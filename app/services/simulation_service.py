import random
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.live_meter_reading import LiveMeterReading
from app.models.meter import Meter
from scripts.generate_historical_readings import (
    generate_reading,
    local_naive,
)

INDIA_TZ = ZoneInfo("Asia/Kolkata")
INTERVAL_MINUTES = 15


def generate_elapsed_readings(db: Session) -> dict:
    """Generate missing completed 15-minute simulated meter readings."""

    now_local = datetime.now(INDIA_TZ)

    completed_boundary = now_local.replace(
        minute=(now_local.minute // INTERVAL_MINUTES) * INTERVAL_MINUTES,
        second=0,
        microsecond=0,
    )

    last_completed_timestamp = local_naive(completed_boundary) - timedelta(
        minutes=INTERVAL_MINUTES
    )

    meters = db.scalars(
        select(Meter).where(Meter.status == "active").order_by(Meter.id)
    ).all()

    # Retrieve all existing live timestamps up to the latest
    # completed interval, not just the previous and current day.
    existing_rows = db.execute(
        select(
            LiveMeterReading.meter_id,
            LiveMeterReading.reading_timestamp,
        ).where(LiveMeterReading.reading_timestamp <= last_completed_timestamp)
    ).all()

    existing_timestamps: dict[int, set[datetime]] = {}

    for meter_id, timestamp in existing_rows:
        existing_timestamps.setdefault(meter_id, set()).add(timestamp)

    inserted_count = 0
    skipped_count = 0

    try:
        for meter in meters:
            meter_timestamps = existing_timestamps.setdefault(meter.id, set())

            timestamp = datetime(
                now_local.year,
                now_local.month,
                1,
            )

            rng = random.Random()

            while timestamp <= last_completed_timestamp:
                if timestamp in meter_timestamps:
                    skipped_count += 1

                else:
                    reading = generate_reading(
                        meter_id=meter.id,
                        timestamp=timestamp,
                        rng=rng,
                    )

                    reading.pop("reading_source", None)

                    db.add(LiveMeterReading(**reading))

                    meter_timestamps.add(timestamp)
                    inserted_count += 1

                timestamp += timedelta(minutes=INTERVAL_MINUTES)

        db.commit()

    except Exception:
        db.rollback()
        raise

    return {
        "date": now_local.date().isoformat(),
        "meters_processed": len(meters),
        "inserted_readings": inserted_count,
        "skipped_readings": skipped_count,
    }
