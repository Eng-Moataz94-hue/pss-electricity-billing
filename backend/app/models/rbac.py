from sqlalchemy import Boolean, Column, DateTime, ForeignKey, String, text
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base


class Role(Base):
    __tablename__ = "roles"

    role_id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    role_code = Column(String, nullable=False, unique=True)
    role_name = Column(String, nullable=False)
    description = Column(String)


class Permission(Base):
    __tablename__ = "permissions"

    permission_id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    permission_code = Column(String, nullable=False, unique=True)
    module_name = Column(String, nullable=False)
    description = Column(String)


class UserRole(Base):
    __tablename__ = "user_roles"

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"), primary_key=True)
    role_id = Column(UUID(as_uuid=True), ForeignKey("roles.role_id"), primary_key=True)


class RolePermission(Base):
    __tablename__ = "role_permissions"

    role_id = Column(UUID(as_uuid=True), ForeignKey("roles.role_id"), primary_key=True)
    permission_id = Column(UUID(as_uuid=True), ForeignKey("permissions.permission_id"), primary_key=True)


class UserStation(Base):
    __tablename__ = "user_stations"

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"), primary_key=True)
    station_id = Column(UUID(as_uuid=True), ForeignKey("stations.station_id"), primary_key=True)
    granted_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"), primary_key=True)
    can_access = Column(Boolean, nullable=False, default=True)
    is_default = Column(Boolean, nullable=False, default=False)
    granted_at = Column(DateTime(timezone=True), nullable=False, server_default=text("now()"))
