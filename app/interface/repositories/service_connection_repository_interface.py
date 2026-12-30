from abc import ABC, abstractmethod

from app.models.service_connection import ServiceConnection


class ServiceConnectionRepositoryInterface(ABC):
    """Define database operations for service connections."""

    @abstractmethod
    def create(
        self,
        user_id: int,
        consumer_number: str,
        service_address: str,
        connection_type: str,
    ) -> ServiceConnection:
        """Create a service connection for a user."""
        raise NotImplementedError

    @abstractmethod
    def get_by_id(self, connection_id: int) -> ServiceConnection | None:
        """Find a service connection by its ID."""
        raise NotImplementedError

    @abstractmethod
    def get_by_user_id(self, user_id: int) -> list[ServiceConnection]:
        """List service connections belonging to a user."""
        raise NotImplementedError

    @abstractmethod
    def get_all_active(self) -> list[ServiceConnection]:
        """List all active service connections."""
        raise NotImplementedError

    @abstractmethod
    def update(
        self,
        connection: ServiceConnection,
        updates: dict[str, object],
    ) -> ServiceConnection:
        """Update permitted service connection fields."""
        raise NotImplementedError
