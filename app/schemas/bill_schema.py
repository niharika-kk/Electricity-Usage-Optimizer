from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class BillCreate(BaseModel):
    """Validate the data required to generate a bill."""

    service_connection_id: int = Field(gt=0)
    billing_month: date


class BillResponse(BaseModel):
    """Define the bill details returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    service_connection_id: int
    billing_month: date
    total_consumption_kwh: Decimal
    total_amount: Decimal
    created_at: datetime
