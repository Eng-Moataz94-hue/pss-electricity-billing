from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import SecurityError, decode_supabase_token, resolve_identity
from app.models.rbac import UserStation
from app.models.user import User
from app.repositories.rbac_repository import RbacRepository


@pytest.fixture
def jwt_config(monkeypatch):
    monkeypatch.setattr(settings, "supabase_url", "https://example.invalid")
    monkeypatch.setattr(settings, "supabase_jwt_secret", "x" * 32)
    return {
        "sub": str(uuid4()), "iss": "https://example.invalid/auth/v1",
        "aud": "authenticated", "role": "authenticated",
        "iat": datetime.now(timezone.utc), "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
    }


def token(claims):
    return jwt.encode(claims, settings.supabase_jwt_secret, algorithm="HS256")


def test_valid_supabase_token(jwt_config):
    assert resolve_identity(token(jwt_config)).user_id == jwt_config["sub"]


@pytest.mark.parametrize("field,value", [
    ("iss", "https://wrong.invalid/auth/v1"), ("aud", "service_role"),
    ("role", "service_role"), ("sub", "invalid"),
    ("exp", datetime.now(timezone.utc) - timedelta(minutes=1)),
])
def test_reject_bad_claims(jwt_config, field, value, monkeypatch):
    jwt_config[field] = value
    monkeypatch.setattr("app.core.security.fetch_supabase_identity", lambda _: pytest.fail("must not fallback"))
    with pytest.raises(SecurityError):
        resolve_identity(token(jwt_config))


@pytest.mark.parametrize("field", ["exp", "iat", "sub", "iss", "aud", "role"])
def test_reject_missing_claim(jwt_config, field):
    del jwt_config[field]
    with pytest.raises(SecurityError):
        decode_supabase_token(token(jwt_config))


def test_remote_mode_and_fail_closed(monkeypatch):
    monkeypatch.setattr(settings, "supabase_jwt_secret", "")
    monkeypatch.setattr(settings, "supabase_url", "")
    with pytest.raises(SecurityError):
        resolve_identity("bad")


def test_scoped_replacement_preserves_other_stations_and_user_list_is_distinct():
    engine = create_engine("sqlite://")
    User.__table__.create(engine)
    UserStation.__table__.create(engine)
    a, b, actor, user_id, other_grantor = [uuid4() for _ in range(5)]
    now = datetime.now(timezone.utc)
    with Session(engine) as db:
        db.add(User(user_id=user_id, username="one", password_hash="unused", full_name="One",
                    phone="123", user_type="employee", is_super_admin=False,
                    failed_login_attempts=0, status="active", created_at=now))
        db.add_all([
            UserStation(user_id=user_id, station_id=a, granted_by_user_id=actor, can_access=True, is_default=False, granted_at=now),
            UserStation(user_id=user_id, station_id=a, granted_by_user_id=other_grantor, can_access=True, is_default=False, granted_at=now),
            UserStation(user_id=user_id, station_id=b, granted_by_user_id=actor, can_access=False, is_default=False, granted_at=now),
        ])
        db.commit()
        repo = RbacRepository(db)
        users, count = repo.list_users(0, 1, None, [a])
        assert count == 1 and len(users) == 1
        repo.replace_user_stations(user_id, [], actor, [a])
        db.commit()
        remaining = db.query(UserStation).all()
        assert len(remaining) == 1 and remaining[0].station_id == b and not remaining[0].can_access
        with pytest.raises(ValueError):
            repo.replace_user_stations(user_id, [b], actor, [a])
    engine.dispose()


def test_service_passes_scope_to_repository():
    from types import SimpleNamespace
    from unittest.mock import Mock
    from app.services.user_service import UserService
    from test_phase4 import make_context

    actor_station, outside, user_id = uuid4(), uuid4(), uuid4()
    context = make_context(["users.update"], station_ids=[actor_station])
    user = SimpleNamespace(user_id=user_id, is_super_admin=False)
    service = UserService(object(), object())
    service.repo = Mock()
    service.repo.get_user.return_value = user
    service.repo.station_ids_for.return_value = [actor_station, outside]
    service.rbac = Mock()
    service._to_out = Mock(return_value="ok")
    assert service.assign_stations(user_id, [actor_station], context) == "ok"
    service.repo.replace_user_stations.assert_called_once_with(
        user_id, [actor_station], context.user.user_id, [actor_station]
    )
    from app.exceptions.api import ForbiddenError
    with pytest.raises(ForbiddenError):
        service.assign_stations(user_id, [outside], context)
