import argparse
import logging
import math
import random
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.meter import Meter
from app.models.meter_reading import MeterReading

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

DAYS_OF_HISTORY = 730
INTERVAL_MINUTES = 15
BATCH_SIZE = 5000
INDIA_TZ = ZoneInfo("Asia/Kolkata")


def local_naive(value: datetime) -> datetime:
    """Convert timestamps to local Indian time without timezone information."""
    if value.tzinfo is not None:
        return value.astimezone(INDIA_TZ).replace(tzinfo=None)
    return value


def generate_reading(
    meter_id: int,
    timestamp: datetime,
    rng: random.Random,
) -> dict:
    """Generate one synthetic household electricity reading."""

    hour = timestamp.hour + timestamp.minute / 60
    month = timestamp.month
    weekday = timestamp.weekday()

    morning_peak = math.exp(-(((hour - 7.5) / 1.8) ** 2))
    evening_peak = math.exp(-(((hour - 19.5) / 2.5) ** 2))
    daytime_activity = math.exp(-(((hour - 13.0) / 4.0) ** 2))

    daily_factor = (
        0.55 + 0.55 * morning_peak + 1.15 * evening_peak + 0.30 * daytime_activity
    )

    seasonal_factor = 1.0
    if month in (3, 4, 5, 6):
        seasonal_factor = 1.30
    elif month in (11, 12, 1):
        seasonal_factor = 0.90

    weekend_factor = 1.12 if weekday >= 5 else 1.0

    household_factor = {
        1: 1.00,
        3: 1.15,
        4: 0.85,
        5: 1.25,
        6: 0.95,
    }.get(meter_id, 1.0)

    variation = rng.uniform(0.75, 1.25)

    energy_kwh = (
        0.055
        * daily_factor
        * seasonal_factor
        * weekend_factor
        * household_factor
        * variation
    )

    if month in (3, 4, 5, 6) and 13 <= hour <= 17:
        if rng.random() < 0.12:
            energy_kwh += rng.uniform(0.08, 0.30)

    energy_kwh = round(max(0.001, energy_kwh), 6)

    voltage = round(rng.uniform(220.0, 240.0), 3)
    current = round((energy_kwh * 4 * 1000) / voltage, 3)
    frequency = round(rng.uniform(49.8, 50.2), 3)

    return {
        "meter_id": meter_id,
        "reading_timestamp": timestamp,
        "energy_kwh": Decimal(str(energy_kwh)),
        "reading_source": "historical",
        "avg_voltage": Decimal(str(voltage)),
        "avg_current": Decimal(str(current)),
        "frequency_hz": Decimal(str(frequency)),
    }


def insert_batch(db: Session, batch: list[dict[str, Any]]) -> int:
    """Insert readings without overwriting existing meter timestamps."""

    if not batch:
        return 0

    statement = (
        pg_insert(MeterReading)
        .values(batch)
        .on_conflict_do_nothing(index_elements=["meter_id", "reading_timestamp"])
        .returning(MeterReading.meter_id)
    )

    result = db.execute(statement)
    inserted_count = len(result.fetchall())
    db.commit()

    return inserted_count


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate synthetic historical meter readings."
    )

    parser.add_argument(
        "--execute",
        action="store_true",
        help="Insert readings. Without this flag, only preview.",
    )

    parser.add_argument(
        "--start",
        type=datetime.fromisoformat,
        help="Optional start datetime (YYYY-MM-DD HH:MM:SS).",
    )

    parser.add_argument(
        "--end",
        type=datetime.fromisoformat,
        help="Optional end datetime (exclusive).",
    )

    args = parser.parse_args()

    if (args.start is None) != (args.end is None):
        parser.error("Both --start and --end must be provided together.")

    if args.start and args.end and args.start >= args.end:
        parser.error("--start must be earlier than --end.")

    if args.start and args.end:
        start_check = local_naive(args.start)
        end_check = local_naive(args.end)

        for value in (start_check, end_check):
            if value.minute % INTERVAL_MINUTES != 0 or value.second != 0:
                parser.error(
                    "Dates must align with 15-minute intervals "
                    "(00, 15, 30, or 45 minutes, with zero seconds)."
                )

    db = SessionLocal()

    try:
        meters = db.scalars(select(Meter).order_by(Meter.id)).all()

        if not meters:
            raise RuntimeError("No meters found. Create the meters first.")

        logger.info("Found %s meters.", len(meters))

        total_slots = 0
        total_missing = 0
        meter_ranges = []

        for meter in meters:
            if args.start and args.end:
                start = local_naive(args.start)
                end = local_naive(args.end)
            else:
                start = local_naive(meter.installed_at)
                end = start + timedelta(days=DAYS_OF_HISTORY)

            slots = int((end - start).total_seconds() / (INTERVAL_MINUTES * 60))

            existing_historical = (
                db.scalar(
                    select(func.count())
                    .select_from(MeterReading)
                    .where(
                        MeterReading.meter_id == meter.id,
                        MeterReading.reading_source == "historical",
                        MeterReading.reading_timestamp >= start,
                        MeterReading.reading_timestamp < end,
                    )
                )
                or 0
            )

            missing_slots = max(0, slots - existing_historical)

            existing_live = (
                db.scalar(
                    select(func.count())
                    .select_from(MeterReading)
                    .where(
                        MeterReading.meter_id == meter.id,
                        MeterReading.reading_source == "simulated_live",
                    )
                )
                or 0
            )

            total_slots += slots
            total_missing += missing_slots

            meter_ranges.append((meter, start, end))

            logger.info(
                "Meter %s (%s): %s to %s | "
                "%s expected | %s historical existing | "
                "%s estimated missing | %s live preserved",
                meter.id,
                meter.meter_number,
                start,
                end,
                slots,
                existing_historical,
                missing_slots,
                existing_live,
            )

        logger.info("Total expected intervals: %s", total_slots)
        logger.info("Total estimated missing intervals: %s", total_missing)

        if not args.execute:
            logger.info("DRY RUN ONLY: no records were inserted.")
            logger.info("Review the output before running with --execute.")
            return

        total_inserted = 0

        for meter, start, end in meter_ranges:
            timestamp = start
            rng = random.Random(20261029 + meter.id)
            batch = []

            logger.info(
                "Processing meter %s for range %s to %s...",
                meter.id,
                start,
                end,
            )

            while timestamp < end:
                batch.append(generate_reading(meter.id, timestamp, rng))
                timestamp += timedelta(minutes=INTERVAL_MINUTES)

                if len(batch) >= BATCH_SIZE:
                    total_inserted += insert_batch(db, batch)
                    batch.clear()

            if batch:
                total_inserted += insert_batch(db, batch)
                batch.clear()

        logger.info("Historical generation completed.")
        logger.info("Actually inserted readings: %s", total_inserted)

        for meter in meters:
            count = (
                db.scalar(
                    select(func.count())
                    .select_from(MeterReading)
                    .where(
                        MeterReading.meter_id == meter.id,
                        MeterReading.reading_source == "historical",
                    )
                )
                or 0
            )

            logger.info(
                "Meter %s: %s historical readings now stored.",
                meter.id,
                count,
            )

    except Exception:
        db.rollback()
        logger.exception("Historical reading generation failed.")
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()
