from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.api.v1.deps import get_meter_service
from app.policies.rbac import AuthContext, require_permission
from app.schemas.meter import MeterCreate, MeterOut, MeterUpdate
from app.schemas.reading import MeterDetailOut
from app.services.meter_service import MeterService

router = APIRouter(prefix="/api/v1/meters", tags=["meters"])


@router.get("/", response_model=list[MeterOut])
def list_meters(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    search: str | None = None,
    station_id: UUID | None = None,
    box_id: UUID | None = None,
    subscription_id: UUID | None = None,
    context: AuthContext = Depends(require_permission("meters.view")),
    service: MeterService = Depends(get_meter_service),
):
    items, _ = service.list(skip, limit, search, station_id, box_id, subscription_id, context)
    return items


@router.post("/", response_model=MeterOut, status_code=201)
def create_meter(
    payload: MeterCreate,
    context: AuthContext = Depends(require_permission("meters.manage")),
    service: MeterService = Depends(get_meter_service),
):
    return service.create(payload, context)


@router.get("/{meter_id}/detail", response_model=MeterDetailOut)
def get_meter_detail(
    meter_id: UUID,
    context: AuthContext = Depends(require_permission("meters.view")),
    service: MeterService = Depends(get_meter_service),
):
    """G3: تفاصيل العداد + آخر قراءة مخزّنة (volt/current/pf أو null). بلا DDL."""
    return service.detail(meter_id, context)


@router.get("/{meter_id}", response_model=MeterOut)
def get_meter(
    meter_id: UUID,
    context: AuthContext = Depends(require_permission("meters.view")),
    service: MeterService = Depends(get_meter_service),
):
    return service.get(meter_id, context)


@router.patch("/{meter_id}", response_model=MeterOut)
def update_meter(
    meter_id: UUID,
    payload: MeterUpdate,
    context: AuthContext = Depends(require_permission("meters.manage")),
    service: MeterService = Depends(get_meter_service),
):
    return service.update(meter_id, payload, context)
