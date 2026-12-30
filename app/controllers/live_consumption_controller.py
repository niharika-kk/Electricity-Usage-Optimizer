from datetime import date, datetime, time, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.live_consumption_service import LiveConsumptionService

router = APIRouter(
    prefix="/consumption",
    tags=["Consumption"],
)


@router.get("/daily")
def get_daily_consumption(
    start_date: date = Query(...),
    end_date: date = Query(...),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    if start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="Start date must not be after end date.",
        )

    service = LiveConsumptionService(db)

    try:
        return service.get_daily_consumption(
            datetime.combine(start_date, time.min),
            datetime.combine(end_date + timedelta(days=1), time.min),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/monthly")
def get_monthly_consumption(
    start_date: date = Query(...),
    end_date: date = Query(...),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    if start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="Start date must not be after end date.",
        )

    service = LiveConsumptionService(db)

    try:
        return service.get_monthly_consumption(
            datetime.combine(start_date, time.min),
            datetime.combine(end_date + timedelta(days=1), time.min),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get(
    "/daily/comparison",
    include_in_schema=False,
)
def compare_daily_consumption(
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    service = LiveConsumptionService(db)

    return service.compare_daily_consumption()
