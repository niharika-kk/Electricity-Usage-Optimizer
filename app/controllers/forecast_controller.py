from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.dependencies import get_forecast_service
from app.schemas.forecast_schema import (
    AdjustedForecastResponse,
    ForecastResponse,
    LiveForecastResponse,
    PredictedBillResponse,
)
from app.services.forecast_service import ForecastService

router = APIRouter(
    prefix="/forecasts",
    tags=["Forecasts"],
)


@router.get(
    "/{meter_id}",
    response_model=ForecastResponse,
    status_code=status.HTTP_200_OK,
    include_in_schema=False,
)
def predict_next_month_consumption(
    meter_id: int,
    forecast_service: Annotated[
        ForecastService,
        Depends(get_forecast_service),
    ],
) -> ForecastResponse:
    """Predict next month's electricity consumption for a meter."""

    prediction = forecast_service.predict_next_month(meter_id)

    return ForecastResponse(**prediction)


@router.get(
    "/live/{meter_id}",
    response_model=LiveForecastResponse,
    status_code=status.HTTP_200_OK,
)
def predict_month_end_consumption(
    meter_id: int,
    forecast_service: Annotated[
        ForecastService,
        Depends(get_forecast_service),
    ],
) -> LiveForecastResponse:
    """Project current month's consumption using live meter readings."""

    prediction = forecast_service.predict_month_end_consumption(meter_id)

    return LiveForecastResponse(**prediction)


@router.get(
    "/bill/{meter_id}",
    response_model=PredictedBillResponse,
    status_code=status.HTTP_200_OK,
    include_in_schema=False,
)
def predict_next_month_bill(
    meter_id: int,
    forecast_service: Annotated[
        ForecastService,
        Depends(get_forecast_service),
    ],
) -> PredictedBillResponse:
    """Predict next month's electricity consumption and bill."""

    prediction = forecast_service.predict_next_month_bill(meter_id)

    return PredictedBillResponse(**prediction)


@router.get(
    "/adjusted/{meter_id}",
    response_model=AdjustedForecastResponse,
    status_code=status.HTTP_200_OK,
)
def predict_current_month_adjusted_consumption(
    meter_id: int,
    forecast_service: Annotated[
        ForecastService,
        Depends(get_forecast_service),
    ],
) -> AdjustedForecastResponse:
    """Predict current month's consumption using a blended forecast."""

    prediction = forecast_service.predict_current_month_adjusted_consumption(meter_id)

    return AdjustedForecastResponse(**prediction)
