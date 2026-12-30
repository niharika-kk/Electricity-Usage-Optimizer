from abc import ABC, abstractmethod

from app.schemas.tariff_schema import (
    TariffCreate,
    TariffResponse,
    TariffUpdate,
)


class TariffServiceInterface(ABC):
    """Contract for tariff-related business operations."""

    @abstractmethod
    def create_tariff(self, tariff_data: TariffCreate) -> TariffResponse:
        """Create a new tariff record."""

    @abstractmethod
    def get_all_tariffs(self) -> list[TariffResponse]:
        """Retrieve all available tariff records."""

    @abstractmethod
    def get_tariff_by_id(self, tariff_id: int) -> TariffResponse:
        """Retrieve a tariff by ID."""

    @abstractmethod
    def update_tariff(
        self,
        tariff_id: int,
        tariff_data: TariffUpdate,
    ) -> TariffResponse:
        """Update an existing tariff."""

    @abstractmethod
    def delete_tariff(self, tariff_id: int) -> None:
        """Soft-delete a tariff by ID."""
