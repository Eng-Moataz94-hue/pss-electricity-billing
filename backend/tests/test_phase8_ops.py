import uuid
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from app.exceptions.api import ConflictError, NotFoundError
from app.schemas.ops import AlertCreate, AlertResolve, ComplaintCreate, StatusChange
from app.services.ops_service import (
    AlertService, ComplaintService, NotificationService, _check_transition,
)
from tests.test_phase5_core import make_context


class FakeRepo:
    def __init__(self, item=None):
        self.item, self.history, self.created = item, [], None

    def get_or_404(self, _):
        if self.item is None:
            raise NotFoundError()
        return self.item

    def create(self, values):
        self.created = values
        base = dict(
            complaint_id=uuid.uuid4(), alert_id=uuid.uuid4(), created_at=datetime.now(tz=timezone.utc),
            subscriber_id=None, subscription_id=None, meter_id=None, handled_by_user_id=None,
            is_resolved=None, resolved_at=None, resolution_note=None)
        base.update(values)
        return SimpleNamespace(**base)

    def update(self, item, values):
        for k, v in values.items():
            setattr(item, k, v)
        return item

    def add_history(self, v):
        self.history.append(v)


def complaint(status="open"):
    return SimpleNamespace(
        complaint_id=uuid.uuid4(), station_id=uuid.uuid4(), ticket_number="C1", subscriber_id=None,
        subscription_id=None, meter_id=None, handled_by_user_id=None, complaint_type="x",
        description="d", status=status, created_at=None)


def make(cls, repo):
    s = cls.__new__(cls)
    s.repo = repo
    return s


ADMIN = make_context(is_super_admin=True)


def test_transitions():
    _check_transition("open", "in_progress")
    _check_transition(None, "in_progress")
    with pytest.raises(ConflictError):
        _check_transition("closed", "open")
    with pytest.raises(ConflictError):
        _check_transition("open", "resolved")


def test_create_complaint_sets_ticket_and_open():
    repo = FakeRepo()
    out = make(ComplaintService, repo).create(
        ComplaintCreate(station_id=uuid.uuid4(), complaint_type="billing", description="wrong bill"), ADMIN)
    assert out.status == "open" and out.ticket_number.startswith("CMP-")


def test_status_change_writes_history():
    c = complaint()
    repo = FakeRepo(c)
    out = make(ComplaintService, repo).change_status(c.complaint_id, StatusChange(new_status="in_progress"), ADMIN)
    assert out.status == "in_progress"
    assert repo.history[0]["old_status"] == "open" and repo.history[0]["ticket_type"] == "complaint"


def test_complaint_station_scope():
    c = complaint()
    ctx = make_context(permissions=["complaints.manage"], station_ids=[uuid.uuid4()])
    with pytest.raises(Exception):
        make(ComplaintService, FakeRepo(c)).change_status(c.complaint_id, StatusChange(new_status="in_progress"), ctx)


def test_alert_resolve_once():
    a = SimpleNamespace(alert_id=uuid.uuid4(), station_id=uuid.uuid4(), meter_id=uuid.uuid4(), alert_type="t",
                        severity="high", message="m", is_resolved=False, resolved_at=None,
                        resolution_note=None, created_at=None)
    svc = make(AlertService, FakeRepo(a))
    assert svc.resolve(a.alert_id, AlertResolve(resolution_note="ok"), ADMIN).is_resolved is True
    with pytest.raises(ConflictError):
        svc.resolve(a.alert_id, AlertResolve(), ADMIN)


def test_notification_only_owner():
    n = SimpleNamespace(notification_id=uuid.uuid4(), user_id=uuid.uuid4(), title="t", body="b", channel="app",
                        reference_type=None, reference_id=None, is_read=False, sent_at=None)
    svc = make(NotificationService, FakeRepo(n))
    with pytest.raises(NotFoundError):
        svc.mark_read(n.notification_id, ADMIN)
    n.user_id = ADMIN.user.user_id
    assert svc.mark_read(n.notification_id, ADMIN).is_read is True


def test_routes_require_permission():
    from fastapi.testclient import TestClient
    from app.core.database import get_db
    from app.main import app
    from app.policies.rbac import get_auth_context
    app.dependency_overrides[get_db] = lambda: None
    app.dependency_overrides[get_auth_context] = lambda: make_context(permissions=[])
    c = TestClient(app)
    for p in ["complaints", "technical-issues", "maintenance", "alerts"]:
        assert c.get(f"/api/v1/{p}/").status_code == 403
    app.dependency_overrides.clear()


def test_report_summary_route_permission_and_shape():
    from fastapi.testclient import TestClient
    from app.api.v1.deps import get_report_service
    from app.core.database import get_db
    from app.main import app
    from app.policies.rbac import get_auth_context

    class Stub:
        def summary(self, station_id, context):
            return {"meters": 1}

    app.dependency_overrides[get_db] = lambda: None
    app.dependency_overrides[get_report_service] = lambda: Stub()
    app.dependency_overrides[get_auth_context] = lambda: make_context(permissions=[])
    c = TestClient(app)
    assert c.get("/api/v1/reports/summary").status_code == 403
    app.dependency_overrides[get_auth_context] = lambda: make_context(permissions=["reports.view"])
    assert c.get("/api/v1/reports/summary").json() == {"meters": 1}
    app.dependency_overrides.clear()
