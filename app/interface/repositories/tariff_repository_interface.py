from abc import ABC, abstractmethod

from app.models.tariff import Tariff
from app.schemas.tariff_schema import TariffCreate, TariffUpdate


class TariffRepositoryInterface(ABC):
    """Interface defining tariff data-access operations."""

    @abstractmethod
    def create(self, tariff_data: TariffCreate) -> Tariff:
        """Create a tariff."""

    @abstractmethod
    def get_all(self) -> list[Tariff]:
        """Retrieve all tariffs."""

    @abstractmethod
    def get_by_id(self, tariff_id: int) -> Tariff | None:
        """Retrieve a tariff by ID."""

    @abstractmethod
    def update(
        self,
        tariff: Tariff,
        tariff_data: TariffUpdate,
    ) -> Tariff:
        """Update a tariff."""

    @abstractmethod
    def delete(self, tariff: Tariff) -> None:
        """ "Soft-delete a tariff."""

    @abstractmethod
    def deactivate_deleted_tariffs(self) -> int:
        """Mark previously soft-deleted tariffs as inactive."""
