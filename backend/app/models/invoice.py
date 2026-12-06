import uuid

from sqlalchemy import Column, Date, DateTime, ForeignKey, Numeric, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB, UUID

from app.models.base import Base


class Invoice(Base):
    __tablename__ = "invoices"

    invoice_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    station_id = Column(UUID(as_uuid=True), ForeignKey("stations.station_id"), nullable=False)
    invoice_number = Column(String, nullable=False, unique=True)
    barcode = Column(String, nullable=False, unique=True)
    subscription_id = Column(UUID(as_uuid=True), ForeignKey("subscriptions.subscription_id"), nullable=False)
    tariff_id = Column(UUID(as_uuid=True), ForeignKey("tariffs.tariff_id"), nullable=False)
    period_id = Column(UUID(as_uuid=True), ForeignKey("billing_periods.period_id"), nullable=False)
    reading_id = Column(UUID(as_uuid=True), ForeignKey("meter_readings.reading_id"), nullable=False)
    issue_date = Column(DateTime(timezone=True))
    due_date = Column(Date, nullable=False)
    consumed_kwh = Column(Numeric, nullable=False)
    slabs_breakdown = Column(JSONB, nullable=False)
    energy_charge = Column(Numeric, nullable=False)
    fixed_service_charge = Column(Numeric, nullable=False)
    extra_fines_or_services = Column(Numeric)
    previous_balance = Column(Numeric)
    discount_amount = Column(Numeric)
    total_amount = Column(Numeric, nullable=False)
    status = Column(String)
    void_reason = Column(Text)
