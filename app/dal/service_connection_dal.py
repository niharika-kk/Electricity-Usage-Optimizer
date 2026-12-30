from sqlalchemy.orm import Session

from app.interface.repositories.service_connection_repository_interface import (
    ServiceConnectionRepositoryInterface,
)
from app.models.service_connection import ServiceConnection
from app.models.tariff import Tariff


class ServiceConnectionDAL(ServiceConnectionRepositoryInterface):
    """Implement database operations for service connections."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        user_id: int,
        consumer_number: str,
        service_address: str,
        connection_type: str,
    ) -> ServiceConnection:
        """Create a service connection with an active matching tariff."""

        tariff = (
            self.db.query(Tariff)
            .filter(
                Tariff.tariff_type == connection_type,
                Tariff.is_active.is_(True),
                Tariff.is_deleted.is_(False),
            )
            .first()
        )

        if tariff is None:
            raise ValueError(f"No active {connection_type} tariff is available.")

        connection = ServiceConnection(
            user_id=user_id,
            tariff_id=tariff.id,
            consumer_number=consumer_number,
            service_address=service_address,
            connection_type=connection_type,
        )

        self.db.add(connection)
        self.db.commit()
        self.db.refresh(connection)

        return connection

    def get_by_id(self, connection_id: int) -> ServiceConnection | None:
        """Find a service connection by its ID."""

        return (
            self.db.query(ServiceConnection)
            .filter(ServiceConnection.id == connection_id)
            .first()
        )

    def get_by_user_id(self, user_id: int) -> list[ServiceConnection]:
        """List service connections belonging to a user."""

        return (
            self.db.query(ServiceConnection)
            .filter(ServiceConnection.user_id == user_id)
            .order_by(ServiceConnection.id)
            .all()
        )

    def get_all_active(self) -> list[ServiceConnection]:
        """List all active service connections."""

        return (
            self.db.query(ServiceConnection)
            .filter(ServiceConnection.status == "active")
            .order_by(ServiceConnection.id)
            .all()
        )

    def update(
        self,
        connection: ServiceConnection,
        updates: dict[str, object],
    ) -> ServiceConnection:
        """Update permitted service connection fields."""

        for field, value in updates.items():
            if field in {"service_address", "connection_type", "status"}:
                setattr(connection, field, value)

        self.db.commit()
        self.db.refresh(connection)

        return connection
