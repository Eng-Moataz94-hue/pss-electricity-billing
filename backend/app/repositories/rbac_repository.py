import uuid
from collections.abc import Sequence

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.exceptions.api import ConflictError, NotFoundError
from app.models.rbac import Permission, Role, RolePermission, UserRole, UserStation
from app.models.user import User


class RbacRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_user(self, user_id: uuid.UUID | str) -> User | None:
        return self.db.get(User, uuid.UUID(str(user_id)))

    def get_user_by_username(self, username: str) -> User | None:
        return self.db.query(User).filter(User.username == username).one_or_none()

    def role_codes_for(self, user_id: uuid.UUID | str) -> list[str]:
        rows = (
            self.db.query(Role.role_code)
            .join(UserRole, UserRole.role_id == Role.role_id)
            .filter(UserRole.user_id == uuid.UUID(str(user_id)))
            .all()
        )
        return [row[0] for row in rows]

    def permission_codes_for(self, user_id: uuid.UUID | str) -> list[str]:
        rows = (
            self.db.query(Permission.permission_code)
            .join(RolePermission, RolePermission.permission_id == Permission.permission_id)
            .join(UserRole, UserRole.role_id == RolePermission.role_id)
            .filter(UserRole.user_id == uuid.UUID(str(user_id)))
            .distinct()
            .all()
        )
        return [row[0] for row in rows]

    def station_ids_for(self, user_id: uuid.UUID | str) -> list[uuid.UUID]:
        rows = (
            self.db.query(UserStation.station_id)
            .filter(
                UserStation.user_id == uuid.UUID(str(user_id)),
                UserStation.can_access.is_(True),
            )
            .all()
        )
        return [row[0] for row in rows]

    def list_roles(self) -> Sequence[Role]:
        return self.db.query(Role).order_by(Role.role_code).all()

    def get_role_by_code(self, code: str) -> Role:
        role = self.db.query(Role).filter(Role.role_code == code).one_or_none()
        if role is None:
            raise NotFoundError()
        return role

    def list_permissions(self, module: str | None = None) -> Sequence[Permission]:
        query = self.db.query(Permission)
        if module:
            query = query.filter(Permission.module_name == module)
        return query.order_by(Permission.permission_code).all()

    def permission_codes_for_role(self, role_id: uuid.UUID) -> list[str]:
        return self.permission_codes_for_role_ids([role_id])

    def permission_codes_for_role_ids(self, role_ids: list[uuid.UUID]) -> list[str]:
        if not role_ids:
            return []
        rows = (
            self.db.query(Permission.permission_code)
            .join(RolePermission, RolePermission.permission_id == Permission.permission_id)
            .filter(RolePermission.role_id.in_(role_ids))
            .distinct()
            .all()
        )
        return [row[0] for row in rows]

    def replace_role_permissions(self, role_id: uuid.UUID, permission_ids: list[uuid.UUID]) -> None:
        self.db.query(RolePermission).filter(RolePermission.role_id == role_id).delete()
        for permission_id in permission_ids:
            self.db.add(RolePermission(role_id=role_id, permission_id=permission_id))

    def replace_user_roles(self, user_id: uuid.UUID, role_ids: list[uuid.UUID]) -> None:
        self.db.query(UserRole).filter(UserRole.user_id == user_id).delete()
        for role_id in role_ids:
            self.db.add(UserRole(user_id=user_id, role_id=role_id))

    def replace_user_stations(
        self, user_id: uuid.UUID, station_ids: list[uuid.UUID], granted_by: uuid.UUID,
        allowed_station_ids: list[uuid.UUID] | None = None,
    ) -> None:
        query = self.db.query(UserStation).filter(UserStation.user_id == user_id)
        if allowed_station_ids is not None:
            if not set(station_ids).issubset(allowed_station_ids):
                raise ValueError("station outside allowed scope")
            query = query.filter(UserStation.station_id.in_(allowed_station_ids))
        query.delete(synchronize_session=False)
        for station_id in station_ids:
            self.db.add(
                UserStation(
                    user_id=user_id,
                    station_id=station_id,
                    granted_by_user_id=granted_by,
                    can_access=True,
                    is_default=False,
                )
            )

    def list_users(
        self,
        skip: int,
        limit: int,
        search: str | None,
        station_ids: list[uuid.UUID] | None,
    ) -> tuple[Sequence[User], int]:
        query = self.db.query(User)
        if search:
            pattern = "%" + search + "%"
            query = query.filter(
                or_(User.username.ilike(pattern), User.full_name.ilike(pattern), User.phone.ilike(pattern))
            )
        if station_ids is not None:
            has_station = self.db.query(UserStation.user_id).filter(
                UserStation.user_id == User.user_id,
                UserStation.station_id.in_(station_ids),
                UserStation.can_access.is_(True),
            ).exists()
            query = query.filter(has_station)
        total = query.with_entities(func.count(User.user_id)).scalar()
        items = query.order_by(User.username).offset(skip).limit(limit).all()
        return items, total

    def add_user(self, user: User) -> User:
        exists = self.db.query(User).filter(
            or_(User.username == user.username, User.phone == user.phone)
        ).first()
        if exists:
            raise ConflictError()
        self.db.add(user)
        self.db.flush()
        return user

    def save(self) -> None:
        self.db.commit()
