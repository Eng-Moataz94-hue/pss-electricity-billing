from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.api.v1.deps import get_distribution_box_service
from app.policies.rbac import AuthContext, require_permission
from app.schemas.distribution_box import DistributionBoxCreate, DistributionBoxOut, DistributionBoxUpdate
from app.services.distribution_box_service import DistributionBoxService

router = APIRouter(prefix="/api/v1/distribution-boxes", tags=["distribution-boxes"])


@router.get("/", response_model=list[DistributionBoxOut])
def list_distribution_boxes(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    search: str | None = None,
    station_id: UUID | None = None,
    area_id: UUID | None = None,
    context: AuthContext = Depends(require_permission("network.view")),
    service: DistributionBoxService = Depends(get_distribution_box_service),
):
    items, _ = service.list(skip, limit, search, station_id, area_id, context)
    return items


@router.post("/", response_model=DistributionBoxOut, status_code=201)
def create_distribution_box(
    payload: DistributionBoxCreate,
    context: AuthContext = Depends(require_permission("network.manage")),
    service: DistributionBoxService = Depends(get_distribution_box_service),
):
    return service.create(payload, context)


@router.get("/{box_id}", response_model=DistributionBoxOut)
def get_distribution_box(
    box_id: UUID,
    context: AuthContext = Depends(require_permission("network.view")),
    service: DistributionBoxService = Depends(get_distribution_box_service),
):
    return service.get(box_id, context)


@router.patch("/{box_id}", response_model=DistributionBoxOut)
def update_distribution_box(
    box_id: UUID,
    payload: DistributionBoxUpdate,
    context: AuthContext = Depends(require_permission("network.manage")),
    service: DistributionBoxService = Depends(get_distribution_box_service),
):
    return service.update(box_id, payload, context)
