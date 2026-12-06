from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.api.v1.deps import get_station_service
from app.policies.rbac import AuthContext, require_permission
from app.schemas.station import StationCreate, StationOut, StationStatusUpdate, StationUpdate
from app.services.station_service import StationService

router = APIRouter(prefix="/api/v1/stations", tags=["stations"])


@router.get("/", response_model=list[StationOut])
def list_stations(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    search: str | None = None,
    context: AuthContext = Depends(require_permission("network.view")),
    service: StationService = Depends(get_station_service),
):
    items, _ = service.list(skip, limit, search, context)
    return items


@router.post("/", response_model=StationOut, status_code=201)
def create_station(
    payload: StationCreate,
    context: AuthContext = Depends(require_permission("network.manage")),
    service: StationService = Depends(get_station_service),
):
    return service.create(payload, context)


@router.get("/{station_id}", response_model=StationOut)
def get_station(
    station_id: UUID,
    context: AuthContext = Depends(require_permission("network.view")),
    service: StationService = Depends(get_station_service),
):
    return service.get(station_id, context)


@router.patch("/{station_id}", response_model=StationOut)
def update_station(
    station_id: UUID,
    payload: StationUpdate,
    context: AuthContext = Depends(require_permission("network.manage")),
    service: StationService = Depends(get_station_service),
):
    return service.update(station_id, payload, context)


@router.patch("/{station_id}/status", response_model=StationOut)
def set_station_status(
    station_id: UUID,
    payload: StationStatusUpdate,
    context: AuthContext = Depends(require_permission("network.manage")),
    service: StationService = Depends(get_station_service),
):
    return service.set_status(station_id, payload, context)
