import uuid
from collections.abc import Sequence

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.exceptions.api import NotFoundError
from app.models.distribution_box import DistributionBox
from app.repositories.common import commit_or_conflict


class DistributionBoxRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, box_id: uuid.UUID) -> DistributionBox | None:
        return self.db.get(DistributionBox, box_id)

    def get_or_404(self, box_id: uuid.UUID) -> DistributionBox:
        box = self.get(box_id)
        if box is None:
            raise NotFoundError()
        return box

    def list(
        self,
        skip: int,
        limit: int,
        search: str | None,
        station_id: uuid.UUID | None,
        area_id: uuid.UUID | None,
        scoped_ids: list[uuid.UUID] | None,
    ) -> tuple[Sequence[DistributionBox], int]:
        query = self.db.query(DistributionBox)
        if station_id is not None:
            query = query.filter(DistributionBox.station_id == station_id)
        elif scoped_ids is not None:
            if not scoped_ids:
                return [], 0
            query = query.filter(DistributionBox.station_id.in_(scoped_ids))
        if area_id is not None:
            query = query.filter(DistributionBox.area_id == area_id)
        if search:
            pattern = f"%{search}%"
            query = query.filter(
                or_(
                    DistributionBox.box_code.ilike(pattern),
                    DistributionBox.area_name.ilike(pattern),
                    DistributionBox.neighborhood.ilike(pattern),
                )
            )
        total = query.count()
        items = query.order_by(DistributionBox.station_id, DistributionBox.box_code).offset(skip).limit(limit).all()
        return items, total

    def create(self, values: dict) -> DistributionBox:
        box = DistributionBox(**values)
        self.db.add(box)
        commit_or_conflict(self.db)
        self.db.refresh(box)
        return box

    def update(self, box: DistributionBox, values: dict) -> DistributionBox:
        for key, value in values.items():
            setattr(box, key, value)
        commit_or_conflict(self.db)
        self.db.refresh(box)
        return box
