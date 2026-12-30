from abc import ABC, abstractmethod
from datetime import datetime

from app.models.meter import Meter


class MeterRepositoryInterface(ABC):
    """Define database operations for meters."""

    @abstractmethod
    def create(
        self,
        service_connection_id: int,
        meter_number: str,
        installed_at: datetime,
    ) -> Meter:
        """Create a meter for a service connection."""
        raise NotImplementedError

    @abstractmethod
    def get_by_id(self, meter_id: int) -> Meter | None:
        """Find a meter by its ID."""
        raise NotImplementedError

    @abstractmethod
    def get_by_service_connection_id(
        self,
        service_connection_id: int,
    ) -> Meter | None:
        """Find a meter linked to a service connection."""
        raise NotImplementedError

    @abstractmethod
    def get_all_by_service_connection_id(
        self,
        service_connection_id: int,
    ) -> list[Meter]:
        """Find all meters linked to a service connection."""
        raise NotImplementedError
