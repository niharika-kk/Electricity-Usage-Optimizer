from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class MeterReadingCreate(BaseModel):
    """Validate data submitted when creating a meter reading."""

    meter_id: int = Field(gt=0)
    reading_timestamp: datetime
    energy_kwh: Decimal = Field(ge=0)

    reading_source: Literal["historical", "simulated_live"] = "simulated_live"

    avg_voltage: Decimal | None = Field(default=None, ge=0)
    avg_current: Decimal | None = Field(default=None, ge=0)
    frequency_hz: Decimal | None = Field(default=None, ge=0)


class MeterReadingResponse(BaseModel):
    """Define the data returned by the meter-reading API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    meter_id: int
    reading_timestamp: datetime
    energy_kwh: Decimal
    reading_source: str
    avg_voltage: Decimal | None
    avg_current: Decimal | None
    frequency_hz: Decimal | None
    created_at: datetime
