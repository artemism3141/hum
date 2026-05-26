"""
Background asyncio task: cancels submissions older than 1 h that are still
in STARTING or PENDING status. Runs every 60 seconds without blocking the API.
"""

import asyncio
import logging
from datetime import datetime, timedelta, timezone

from sqlmodel import select

from app.database import async_session_factory
from app.models.enums import SubmissionStatus
from app.models.submission import Submission

logger = logging.getLogger(__name__)

_STALE_AFTER = timedelta(hours=1)
_ACTIVE_STATUSES = (SubmissionStatus.STARTING, SubmissionStatus.PENDING)


async def cleanup_stale_submissions() -> None:
    logger.info("Cleanup task started")
    while True:
        try:
            await asyncio.sleep(60)
            cutoff = datetime.now(timezone.utc) - _STALE_AFTER
            async with async_session_factory() as session:
                result = await session.exec(
                    select(Submission).where(
                        Submission.status.in_(_ACTIVE_STATUSES),
                        Submission.created_at < cutoff,
                    )
                )
                stale = result.all()
                if stale:
                    for sub in stale:
                        sub.status = SubmissionStatus.CANCELED
                        session.add(sub)
                    await session.commit()
                    logger.info("Cancelled %d stale submission(s)", len(stale))
        except asyncio.CancelledError:
            logger.info("Cleanup task stopped")
            return
        except Exception:
            logger.exception("Error in cleanup task")
