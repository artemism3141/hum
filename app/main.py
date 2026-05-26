import asyncio
import logging
from concurrent.futures import ProcessPoolExecutor
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlmodel import SQLModel

from app.database import engine
from app.deps import set_executor
from app.models import (  # noqa: F401  — side-effect: registers all tables
    Bonus,
    HackathonInfo,
    Note,
    Question,
    Submission,
    Team,
    Template,
    User,
)
from app.routers import admin, public, user
from app.tasks.cleanup import cleanup_stale_submissions

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)

    executor = ProcessPoolExecutor(max_workers=4)
    set_executor(executor)

    cleanup_task = asyncio.create_task(cleanup_stale_submissions())

    yield

    cleanup_task.cancel()
    try:
        await cleanup_task
    except asyncio.CancelledError:
        pass

    executor.shutdown(wait=False)
    await engine.dispose()


app = FastAPI(title="Hackathon Leaderboard", version="0.1.0", lifespan=lifespan)

app.include_router(admin.router)
app.include_router(public.router)
app.include_router(user.router)


@app.get("/health")
async def health():
    return {"status": "ok"}
