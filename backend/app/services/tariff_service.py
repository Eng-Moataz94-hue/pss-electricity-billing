from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from app.exceptions.api import ConflictError, ForbiddenError, NotFoundError
from app.models.tariff import Tariff
from app.policies.rbac import AuthContext, ensure_station_access, scoped_station_ids
from app.repositories.station_repository import StationRepository
from app.repositories.tariff_repository import TariffRepository
from app.schemas.tariff import (
    TariffCreate,
    TariffOut,
    TariffSlabCreate,
    TariffSlabOut,
    TariffSlabUpdate,
    TariffUpdate,
)

INFINITE = Decimal("999999999999")


class TariffService:
    def __init__(self, db: Session):
        self.repo = TariffRepository(db)
        self.stations = StationRepository(db)

    def _ensure_tariff_scope(self, tariff: Tariff, context: AuthContext, write: bool = False) -> None:
        if tariff.station_id is None:
            # Global tariffs are visible to everyone but managed by the system admin only.
            if write and not context.is_super_admin:
                raise ForbiddenError()
            return
        ensure_station_access(context, tariff.station_id)

    def _validate_slab_range(
        self,
        tariff_id: UUID,
        slab_order: int,
        from_kwh: Decimal,
        to_kwh: Decimal | None,
        exclude_slab_id: UUID | None = None,
    ) -> None:
        if to_kwh is not None and to_kwh <= from_kwh:
            raise ConflictError()
        new_hi = to_kwh if to_kwh is not None else INFINITE
        for slab in self.repo.list_slabs(tariff_id):
            if exclude_slab_id is not None and slab.slab_id == exclude_slab_id:
                continue
            if slab.slab_order == slab_order:
                raise ConflictError()
            existing_hi = slab.to_kwh if slab.to_kwh is not None else INFINITE
            if from_kwh < existing_hi and new_hi > slab.from_kwh:
                raise ConflictError()

    def list(
        self,
        skip: int,
        limit: int,
        search: str | None,
        station_id: UUID | None,
        context: AuthContext,
    ) -> tuple[list[TariffOut], int]:
        if station_id is not None:
            ensure_station_access(context, station_id)
        items, total = self.repo.list(skip, limit, search, station_id, scoped_station_ids(context))
        return [TariffOut.model_validate(item) for item in items], total

    def get(self, tariff_id: UUID, context: AuthContext) -> TariffOut:
        tariff = self.repo.get_or_404(tariff_id)
        self._ensure_tariff_scope(tariff, context)
        return TariffOut.model_validate(tariff)

    def create(self, payload: TariffCreate, context: AuthContext) -> TariffOut:
        if payload.station_id is None:
            if not context.is_super_admin:
                raise ForbiddenError()
        else:
            station = self.stations.get(payload.station_id)
            if station is None:
                raise NotFoundError()
            ensure_station_access(context, payload.station_id)
        tariff = self.repo.create(payload.model_dump())
        return TariffOut.model_validate(tariff)

    def update(self, tariff_id: UUID, payload: TariffUpdate, context: AuthContext) -> TariffOut:
        tariff = self.repo.get_or_404(tariff_id)
        self._ensure_tariff_scope(tariff, context, write=True)
        values = payload.model_dump(exclude_unset=True)
        if values:
            tariff = self.repo.update(tariff, values)
        return TariffOut.model_validate(tariff)

    def list_slabs(self, tariff_id: UUID, context: AuthContext) -> list[TariffSlabOut]:
        tariff = self.repo.get_or_404(tariff_id)
        self._ensure_tariff_scope(tariff, context)
        return [TariffSlabOut.model_validate(slab) for slab in self.repo.list_slabs(tariff.tariff_id)]

    def create_slab(self, tariff_id: UUID, payload: TariffSlabCreate, context: AuthContext) -> TariffSlabOut:
        tariff = self.repo.get_or_404(tariff_id)
        self._ensure_tariff_scope(tariff, context, write=True)
        self._validate_slab_range(tariff.tariff_id, payload.slab_order, payload.from_kwh, payload.to_kwh)
        slab = self.repo.create_slab({"tariff_id": tariff.tariff_id, **payload.model_dump()})
        return TariffSlabOut.model_validate(slab)

    def update_slab(self, slab_id: UUID, payload: TariffSlabUpdate, context: AuthContext) -> TariffSlabOut:
        slab = self.repo.get_slab_or_404(slab_id)
        tariff = self.repo.get_or_404(slab.tariff_id)
        self._ensure_tariff_scope(tariff, context, write=True)
        values = payload.model_dump(exclude_unset=True)
        merged = {
            "slab_order": values.get("slab_order", slab.slab_order),
            "from_kwh": values.get("from_kwh", slab.from_kwh),
            "to_kwh": values["to_kwh"] if "to_kwh" in values else slab.to_kwh,
        }
        self._validate_slab_range(
            tariff.tariff_id,
            merged["slab_order"],
            merged["from_kwh"],
            merged["to_kwh"],
            exclude_slab_id=slab.slab_id,
        )
        if values:
            slab = self.repo.update_slab(slab, values)
        return TariffSlabOut.model_validate(slab)

    def delete_slab(self, slab_id: UUID, context: AuthContext) -> None:
        slab = self.repo.get_slab_or_404(slab_id)
        tariff = self.repo.get_or_404(slab.tariff_id)
        self._ensure_tariff_scope(tariff, context, write=True)
        self.repo.delete_slab(slab)
