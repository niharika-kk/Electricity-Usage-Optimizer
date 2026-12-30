from abc import ABC, abstractmethod
from typing import Any


class MeterReadingServiceInterface(ABC):
    """Contract for meter-reading business logic."""

    @abstractmethod
    def create_reading(self, reading_data: dict[str, Any]) -> Any:
        """Validate and create a meter reading."""
        raise NotImplementedError

    @abstractmethod
    def get_latest_reading(self, meter_id: int) -> Any | None:
        """Return the latest reading for a meter."""
        raise NotImplementedError
