import uuid

from sqlalchemy import Boolean, Column, ForeignKey, String, text
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base


class Area(Base):
    __tablename__ = "areas"

    area_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    station_id = Column(UUID(as_uuid=True), ForeignKey("stations.station_id"), nullable=False)
    area_code = Column(String(30), nullable=False)
    area_name = Column(String(100), nullable=False)
    parent_area_id = Column(UUID(as_uuid=True), ForeignKey("areas.area_id"))
    is_active = Column(Boolean, nullable=False, default=True)
