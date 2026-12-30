from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class MeterCreate(BaseModel):
    """Validate the data required to create a meter."""

    service_connection_id: int = Field(gt=0)
    meter_number: str = Field(min_length=1, max_length=50)
    installed_at: datetime


class MeterResponse(BaseModel):
    """Define the meter details returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    service_connection_id: int
    meter_number: str
    installed_at: datetime
    status: str
    created_at: datetime
