from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

import bcrypt
import httpx
import jwt
from pydantic import BaseModel, Field

from app.core.config import settings


class Identity(BaseModel):
    user_id: str
    email: str | None = None
    phone: str | None = None
    claims: dict[str, Any] = Field(default_factory=dict)


class SecurityError(Exception):
    pass


def hash_secret(value: str) -> str:
    return bcrypt.hashpw(value.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_secret(value: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(value.encode("utf-8"), hashed.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def create_access_token(subject: str, expires_minutes: int | None = None) -> str:
    now = datetime.now(tz=timezone.utc)
    minutes = expires_minutes if expires_minutes is not None else settings.access_token_expire_minutes
    payload = {
        "sub": subject,
        "iat": now,
        "exp": now + timedelta(minutes=minutes),
        "iss": "pss-backend",
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def decode_local_token(token: str) -> dict[str, Any]:
    try:
        return jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"verify_aud": False},
        )
    except jwt.PyJWTError as exc:
        raise SecurityError("invalid token") from exc


def decode_supabase_token(token: str) -> dict[str, Any]:
    if not settings.supabase_jwt_secret or not settings.supabase_url:
        raise SecurityError("supabase jwt verification is not configured")
    try:
        claims = jwt.decode(
            token,
            settings.supabase_jwt_secret,
            algorithms=["HS256"],
            issuer=settings.supabase_url.rstrip("/") + "/auth/v1",
            audience="authenticated",
            options={"require": ["exp", "iat", "sub", "iss", "aud", "role"]},
        )
        if claims.get("role") != "authenticated":
            raise SecurityError("invalid token role")
        UUID(claims["sub"])
        return claims
    except (jwt.PyJWTError, ValueError, TypeError, AttributeError) as exc:
        raise SecurityError("invalid supabase token") from exc


def fetch_supabase_identity(token: str) -> Identity:
    if not settings.supabase_url or not settings.supabase_anon_key:
        raise SecurityError("supabase auth is not configured")
    url = settings.supabase_url.rstrip("/") + "/auth/v1/user"
    headers = {
        "apikey": settings.supabase_anon_key,
        "Authorization": "Bearer " + token,
    }
    try:
        response = httpx.get(url, headers=headers, timeout=settings.auth_request_timeout_seconds)
    except httpx.HTTPError as exc:
        raise SecurityError("supabase auth is unreachable") from exc
    if response.status_code != 200:
        raise SecurityError("invalid credentials")
    try:
        data = response.json()
        user_id = data["id"]
        UUID(user_id)
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        raise SecurityError("invalid identity") from exc
    return Identity(
        user_id=str(user_id),
        email=data.get("email"),
        phone=data.get("phone"),
        claims=data,
    )


def resolve_identity(token: str) -> Identity:
    # A configured signing key is authoritative: never retry a rejected token
    # through a less restrictive path. Without it, Auth validates remotely.
    if not settings.supabase_jwt_secret:
        return fetch_supabase_identity(token)
    claims = decode_supabase_token(token)
    return Identity(
        user_id=claims["sub"],
        email=claims.get("email"),
        phone=claims.get("phone"),
        claims=claims,
    )
