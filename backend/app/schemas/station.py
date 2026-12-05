from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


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
