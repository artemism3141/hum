from concurrent.futures import ProcessPoolExecutor
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.config import settings
from app.database import get_session
from app.models.user import User

_executor: ProcessPoolExecutor | None = None


def set_executor(exc: ProcessPoolExecutor) -> None:
    global _executor
    _executor = exc


def get_executor() -> ProcessPoolExecutor:
    if _executor is None:
        raise RuntimeError("Executor not initialised")
    return _executor


async def get_current_user(
    x_user_id: Annotated[int | None, Header()] = None,
    session: AsyncSession = Depends(get_session),
) -> User:
    if x_user_id is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "X-User-Id header required")
    user = await session.get(User, x_user_id)
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    return user


#def require_admin(x_api_key: Annotated[str | None, Header()] = None) -> None:
def require_admin() -> None:
    pass
    #if x_api_key != settings.admin_api_key:
    #    raise HTTPException(status.HTTP_403_FORBIDDEN, "Invalid admin API key")
