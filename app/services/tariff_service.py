from fastapi import HTTPException, status

from app.interface.repositories.tariff_repository_interface import (
    TariffRepositoryInterface,
)
from app.interface.services.tariff_service_interface import (
    TariffServiceInterface,
)
from app.schemas.tariff_schema import (
    TariffCreate,
    TariffResponse,
    TariffUpdate,
)


class TariffService(TariffServiceInterface):
    """Handles application logic for tariff operations."""

    def __init__(self, tariff_repository: TariffRepositoryInterface):
        self.tariff_repository = tariff_repository

    def create_tariff(self, tariff_data: TariffCreate) -> TariffResponse:
        """Create a new tariff record."""
        tariff = self.tariff_repository.create(tariff_data)
        return TariffResponse.model_validate(tariff)

    def get_all_tariffs(self) -> list[TariffResponse]:
        """Return all tariffs that have not been deleted."""
        tariffs = self.tariff_repository.get_all()
        return [TariffResponse.model_validate(tariff) for tariff in tariffs]

    def get_tariff_by_id(self, tariff_id: int) -> TariffResponse:
        """Retrieve a tariff by ID."""
        tariff = self.tariff_repository.get_by_id(tariff_id)

        if tariff is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tariff not found",
            )

        return TariffResponse.model_validate(tariff)

    def update_tariff(
        self,
        tariff_id: int,
        tariff_data: TariffUpdate,
    ) -> TariffResponse:
        """Update an existing tariff."""
        tariff = self.tariff_repository.get_by_id(tariff_id)

        if tariff is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tariff not found",
            )

        updated_tariff = self.tariff_repository.update(
            tariff,
            tariff_data,
        )
        return TariffResponse.model_validate(updated_tariff)

    def delete_tariff(self, tariff_id: int) -> None:
        """Soft-delete a tariff by ID."""
        tariff = self.tariff_repository.get_by_id(tariff_id)

        if tariff is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tariff not found",
            )

        self.tariff_repository.delete(tariff)

    def deactivate_deleted_tariffs(self) -> int:
        """Mark previously soft-deleted tariffs as inactive."""
        return self.tariff_repository.deactivate_deleted_tariffs()
