import uuid
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.api.v1.deps import get_auth_service, get_rbac_service, get_user_service
from app.core.database import get_db
from app.core.security import (
    Identity,
    SecurityError,
    create_access_token,
    decode_local_token,
    hash_secret,
    verify_secret,
)
from app.exceptions.api import ForbiddenError
from app.main import app
from app.policies.rbac import (
    AuthContext,
    ensure_station_access,
    get_auth_context,
    scoped_station_ids,
)
from app.services.auth_service import AuthService
from app.services.rbac_service import RbacService
from app.services.user_service import UserService


def make_context(permissions=(), is_super_admin=False, station_ids=()):
    user_id = uuid.uuid4()
    return AuthContext(
        identity=Identity(user_id=str(user_id)),
        user=SimpleNamespace(
            user_id=user_id,
            username="tester",
            full_name="Tester",
            user_type="employee",
            is_super_admin=is_super_admin,
            status="active",
        ),
        roles=[],
        permissions=list(permissions),
        station_ids=list(station_ids),
        is_super_admin=is_super_admin,
    )


class FakeUserService:
    def list_users(self, skip, limit, search, context):
        return [], 0


class FakeRbacService:
    def list_roles(self, context):
        return []

    def list_permissions(self, module=None):
        return []


@pytest.fixture
def client():
    app.dependency_overrides[get_db] = lambda: None
    app.dependency_overrides[get_auth_context] = lambda: make_context(["users.view"])
    app.dependency_overrides[get_user_service] = lambda: FakeUserService()
    app.dependency_overrides[get_rbac_service] = lambda: FakeRbacService()
    app.dependency_overrides[get_auth_service] = lambda: AuthService()
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_health(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_me_returns_identity(client):
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "tester"
    assert "users.view" in data["permissions"]


def test_permission_denied_is_403(client):
    app.dependency_overrides[get_auth_context] = lambda: make_context(["users.view"])
    response = client.get("/api/v1/rbac/roles")
    assert response.status_code == 403
    assert response.json()["code"] == "forbidden"


def test_super_admin_bypasses_permission(client):
    app.dependency_overrides[get_auth_context] = lambda: make_context(is_super_admin=True)
    response = client.get("/api/v1/rbac/roles")
    assert response.status_code == 200


def test_station_scope():
    station_id = uuid.uuid4()
    context = make_context(station_ids=[station_id])
    ensure_station_access(context, station_id)
    with pytest.raises(ForbiddenError):
        ensure_station_access(context, uuid.uuid4())
    assert scoped_station_ids(context) == [station_id]
    assert scoped_station_ids(make_context(is_super_admin=True)) is None


def test_password_hashing():
    hashed = hash_secret("strong-password")
    assert hashed != "strong-password"
    assert verify_secret("strong-password", hashed)
    assert not verify_secret("wrong-password", hashed)


def test_local_tokens():
    token = create_access_token("user-1")
    assert decode_local_token(token)["sub"] == "user-1"
    with pytest.raises(SecurityError):
        decode_local_token("not-a-token")


def test_services_use_db_session():
    db = object()
    assert UserService(db, object()).repo.db is db
    assert RbacService(db).repo.db is db
