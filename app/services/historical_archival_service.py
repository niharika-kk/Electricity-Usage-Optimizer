import logging
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.ml.etl.etl_pipeline import run_etl
from app.models.live_meter_reading import LiveMeterReading
from app.models.meter_reading import MeterReading

logger = logging.getLogger(__name__)


def archive_live_readings(
    db: Session,
    cutoff: datetime,
) -> int:
    """Copy completed live readings before the cutoff into historical data."""

    live_readings = db.scalars(
        select(LiveMeterReading)
        .where(LiveMeterReading.reading_timestamp < cutoff)
        .order_by(
            LiveMeterReading.meter_id,
            LiveMeterReading.reading_timestamp,
        )
    ).all()

    if not live_readings:
        logger.info("No live readings available for historical archival.")
        return 0

    records = [
        {
            "meter_id": reading.meter_id,
            "reading_timestamp": reading.reading_timestamp,
            "energy_kwh": reading.energy_kwh,
            "reading_source": "historical",
            "avg_voltage": reading.avg_voltage,
            "avg_current": reading.avg_current,
            "frequency_hz": reading.frequency_hz,
        }
        for reading in live_readings
    ]

    statement = (
        pg_insert(MeterReading)
        .values(records)
        .on_conflict_do_nothing(
            index_elements=[
                "meter_id",
                "reading_timestamp",
            ]
        )
        .returning(MeterReading.id)
    )

    result = db.execute(statement)
    inserted_count = len(result.fetchall())

    # Commit archival before running ETL.
    db.commit()

    logger.info(
        "Historical archival completed. Inserted %s readings.",
        inserted_count,
    )

    return inserted_count


def archive_and_refresh_history(
    db: Session,
    cutoff: datetime,
) -> dict[str, int]:
    """Archive live readings and refresh cleaned historical consumption."""

    inserted_count = archive_live_readings(db, cutoff)

    # Run ETL even if no new rows were inserted.
    # This also allows a previous failed ETL run to recover.
    run_etl(db)

    logger.info("Historical ETL refresh completed successfully.")

    return {
        "archived_readings": inserted_count,
    }
