from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class _Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ComplaintCreate(BaseModel):
    station_id: UUID
    complaint_type: str = Field(min_length=1)
    description: str = Field(min_length=1)
    subscriber_id: UUID | None = None
    subscription_id: UUID | None = None
    meter_id: UUID | None = None
    applicant_name: str | None = None
    applicant_mobile: str | None = None
    applicant_address: str | None = None
    photo_url: str | None = None
    gps_lat: Decimal | None = None
    gps_lng: Decimal | None = None


class StatusChange(BaseModel):
    new_status: str = Field(min_length=1)
    note: str | None = None


class ComplaintOut(_Out):
    complaint_id: UUID
    station_id: UUID
    ticket_number: str
    subscriber_id: UUID | None
    subscription_id: UUID | None
    meter_id: UUID | None
    handled_by_user_id: UUID | None
    complaint_type: str
    description: str
    status: str | None
    created_at: datetime | None


class IssueCreate(BaseModel):
    meter_id: UUID
    issue_category: str = Field(min_length=1)
    severity_level: str | None = None
    complaint_id: UUID | None = None
    assigned_to_user_id: UUID | None = None
    estimated_loss_kwh: Decimal | None = Field(default=None, ge=0)
    gps_lat: Decimal | None = None
    gps_lng: Decimal | None = None


class IssueOut(_Out):
    issue_id: UUID
    station_id: UUID
    meter_id: UUID
    complaint_id: UUID | None
    assigned_to_user_id: UUID | None
    issue_category: str
    severity_level: str | None
    estimated_loss_kwh: Decimal | None
    fine_amount: Decimal | None
    status: str | None
    created_at: datetime | None


class MaintenanceCreate(BaseModel):
    meter_id: UUID
    action_type: str = Field(min_length=1)
    notes: str = Field(min_length=1)
    issue_id: UUID | None = None
    old_meter_serial: str | None = None
    old_meter_final_kwh: Decimal | None = None
    new_meter_initial_kwh: Decimal | None = None
    old_ct_ratio: Decimal | None = None
    new_ct_ratio: Decimal | None = None
    old_security_seal_no: str | None = None
    new_security_seal_no: str | None = None
    reading_at_action: Decimal | None = None


class MaintenanceOut(_Out):
    maintenance_id: UUID
    station_id: UUID
    meter_id: UUID
    issue_id: UUID | None
    executed_by_user_id: UUID
    action_type: str
    notes: str
    executed_at: datetime | None


class AlertCreate(BaseModel):
    meter_id: UUID
    alert_type: str = Field(min_length=1)
    severity: str = Field(min_length=1)
    message: str = Field(min_length=1)
    reading_id: UUID | None = None


class AlertResolve(BaseModel):
    resolution_note: str | None = None


class AlertOut(_Out):
    alert_id: UUID
    station_id: UUID
    meter_id: UUID
    alert_type: str
    severity: str
    message: str
    is_resolved: bool | None
    resolved_at: datetime | None
    resolution_note: str | None
    created_at: datetime | None


class NotificationOut(_Out):
    notification_id: UUID
    title: str
    body: str
    channel: str
    reference_type: str | None
    reference_id: UUID | None
    is_read: bool | None
    sent_at: datetime | None
