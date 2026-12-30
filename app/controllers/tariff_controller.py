from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.dal.tariff_dal import TariffDAL
from app.database import get_db
from app.schemas.tariff_schema import (
    TariffCreate,
    TariffResponse,
    TariffUpdate,
)
from app.services.tariff_service import TariffService

router = APIRouter(
    prefix="/tariffs",
    tags=["Tariffs"],
)


def get_tariff_service(
    db: Annotated[Session, Depends(get_db)],
) -> TariffService:
    """Create a tariff service with its database repository."""
    tariff_repository = TariffDAL(db)
    return TariffService(tariff_repository)


@router.post(
    "/",
    response_model=TariffResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_tariff(
    tariff_data: TariffCreate,
    tariff_service: Annotated[TariffService, Depends(get_tariff_service)],
) -> TariffResponse:
    """Create a new electricity tariff."""
    return tariff_service.create_tariff(tariff_data)


@router.get(
    "/",
    response_model=list[TariffResponse],
    status_code=status.HTTP_200_OK,
)
def get_all_tariffs(
    tariff_service: Annotated[TariffService, Depends(get_tariff_service)],
) -> list[TariffResponse]:
    """Retrieve all available electricity tariffs."""
    return tariff_service.get_all_tariffs()


@router.get(
    "/{tariff_id}",
    response_model=TariffResponse,
    status_code=status.HTTP_200_OK,
)
def get_tariff_by_id(
    tariff_id: int,
    tariff_service: Annotated[TariffService, Depends(get_tariff_service)],
) -> TariffResponse:
    """Retrieve a tariff by its ID."""
    return tariff_service.get_tariff_by_id(tariff_id)


@router.put(
    "/{tariff_id}",
    response_model=TariffResponse,
    status_code=status.HTTP_200_OK,
)
def update_tariff(
    tariff_id: int,
    tariff_data: TariffUpdate,
    tariff_service: Annotated[TariffService, Depends(get_tariff_service)],
) -> TariffResponse:
    """Update an existing electricity tariff."""
    return tariff_service.update_tariff(tariff_id, tariff_data)


@router.delete(
    "/{tariff_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_tariff(
    tariff_id: int,
    tariff_service: Annotated[
        TariffService,
        Depends(get_tariff_service),
    ],
) -> Response:
    """Soft-delete a tariff by ID."""
    tariff_service.delete_tariff(tariff_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.patch(
    "/deactivate-deleted",
    status_code=status.HTTP_200_OK,
    include_in_schema=False,
)
def deactivate_deleted_tariffs(
    tariff_service: Annotated[
        TariffService,
        Depends(get_tariff_service),
    ],
) -> dict[str, int | str]:
    """Mark previously soft-deleted tariffs as inactive."""
    updated_count = tariff_service.deactivate_deleted_tariffs()
    return {
        "message": "Deleted tariffs marked as inactive",
        "updated_count": updated_count,
    }
