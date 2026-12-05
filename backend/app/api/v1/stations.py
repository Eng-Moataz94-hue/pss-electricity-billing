from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.policies.rbac import AuthContext, require_permission
from app.schemas.station import StationCreate, StationRead, StationUpdate
from app.services.station_service import StationService

router = APIRouter(prefix="/api/v1/stations", tags=["stations"])


@router.get("/", response_model=list[StationRead])
def list_stations(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    context: AuthContext = Depends(require_permission("stations.view")),
    db: Session = Depends(get_db),
):
    return StationService(db).list(context, skip, limit)


@router.get("/{station_id}", response_model=StationRead)
def get_station(
    station_id: UUID,
    context: AuthContext = Depends(require_permission("stations.view")),
    db: Session = Depends(get_db),
):
    return StationService(db).get(station_id, context)


@router.post("/", response_model=StationRead, status_code=201)
def create_station(
    payload: StationCreate,
    context: AuthContext = Depends(require_permission("stations.create")),
    db: Session = Depends(get_db),
):
    return StationService(db).create(payload, context)


@router.patch("/{station_id}", response_model=StationRead)
def update_station(
    station_id: UUID,
    payload: StationUpdate,
    context: AuthContext = Depends(require_permission("stations.update")),
    db: Session = Depends(get_db),
):
    return StationService(db).update(station_id, payload, context)
