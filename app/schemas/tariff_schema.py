from pydantic import BaseModel, ConfigDict, Field


class TariffCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    rate_per_kwh: float = Field(ge=0, le=99999999.99)
    tariff_type: str = Field(min_length=1, max_length=30)

    slab1_limit: int = Field(gt=0)
    slab1_rate: float = Field(ge=0, le=99999999.99)
    slab2_limit: int = Field(gt=0)
    slab2_rate: float = Field(ge=0, le=99999999.99)
    slab3_rate: float = Field(ge=0, le=99999999.99)


class TariffUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    rate_per_kwh: float | None = Field(default=None, ge=0, le=99999999.99)
    tariff_type: str | None = Field(default=None, min_length=1, max_length=30)

    slab1_limit: int | None = Field(default=None, gt=0)
    slab1_rate: float | None = Field(default=None, ge=0, le=99999999.99)
    slab2_limit: int | None = Field(default=None, gt=0)
    slab2_rate: float | None = Field(default=None, ge=0, le=99999999.99)
    slab3_rate: float | None = Field(default=None, ge=0, le=99999999.99)

    is_active: bool | None = None


class TariffResponse(BaseModel):
    id: int
    name: str
    rate_per_kwh: float
    tariff_type: str
    slab1_limit: int
    slab1_rate: float
    slab2_limit: int
    slab2_rate: float
    slab3_rate: float
    is_active: bool

    model_config = ConfigDict(from_attributes=True)
