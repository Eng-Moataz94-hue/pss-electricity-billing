import uuid

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, text
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base


class Station(Base):
    __tablename__ = "stations"

    station_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    station_code = Column(String(20), nullable=False, unique=True)
    station_name = Column(String(120), nullable=False)
    city = Column(String(60))
    complaints_phone = Column(String(20))
    grace_period_days = Column(Integer)
    access_status = Column(String(20), nullable=False, default="active")
    suspended_reason = Column(Text)
    suspended_at = Column(DateTime(timezone=True))
    suspended_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"))
    created_at = Column(DateTime(timezone=True), server_default=text("now()"))
