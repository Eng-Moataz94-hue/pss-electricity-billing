import uuid

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, Numeric, SmallInteger, String, text
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base


class Meter(Base):
    __tablename__ = "meters"

    meter_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    station_id = Column(UUID(as_uuid=True), ForeignKey("stations.station_id"), nullable=False)
    box_id = Column(UUID(as_uuid=True), ForeignKey("distribution_boxes.box_id"))
    subscription_id = Column(UUID(as_uuid=True), ForeignKey("subscriptions.subscription_id"))
    meter_serial = Column(String, nullable=False, unique=True)
    product_key = Column(String)
    iot_device_name = Column(String)
    meter_model = Column(String, nullable=False)
    is_feeder_meter = Column(Boolean)
    ct_ratio = Column(Numeric, nullable=False)
    pt_ratio = Column(Numeric, nullable=False)
    digits_count = Column(Integer, nullable=False)
    security_seal_no = Column(String, unique=True)
    initial_reading_kwh = Column(Numeric)
    relay_status = Column(String)
    last_seen_at = Column(DateTime(timezone=True))
    rssi = Column(SmallInteger)
    status = Column(String)
    installed_at = Column(DateTime(timezone=True))
