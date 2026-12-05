import secrets
import uuid

from app.exceptions.api import ConflictError, ForbiddenError, NotFoundError
from app.models.user import User
from app.policies.rbac import AuthContext, ensure_station_access, scoped_station_ids
from app.repositories.rbac_repository import RbacRepository
from app.schemas.user import UserCreate, UserOut, UserUpdate
from app.core.security import hash_secret
from app.services.rbac_service import RbacService


class UserService:
    def __init__(self, db, auth_service):
        self.repo = RbacRepository(db)
        self.rbac = RbacService(db)
        self.auth = auth_service

    def _to_out(self, user: User) -> UserOut:
        return UserOut(
            user_id=user.user_id,
            username=user.username,
            full_name=user.full_name,
            phone=user.phone,
            user_type=user.user_type,
            is_super_admin=bool(user.is_super_admin),
            status=user.status,
            created_at=user.created_at,
            roles=self.repo.role_codes_for(user.user_id),
            station_ids=self.repo.station_ids_for(user.user_id),
        )

    def _validate_stations(self, station_ids: list[uuid.UUID], context: AuthContext) -> list[uuid.UUID]:
        unique_ids = list(dict.fromkeys(station_ids))
        if not context.is_super_admin:
            for station_id in unique_ids:
                ensure_station_access(context, station_id)
        return unique_ids

    def _get_visible(self, user_id: uuid.UUID, context: AuthContext) -> User:
        user = self.repo.get_user(user_id)
        if user is None:
            raise NotFoundError()
        if not context.is_super_admin:
            own = self.repo.station_ids_for(user.user_id)
            if not any(station_id in context.station_ids for station_id in own):
                raise ForbiddenError()
        return user

    def list_users(self, skip: int, limit: int, search: str | None, context: AuthContext) -> tuple[list[UserOut], int]:
        items, total = self.repo.list_users(skip, limit, search, scoped_station_ids(context))
        return [self._to_out(item) for item in items], total

    def get(self, user_id: uuid.UUID, context: AuthContext) -> UserOut:
        return self._to_out(self._get_visible(user_id, context))

    def create(self, payload: UserCreate, context: AuthContext) -> UserOut:
        role_ids = self.rbac.guard_role_assignment(payload.role_codes, context)
        station_ids = self._validate_stations(payload.station_ids, context)
        auth_user_id = self.auth.provision_user(
            payload.email, payload.password, payload.full_name, payload.phone
        )
        user = User(
            user_id=uuid.UUID(auth_user_id),
            username=payload.username,
            password_hash=hash_secret(secrets.token_urlsafe(32)),
            full_name=payload.full_name,
            phone=payload.phone,
            user_type=payload.user_type,
            is_super_admin=False,
            status="active",
        )
        self.repo.add_user(user)
        self.repo.replace_user_roles(user.user_id, role_ids)
        self.repo.replace_user_stations(user.user_id, station_ids, context.user.user_id)
        self.repo.save()
        return self._to_out(user)

    def update(self, user_id: uuid.UUID, payload: UserUpdate, context: AuthContext) -> UserOut:
        user = self._get_visible(user_id, context)
        self.rbac.ensure_not_protected(user, context)
        if payload.full_name is not None:
            user.full_name = payload.full_name
        if payload.user_type is not None:
            user.user_type = payload.user_type
        if payload.status is not None:
            self._set_status(user, payload.status, context)
        self.repo.save()
        return self._to_out(user)

    def set_status(self, user_id: uuid.UUID, status: str, context: AuthContext) -> UserOut:
        user = self._get_visible(user_id, context)
        self._set_status(user, status, context)
        self.repo.save()
        return self._to_out(user)

    def _set_status(self, user: User, status: str, context: AuthContext) -> None:
        if status not in {"active", "disabled", "suspended"}:
            raise ConflictError()
        self.rbac.ensure_not_protected(user, context)
        user.status = status

    def assign_roles(self, user_id: uuid.UUID, role_codes: list[str], context: AuthContext) -> UserOut:
        user = self._get_visible(user_id, context)
        self.rbac.ensure_not_protected(user, context)
        role_ids = self.rbac.guard_role_assignment(role_codes, context)
        self.repo.replace_user_roles(user.user_id, role_ids)
        self.repo.save()
        return self._to_out(user)

    def assign_stations(
        self, user_id: uuid.UUID, station_ids: list[uuid.UUID], context: AuthContext
    ) -> UserOut:
        user = self._get_visible(user_id, context)
        self.rbac.ensure_not_protected(user, context)
        validated = self._validate_stations(station_ids, context)
        self.repo.replace_user_stations(
            user.user_id, validated, context.user.user_id, scoped_station_ids(context)
        )
        self.repo.save()
        return self._to_out(user)
