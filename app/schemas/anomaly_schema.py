from datetime import date

from pydantic import BaseModel


class AnomalyPredictionRequest(BaseModel):
    """Request schema for daily anomaly prediction."""

    meter_id: int
    date: date
