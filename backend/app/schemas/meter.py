from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class MeterCreate(BaseModel):
    station_id: UUID
    box_id: UUID | None = None
    subscription_id: UUID | None = None
    meter_serial: str = Field(min_length=1, max_length=100)
    product_key: str | None = Field(default=None, max_length=100)
    iot_device_name: str | None = Field(default=None, max_length=100)
    meter_model: str = Field(min_length=1, max_length=60)
    is_feeder_meter: bool = False
    ct_ratio: Decimal = Field(default=Decimal("1"), gt=0)
    pt_ratio: Decimal = Field(default=Decimal("1"), gt=0)
    digits_count: int = Field(default=6, ge=1, le=12)
    security_seal_no: str | None = Field(default=None, max_length=60)
    initial_reading_kwh: Decimal | None = Field(default=None, ge=0)
    status: str | None = Field(default=None, max_length=20)


class MeterUpdate(BaseModel):
    box_id: UUID | None = None
    subscription_id: UUID | None = None
    product_key: str | None = Field(default=None, max_length=100)
    iot_device_name: str | None = Field(default=None, max_length=100)
    meter_model: str | None = Field(default=None, min_length=1, max_length=60)
    security_seal_no: str | None = Field(default=None, max_length=60)
    relay_status: str | None = Field(default=None, max_length=20)
    status: str | None = Field(default=None, max_length=20)


class MeterOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    meter_id: UUID
    station_id: UUID
    box_id: UUID | None
    subscription_id: UUID | None
    meter_serial: str
    product_key: str | None
    iot_device_name: str | None
    meter_model: str
    is_feeder_meter: bool | None
    ct_ratio: Decimal
    pt_ratio: Decimal
    digits_count: int
    security_seal_no: str | None
    initial_reading_kwh: Decimal | None
    relay_status: str | None
    last_seen_at: datetime | None
    rssi: int | None
    status: str | None
    installed_at: datetime | None
