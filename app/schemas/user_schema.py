from datetime import datetime
from typing import Self

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)


class UserCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    address: str | None = Field(default=None, max_length=255)
    household_size: int | None = Field(default=None, ge=1)

    @field_validator("password")
    @classmethod
    def validate_password(cls, password: str) -> str:
        if not any(char.isalpha() for char in password):
            raise ValueError("Password must contain at least one letter.")

        if not any(char.isdigit() for char in password):
            raise ValueError("Password must contain at least one number.")

        if not any(not char.isalnum() for char in password):
            raise ValueError("Password must contain at least one special character.")

        return password


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=100)
    email: EmailStr | None = None
    address: str | None = Field(default=None, max_length=255)
    household_size: int | None = Field(default=None, ge=1)

    @model_validator(mode="after")
    def validate_at_least_one_field(self) -> Self:
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")
        return self


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr
    address: str | None
    household_size: int | None
    created_at: datetime
    updated_at: datetime


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
