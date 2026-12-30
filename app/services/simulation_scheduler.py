import asyncio
import logging
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from app.database import SessionLocal
from app.services.simulation_service import generate_elapsed_readings

logger = logging.getLogger(__name__)

INDIA_TZ = ZoneInfo("Asia/Kolkata")
INTERVAL_MINUTES = 15


async def run_simulation_scheduler() -> None:
    """Generate simulated meter readings every 15 minutes."""

    while True:
        now = datetime.now(INDIA_TZ)

        next_run = now.replace(second=0, microsecond=0)
        minutes_until_next = INTERVAL_MINUTES - now.minute % INTERVAL_MINUTES
        next_run += timedelta(minutes=minutes_until_next)

        wait_seconds = (next_run - now).total_seconds()

        logger.info(
            "Next simulated reading generation scheduled at %s",
            next_run.isoformat(),
        )

        await asyncio.sleep(wait_seconds)

        db = SessionLocal()

        try:
            result = generate_elapsed_readings(db)

            logger.info(
                "Automatic simulation completed: %s",
                result,
            )

        except Exception:
            logger.exception("Automatic simulation failed")

        finally:
            db.close()
