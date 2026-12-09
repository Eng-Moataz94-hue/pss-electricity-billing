"""R1: بوابات شاشة إدارة المستخدمين على endpoints موجودة (users.view/create/update)."""
import uuid

import pytest
from fastapi.testclient import TestClient

from app.api.v1.deps import get_user_service
from app.core.database import get_db
from app.main import app
from app.policies.rbac import get_auth_context
from tests.test_phase5_core import make_context


def user_out(**overrides):
    row = {
        "user_id": str(uuid.uuid4()),
        "username": "demo_user",
        "full_name": "مستخدم تجريبي",
        "phone": "+967770000001",
        "user_type": "employee",
        "is_super_admin": False,
        "status": "active",
        "created_at": "2026-12-07T00:00:00Z",
        "roles": ["company_employee"],
        "station_ids": [],
    }
    row.update(overrides)
    return row


class StubUsers:
    """خدمة مستخدمين وهمية لاختبار البوابات فقط (لا قاعدة حية)."""

    def __init__(self):
        self.calls = []

    def list_users(self, skip, limit, search, context):
        self.calls.append(("list",))
        return [user_out()], 1

    def create(self, payload, context):
        self.calls.append(("create", payload.username))
        return user_out(username=payload.username)

    def get(self, user_id, context):
        return user_out(user_id=str(user_id))

    def update(self, user_id, payload, context):
        self.calls.append(("update", payload.full_name))
        return user_out(full_name=payload.full_name or "مستخدم تجريبي")

    def set_status(self, user_id, status, context):
        self.calls.append(("status", status))
        return user_out(status=status)

    def assign_roles(self, user_id, role_codes, context):
        self.calls.append(("roles", role_codes))
        return user_out(roles=role_codes)

    def assign_stations(self, user_id, station_ids, context):
        self.calls.append(("stations", [str(s) for s in station_ids]))
        return user_out(station_ids=[str(s) for s in station_ids])


@pytest.fixture
def client():
    stub = StubUsers()
    app.dependency_overrides[get_db] = lambda: None
    app.dependency_overrides[get_user_service] = lambda: stub
    yield TestClient(app), stub
    app.dependency_overrides.clear()


VALID_CREATE = {
    "username": "new_demo",
    "full_name": "مستخدم جديد",
    "phone": "+967770000002",
    "email": "new_demo@example.com",
    "password": "Sup3rSecret!",
    "user_type": "employee",
    "role_codes": ["company_employee"],
    "station_ids": [],
}


def test_list_requires_users_view(client):
    c, _ = client
    app.dependency_overrides[get_auth_context] = lambda: make_context(permissions=[])
    assert c.get("/api/v1/users/").status_code == 403
    app.dependency_overrides[get_auth_context] = lambda: make_context(permissions=["users.view"])
    r = c.get("/api/v1/users/")
    assert r.status_code == 200
    assert isinstance(r.json(), list) and r.json()[0]["username"] == "demo_user"


def test_create_requires_users_create_and_validates(client):
    c, stub = client
    app.dependency_overrides[get_auth_context] = lambda: make_context(permissions=["users.view"])
    assert c.post("/api/v1/users/", json=VALID_CREATE).status_code == 403

    app.dependency_overrides[get_auth_context] = lambda: make_context(permissions=["users.create"])
    bad = dict(VALID_CREATE); bad.pop("email")
    assert c.post("/api/v1/users/", json=bad).status_code == 422
    r = c.post("/api/v1/users/", json=VALID_CREATE)
    assert r.status_code == 201
    assert r.json()["username"] == "new_demo"
    assert ("create", "new_demo") in stub.calls


def test_update_status_roles_stations_require_users_update(client):
    c, stub = client
    uid = str(uuid.uuid4())
    app.dependency_overrides[get_auth_context] = lambda: make_context(permissions=["users.view"])
    assert c.patch(f"/api/v1/users/{uid}", json={"full_name": "x"}).status_code == 403
    assert c.patch(f"/api/v1/users/{uid}/status", params={"status": "disabled"}).status_code == 403
    assert c.put(f"/api/v1/users/{uid}/roles", json={"role_codes": []}).status_code == 403
    assert c.put(f"/api/v1/users/{uid}/stations", json={"station_ids": []}).status_code == 403

    app.dependency_overrides[get_auth_context] = lambda: make_context(permissions=["users.update"])
    assert c.patch(f"/api/v1/users/{uid}", json={"full_name": "مستخدم معدل"}).status_code == 200
    assert c.patch(f"/api/v1/users/{uid}/status", params={"status": "disabled"}).status_code == 200
    role_r = c.put(f"/api/v1/users/{uid}/roles", json={"role_codes": ["technician"]})
    assert role_r.status_code == 200 and role_r.json()["roles"] == ["technician"]
    station_id = str(uuid.uuid4())
    st_r = c.put(f"/api/v1/users/{uid}/stations", json={"station_ids": [station_id]})
    assert st_r.status_code == 200
    assert ("status", "disabled") in stub.calls
    assert ("roles", ["technician"]) in stub.calls
    assert ("stations", [station_id]) in stub.calls


def test_status_endpoint_rejects_unknown_value():
    """القيمة غير المعروفة تُرفض (active/disabled/suspended فقط) — عبر الخدمة الحقيقية."""
    from types import SimpleNamespace
    from app.exceptions.api import ConflictError
    from app.services.user_service import UserService
    real = UserService.__new__(UserService)
    with pytest.raises(ConflictError):
        real._set_status(SimpleNamespace(status="active"), "bogus",
                         make_context(is_super_admin=True))
