"""
Shared fixtures for all test modules.

All fixtures are function-scoped → each test gets a fresh in-memory SQLite
database, so tests are fully isolated.

SQLite is used instead of PostgreSQL so the suite runs without any external
services.  The one known difference is that SQLite ignores FK constraints by
default, which is fine for our tests since we control the seed data.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlmodel import SQLModel
from sqlmodel.ext.asyncio.session import AsyncSession

from app.database import get_session
from app.deps import get_current_user, get_executor, require_admin
from app.main import app
from app.models import Bonus, Question, Submission, Team, Template, User
from app.models.enums import SubmissionStatus

TEST_DB_URL = "sqlite+aiosqlite:///:memory:"


# ── Core DB fixture ────────────────────────────────────────────────────────────

@pytest_asyncio.fixture
async def db_session():
    engine = create_async_engine(TEST_DB_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)

    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.drop_all)
    await engine.dispose()


# ── Client helpers ─────────────────────────────────────────────────────────────

@pytest_asyncio.fixture
async def admin_client(db_session):
    """Authenticated admin client with session override."""
    async def _session():
        yield db_session

    app.dependency_overrides[get_session] = _session
    app.dependency_overrides[require_admin] = lambda: None

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def anon_client(db_session):
    """Unauthenticated client — no admin / user overrides."""
    async def _session():
        yield db_session

    app.dependency_overrides[get_session] = _session

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


# ── Seed helpers ───────────────────────────────────────────────────────────────

@pytest_asyncio.fixture
async def team(db_session) -> Team:
    t = Team(name="Alpha", image="https://example.com/alpha.png")
    db_session.add(t)
    await db_session.commit()
    await db_session.refresh(t)
    return t


@pytest_asyncio.fixture
async def user(db_session, team) -> User:
    u = User(username="alice", team_id=team.id)
    db_session.add(u)
    await db_session.commit()
    await db_session.refresh(u)
    return u


@pytest_asyncio.fixture
async def template(db_session) -> Template:
    t = Template(title="Challenge 1", repo_url="https://github.com/org/repo", training=False)
    db_session.add(t)
    await db_session.commit()
    await db_session.refresh(t)
    return t


@pytest_asyncio.fixture
async def questions(db_session, template) -> list[Question]:
    q1 = Question(template_id=template.id, points=10.0, body="What is 2+2?")
    q2 = Question(template_id=template.id, points=20.0, body="Explain recursion.")
    db_session.add(q1)
    db_session.add(q2)
    await db_session.commit()
    await db_session.refresh(q1)
    await db_session.refresh(q2)
    return [q1, q2]


@pytest_asyncio.fixture
async def graded_submission(db_session, user, team, template) -> Submission:
    sub = Submission(
        user_id=user.id,
        team_id=team.id,
        template_id=template.id,
        agent_endpoint="http://agent.test/",
        status=SubmissionStatus.GRADED,
        grade=75.0,
    )
    db_session.add(sub)
    await db_session.commit()
    await db_session.refresh(sub)
    return sub


@pytest_asyncio.fixture
async def active_submission(db_session, user, team, template) -> Submission:
    sub = Submission(
        user_id=user.id,
        team_id=team.id,
        template_id=template.id,
        agent_endpoint="http://agent.test/",
        status=SubmissionStatus.STARTING,
    )
    db_session.add(sub)
    await db_session.commit()
    await db_session.refresh(sub)
    return sub


# ── Authenticated user client ─────────────────────────────────────────────────

@pytest_asyncio.fixture
async def user_client(db_session, user, team, template):
    """
    Client pre-authenticated as *user*.  Also seeds a template so that the
    submit endpoint (which hard-codes template_id=1) can satisfy the FK.
    Returns (client, user, team).
    """
    executor = ThreadPoolExecutor(max_workers=1)

    async def _session():
        yield db_session

    async def _current_user():
        return user

    app.dependency_overrides[get_session] = _session
    app.dependency_overrides[get_current_user] = _current_user
    app.dependency_overrides[get_executor] = lambda: executor

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac, user, team

    app.dependency_overrides.clear()
    executor.shutdown(wait=False)
