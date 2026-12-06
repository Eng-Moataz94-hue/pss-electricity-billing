import secrets
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from app.exceptions.api import ConflictError, NotFoundError
from app.models.ops import Alert, Complaint, MaintenanceRecord, Notification, TechnicalIssue
from app.policies.rbac import AuthContext, ensure_station_access, scoped_station_ids
from app.repositories.meter_repository import MeterRepository
from app.repositories.ops_repository import OpsRepository
from app.schemas.ops import (
    AlertCreate, AlertOut, AlertResolve, ComplaintCreate, ComplaintOut, IssueCreate, IssueOut,
    MaintenanceCreate, MaintenanceOut, NotificationOut, StatusChange,
)

# Allowed ticket transitions. The live DB has no closed list; this one is a project decision.
TICKET_TRANSITIONS = {
    "open": {"in_progress", "closed", "rejected"},
    "in_progress": {"resolved", "closed", "rejected"},
    "resolved": {"closed", "in_progress"},
    "closed": set(),
    "rejected": set(),
}


def _check_transition(old: str | None, new: str) -> None:
    allowed = TICKET_TRANSITIONS.get(old or "open")
    if allowed is None or new not in allowed:
        raise ConflictError()


class ComplaintService:
    def __init__(self, db: Session):
        self.repo = OpsRepository(db, Complaint, "complaint_id", "created_at")

    def list(self, skip, limit, station_id, status, context: AuthContext):
        if station_id is not None:
            ensure_station_access(context, station_id)
        items, total = self.repo.list(skip, limit, station_id, scoped_station_ids(context), {"status": status})
        return [ComplaintOut.model_validate(i) for i in items], total

    def get(self, complaint_id: UUID, context: AuthContext) -> ComplaintOut:
        item = self.repo.get_or_404(complaint_id)
        ensure_station_access(context, item.station_id)
        return ComplaintOut.model_validate(item)

    def create(self, payload: ComplaintCreate, context: AuthContext) -> ComplaintOut:
        ensure_station_access(context, payload.station_id)
        values = payload.model_dump()
        values["ticket_number"] = f"CMP-{datetime.now(tz=timezone.utc):%Y%m%d}-{secrets.token_hex(3).upper()}"
        values["status"] = "open"
        return ComplaintOut.model_validate(self.repo.create(values))

    def change_status(self, complaint_id: UUID, payload: StatusChange, context: AuthContext) -> ComplaintOut:
        item = self.repo.get_or_404(complaint_id)
        ensure_station_access(context, item.station_id)
        _check_transition(item.status, payload.new_status)
        old = item.status
        updated = self.repo.update(item, {"status": payload.new_status, "handled_by_user_id": context.user.user_id})
        self.repo.add_history({
            "station_id": item.station_id, "ticket_type": "complaint", "ticket_id": item.complaint_id,
            "old_status": old, "new_status": payload.new_status,
            "changed_by_user_id": context.user.user_id, "note": payload.note,
        })
        return ComplaintOut.model_validate(updated)


class IssueService:
    def __init__(self, db: Session):
        self.repo = OpsRepository(db, TechnicalIssue, "issue_id", "created_at")
        self.meters = MeterRepository(db)

    def list(self, skip, limit, station_id, status, context: AuthContext):
        if station_id is not None:
            ensure_station_access(context, station_id)
        items, total = self.repo.list(skip, limit, station_id, scoped_station_ids(context), {"status": status})
        return [IssueOut.model_validate(i) for i in items], total

    def get(self, issue_id: UUID, context: AuthContext) -> IssueOut:
        item = self.repo.get_or_404(issue_id)
        ensure_station_access(context, item.station_id)
        return IssueOut.model_validate(item)

    def create(self, payload: IssueCreate, context: AuthContext) -> IssueOut:
        meter = self.meters.get(payload.meter_id)
        if meter is None:
            raise NotFoundError()
        ensure_station_access(context, meter.station_id)
        values = payload.model_dump()
        values.update(station_id=meter.station_id, status="open")
        return IssueOut.model_validate(self.repo.create(values))

    def change_status(self, issue_id: UUID, payload: StatusChange, context: AuthContext) -> IssueOut:
        item = self.repo.get_or_404(issue_id)
        ensure_station_access(context, item.station_id)
        _check_transition(item.status, payload.new_status)
        old = item.status
        updated = self.repo.update(item, {"status": payload.new_status})
        self.repo.add_history({
            "station_id": item.station_id, "ticket_type": "technical_issue", "ticket_id": item.issue_id,
            "old_status": old, "new_status": payload.new_status,
            "changed_by_user_id": context.user.user_id, "note": payload.note,
        })
        return IssueOut.model_validate(updated)


class MaintenanceService:
    def __init__(self, db: Session):
        self.repo = OpsRepository(db, MaintenanceRecord, "maintenance_id", "executed_at")
        self.meters = MeterRepository(db)

    def list(self, skip, limit, station_id, meter_id, context: AuthContext):
        if station_id is not None:
            ensure_station_access(context, station_id)
        items, total = self.repo.list(skip, limit, station_id, scoped_station_ids(context), {"meter_id": meter_id})
        return [MaintenanceOut.model_validate(i) for i in items], total

    def create(self, payload: MaintenanceCreate, context: AuthContext) -> MaintenanceOut:
        meter = self.meters.get(payload.meter_id)
        if meter is None:
            raise NotFoundError()
        ensure_station_access(context, meter.station_id)
        values = payload.model_dump()
        values.update(
            station_id=meter.station_id,
            subscription_id=getattr(meter, "subscription_id", None),
            executed_by_user_id=context.user.user_id,
        )
        return MaintenanceOut.model_validate(self.repo.create(values))


class AlertService:
    def __init__(self, db: Session):
        self.repo = OpsRepository(db, Alert, "alert_id", "created_at")
        self.meters = MeterRepository(db)

    def list(self, skip, limit, station_id, is_resolved, context: AuthContext):
        if station_id is not None:
            ensure_station_access(context, station_id)
        items, total = self.repo.list(skip, limit, station_id, scoped_station_ids(context), {"is_resolved": is_resolved})
        return [AlertOut.model_validate(i) for i in items], total

    def create(self, payload: AlertCreate, context: AuthContext) -> AlertOut:
        meter = self.meters.get(payload.meter_id)
        if meter is None:
            raise NotFoundError()
        ensure_station_access(context, meter.station_id)
        values = payload.model_dump()
        values.update(station_id=meter.station_id, is_resolved=False)
        return AlertOut.model_validate(self.repo.create(values))

    def resolve(self, alert_id: UUID, payload: AlertResolve, context: AuthContext) -> AlertOut:
        item = self.repo.get_or_404(alert_id)
        ensure_station_access(context, item.station_id)
        if item.is_resolved:
            raise ConflictError()
        updated = self.repo.update(item, {
            "is_resolved": True, "resolved_at": datetime.now(tz=timezone.utc),
            "resolution_note": payload.resolution_note, "reviewed_by_user_id": context.user.user_id,
        })
        return AlertOut.model_validate(updated)


class NotificationService:
    """Notifications are always limited to the calling user."""

    def __init__(self, db: Session):
        self.repo = OpsRepository(db, Notification, "notification_id", "sent_at")

    def list_mine(self, skip, limit, unread_only, context: AuthContext):
        items, total = self.repo.list(skip, limit, None, None, {
            "user_id": context.user.user_id, "is_read": False if unread_only else None,
        })
        return [NotificationOut.model_validate(i) for i in items], total

    def mark_read(self, notification_id: UUID, context: AuthContext) -> NotificationOut:
        item = self.repo.get_or_404(notification_id)
        if item.user_id != context.user.user_id:
            raise NotFoundError()
        return NotificationOut.model_validate(self.repo.update(item, {"is_read": True}))
