from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.anomaly_schema import AnomalyPredictionRequest
from app.services.anomaly_service import AnomalyService

router = APIRouter(prefix="/anomalies", tags=["Anomaly Detection"])


@router.post("/predict")
def predict_anomaly(
    data: AnomalyPredictionRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> dict[str, int | float | bool | str]:
    """Predict whether a meter's daily consumption is anomalous."""

    models = request.app.state.anomaly_models
    baselines = request.app.state.anomaly_baselines

    try:
        return AnomalyService.predict_for_day(
            db=db,
            meter_id=data.meter_id,
            target_date=data.date,
            models=models,
            baselines=baselines,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.get("/live")
def predict_live_anomalies(
    request: Request,
    db: Session = Depends(get_db),
) -> list[dict[str, int | float | bool | str]]:
    """Detect unusual consumption in the latest live readings."""

    baselines = request.app.state.anomaly_baselines

    try:
        return AnomalyService.predict_for_live_readings(
            db=db,
            baselines=baselines,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
