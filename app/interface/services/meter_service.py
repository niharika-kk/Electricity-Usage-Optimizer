from datetime import datetime

from app.interface.repositories.meter_repository_interface import (
    MeterRepositoryInterface,
)
from app.models.meter import Meter


class MeterService:
    """Handle business logic for meter operations."""

    def __init__(self, repository: MeterRepositoryInterface) -> None:
        self.repository = repository

    def create_meter(
        self,
        service_connection_id: int,
        meter_number: str,
        installed_at: datetime,
    ) -> Meter:
        """Create a meter after validating its service connection."""

        existing_meter = self.repository.get_by_service_connection_id(
            service_connection_id
        )

        if existing_meter is not None:
            raise ValueError("A meter already exists for this service connection.")

        return self.repository.create(
            service_connection_id=service_connection_id,
            meter_number=meter_number,
            installed_at=installed_at,
        )

    def get_meter(self, meter_id: int) -> Meter | None:
        """Retrieve a meter by its ID."""
        return self.repository.get_by_id(meter_id)
