from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AreaCreate(BaseModel):
    station_id: UUID
    area_code: str = Field(min_length=1, max_length=30)
    area_name: str = Field(min_length=1, max_length=100)
    parent_area_id: UUID | None = None


class AreaUpdate(BaseModel):
    area_code: str | None = Field(default=None, min_length=1, max_length=30)
    area_name: str | None = Field(default=None, min_length=1, max_length=100)
    parent_area_id: UUID | None = None
    is_active: bool | None = None


class AreaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    area_id: UUID
    station_id: UUID
    area_code: str
    area_name: str
    parent_area_id: UUID | None
    is_active: bool
