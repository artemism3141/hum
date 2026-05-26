import asyncio
import json
import logging
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.config import settings
from app.database import get_session
from app.deps import get_current_user, get_executor
from concurrent.futures import ProcessPoolExecutor
from app.grading.pipeline import grade_submission_worker
from app.grading.schemas import AnswerItem, SubmitRequest
from app.models.enums import SubmissionStatus
from app.models.submission import Submission
from app.models.team import Team
from app.models.template import Template
from app.models.user import User

router = APIRouter(prefix="/user", tags=["user"])

logger = logging.getLogger(__name__)


_RATE_LIMIT_WINDOW = timedelta(hours=1)
_ACTIVE_STATUSES = (SubmissionStatus.STARTING, SubmissionStatus.PENDING)


async def _get_next_template(team_id: int, session: AsyncSession) -> Template:
    """Round-robin template selection per team.

    Cycles through non-training templates (ordered by id) based on how many
    submissions the team has already created.  Cancelled submissions still
    advance the counter so the rotation is deterministic regardless of outcome.
    """
    templates_result = await session.exec(
        select(Template).where(Template.training == True).order_by(Template.id)
    )
    templates = templates_result.all()

    print(templates)

    if not templates:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "No templates configured")

    count_result = await session.exec(
        select(Submission).where(Submission.team_id == team_id)
    )
    count = len(count_result.all())

    return templates[count % len(templates)]


@router.get("/me")
async def me(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    team_name: str | None = None
    if current_user.team_id:
        team = await session.get(Team, current_user.team_id)
        team_name = team.name if team else None
    return {"username": current_user.username, "team_name": team_name}


@router.get("/submissions")
async def my_submissions(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    result = await session.exec(
        select(Submission)
        .where(Submission.user_id == current_user.id)
        .order_by(Submission.created_at.desc())
    )
    subs = result.all()
    return [
        {
            "submission_id": s.submission_id,
            "comment": s.comment,
            "agent_endpoint": s.agent_endpoint,
            "status": s.status,
            "grade": s.grade,
            "created_at": s.created_at,
        }
        for s in subs
    ]


@router.post("/submit", status_code=status.HTTP_201_CREATED)
async def submit(
    body: SubmitRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    if not current_user.team_id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "User has no team assigned")

    # Block if an active submission already exists
    active_result = await session.exec(
        select(Submission).where(
            Submission.team_id == current_user.team_id,
            Submission.status.in_(_ACTIVE_STATUSES),
        )
    )
    if active_result.first():
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "You already have a pending or starting submission",
        )

    # Rate-limit: one non-cancelled submission per hour window.
    # Cancelled submissions don't count so users can retry immediately.
    cutoff = datetime.now(timezone.utc) - _RATE_LIMIT_WINDOW
    recent_result = await session.exec(
        select(Submission).where(
            Submission.user_id == current_user.id,
            Submission.created_at >= cutoff,
            Submission.status != SubmissionStatus.CANCELED,
        )
    )
    if recent_result.first():
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Rate limit: one submission per hour",
        )

    template = await _get_next_template(current_user.team_id, session)

    submission = Submission(
        user_id=current_user.id,
        team_id=current_user.team_id,
        template_id=template.id,
        agent_endpoint=body.agent_url,
        comment=body.comment,
        status=SubmissionStatus.STARTING,
    )
    session.add(submission)
    await session.commit()
    await session.refresh(submission)

    # TODO build the request body
    # TODO call the agent (body.agent_url)
    
    return {
        "submission_id": submission.submission_id,
        "status": submission.status,
        "template_id": template.id,
        "template_title": template.title,
        "repo_url": template.repo_url,
    }


@router.post("/answer/{submission_id}")
async def submit_answer(
    submission_id: str,
    file: UploadFile,
    session: AsyncSession = Depends(get_session),
    executor: ProcessPoolExecutor = Depends(get_executor),
):
    # check submission_id and status
    logger.info(f"Answer submission: {submission_id}")
    result = await session.exec(
        select(Submission).where(Submission.submission_id == submission_id)
    )
    submission = result.first()
    if not submission:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Submission not found")
    if submission.status not in _ACTIVE_STATUSES:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Submission is {submission.status}, cannot accept answers",
        )

    # check file + extract
    if file.content_type not in ("application/json", "text/plain"):
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "File must be JSON")
    try:
        raw = await file.read()
        data = json.loads(raw)
        answers = [AnswerItem.model_validate(item) for item in data]
    except (json.JSONDecodeError, ValueError) as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"Invalid JSON: {exc}")
    logger.info(f"{submission_id}: json parsed")

    submission.status = SubmissionStatus.PENDING
    session.add(submission)
    await session.commit()
    logger.info(f"{submission_id}: status pending")

    loop = asyncio.get_event_loop()
    loop.run_in_executor(
        executor,
        grade_submission_worker,
        submission.id,
        [a.model_dump() for a in answers],
        settings.database_url,
        settings.openai_api_base,
        settings.openai_api_key,
        settings.openai_model,
    )

    return {"status": SubmissionStatus.PENDING}


@router.post("/cancel/{submission_id}", status_code=status.HTTP_200_OK)
async def cancel_submission(
    submission_id: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    if not current_user.team_id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "User has no team assigned")

    result = await session.exec(
        select(Submission).where(
            Submission.submission_id == submission_id,
            Submission.team_id == current_user.team_id,
        )
    )
    submission = result.first()
    if not submission:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Submission not found")

    if submission.status not in _ACTIVE_STATUSES:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Cannot cancel a submission with status {submission.status}",
        )

    submission.status = SubmissionStatus.CANCELED
    session.add(submission)
    await session.commit()
    return {"status": SubmissionStatus.CANCELED}
