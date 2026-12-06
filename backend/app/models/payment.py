import uuid

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, Numeric, String, Text, text
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base


class Payment(Base):
    __tablename__ = "payments"

    payment_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    station_id = Column(UUID(as_uuid=True), ForeignKey("stations.station_id"), nullable=False)
    book_id = Column(UUID(as_uuid=True))
    receipt_number = Column(String, nullable=False, unique=True)
    recorded_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False)
    amount_paid = Column(Numeric, nullable=False)
    overpayment_credit = Column(Numeric)
    discount_requested = Column(Numeric)
    discount_reason = Column(Text)
    discount_approved_by_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"))
    payment_method = Column(String, nullable=False)
    wallet_provider = Column(String)
    remittance_ref_no = Column(String)
    sender_name = Column(String)
    proof_image_url = Column(Text)
    claim_status = Column(String)
    rejection_reason = Column(Text)
    reviewed_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"))
    is_settled_with_safe = Column(Boolean)
    tamper_chain_hash = Column(String, nullable=False, unique=True)
    paid_at = Column(DateTime(timezone=True))


class PaymentAllocation(Base):
    __tablename__ = "payment_allocations"

    allocation_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    payment_id = Column(UUID(as_uuid=True), ForeignKey("payments.payment_id"), nullable=False)
    invoice_id = Column(UUID(as_uuid=True), ForeignKey("invoices.invoice_id"), nullable=False)
    allocated_amount = Column(Numeric, nullable=False)
    allocation_order = Column(Integer, nullable=False)
