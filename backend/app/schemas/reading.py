from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ManualReadingCreate(BaseModel):
    meter_id: UUID
    current_reading_kwh: Decimal = Field(ge=0)
    recorded_at: datetime | None = None
    is_blind_mode: bool = False
    meter_image_url: str | None = None
    gps_lat: Decimal | None = Field(default=None, ge=-90, le=90)
    gps_lng: Decimal | None = Field(default=None, ge=-180, le=180)


class ReadingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    reading_id: UUID
    station_id: UUID
    meter_id: UUID
    period_id: UUID
    entered_by_user_id: UUID | None
    previous_reading_kwh: Decimal
    current_reading_kwh: Decimal
    ct_ratio_applied: Decimal
    consumed_kwh: Decimal
    reading_source: str
    is_blind_mode: bool | None
    is_exceptional: bool | None
    exception_reason: str | None
    recorded_at: datetime | None
    # G3: قياسات الطور الواحد المخزّنة (تُترك null عند عدم توفرها — لا اختراع أرقام).
    voltage_ua: Decimal | None = None
    current_ia: Decimal | None = None
    power_factor: Decimal | None = None
