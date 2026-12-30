from datetime import datetime

from sqlalchemy.orm import Session

from app.interface.repositories.meter_repository_interface import (
    MeterRepositoryInterface,
)
from app.models.meter import Meter


class MeterDAL(MeterRepositoryInterface):
    """Implement database operations for meters."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        service_connection_id: int,
        meter_number: str,
        installed_at: datetime,
    ) -> Meter:
        meter = Meter(
            service_connection_id=service_connection_id,
            meter_number=meter_number,
            installed_at=installed_at,
        )
        self.db.add(meter)
        self.db.commit()
        self.db.refresh(meter)
        return meter

    def get_by_id(self, meter_id: int) -> Meter | None:
        return self.db.query(Meter).filter(Meter.id == meter_id).first()

    def get_by_service_connection_id(
        self,
        service_connection_id: int,
    ) -> Meter | None:
        return (
            self.db.query(Meter)
            .filter(Meter.service_connection_id == service_connection_id)
            .first()
        )

    def get_all_by_service_connection_id(
        self,
        service_connection_id: int,
    ) -> list[Meter]:
        """Find all meters linked to a service connection."""
        return (
            self.db.query(Meter)
            .filter(Meter.service_connection_id == service_connection_id)
            .all()
        )
