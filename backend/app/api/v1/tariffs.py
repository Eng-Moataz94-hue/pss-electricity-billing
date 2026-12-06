from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.api.v1.deps import get_tariff_service
from app.policies.rbac import AuthContext, require_permission
from app.schemas.tariff import (
    TariffCreate,
    TariffOut,
    TariffSlabCreate,
    TariffSlabOut,
    TariffSlabUpdate,
    TariffUpdate,
)
from app.services.tariff_service import TariffService

router = APIRouter(prefix="/api/v1/tariffs", tags=["tariffs"])


@router.get("/", response_model=list[TariffOut])
def list_tariffs(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    search: str | None = None,
    station_id: UUID | None = None,
    context: AuthContext = Depends(require_permission("tariffs.view")),
    service: TariffService = Depends(get_tariff_service),
):
    items, _ = service.list(skip, limit, search, station_id, context)
    return items


@router.post("/", response_model=TariffOut, status_code=201)
def create_tariff(
    payload: TariffCreate,
    context: AuthContext = Depends(require_permission("tariffs.manage")),
    service: TariffService = Depends(get_tariff_service),
):
    return service.create(payload, context)


@router.patch("/slabs/{slab_id}", response_model=TariffSlabOut)
def update_tariff_slab(
    slab_id: UUID,
    payload: TariffSlabUpdate,
    context: AuthContext = Depends(require_permission("tariffs.manage")),
    service: TariffService = Depends(get_tariff_service),
):
    return service.update_slab(slab_id, payload, context)


@router.delete("/slabs/{slab_id}", status_code=204)
def delete_tariff_slab(
    slab_id: UUID,
    context: AuthContext = Depends(require_permission("tariffs.manage")),
    service: TariffService = Depends(get_tariff_service),
):
    service.delete_slab(slab_id, context)


@router.get("/{tariff_id}", response_model=TariffOut)
def get_tariff(
    tariff_id: UUID,
    context: AuthContext = Depends(require_permission("tariffs.view")),
    service: TariffService = Depends(get_tariff_service),
):
    return service.get(tariff_id, context)


@router.patch("/{tariff_id}", response_model=TariffOut)
def update_tariff(
    tariff_id: UUID,
    payload: TariffUpdate,
    context: AuthContext = Depends(require_permission("tariffs.manage")),
    service: TariffService = Depends(get_tariff_service),
):
    return service.update(tariff_id, payload, context)


@router.get("/{tariff_id}/slabs", response_model=list[TariffSlabOut])
def list_tariff_slabs(
    tariff_id: UUID,
    context: AuthContext = Depends(require_permission("tariffs.view")),
    service: TariffService = Depends(get_tariff_service),
):
    return service.list_slabs(tariff_id, context)


@router.post("/{tariff_id}/slabs", response_model=TariffSlabOut, status_code=201)
def create_tariff_slab(
    tariff_id: UUID,
    payload: TariffSlabCreate,
    context: AuthContext = Depends(require_permission("tariffs.manage")),
    service: TariffService = Depends(get_tariff_service),
):
    return service.create_slab(tariff_id, payload, context)
