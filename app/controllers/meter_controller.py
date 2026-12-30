from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.dal.meter_dal import MeterDAL
from app.database import get_db
from app.models.meter import Meter
from app.schemas.meter_schema import MeterCreate, MeterResponse
from app.services.meter_service import MeterService

router = APIRouter(
    prefix="/meters",
    tags=["Meters"],
)


def to_meter_response(meter: Meter) -> MeterResponse:
    """Convert a database model into an API response schema."""
    return MeterResponse.model_validate(meter)


@router.post(
    "/",
    response_model=MeterResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_meter(
    meter_data: MeterCreate,
    db: Session = Depends(get_db),
) -> MeterResponse:
    """Create a meter for a service connection."""
    service = MeterService(MeterDAL(db))

    try:
        meter = service.create_meter(
            service_connection_id=meter_data.service_connection_id,
            meter_number=meter_data.meter_number,
            installed_at=meter_data.installed_at,
        )
        return to_meter_response(meter)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.get(
    "/{meter_id}",
    response_model=MeterResponse,
)
def get_meter(
    meter_id: int,
    db: Session = Depends(get_db),
) -> MeterResponse:
    """Retrieve a meter by its ID."""
    service = MeterService(MeterDAL(db))
    meter = service.get_meter(meter_id)

    if meter is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Meter not found.",
        )

    return to_meter_response(meter)
