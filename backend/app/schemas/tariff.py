from datetime import date
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class TariffCreate(BaseModel):
    station_id: UUID | None = None
    tariff_code: str = Field(min_length=1, max_length=50)
    tariff_name: str = Field(min_length=1, max_length=150)
    pricing_type: str = Field(min_length=1, max_length=20)
    fixed_fee_1phase: Decimal = Field(ge=0)
    fixed_fee_3phase: Decimal = Field(ge=0)
    other_fixed_fees: Decimal | None = Field(default=None, ge=0)
    max_expected_increase_pct: Decimal | None = Field(default=None, ge=0)
    effective_from: date | None = None
    effective_to: date | None = None
    is_active: bool = True


class TariffUpdate(BaseModel):
    tariff_code: str | None = Field(default=None, min_length=1, max_length=50)
    tariff_name: str | None = Field(default=None, min_length=1, max_length=150)
    pricing_type: str | None = Field(default=None, min_length=1, max_length=20)
    fixed_fee_1phase: Decimal | None = Field(default=None, ge=0)
    fixed_fee_3phase: Decimal | None = Field(default=None, ge=0)
    other_fixed_fees: Decimal | None = Field(default=None, ge=0)
    max_expected_increase_pct: Decimal | None = Field(default=None, ge=0)
    effective_from: date | None = None
    effective_to: date | None = None
    is_active: bool | None = None


class TariffOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    tariff_id: UUID
    station_id: UUID | None
    tariff_code: str
    tariff_name: str
    pricing_type: str
    fixed_fee_1phase: Decimal
    fixed_fee_3phase: Decimal
    other_fixed_fees: Decimal | None
    max_expected_increase_pct: Decimal | None
    effective_from: date | None
    effective_to: date | None
    is_active: bool | None


class TariffSlabCreate(BaseModel):
    slab_order: int = Field(ge=1)
    from_kwh: Decimal = Field(ge=0)
    to_kwh: Decimal | None = Field(default=None, gt=0)
    price_per_kwh: Decimal = Field(ge=0)


class TariffSlabUpdate(BaseModel):
    slab_order: int | None = Field(default=None, ge=1)
    from_kwh: Decimal | None = Field(default=None, ge=0)
    to_kwh: Decimal | None = Field(default=None, gt=0)
    price_per_kwh: Decimal | None = Field(default=None, ge=0)


class TariffSlabOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    slab_id: UUID
    tariff_id: UUID
    slab_order: int
    from_kwh: Decimal
    to_kwh: Decimal | None
    price_per_kwh: Decimal
