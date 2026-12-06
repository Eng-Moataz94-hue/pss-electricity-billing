from datetime import date
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class BillingPeriodCreate(BaseModel):
    station_id: UUID
    period_code: str = Field(min_length=1, max_length=50)
    period_name: str = Field(min_length=1, max_length=120)
    fiscal_year: int = Field(ge=2000, le=2100)
    period_number: int = Field(ge=1, le=12)
    start_date: date
    end_date: date


class BillingPeriodUpdate(BaseModel):
    period_name: str | None = Field(default=None, min_length=1, max_length=120)
    status: str | None = Field(default=None, pattern="^(open|closed)$")


class BillingPeriodOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    period_id: UUID
    station_id: UUID
    period_code: str
    period_name: str
    fiscal_year: int
    period_number: int
    start_date: date
    end_date: date
    period_days: int | None
    status: str | None
