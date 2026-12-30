import asyncio
import logging
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from fastapi import HTTPException

from app.dal.bill_dal import BillDAL
from app.dal.meter_dal import MeterDAL
from app.dal.meter_reading_dal import MeterReadingDAL
from app.dal.service_connection_dal import ServiceConnectionDAL
from app.dal.tariff_dal import TariffDAL
from app.database import SessionLocal
from app.services.bill_service import BillService
from app.services.historical_archival_service import (
    archive_and_refresh_history,
)

logger = logging.getLogger(__name__)

INDIA_TZ = ZoneInfo("Asia/Kolkata")


def get_next_monthly_billing_time(now: datetime) -> datetime:
    """Return the next first day of a month at 1:00 AM Indian time."""

    next_run = now.replace(
        day=1,
        hour=1,
        minute=0,
        second=0,
        microsecond=0,
    )

    if next_run <= now:
        if now.month == 12:
            next_run = next_run.replace(
                year=now.year + 1,
                month=1,
            )
        else:
            next_run = next_run.replace(month=now.month + 1)

    return next_run


def run_monthly_billing(run_date: date | None = None) -> None:
    """Archive previous-month readings and generate bills for active connections."""

    if run_date is None:
        run_date = datetime.now(INDIA_TZ).date()

    current_month_start = run_date.replace(day=1)
    previous_month = (current_month_start - timedelta(days=1)).replace(day=1)

    cutoff = datetime.combine(current_month_start, time.min)

    db = SessionLocal()

    try:
        # Archive live readings and refresh ETL before generating bills.
        archival_result = archive_and_refresh_history(
            db=db,
            cutoff=cutoff,
        )

        logger.info(
            "Monthly archival and ETL completed: %s",
            archival_result,
        )

        bill_repository = BillDAL(db)
        service_connection_repository = ServiceConnectionDAL(db)

        bill_service = BillService(
            bill_repository=bill_repository,
            service_connection_repository=service_connection_repository,
            tariff_repository=TariffDAL(db),
            meter_repository=MeterDAL(db),
            meter_reading_repository=MeterReadingDAL(db),
        )

        connections = service_connection_repository.get_all_active()

        logger.info(
            "Starting bill generation for %s active service connections for %s.",
            len(connections),
            previous_month,
        )

        generated_count = 0
        skipped_count = 0
        failed_count = 0

        for connection in connections:
            existing_bill = bill_repository.get_by_connection_and_month(
                connection.id,
                previous_month,
            )

            if existing_bill:
                logger.info(
                    "Skipping existing bill for service connection %s.",
                    connection.id,
                )
                skipped_count += 1
                continue

            try:
                bill_service.generate_bill(
                    service_connection_id=connection.id,
                    billing_month=previous_month,
                )

                generated_count += 1

                logger.info(
                    "Bill generated for service connection %s.",
                    connection.id,
                )

            except HTTPException as exc:
                failed_count += 1

                logger.warning(
                    "Bill generation skipped for service connection %s: %s",
                    connection.id,
                    exc.detail,
                )

            except Exception:
                failed_count += 1

                logger.exception(
                    "Bill generation failed for service connection %s.",
                    connection.id,
                )

        logger.info(
            "Monthly billing completed for %s. Generated: %s, skipped: %s, failed: %s.",
            previous_month,
            generated_count,
            skipped_count,
            failed_count,
        )

    except Exception:
        logger.exception(
            "Monthly archival, ETL, or billing process failed for %s.",
            previous_month,
        )

    finally:
        db.close()


async def run_monthly_billing_scheduler() -> None:
    """Run automatic monthly billing on the first day at 1:00 AM."""
    run_monthly_billing()

    while True:
        now = datetime.now(INDIA_TZ)
        next_run = get_next_monthly_billing_time(now)

        wait_seconds = (next_run - now).total_seconds()

        logger.info(
            "Next monthly billing scheduled at %s",
            next_run.isoformat(),
        )

        await asyncio.sleep(wait_seconds)

        run_monthly_billing()
