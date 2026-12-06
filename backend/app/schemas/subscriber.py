from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class SubscriberCreate(BaseModel):
    station_id: UUID
    user_id: UUID | None = None
    subscriber_code: str = Field(min_length=1, max_length=50)
    full_name: str = Field(min_length=1, max_length=150)
    national_id_or_cr: str | None = Field(default=None, max_length=50)
    id_card_photo_url: str | None = None
    primary_mobile: str = Field(min_length=1, max_length=20)
    secondary_phone: str | None = Field(default=None, max_length=20)
    occupancy_type: str | None = Field(default=None, max_length=20)
    address_details: str | None = None


class SubscriberUpdate(BaseModel):
    user_id: UUID | None = None
    full_name: str | None = Field(default=None, min_length=1, max_length=150)
    national_id_or_cr: str | None = Field(default=None, max_length=50)
    id_card_photo_url: str | None = None
    primary_mobile: str | None = Field(default=None, min_length=1, max_length=20)
    secondary_phone: str | None = Field(default=None, max_length=20)
    occupancy_type: str | None = Field(default=None, max_length=20)
    address_details: str | None = None


class SubscriberOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    subscriber_id: UUID
    station_id: UUID
    user_id: UUID | None
    subscriber_code: str
    full_name: str
    national_id_or_cr: str | None
    id_card_photo_url: str | None
    primary_mobile: str
    secondary_phone: str | None
    occupancy_type: str | None
    address_details: str | None
    created_at: datetime | None
