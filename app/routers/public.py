from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select as sa_select

from app.database import get_session
from app.models.bonus import Bonus
from app.models.enums import SubmissionStatus
from app.models.hackathon import HackathonInfo
from app.models.submission import Submission
from app.models.team import Team

router = APIRouter(prefix="/public", tags=["public"])


class LeaderboardEntry(BaseModel):
    team_id: int
    team_name: str
    image: str | None
    best_submission: float
    bonus_total: float
    score: float


@router.get("/leaderboard", response_model=list[LeaderboardEntry])
async def leaderboard(session: AsyncSession = Depends(get_session)):
    best_sub = func.coalesce(func.max(Submission.grade), 0.0)
    bonus_sum = func.coalesce(func.sum(Bonus.points), 0.0)

    stmt = (
        sa_select(
            Team.id.label("team_id"),
            Team.name.label("team_name"),
            Team.image.label("image"),
            best_sub.label("best_submission"),
            bonus_sum.label("bonus_total"),
            (best_sub + bonus_sum).label("score"),
        )
        .outerjoin(
            Submission,
            (Submission.team_id == Team.id)
            & (Submission.status == SubmissionStatus.GRADED),
        )
        .outerjoin(Bonus, Bonus.team_id == Team.id)
        .group_by(Team.id, Team.name, Team.image)
        .order_by((best_sub + bonus_sum).desc())
    )

    result = await session.execute(stmt)
    rows = result.mappings().all()
    return [LeaderboardEntry(**row) for row in rows]


@router.get("/hackathon")
async def hackathon_info(session: AsyncSession = Depends(get_session)):
    info = await session.get(HackathonInfo, 1)
    if not info:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Hackathon info not configured")
    return info
