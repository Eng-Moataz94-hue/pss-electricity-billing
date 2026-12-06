from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=150)
    full_name: str = Field(min_length=1)
    phone: str = Field(min_length=1)
    email: EmailStr
    password: SecretStr = Field(min_length=8)
    user_type: str = Field(min_length=1)
    role_codes: list[str] = Field(default_factory=list)
    station_ids: list[UUID] = Field(default_factory=list)


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1)
    user_type: str | None = Field(default=None, min_length=1)
    status: str | None = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: UUID
    username: str
    full_name: str
    phone: str
    user_type: str
    is_super_admin: bool
    status: str
    created_at: datetime | None = None
    roles: list[str] = Field(default_factory=list)
    station_ids: list[UUID] = Field(default_factory=list)


class RoleAssignment(BaseModel):
    role_codes: list[str] = Field(default_factory=list)


class StationAssignment(BaseModel):
    station_ids: list[UUID] = Field(default_factory=list)


class PageParams(BaseModel):
    skip: int = Field(default=0, ge=0)
    limit: int = Field(default=50, ge=1, le=200)
    search: str | None = None
