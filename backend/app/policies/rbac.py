from dataclasses import dataclass, field
from uuid import UUID

from fastapi import Depends, Header

from app.core.database import get_db
from app.core.security import Identity, SecurityError, resolve_identity
from app.exceptions.api import ForbiddenError, UnauthorizedError
from app.models.user import User
from app.repositories.rbac_repository import RbacRepository


@dataclass
class AuthContext:
    identity: Identity
    user: User
    roles: list[str]
    permissions: list[str]
    station_ids: list[UUID]
    is_super_admin: bool
    scopes: dict[str, list[UUID]] = field(default_factory=dict)


def get_auth_context(
    authorization: str | None = Header(default=None),
    db=Depends(get_db),
) -> AuthContext:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise UnauthorizedError()
    token = authorization.split(" ", 1)[1].strip()
    if not token:
        raise UnauthorizedError()
    try:
        identity = resolve_identity(token)
    except SecurityError as exc:
        raise UnauthorizedError() from exc
    repo = RbacRepository(db)
    user = repo.get_user(identity.user_id)
    if user is None or user.status != "active":
        raise UnauthorizedError()
    return AuthContext(
        identity=identity,
        user=user,
        roles=repo.role_codes_for(user.user_id),
        permissions=repo.permission_codes_for(user.user_id),
        station_ids=repo.station_ids_for(user.user_id),
        is_super_admin=bool(user.is_super_admin),
    )


def require_permission(permission_code: str):
    def dependency(context: AuthContext = Depends(get_auth_context)) -> AuthContext:
        if not context.is_super_admin and permission_code not in context.permissions:
            raise ForbiddenError()
        return context

    return dependency


def scoped_station_ids(context: AuthContext) -> list[UUID] | None:
    if context.is_super_admin:
        return None
    return context.station_ids


def ensure_station_access(context: AuthContext, station_id: UUID) -> None:
    if context.is_super_admin:
        return
    if station_id not in context.station_ids:
        raise ForbiddenError()
