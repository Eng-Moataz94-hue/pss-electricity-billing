import uuid

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Numeric, SmallInteger, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB, UUID

from app.models.base import Base

_pk = dict(primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
_now = dict(server_default=text("now()"))


class Complaint(Base):
    __tablename__ = "complaints"
    complaint_id = Column(UUID(as_uuid=True), **_pk)
    station_id = Column(UUID(as_uuid=True), ForeignKey("stations.station_id"), nullable=False)
    ticket_number = Column(String, nullable=False, unique=True)
    subscriber_id = Column(UUID(as_uuid=True), ForeignKey("subscribers.subscriber_id"))
    applicant_name = Column(String)
    applicant_mobile = Column(String)
    applicant_national_id = Column(String)
    applicant_address = Column(Text)
    subscription_id = Column(UUID(as_uuid=True), ForeignKey("subscriptions.subscription_id"))
    meter_id = Column(UUID(as_uuid=True), ForeignKey("meters.meter_id"))
    handled_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"))
    complaint_type = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    photo_url = Column(Text)
    gps_lat = Column(Numeric)
    gps_lng = Column(Numeric)
    rating = Column(SmallInteger)
    status = Column(String)
    created_at = Column(DateTime(timezone=True), **_now)


class TechnicalIssue(Base):
    __tablename__ = "technical_issues"
    issue_id = Column(UUID(as_uuid=True), **_pk)
    station_id = Column(UUID(as_uuid=True), ForeignKey("stations.station_id"), nullable=False)
    meter_id = Column(UUID(as_uuid=True), ForeignKey("meters.meter_id"), nullable=False)
    complaint_id = Column(UUID(as_uuid=True), ForeignKey("complaints.complaint_id"))
    assigned_to_user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"))
    issue_category = Column(String, nullable=False)
    severity_level = Column(String)
    estimated_loss_kwh = Column(Numeric)
    fine_amount = Column(Numeric)
    fine_approved_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"))
    evidence_photos = Column(JSONB)
    evidence_video_url = Column(Text)
    gps_lat = Column(Numeric)
    gps_lng = Column(Numeric)
    status = Column(String)
    created_at = Column(DateTime(timezone=True), **_now)


class MaintenanceRecord(Base):
    __tablename__ = "maintenance_records"
    maintenance_id = Column(UUID(as_uuid=True), **_pk)
    station_id = Column(UUID(as_uuid=True), ForeignKey("stations.station_id"), nullable=False)
    meter_id = Column(UUID(as_uuid=True), ForeignKey("meters.meter_id"), nullable=False)
    subscription_id = Column(UUID(as_uuid=True), ForeignKey("subscriptions.subscription_id"))
    issue_id = Column(UUID(as_uuid=True), ForeignKey("technical_issues.issue_id"))
    executed_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False)
    action_type = Column(String, nullable=False)
    old_meter_serial = Column(String)
    old_meter_final_kwh = Column(Numeric)
    new_meter_initial_kwh = Column(Numeric)
    old_ct_ratio = Column(Numeric)
    new_ct_ratio = Column(Numeric)
    old_security_seal_no = Column(String)
    new_security_seal_no = Column(String)
    reading_at_action = Column(Numeric)
    photo_evidence_url = Column(Text)
    notes = Column(Text, nullable=False)
    executed_at = Column(DateTime(timezone=True), **_now)


class Alert(Base):
    __tablename__ = "alerts"
    alert_id = Column(UUID(as_uuid=True), **_pk)
    station_id = Column(UUID(as_uuid=True), ForeignKey("stations.station_id"), nullable=False)
    meter_id = Column(UUID(as_uuid=True), ForeignKey("meters.meter_id"), nullable=False)
    issue_id = Column(UUID(as_uuid=True), ForeignKey("technical_issues.issue_id"))
    reading_id = Column(UUID(as_uuid=True), ForeignKey("meter_readings.reading_id"))
    reviewed_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"))
    alert_type = Column(String, nullable=False)
    severity = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    is_resolved = Column(Boolean)
    resolved_at = Column(DateTime(timezone=True))
    resolution_note = Column(Text)
    created_at = Column(DateTime(timezone=True), **_now)


class Notification(Base):
    __tablename__ = "notifications"
    notification_id = Column(UUID(as_uuid=True), **_pk)
    station_id = Column(UUID(as_uuid=True), ForeignKey("stations.station_id"))
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False)
    channel = Column(String, nullable=False)
    title = Column(String, nullable=False)
    body = Column(Text, nullable=False)
    reference_type = Column(String)
    reference_id = Column(UUID(as_uuid=True))
    is_read = Column(Boolean)
    sent_at = Column(DateTime(timezone=True), **_now)


class TicketStatusHistory(Base):
    __tablename__ = "ticket_status_history"
    history_id = Column(UUID(as_uuid=True), **_pk)
    station_id = Column(UUID(as_uuid=True), ForeignKey("stations.station_id"), nullable=False)
    ticket_type = Column(String, nullable=False)
    ticket_id = Column(UUID(as_uuid=True), nullable=False)
    old_status = Column(String)
    new_status = Column(String, nullable=False)
    changed_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False)
    note = Column(Text)
    changed_at = Column(DateTime(timezone=True), **_now)
