import uuid
from datetime import datetime, timezone
from collections.abc import Sequence

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.exceptions.api import NotFoundError
from app.models.station import Station
from app.repositories.common import commit_or_conflict


class StationRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, station_id: uuid.UUID) -> Station | None:
        return self.db.get(Station, station_id)

    def get_or_404(self, station_id: uuid.UUID) -> Station:
        station = self.get(station_id)
        if station is None:
            raise NotFoundError()
        return station

    def list(
        self,
        skip: int,
        limit: int,
        search: str | None,
        scoped_ids: list[uuid.UUID] | None,
    ) -> tuple[Sequence[Station], int]:
        query = self.db.query(Station)
        if scoped_ids is not None:
            if not scoped_ids:
                return [], 0
            query = query.filter(Station.station_id.in_(scoped_ids))
        if search:
            pattern = f"%{search}%"
            query = query.filter(
                or_(
                    Station.station_code.ilike(pattern),
                    Station.station_name.ilike(pattern),
                    Station.city.ilike(pattern),
                )
            )
        total = query.count()
        items = query.order_by(Station.station_code).offset(skip).limit(limit).all()
        return items, total

    def create(self, values: dict) -> Station:
        values.setdefault("created_at", datetime.now(tz=timezone.utc))
        station = Station(**values)
        self.db.add(station)
        commit_or_conflict(self.db)
        self.db.refresh(station)
        return station

    def update(self, station: Station, values: dict) -> Station:
        for key, value in values.items():
            setattr(station, key, value)
        commit_or_conflict(self.db)
        self.db.refresh(station)
        return station
