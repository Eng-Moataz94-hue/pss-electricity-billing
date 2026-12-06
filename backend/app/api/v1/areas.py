from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.api.v1.deps import get_area_service
from app.policies.rbac import AuthContext, require_permission
from app.schemas.area import AreaCreate, AreaOut, AreaUpdate
from app.services.area_service import AreaService

router = APIRouter(prefix="/api/v1/areas", tags=["areas"])


@router.get("/", response_model=list[AreaOut])
def list_areas(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    search: str | None = None,
    station_id: UUID | None = None,
    context: AuthContext = Depends(require_permission("network.view")),
    service: AreaService = Depends(get_area_service),
):
    items, _ = service.list(skip, limit, search, station_id, context)
    return items


@router.post("/", response_model=AreaOut, status_code=201)
def create_area(
    payload: AreaCreate,
    context: AuthContext = Depends(require_permission("network.manage")),
    service: AreaService = Depends(get_area_service),
):
    return service.create(payload, context)


@router.get("/{area_id}", response_model=AreaOut)
def get_area(
    area_id: UUID,
    context: AuthContext = Depends(require_permission("network.view")),
    service: AreaService = Depends(get_area_service),
):
    return service.get(area_id, context)


@router.patch("/{area_id}", response_model=AreaOut)
def update_area(
    area_id: UUID,
    payload: AreaUpdate,
    context: AuthContext = Depends(require_permission("network.manage")),
    service: AreaService = Depends(get_area_service),
):
    return service.update(area_id, payload, context)
