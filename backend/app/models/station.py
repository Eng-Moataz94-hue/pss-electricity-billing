from sqlalchemy import Column, DateTime, Integer, String, Text, Uuid

from app.models.base import Base


class Station(Base):
    __tablename__ = "stations"

    station_id = Column(Uuid(as_uuid=True), primary_key=True)
    station_code = Column(String(20), nullable=False, unique=True)
    station_name = Column(String(120), nullable=False)
    city = Column(String(60))
    complaints_phone = Column(String(20))
    grace_period_days = Column(Integer)
    access_status = Column(String(20), nullable=False)
    suspended_reason = Column(Text)
    suspended_at = Column(DateTime(timezone=True))
    suspended_by_user_id = Column(Uuid(as_uuid=True))
    created_at = Column(DateTime(timezone=True))
