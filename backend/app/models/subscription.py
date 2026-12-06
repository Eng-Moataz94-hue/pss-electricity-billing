import uuid

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, Numeric, String, text
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base


class Subscription(Base):
    __tablename__ = "subscriptions"

    subscription_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    station_id = Column(UUID(as_uuid=True), ForeignKey("stations.station_id"), nullable=False)
    account_number = Column(String, nullable=False, unique=True)
    subscriber_id = Column(UUID(as_uuid=True), ForeignKey("subscribers.subscriber_id"), nullable=False)
    tariff_id = Column(UUID(as_uuid=True), ForeignKey("tariffs.tariff_id"), nullable=False)
    route_sequence = Column(Integer, nullable=False)
    neighbor_account_no = Column(String)
    phase_type = Column(String)
    insurance_deposit = Column(Numeric)
    opening_balance = Column(Numeric)
    budget_cap_amount = Column(Numeric)
    budget_mode = Column(String)
    is_away_mode = Column(Boolean)
    away_since = Column(DateTime(timezone=True))
    status = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=text("now()"))
