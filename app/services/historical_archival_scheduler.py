import asyncio
import logging
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from app.database import SessionLocal
from app.services.historical_archival_service import (
    archive_and_refresh_history,
)

logger = logging.getLogger(__name__)

INDIA_TZ = ZoneInfo("Asia/Kolkata")

# Temporary cutoff for the December 2026 demo.
NOVEMBER_ARCHIVAL_CUTOFF = datetime(2026, 12, 1, 0, 0)


def get_next_archival_time(now: datetime) -> datetime:
    """Return the next Monday at 12:30 AM Indian time."""

    next_run = now.replace(
        hour=0,
        minute=30,
        second=0,
        microsecond=0,
    )

    days_until_monday = (7 - now.weekday()) % 7
    next_run += timedelta(days=days_until_monday)

    if next_run <= now:
        next_run += timedelta(days=7)

    return next_run


def run_archival(
    cutoff: datetime,
    description: str,
) -> None:
    """Run archival and ETL using a database session."""

    db = SessionLocal()

    try:
        result = archive_and_refresh_history(
            db=db,
            cutoff=cutoff,
        )

        logger.info("%s completed: %s", description, result)

    except Exception:
        logger.exception("%s failed.", description)

    finally:
        db.close()


async def run_historical_archival_scheduler() -> None:
    """Run initial November archival and then archive every Monday."""

    # Temporary one-time November archival for the December demo.
    run_archival(
        cutoff=NOVEMBER_ARCHIVAL_CUTOFF,
        description="Initial November historical archival",
    )

    while True:
        now = datetime.now(INDIA_TZ)
        next_run = get_next_archival_time(now)

        wait_seconds = (next_run - now).total_seconds()

        logger.info(
            "Next historical archival scheduled at %s",
            next_run.isoformat(),
        )

        await asyncio.sleep(wait_seconds)

        now_local = datetime.now(INDIA_TZ)

        monday_start = now_local.replace(
            hour=0,
            minute=0,
            second=0,
            microsecond=0,
        ) - timedelta(days=now_local.weekday())

        cutoff = monday_start.replace(tzinfo=None)

        run_archival(
            cutoff=cutoff,
            description="Weekly historical archival",
        )
