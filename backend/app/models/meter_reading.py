import uuid

from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Numeric, String, text
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base


class MeterReading(Base):
    __tablename__ = "meter_readings"

    reading_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    station_id = Column(UUID(as_uuid=True), ForeignKey("stations.station_id"), nullable=False)
    meter_id = Column(UUID(as_uuid=True), ForeignKey("meters.meter_id"), nullable=False)
    period_id = Column(UUID(as_uuid=True), ForeignKey("billing_periods.period_id"), nullable=False)
    batch_id = Column(UUID(as_uuid=True), ForeignKey("meter_reading_batches.batch_id"))
    entered_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"))
    batch_code = Column(String)
    previous_reading_kwh = Column(Numeric, nullable=False)
    current_reading_kwh = Column(Numeric, nullable=False)
    ct_ratio_applied = Column(Numeric, nullable=False)
    consumed_kwh = Column(Numeric, nullable=False)
    reading_source = Column(String, nullable=False)
    is_blind_mode = Column(Boolean)
    is_exceptional = Column(Boolean)
    exception_reason = Column(String)
    is_audited = Column(Boolean)
    ocr_extracted_val = Column(Numeric)
    meter_image_url = Column(String)
    gps_lat = Column(Numeric)
    gps_lng = Column(Numeric)
    gps_accuracy_m = Column(Numeric)
    voltage_ua = Column(Numeric)
    current_ia = Column(Numeric)
    power_factor = Column(Numeric)
    prestate_word = Column(String)
    recorded_at = Column(DateTime(timezone=True))


class MeterReadingBatch(Base):
    __tablename__ = "meter_reading_batches"

    batch_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    station_id = Column(UUID(as_uuid=True), ForeignKey("stations.station_id"), nullable=False)
    period_id = Column(UUID(as_uuid=True), ForeignKey("billing_periods.period_id"), nullable=False)
    box_id = Column(UUID(as_uuid=True), ForeignKey("distribution_boxes.box_id"))
    batch_code = Column(String, nullable=False, unique=True)
    reading_date = Column(Date, nullable=False)
    source = Column(String, nullable=False)
    total_manual_kwh = Column(Numeric)
    total_auto_kwh = Column(Numeric)
    status = Column(String, nullable=False)
    approved_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"))
    approved_at = Column(DateTime(timezone=True))
