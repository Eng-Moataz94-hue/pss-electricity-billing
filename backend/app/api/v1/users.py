from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.api.v1.deps import get_user_service
from app.policies.rbac import AuthContext, require_permission
from app.schemas.user import RoleAssignment, StationAssignment, UserCreate, UserOut, UserUpdate
from app.services.user_service import UserService

router = APIRouter(prefix="/api/v1/users", tags=["users"])


@router.get("/", response_model=list[UserOut])
def list_users(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    search: str | None = None,
    context: AuthContext = Depends(require_permission("users.view")),
    service: UserService = Depends(get_user_service),
):
    items, _ = service.list_users(skip, limit, search, context)
    return items


@router.post("/", response_model=UserOut, status_code=201)
def create_user(
    payload: UserCreate,
    context: AuthContext = Depends(require_permission("users.create")),
    service: UserService = Depends(get_user_service),
):
    return service.create(payload, context)


@router.get("/{user_id}", response_model=UserOut)
def get_user(
    user_id: UUID,
    context: AuthContext = Depends(require_permission("users.view")),
    service: UserService = Depends(get_user_service),
):
    return service.get(user_id, context)


@router.patch("/{user_id}", response_model=UserOut)
def update_user(
    user_id: UUID,
    payload: UserUpdate,
    context: AuthContext = Depends(require_permission("users.update")),
    service: UserService = Depends(get_user_service),
):
    return service.update(user_id, payload, context)


@router.patch("/{user_id}/status", response_model=UserOut)
def set_user_status(
    user_id: UUID,
    status: str,
    context: AuthContext = Depends(require_permission("users.update")),
    service: UserService = Depends(get_user_service),
):
    return service.set_status(user_id, status, context)


@router.put("/{user_id}/roles", response_model=UserOut)
def assign_roles(
    user_id: UUID,
    payload: RoleAssignment,
    context: AuthContext = Depends(require_permission("users.update")),
    service: UserService = Depends(get_user_service),
):
    return service.assign_roles(user_id, payload.role_codes, context)


@router.put("/{user_id}/stations", response_model=UserOut)
def assign_stations(
    user_id: UUID,
    payload: StationAssignment,
    context: AuthContext = Depends(require_permission("users.update")),
    service: UserService = Depends(get_user_service),
):
    return service.assign_stations(user_id, payload.station_ids, context)
