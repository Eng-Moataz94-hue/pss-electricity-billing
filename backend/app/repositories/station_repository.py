from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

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
