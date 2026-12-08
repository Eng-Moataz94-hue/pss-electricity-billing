"""G6: بوابة POST /api/v1/maintenance/ — نفس الصلاحية الحالية maintenance.manage دون تغيير."""
import uuid
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.api.v1.deps import get_maintenance_service
from app.core.database import get_db
from app.main import app
from app.policies.rbac import get_auth_context
from tests.test_phase5_core import make_context

METER = uuid.uuid4()
BODY = {"meter_id": str(METER), "action_type": "فحص", "notes": "فحص ميداني مسجل من التنبيه"}


def test_post_requires_maintenance_manage():
    app.dependency_overrides[get_db] = lambda: None
    app.dependency_overrides[get_auth_context] = lambda: make_context(permissions=[])
    app.dependency_overrides[get_maintenance_service] = lambda: object()
    try:
        c = TestClient(app)
        assert c.post("/api/v1/maintenance/", json=BODY).status_code == 403
    finally:
        app.dependency_overrides.clear()


def test_post_accepts_inspection_payload_with_permission():
    captured = {}

    class Stub:
        def create(self, payload, context):
            captured.update(payload.model_dump())
            return SimpleNamespace(
                maintenance_id=uuid.uuid4(), station_id=uuid.uuid4(), meter_id=payload.meter_id,
                issue_id=None, executed_by_user_id=context.user.user_id,
                action_type=payload.action_type, notes=payload.notes, executed_at=None,
            )

    app.dependency_overrides[get_db] = lambda: None
    app.dependency_overrides[get_auth_context] = lambda: make_context(permissions=["maintenance.manage"])
    app.dependency_overrides[get_maintenance_service] = lambda: Stub()
    try:
        c = TestClient(app)
        res = c.post("/api/v1/maintenance/", json=BODY)
        assert res.status_code == 201
        assert res.json()["action_type"] == "فحص"
        assert captured["meter_id"] == METER
        assert captured["notes"] == "فحص ميداني مسجل من التنبيه"
    finally:
        app.dependency_overrides.clear()
