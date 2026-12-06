import uuid

from sqlalchemy import Column, DateTime, ForeignKey, String, Text, text
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base


class Subscriber(Base):
    __tablename__ = "subscribers"

    subscriber_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    station_id = Column(UUID(as_uuid=True), ForeignKey("stations.station_id"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"), unique=True)
    subscriber_code = Column(String, nullable=False, unique=True)
    full_name = Column(String, nullable=False)
    national_id_or_cr = Column(String, unique=True)
    id_card_photo_url = Column(Text)
    primary_mobile = Column(String, nullable=False, unique=True)
    secondary_phone = Column(String)
    occupancy_type = Column(String)
    address_details = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=text("now()"))
