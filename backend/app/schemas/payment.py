from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CashPaymentCreate(BaseModel):
    """Manual cash collection against a single invoice."""

    invoice_id: UUID
    amount_paid: Decimal = Field(gt=0)
    receipt_number: str | None = Field(default=None, min_length=1)
    sender_name: str | None = None


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    payment_id: UUID
    station_id: UUID
    receipt_number: str
    recorded_by_user_id: UUID
    amount_paid: Decimal
    overpayment_credit: Decimal | None
    payment_method: str
    sender_name: str | None
    claim_status: str | None
    tamper_chain_hash: str
    paid_at: datetime | None
    invoice_id: UUID | None = None
    allocated_amount: Decimal | None = None


class InvoiceBalance(BaseModel):
    invoice_id: UUID
    total_amount: Decimal
    paid_amount: Decimal
    remaining: Decimal
    status: str | None
