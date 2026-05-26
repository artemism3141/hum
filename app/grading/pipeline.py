"""
Grading pipeline — runs inside a subprocess via ProcessPoolExecutor.

Each worker call creates its own asyncio event loop and DB engine so it
is fully isolated from the parent process.
"""

import asyncio
import logging

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.grading.judge import judge_question
from app.models.enums import SubmissionStatus
from app.models.note import Note
from app.models.question import Question
from app.models.submission import Submission

logger = logging.getLogger(__name__)

_ACTIVE_STATUSES = {SubmissionStatus.STARTING, SubmissionStatus.PENDING}


def grade_submission_worker(
    submission_id: int,
    answers: list[dict],
    db_url: str,
    openai_base: str,
    openai_key: str,
    openai_model: str,
) -> None:
    """Entry point executed in a subprocess. Blocks until grading completes."""
    asyncio.run(
        _grade(submission_id, answers, db_url, openai_base, openai_key, openai_model)
    )


async def _grade(
    submission_id: int,
    answers: list[dict],
    db_url: str,
    openai_base: str,
    openai_key: str,
    openai_model: str,
) -> None:
    engine = create_async_engine(db_url, echo=False)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    try:
        async with session_factory() as session:
            submission = await session.get(Submission, submission_id)
            if not submission or submission.status not in _ACTIVE_STATUSES:
                return

            questions_result = await session.exec(
                select(Question).where(Question.template_id == submission.template_id)
            )
            questions = questions_result.all()

            answer_map: dict[int, dict] = {int(a["question"]): a for a in answers}
            logger.info(f"answer_map {answer_map}")
            logger.info(f"answer_map_keys: {set(answer_map.keys())}")
            q_set = {q.id for q in questions}
            logger.info(f"questions_keys:  {q_set}")

            if set(answer_map.keys()) != {q.id for q in questions}:
                logger.warning(
                    "Submission %s: answer/question mismatch — cancelling", submission_id
                )
                submission.status = SubmissionStatus.CANCELED
                session.add(submission)
                await session.commit()
                return

            total_grade = 0.0

            for question in questions:
                a = answer_map[question.id]
                score, reasoning = await judge_question(
                    question_body=question.body,
                    question_points=question.points,
                    grading_prompt=question.grading_prompt,
                    answer=a["answer"],
                    confidence=a["confidence"],
                    evidence=a.get("evidence", []),
                    openai_base=openai_base,
                    openai_key=openai_key,
                    openai_model=openai_model,
                )
                note = Note(
                    question_id=question.id,
                    submission_id=submission_id,
                    team_id=submission.team_id,
                    score=score,
                    reasoning=reasoning,
                )
                session.add(note)
                total_grade += score

            submission.grade = total_grade
            submission.status = SubmissionStatus.GRADED
            session.add(submission)
            await session.commit()

    except Exception:
        logger.exception("Grading failed for submission %s", submission_id)
    finally:
        await engine.dispose()
