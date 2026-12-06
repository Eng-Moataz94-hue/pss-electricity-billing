from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DistributionBoxCreate(BaseModel):
    station_id: UUID
    area_id: UUID | None = None
    box_code: str = Field(min_length=1, max_length=50)
    area_name: str = Field(min_length=1, max_length=100)
    neighborhood: str = Field(min_length=1, max_length=100)
    street_address: str = Field(min_length=1)
    cable_type: str = Field(min_length=1, max_length=20)
    gateway_mac: str | None = Field(default=None, max_length=17)
    gps_lat: Decimal | None = Field(default=None, ge=-90, le=90)
    gps_lng: Decimal | None = Field(default=None, ge=-180, le=180)


class DistributionBoxUpdate(BaseModel):
    area_id: UUID | None = None
    box_code: str | None = Field(default=None, min_length=1, max_length=50)
    area_name: str | None = Field(default=None, min_length=1, max_length=100)
    neighborhood: str | None = Field(default=None, min_length=1, max_length=100)
    street_address: str | None = Field(default=None, min_length=1)
    cable_type: str | None = Field(default=None, min_length=1, max_length=20)
    gateway_mac: str | None = Field(default=None, max_length=17)
    gps_lat: Decimal | None = Field(default=None, ge=-90, le=90)
    gps_lng: Decimal | None = Field(default=None, ge=-180, le=180)


class DistributionBoxOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    box_id: UUID
    station_id: UUID
    area_id: UUID | None
    box_code: str
    area_name: str
    neighborhood: str
    street_address: str
    cable_type: str
    gateway_mac: str | None
    gps_lat: Decimal | None
    gps_lng: Decimal | None
    feeder_meter_id: UUID | None
