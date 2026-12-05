from uuid import UUID, uuid4

from sqlalchemy.orm import Session

from app.exceptions.api import ForbiddenError, NotFoundError
from app.models.station import Station
from app.policies.rbac import AuthContext, ensure_station_access, scoped_station_ids
from app.repositories.station_repository import StationRepository
from app.schemas.station import StationCreate, StationUpdate


class StationService:
    def __init__(self, db: Session):
        self.repo = StationRepository(db)

    def list(self, context: AuthContext, skip: int, limit: int):
        return self.repo.list(scoped_station_ids(context), skip, limit)

    def get(self, station_id: UUID, context: AuthContext):
        ensure_station_access(context, station_id)
        station = self.repo.get(station_id)
        if station is None:
            raise NotFoundError()
        return station

    def create(self, payload: StationCreate, context: AuthContext):
        # A new station has no scope grant yet. Avoid granting access implicitly.
        if not context.is_super_admin:
            raise ForbiddenError()
        return self.repo.save(Station(station_id=uuid4(), **payload.model_dump()))

    def update(self, station_id: UUID, payload: StationUpdate, context: AuthContext):
        station = self.get(station_id, context)
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(station, field, value)
        return self.repo.save(station)
