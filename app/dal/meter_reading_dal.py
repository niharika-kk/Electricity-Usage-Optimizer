from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.interface.repositories.meter_reading_repository_interface import (
    MeterReadingRepositoryInterface,
)
from app.models.meter_reading import MeterReading


class MeterReadingDAL(MeterReadingRepositoryInterface):
    """SQLAlchemy implementation of the meter-reading repository."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, reading_data: dict[str, Any]) -> MeterReading:
        reading = MeterReading(**reading_data)
        self.db.add(reading)
        self.db.commit()
        self.db.refresh(reading)
        return reading

    def get_by_id(self, reading_id: int) -> MeterReading | None:
        statement = select(MeterReading).where(MeterReading.id == reading_id)
        return self.db.scalar(statement)

    def get_latest_by_meter(self, meter_id: int) -> MeterReading | None:
        statement = (
            select(MeterReading)
            .where(MeterReading.meter_id == meter_id)
            .order_by(
                MeterReading.reading_timestamp.desc(),
                MeterReading.id.desc(),
            )
            .limit(1)
        )
        return self.db.scalar(statement)

    def get_by_meter_and_date_range(
        self,
        meter_id: int,
        start_datetime: datetime,
        end_datetime: datetime,
    ) -> list[MeterReading]:
        """Return readings for a meter within a date range."""
        statement = (
            select(MeterReading)
            .where(
                MeterReading.meter_id == meter_id,
                MeterReading.reading_timestamp >= start_datetime,
                MeterReading.reading_timestamp < end_datetime,
            )
            .order_by(MeterReading.reading_timestamp)
        )
        return list(self.db.scalars(statement).all())

    def exists_at_timestamp(
        self,
        meter_id: int,
        reading_timestamp: datetime,
    ) -> bool:
        statement = select(MeterReading.id).where(
            MeterReading.meter_id == meter_id,
            MeterReading.reading_timestamp == reading_timestamp,
        )
        return self.db.scalar(statement) is not None
