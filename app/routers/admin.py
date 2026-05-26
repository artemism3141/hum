from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.database import get_session
from app.deps import require_admin
from app.models.bonus import Bonus
from app.models.hackathon import HackathonInfo
from app.models.question import Question
from app.models.team import Team
from app.models.template import Template
from app.models.user import User

router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(require_admin)],
)


# ── Teams ─────────────────────────────────────────────────────────────────────

class TeamCreate(BaseModel):
    name: str
    image: str | None = None


class TeamUpdate(BaseModel):
    name: str | None = None
    image: str | None = None


@router.get("/teams", tags=["teams"])
async def list_teams(session: AsyncSession = Depends(get_session)):
    result = await session.exec(select(Team))
    return result.all()


@router.post("/teams", tags=["teams"], status_code=status.HTTP_201_CREATED)
async def create_team(body: TeamCreate, session: AsyncSession = Depends(get_session)):
    team = Team(**body.model_dump())
    session.add(team)
    await session.commit()
    await session.refresh(team)
    return team


@router.get("/teams/{team_id}", tags=["teams"])
async def get_team(team_id: int, session: AsyncSession = Depends(get_session)):
    team = await session.get(Team, team_id)
    if not team:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Team not found")
    return team


@router.patch("/teams/{team_id}", tags=["teams"])
async def update_team(
    team_id: int, body: TeamUpdate, session: AsyncSession = Depends(get_session)
):
    team = await session.get(Team, team_id)
    if not team:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Team not found")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(team, field, value)
    session.add(team)
    await session.commit()
    await session.refresh(team)
    return team


@router.delete("/teams/{team_id}", tags=["teams"], status_code=status.HTTP_204_NO_CONTENT)
async def delete_team(team_id: int, session: AsyncSession = Depends(get_session)):
    team = await session.get(Team, team_id)
    if not team:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Team not found")
    await session.delete(team)
    await session.commit()


# ── Users ─────────────────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    username: str
    team_id: int | None = None


class UserUpdate(BaseModel):
    username: str | None = None
    team_id: int | None = None


@router.get("/users", tags=["users"])
async def list_users(session: AsyncSession = Depends(get_session)):
    result = await session.exec(select(User))
    return result.all()


@router.post("/users", tags=["users"], status_code=status.HTTP_201_CREATED)
async def create_user(body: UserCreate, session: AsyncSession = Depends(get_session)):
    user = User(**body.model_dump())
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


@router.get("/users/{user_id}", tags=["users"])
async def get_user(user_id: int, session: AsyncSession = Depends(get_session)):
    user = await session.get(User, user_id)
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    return user


@router.patch("/users/{user_id}", tags=["users"])
async def update_user(
    user_id: int, body: UserUpdate, session: AsyncSession = Depends(get_session)
):
    user = await session.get(User, user_id)
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(user, field, value)
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


@router.delete("/users/{user_id}", tags=["users"], status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(user_id: int, session: AsyncSession = Depends(get_session)):
    user = await session.get(User, user_id)
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    await session.delete(user)
    await session.commit()


class AssignTeam(BaseModel):
    team_id: int


@router.post("/users/{user_id}/team", tags=["users"])
async def assign_user_to_team(
    user_id: int, body: AssignTeam, session: AsyncSession = Depends(get_session)
):
    user = await session.get(User, user_id)
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    team = await session.get(Team, body.team_id)
    if not team:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Team not found")
    user.team_id = body.team_id
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


# ── Templates ─────────────────────────────────────────────────────────────────

class TemplateCreate(BaseModel):
    title: str
    repo_url: str
    training: bool = False


class TemplateUpdate(BaseModel):
    title: str | None = None
    repo_url: str | None = None
    training: bool | None = None


@router.get("/templates", tags=["template"])
async def list_templates(session: AsyncSession = Depends(get_session)):
    result = await session.exec(select(Template))
    a = result.all()
    return a


@router.post("/templates", tags=["template"], status_code=status.HTTP_201_CREATED)
async def create_template(body: TemplateCreate, session: AsyncSession = Depends(get_session)):
    template = Template(**body.model_dump())
    session.add(template)
    await session.commit()
    await session.refresh(template)
    return template


@router.get("/templates/{template_id}", tags=["template"])
async def get_template(template_id: int, session: AsyncSession = Depends(get_session)):
    template = await session.get(Template, template_id)
    if not template:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Template not found")
    return template


@router.patch("/templates/{template_id}", tags=["template"])
async def update_template(
    template_id: int, body: TemplateUpdate, session: AsyncSession = Depends(get_session)
):
    template = await session.get(Template, template_id)
    if not template:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Template not found")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(template, field, value)
    session.add(template)
    await session.commit()
    await session.refresh(template)
    return template


@router.delete("/templates/{template_id}", tags=["template"], status_code=status.HTTP_204_NO_CONTENT)
async def delete_template(template_id: int, session: AsyncSession = Depends(get_session)):
    template = await session.get(Template, template_id)
    if not template:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Template not found")
    await session.delete(template)
    await session.commit()


# ── Questions ─────────────────────────────────────────────────────────────────

class QuestionCreate(BaseModel):
    template_id: int
    points: float
    body: str
    grading_prompt: str | None = None


class QuestionUpdate(BaseModel):
    points: float | None = None
    body: str | None = None
    grading_prompt: str | None = None


@router.get("/templates/{template_id}/questions", tags=["questions"])
async def list_questions(template_id: int, session: AsyncSession = Depends(get_session)):
    result = await session.exec(
        select(Question).where(Question.template_id == template_id)
    )
    return result.all()


@router.post("/questions", tags=["questions"], status_code=status.HTTP_201_CREATED)
async def create_question(body: QuestionCreate, session: AsyncSession = Depends(get_session)):
    question = Question(**body.model_dump())
    session.add(question)
    await session.commit()
    await session.refresh(question)
    return question


@router.patch("/questions/{question_id}", tags=["questions"])
async def update_question(
    question_id: int, body: QuestionUpdate, session: AsyncSession = Depends(get_session)
):
    question = await session.get(Question, question_id)
    if not question:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Question not found")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(question, field, value)
    session.add(question)
    await session.commit()
    await session.refresh(question)
    return question


@router.delete("/questions/{question_id}", tags=["questions"], status_code=status.HTTP_204_NO_CONTENT)
async def delete_question(question_id: int, session: AsyncSession = Depends(get_session)):
    question = await session.get(Question, question_id)
    if not question:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Question not found")
    await session.delete(question)
    await session.commit()


# ── Bonuses ───────────────────────────────────────────────────────────────────

class BonusCreate(BaseModel):
    team_id: int
    points: float
    title: str
    body: str
    answer: str


class BonusUpdate(BaseModel):
    points: float | None = None
    title: str | None = None
    body: str | None = None
    answer: str | None = None


@router.get("/bonuses", tags=["bonus"])
async def list_bonuses(
    team_id: int | None = None, session: AsyncSession = Depends(get_session)
):
    stmt = select(Bonus)
    if team_id is not None:
        stmt = stmt.where(Bonus.team_id == team_id)
    result = await session.exec(stmt)
    return result.all()


@router.post("/bonuses", tags=["bonus"], status_code=status.HTTP_201_CREATED)
async def create_bonus(body: BonusCreate, session: AsyncSession = Depends(get_session)):
    bonus = Bonus(**body.model_dump())
    session.add(bonus)
    await session.commit()
    await session.refresh(bonus)
    return bonus


@router.patch("/bonuses/{bonus_id}", tags=["bonus"])
async def update_bonus(
    bonus_id: int, body: BonusUpdate, session: AsyncSession = Depends(get_session)
):
    bonus = await session.get(Bonus, bonus_id)
    if not bonus:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Bonus not found")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(bonus, field, value)
    session.add(bonus)
    await session.commit()
    await session.refresh(bonus)
    return bonus


@router.delete("/bonuses/{bonus_id}", tags=["bonus"], status_code=status.HTTP_204_NO_CONTENT)
async def delete_bonus(bonus_id: int, session: AsyncSession = Depends(get_session)):
    bonus = await session.get(Bonus, bonus_id)
    if not bonus:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Bonus not found")
    await session.delete(bonus)
    await session.commit()


# ── HackathonInfo ─────────────────────────────────────────────────────────────

class HackathonInfoUpdate(BaseModel):
    timezone: str | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None
    score_max: float | None = None


@router.get("/hackathon", tags=["hackathon"])
async def get_hackathon_info(session: AsyncSession = Depends(get_session)):
    info = await session.get(HackathonInfo, 1)
    if not info:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Hackathon info not configured")
    return info


@router.put("/hackathon", tags=["hackathon"])
async def upsert_hackathon_info(
    body: HackathonInfoUpdate, session: AsyncSession = Depends(get_session)
):
    info = await session.get(HackathonInfo, 1)
    if not info:
        info = HackathonInfo(id=1)
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(info, field, value)
    session.add(info)
    await session.commit()
    await session.refresh(info)
    return info
