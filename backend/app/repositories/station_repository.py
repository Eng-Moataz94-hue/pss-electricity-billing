from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.exceptions.api import ConflictError

from app.models.station import Station


class StationRepository:
    def __init__(self, db: Session):
        self.db = db

    def list(self, station_ids: list[UUID] | None, skip: int, limit: int) -> list[Station]:
        query = select(Station)
        if station_ids is not None:
            query = query.where(Station.station_id.in_(station_ids))
        query = query.order_by(Station.station_code, Station.station_id).offset(skip).limit(limit)
        return list(self.db.scalars(query).all())

    def get(self, station_id: UUID) -> Station | None:
        return self.db.get(Station, station_id)

    def save(self, station: Station) -> Station:
        self.db.add(station)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise ConflictError() from exc
        self.db.refresh(station)
        return station
