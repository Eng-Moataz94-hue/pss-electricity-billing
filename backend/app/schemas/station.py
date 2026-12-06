from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

ALLOWED_ACCESS_STATUSES = ("active", "suspended")


class StationCreate(BaseModel):
    station_code: str = Field(min_length=1, max_length=20)
    station_name: str = Field(min_length=1, max_length=120)
    city: str | None = Field(default=None, max_length=60)
    complaints_phone: str | None = Field(default=None, max_length=20)
    grace_period_days: int | None = Field(default=None, ge=0)


class StationUpdate(BaseModel):
    station_code: str | None = Field(default=None, min_length=1, max_length=20)
    station_name: str | None = Field(default=None, min_length=1, max_length=120)
    city: str | None = Field(default=None, max_length=60)
    complaints_phone: str | None = Field(default=None, max_length=20)
    grace_period_days: int | None = Field(default=None, ge=0)


class StationStatusUpdate(BaseModel):
    access_status: str = Field(pattern="^(active|suspended)$")
    suspended_reason: str | None = None


class StationOut(BaseModel):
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
