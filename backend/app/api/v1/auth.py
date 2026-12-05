from fastapi import APIRouter, Depends, Header

from app.api.v1.deps import get_auth_service
from app.policies.rbac import AuthContext, get_auth_context
from app.schemas.auth import IdentityResponse, LoginRequest, RefreshRequest, TokenResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, service: AuthService = Depends(get_auth_service)):
    return service.login(payload.email, payload.password)


@router.post("/refresh", response_model=TokenResponse)
def refresh(payload: RefreshRequest, service: AuthService = Depends(get_auth_service)):
    return service.refresh(payload.refresh_token)


@router.post("/logout", status_code=204)
def logout(
    authorization: str | None = Header(default=None),
    context: AuthContext = Depends(get_auth_context),
    service: AuthService = Depends(get_auth_service),
):
    service.logout(authorization.split(" ", 1)[1])
    return None


@router.get("/me", response_model=IdentityResponse)
def me(context: AuthContext = Depends(get_auth_context)):
    return IdentityResponse(
        user_id=str(context.user.user_id),
        email=context.identity.email,
        username=context.user.username,
        full_name=context.user.full_name,
        user_type=context.user.user_type,
        is_super_admin=context.is_super_admin,
        status=context.user.status,
        roles=context.roles,
        permissions=context.permissions,
        station_ids=[str(station_id) for station_id in context.station_ids],
    )
