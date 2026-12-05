from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class StationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    station_id: UUID
    station_code: str
    station_name: str
    city: str | None
    complaints_phone: str | None
    grace_period_days: int | None
    access_status: str
    suspended_reason: str | None
    suspended_at: datetime | None
    suspended_by_user_id: UUID | None
    created_at: datetime | None


class StationCreate(BaseModel):
    station_code: str = Field(min_length=1, max_length=20)
    station_name: str = Field(min_length=1, max_length=120)
    city: str | None = Field(default=None, max_length=60)
    complaints_phone: str | None = Field(default=None, max_length=20)
    grace_period_days: int | None = Field(default=None, ge=0)
    access_status: str = Field(min_length=1, max_length=20)

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class StationUpdate(BaseModel):
    station_code: str | None = Field(default=None, min_length=1, max_length=20)
    station_name: str | None = Field(default=None, min_length=1, max_length=120)
    city: str | None = Field(default=None, max_length=60)
    complaints_phone: str | None = Field(default=None, max_length=20)
    grace_period_days: int | None = Field(default=None, ge=0)

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    @model_validator(mode="after")
    def required_columns_cannot_be_null(self):
        for field in ("station_code", "station_name"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self
