import uuid
from collections.abc import Sequence

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.exceptions.api import NotFoundError
from app.models.tariff import Tariff, TariffSlab
from app.repositories.common import commit_or_conflict


class TariffRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, tariff_id: uuid.UUID) -> Tariff | None:
        return self.db.get(Tariff, tariff_id)

    def get_or_404(self, tariff_id: uuid.UUID) -> Tariff:
        tariff = self.get(tariff_id)
        if tariff is None:
            raise NotFoundError()
        return tariff

    def list(
        self,
        skip: int,
        limit: int,
        search: str | None,
        station_id: uuid.UUID | None,
        scoped_ids: list[uuid.UUID] | None,
    ) -> tuple[Sequence[Tariff], int]:
        query = self.db.query(Tariff)
        if station_id is not None:
            query = query.filter(Tariff.station_id == station_id)
        elif scoped_ids is not None:
            # Scoped users see global tariffs plus their stations' tariffs.
            if not scoped_ids:
                query = query.filter(Tariff.station_id.is_(None))
            else:
                query = query.filter(
                    or_(Tariff.station_id.is_(None), Tariff.station_id.in_(scoped_ids))
                )
        if search:
            pattern = f"%{search}%"
            query = query.filter(
                or_(Tariff.tariff_code.ilike(pattern), Tariff.tariff_name.ilike(pattern))
            )
        total = query.count()
        items = query.order_by(Tariff.tariff_code).offset(skip).limit(limit).all()
        return items, total

    def create(self, values: dict) -> Tariff:
        tariff = Tariff(**values)
        self.db.add(tariff)
        commit_or_conflict(self.db)
        self.db.refresh(tariff)
        return tariff

    def update(self, tariff: Tariff, values: dict) -> Tariff:
        for key, value in values.items():
            setattr(tariff, key, value)
        commit_or_conflict(self.db)
        self.db.refresh(tariff)
        return tariff

    def list_slabs(self, tariff_id: uuid.UUID) -> Sequence[TariffSlab]:
        return (
            self.db.query(TariffSlab)
            .filter(TariffSlab.tariff_id == tariff_id)
            .order_by(TariffSlab.slab_order)
            .all()
        )

    def get_slab(self, slab_id: uuid.UUID) -> TariffSlab | None:
        return self.db.get(TariffSlab, slab_id)

    def get_slab_or_404(self, slab_id: uuid.UUID) -> TariffSlab:
        slab = self.get_slab(slab_id)
        if slab is None:
            raise NotFoundError()
        return slab

    def create_slab(self, values: dict) -> TariffSlab:
        slab = TariffSlab(**values)
        self.db.add(slab)
        commit_or_conflict(self.db)
        self.db.refresh(slab)
        return slab

    def update_slab(self, slab: TariffSlab, values: dict) -> TariffSlab:
        for key, value in values.items():
            setattr(slab, key, value)
        commit_or_conflict(self.db)
        self.db.refresh(slab)
        return slab

    def delete_slab(self, slab: TariffSlab) -> None:
        self.db.delete(slab)
        commit_or_conflict(self.db)
