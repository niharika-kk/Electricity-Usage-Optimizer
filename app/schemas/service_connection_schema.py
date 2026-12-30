from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ServiceConnectionCreate(BaseModel):
    """Validate data required to create a service connection."""

    consumer_number: str = Field(min_length=1, max_length=50)
    service_address: str = Field(min_length=1, max_length=255)
    connection_type: Literal["domestic", "commercial"] = "domestic"


class ServiceConnectionResponse(BaseModel):
    """Define the service connection data returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    tariff_id: int
    consumer_number: str
    service_address: str
    connection_type: str
    status: str
    created_at: datetime
    updated_at: datetime


class ServiceConnectionUpdate(BaseModel):
    """Validate fields that may be updated on a service connection."""

    service_address: str | None = Field(
        default=None,
        min_length=1,
        max_length=255,
    )
    connection_type: Literal["domestic", "commercial"] | None = None
