from datetime import date

from pydantic import BaseModel, ConfigDict


class ForecastResponse(BaseModel):
    """Schema for next-month electricity consumption prediction."""

    model_config = ConfigDict(from_attributes=True)

    meter_id: int
    last_consumption_month: date
    forecast_month: date
    predicted_consumption_kwh: float


class LiveForecastResponse(BaseModel):
    """Response schema for live month-end consumption projection."""

    model_config = ConfigDict(from_attributes=True)

    meter_id: int
    month: date
    actual_consumption_kwh: float
    elapsed_days: int
    remaining_days: int
    average_daily_consumption_kwh: float
    projected_remaining_consumption_kwh: float
    projected_month_total_kwh: float


class PredictedBillResponse(BaseModel):
    """Response schema for next-month electricity bill prediction."""

    model_config = ConfigDict(from_attributes=True)

    meter_id: int
    last_consumption_month: date
    forecast_month: date
    predicted_consumption_kwh: float
    predicted_bill_amount: float


class AdjustedForecastResponse(BaseModel):
    """Response schema for blended current-month consumption forecast."""

    model_config = ConfigDict(from_attributes=True)

    meter_id: int
    forecast_month: date
    ml_predicted_consumption_kwh: float
    live_projected_consumption_kwh: float
    elapsed_days: int
    total_days: int
    live_projection_weight: float
    adjusted_consumption_kwh: float
