"""R2: مصفوفة الأدوار×الصلاحيات — endpoints خلف settings.manage."""
import uuid
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.api.v1.deps import get_rbac_service
from app.core.database import get_db
from app.main import app
from app.policies.rbac import get_auth_context
from tests.test_phase5_core import make_context


class StubRbac:
    def __init__(self):
        self.saved = []

    def list_roles(self, context):
        return [{
            "role_id": str(uuid.uuid4()),
            "role_code": "company_employee",
            "role_name": "موظف الشركة",
            "description": None,
            "permission_codes": ["meters.view"],
        }]

    def list_permissions(self):
        return [{
            "permission_id": str(uuid.uuid4()),
            "permission_code": "meters.manage",
            "module_name": "meters",
            "description": "إدارة العدادات",
        }]

    def set_role_permissions(self, role_id, permission_codes, context):
        self.saved.append((str(role_id), list(permission_codes)))


def test_role_and_permission_lists_require_settings_manage():
    stub = StubRbac()
    app.dependency_overrides[get_db] = lambda: None
    app.dependency_overrides[get_rbac_service] = lambda: stub
    app.dependency_overrides[get_auth_context] = lambda: make_context(permissions=["users.view"])
    c = TestClient(app)
    try:
        assert c.get("/api/v1/rbac/roles").status_code == 403
        assert c.get("/api/v1/rbac/permissions").status_code == 403

        app.dependency_overrides[get_auth_context] = lambda: make_context(permissions=["settings.manage"])
        r = c.get("/api/v1/rbac/roles")
        assert r.status_code == 200
        assert r.json()[0]["permission_codes"] == ["meters.view"]  # جاهزة للمصفوفة
        r = c.get("/api/v1/rbac/permissions")
        assert r.status_code == 200
        assert r.json()[0]["module_name"] == "meters"
    finally:
        app.dependency_overrides.clear()


def test_set_role_permissions_gate_and_payload():
    stub = StubRbac()
    app.dependency_overrides[get_db] = lambda: None
    app.dependency_overrides[get_rbac_service] = lambda: stub
    c = TestClient(app)
    role_id = str(uuid.uuid4())
    try:
        app.dependency_overrides[get_auth_context] = lambda: make_context(permissions=[])
        r = c.put(f"/api/v1/rbac/roles/{role_id}/permissions",
                  json={"permission_codes": ["meters.manage"]})
        assert r.status_code == 403

        app.dependency_overrides[get_auth_context] = lambda: make_context(permissions=["settings.manage"])
        r = c.put(f"/api/v1/rbac/roles/{role_id}/permissions",
                  json={"permission_codes": ["meters.manage", "meters.view"]})
        assert r.status_code == 204
        assert stub.saved == [(role_id, ["meters.manage", "meters.view"])]

        # تحقق شكل المدخلات: نص بدل قائمة → 422؛ الجسم الفارغ مسموح (يعني تفريغ الصلاحيات)
        bad = c.put(f"/api/v1/rbac/roles/{role_id}/permissions", json={"permission_codes": "meters.manage"})
        assert bad.status_code == 422
        clear = c.put(f"/api/v1/rbac/roles/{role_id}/permissions", json={})
        assert clear.status_code == 204
    finally:
        app.dependency_overrides.clear()


def test_role_permission_update_service_rejects_unknown_codes_and_escalation():
    """منطق الخدمة الحقيقي: كود غير موجود → 404، وتصعيد صلاحيات لغير المدير → 403."""
    import pytest
    from app.exceptions.api import ForbiddenError, NotFoundError
    from app.services.rbac_service import RbacService

    svc = RbacService.__new__(RbacService)
    svc.repo = SimpleNamespace(
        list_permissions=lambda: [SimpleNamespace(permission_id=uuid.uuid4(),
                                                  permission_code="meters.manage")],
        replace_role_permissions=lambda rid, ids: None,
        save=lambda: None,
    )
    super_ctx = make_context(is_super_admin=True)
    with pytest.raises(NotFoundError):
        svc.set_role_permissions(uuid.uuid4(), ["no.such.permission"], super_ctx)
    svc.set_role_permissions(uuid.uuid4(), ["meters.manage"], super_ctx)  # كود معروف يُقبل

    limited = make_context(permissions=["meters.view"])
    with pytest.raises(ForbiddenError):
        svc.set_role_permissions(uuid.uuid4(), ["users.create"], limited)
