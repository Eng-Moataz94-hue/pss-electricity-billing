import uuid

from sqlalchemy import Column, Date, ForeignKey, Integer, String, text
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base


class BillingPeriod(Base):
    __tablename__ = "billing_periods"

    period_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    station_id = Column(UUID(as_uuid=True), ForeignKey("stations.station_id"), nullable=False)
    period_code = Column(String, nullable=False, unique=True)
    period_name = Column(String, nullable=False)
    fiscal_year = Column(Integer, nullable=False)
    period_number = Column(Integer, nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    period_days = Column(Integer)
    status = Column(String)
