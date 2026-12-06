from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.v1.deps import get_rbac_service
from app.policies.rbac import AuthContext, require_permission
from app.schemas.rbac import PermissionOut, RoleOut, RolePermissionUpdate
from app.services.rbac_service import RbacService

router = APIRouter(prefix="/api/v1/rbac", tags=["rbac"])


@router.get("/roles", response_model=list[RoleOut])
def list_roles(
    context: AuthContext = Depends(require_permission("settings.manage")),
    service: RbacService = Depends(get_rbac_service),
):
    return service.list_roles(context)


@router.get("/permissions", response_model=list[PermissionOut])
def list_permissions(
    context: AuthContext = Depends(require_permission("settings.manage")),
    service: RbacService = Depends(get_rbac_service),
):
    return service.list_permissions()


@router.put("/roles/{role_id}/permissions", status_code=204)
def set_role_permissions(
    role_id: UUID,
    payload: RolePermissionUpdate,
    context: AuthContext = Depends(require_permission("settings.manage")),
    service: RbacService = Depends(get_rbac_service),
):
    service.set_role_permissions(role_id, payload.permission_codes, context)
    return None
