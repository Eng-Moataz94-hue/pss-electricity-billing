import uuid

from sqlalchemy import Column, ForeignKey, Numeric, String, Text, text
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base


class DistributionBox(Base):
    __tablename__ = "distribution_boxes"

    box_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    station_id = Column(UUID(as_uuid=True), ForeignKey("stations.station_id"), nullable=False)
    area_id = Column(UUID(as_uuid=True), ForeignKey("areas.area_id"))
    box_code = Column(String(50), nullable=False, unique=True)
    area_name = Column(String(100), nullable=False)
    neighborhood = Column(String(100), nullable=False)
    street_address = Column(Text, nullable=False)
    cable_type = Column(String(20), nullable=False)
    gateway_mac = Column(String(17), unique=True)
    gps_lat = Column(Numeric(10, 7))
    gps_lng = Column(Numeric(10, 7))
    feeder_meter_id = Column(UUID(as_uuid=True), ForeignKey("meters.meter_id"))
