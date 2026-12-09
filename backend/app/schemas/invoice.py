from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class InvoiceIssue(BaseModel):
    subscription_id: UUID
    period_id: UUID
    reading_id: UUID
    due_date: date | None = None
    extra_fines_or_services: Decimal | None = Field(default=None, ge=0)
    previous_balance: Decimal | None = None
    discount_amount: Decimal | None = Field(default=None, ge=0)


class InvoiceVoid(BaseModel):
    void_reason: str = Field(min_length=1)


class InvoiceBatchIssue(BaseModel):
    """طلب إصدار جماعي لفترة فوترة واحدة (M3)."""

    period_id: UUID
    station_id: UUID | None = None


class InvoiceBatchSkip(BaseModel):
    subscriber_id: UUID | None = None
    reason: str


class InvoiceBatchResult(BaseModel):
    issued_count: int
    skipped: list[InvoiceBatchSkip]
    errors: list[InvoiceBatchSkip]


class InvoiceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    invoice_id: UUID
    station_id: UUID
    invoice_number: str
    barcode: str
    subscription_id: UUID
    tariff_id: UUID
    period_id: UUID
    reading_id: UUID
    issue_date: datetime | None
    due_date: date
    consumed_kwh: Decimal
    slabs_breakdown: list
    energy_charge: Decimal
    fixed_service_charge: Decimal
    extra_fines_or_services: Decimal | None
    previous_balance: Decimal | None
    discount_amount: Decimal | None
    total_amount: Decimal
    status: str | None
    void_reason: str | None
