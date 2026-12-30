from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any

from app.models.meter_reading import MeterReading


class MeterReadingRepositoryInterface(ABC):
    """Contract for meter-reading data access."""

    @abstractmethod
    def create(self, reading_data: dict[str, Any]) -> Any:
        """Create and return a meter reading."""
        raise NotImplementedError

    @abstractmethod
    def get_by_id(self, reading_id: int) -> Any | None:
        """Return a reading by its ID, or None if not found."""
        raise NotImplementedError

    @abstractmethod
    def get_latest_by_meter(self, meter_id: int) -> Any | None:
        """Return the latest reading for a meter, or None."""
        raise NotImplementedError

    @abstractmethod
    def get_by_meter_and_date_range(
        self,
        meter_id: int,
        start_datetime: datetime,
        end_datetime: datetime,
    ) -> list[MeterReading]:
        """Return readings for a meter within a date range."""
        raise NotImplementedError

    @abstractmethod
    def exists_at_timestamp(
        self,
        meter_id: int,
        reading_timestamp: datetime,
    ) -> bool:
        """Check whether a reading exists at this timestamp."""
        raise NotImplementedError
