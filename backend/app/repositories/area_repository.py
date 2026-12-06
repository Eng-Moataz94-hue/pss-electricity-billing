import uuid
from collections.abc import Sequence

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.exceptions.api import NotFoundError
from app.models.area import Area
from app.repositories.common import commit_or_conflict


class AreaRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, area_id: uuid.UUID) -> Area | None:
        return self.db.get(Area, area_id)

    def get_or_404(self, area_id: uuid.UUID) -> Area:
        area = self.get(area_id)
        if area is None:
            raise NotFoundError()
        return area

    def list(
        self,
        skip: int,
        limit: int,
        search: str | None,
        station_id: uuid.UUID | None,
        scoped_ids: list[uuid.UUID] | None,
    ) -> tuple[Sequence[Area], int]:
        query = self.db.query(Area)
        if station_id is not None:
            query = query.filter(Area.station_id == station_id)
        elif scoped_ids is not None:
            if not scoped_ids:
                return [], 0
            query = query.filter(Area.station_id.in_(scoped_ids))
        if search:
            pattern = f"%{search}%"
            query = query.filter(
                or_(
                    Area.area_code.ilike(pattern),
                    Area.area_name.ilike(pattern),
                )
            )
        total = query.count()
        items = query.order_by(Area.station_id, Area.area_code).offset(skip).limit(limit).all()
        return items, total

    def create(self, values: dict) -> Area:
        area = Area(**values)
        self.db.add(area)
        commit_or_conflict(self.db)
        self.db.refresh(area)
        return area

    def update(self, area: Area, values: dict) -> Area:
        for key, value in values.items():
            setattr(area, key, value)
        commit_or_conflict(self.db)
        self.db.refresh(area)
        return area
