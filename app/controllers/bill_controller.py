from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.dependencies import get_bill_service
from app.schemas.bill_schema import BillCreate, BillResponse
from app.services.bill_service import BillService

router = APIRouter(
    prefix="/bills",
    tags=["Bills"],
)


@router.post(
    "/",
    response_model=BillResponse,
    status_code=status.HTTP_201_CREATED,
)
def generate_bill(
    bill_data: BillCreate,
    bill_service: Annotated[BillService, Depends(get_bill_service)],
) -> BillResponse:
    """Generate an electricity bill for a service connection."""
    return bill_service.generate_bill(
        bill_data.service_connection_id,
        bill_data.billing_month,
    )


@router.get(
    "/by-month/{service_connection_id}",
    response_model=BillResponse,
    status_code=status.HTTP_200_OK,
)
def get_bill_for_month(
    service_connection_id: int,
    year: int,
    month: int,
    bill_service: Annotated[BillService, Depends(get_bill_service)],
) -> BillResponse:
    return bill_service.get_bill_for_month(
        service_connection_id,
        year,
        month,
    )


@router.get(
    "/{bill_id}",
    response_model=BillResponse,
    status_code=status.HTTP_200_OK,
)
def get_bill(
    bill_id: int,
    bill_service: Annotated[BillService, Depends(get_bill_service)],
) -> BillResponse:
    """Retrieve an electricity bill by ID."""
    return bill_service.get_bill(bill_id)
