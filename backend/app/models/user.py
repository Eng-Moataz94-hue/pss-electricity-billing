import uuid

from sqlalchemy import Boolean, Column, DateTime, Integer, Numeric, String, text
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base


class User(Base):
    __tablename__ = "users"

    user_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    username = Column(String, nullable=False, unique=True)
    password_hash = Column(String, nullable=False)
    full_name = Column(String, nullable=False)
    phone = Column(String, nullable=False, unique=True)
    user_type = Column(String, nullable=False)
    is_super_admin = Column(Boolean, nullable=False, default=False)
    trusted_device_uuid = Column(String, unique=True)
    max_cash_custody_limit = Column(Numeric)
    current_cash_custody = Column(Numeric)
    mfa_enabled = Column(Boolean)
    mfa_secret = Column(String)
    failed_login_attempts = Column(Integer, nullable=False, default=0)
    locked_until = Column(DateTime(timezone=True))
    status = Column(String, nullable=False, default="active")
    password_changed_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=text("now()"))
