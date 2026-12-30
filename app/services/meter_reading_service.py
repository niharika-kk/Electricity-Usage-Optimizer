from datetime import datetime
from decimal import Decimal
from typing import Any

from app.interface.repositories.meter_reading_repository_interface import (
    MeterReadingRepositoryInterface,
)
from app.interface.services.meter_reading_service_interface import (
    MeterReadingServiceInterface,
)


class MeterReadingService(MeterReadingServiceInterface):
    """Business logic for meter readings."""

    def __init__(
        self,
        repository: MeterReadingRepositoryInterface,
    ) -> None:
        self.repository = repository

    def create_reading(self, reading_data: dict[str, Any]) -> Any:
        """Validate and save a meter reading."""
        required_fields = {"meter_id", "reading_timestamp", "energy_kwh"}
        missing_fields = required_fields - reading_data.keys()

        if missing_fields:
            raise ValueError(
                f"Missing required fields: {', '.join(sorted(missing_fields))}"
            )

        meter_id = reading_data["meter_id"]
        timestamp = reading_data["reading_timestamp"]
        energy_kwh = reading_data["energy_kwh"]

        if not isinstance(meter_id, int) or isinstance(meter_id, bool) or meter_id <= 0:
            raise ValueError("meter_id must be a positive integer")

        if not isinstance(timestamp, datetime):
            raise ValueError("reading_timestamp must be a datetime")

        if not isinstance(energy_kwh, (int, float, Decimal)):
            raise ValueError("energy_kwh must be numeric")

        if not Decimal(str(energy_kwh)).is_finite():
            raise ValueError("energy_kwh must be a finite number")

        if Decimal(str(energy_kwh)) < 0:
            raise ValueError("energy_kwh cannot be negative")

        if self.repository.exists_at_timestamp(meter_id, timestamp):
            raise ValueError(
                "A reading already exists for this meter at this timestamp"
            )

        reading_data = dict(reading_data)
        reading_data.setdefault("reading_source", "simulated_live")

        return self.repository.create(reading_data)

    def get_latest_reading(self, meter_id: int) -> Any | None:
        """Return the latest reading for a meter."""
        if not isinstance(meter_id, int) or isinstance(meter_id, bool) or meter_id <= 0:
            raise ValueError("meter_id must be a positive integer")

        return self.repository.get_latest_by_meter(meter_id)
