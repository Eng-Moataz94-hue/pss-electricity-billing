from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class SubscriptionCreate(BaseModel):
    station_id: UUID
    account_number: str = Field(min_length=1, max_length=50)
    subscriber_id: UUID
    tariff_id: UUID
    route_sequence: int = Field(ge=1)
    neighbor_account_no: str | None = Field(default=None, max_length=50)
    phase_type: str | None = Field(default=None, max_length=20)
    insurance_deposit: Decimal | None = Field(default=None, ge=0)
    opening_balance: Decimal | None = None
    budget_cap_amount: Decimal | None = Field(default=None, ge=0)
    budget_mode: str | None = Field(default=None, max_length=20)
    is_away_mode: bool = False
    status: str | None = Field(default=None, max_length=20)


class SubscriptionUpdate(BaseModel):
    account_number: str | None = Field(default=None, min_length=1, max_length=50)
    tariff_id: UUID | None = None
    route_sequence: int | None = Field(default=None, ge=1)
    neighbor_account_no: str | None = Field(default=None, max_length=50)
    phase_type: str | None = Field(default=None, max_length=20)
    insurance_deposit: Decimal | None = Field(default=None, ge=0)
    opening_balance: Decimal | None = None
    budget_cap_amount: Decimal | None = Field(default=None, ge=0)
    budget_mode: str | None = Field(default=None, max_length=20)
    is_away_mode: bool | None = None
    status: str | None = Field(default=None, max_length=20)


class SubscriptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    subscription_id: UUID
    station_id: UUID
    account_number: str
    subscriber_id: UUID
    tariff_id: UUID
    route_sequence: int
    neighbor_account_no: str | None
    phase_type: str | None
    insurance_deposit: Decimal | None
    opening_balance: Decimal | None
    budget_cap_amount: Decimal | None
    budget_mode: str | None
    is_away_mode: bool | None
    away_since: datetime | None
    status: str | None
    created_at: datetime | None
