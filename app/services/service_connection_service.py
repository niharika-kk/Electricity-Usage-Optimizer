from app.interface.repositories.service_connection_repository_interface import (
    ServiceConnectionRepositoryInterface,
)
from app.models.service_connection import ServiceConnection


class ServiceConnectionService:
    """Handle business logic for service connections."""

    def __init__(
        self,
        repository: ServiceConnectionRepositoryInterface,
    ) -> None:
        self.repository = repository

    def create_connection(
        self,
        user_id: int,
        consumer_number: str,
        service_address: str,
        connection_type: str,
    ) -> ServiceConnection:
        return self.repository.create(
            user_id=user_id,
            consumer_number=consumer_number,
            service_address=service_address.strip(),
            connection_type=connection_type,
        )

    def get_connection(
        self,
        connection_id: int,
        user_id: int,
    ) -> ServiceConnection | None:
        connection = self.repository.get_by_id(connection_id)

        if connection is None or connection.user_id != user_id:
            return None

        return connection

    def get_user_connections(self, user_id: int) -> list[ServiceConnection]:
        return self.repository.get_by_user_id(user_id)

    def update_connection(
        self,
        connection_id: int,
        user_id: int,
        updates: dict[str, object],
    ) -> ServiceConnection | None:
        connection = self.repository.get_by_id(connection_id)

        if connection is None or connection.user_id != user_id:
            return None

        permitted_fields = {"service_address", "connection_type"}
        safe_updates = {
            field: value
            for field, value in updates.items()
            if field in permitted_fields
        }

        if not safe_updates:
            return connection

        if "service_address" in safe_updates:
            address = safe_updates["service_address"]
            if isinstance(address, str):
                safe_updates["service_address"] = address.strip()

        return self.repository.update(connection, safe_updates)
