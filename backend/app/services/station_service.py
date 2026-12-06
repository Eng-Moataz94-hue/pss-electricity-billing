from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from app.exceptions.api import ForbiddenError
from app.models.station import Station
from app.policies.rbac import AuthContext, ensure_station_access, scoped_station_ids
from app.repositories.station_repository import StationRepository
from app.schemas.station import StationCreate, StationOut, StationStatusUpdate, StationUpdate


class StationService:
    def __init__(self, db: Session):
        self.repo = StationRepository(db)

    def list(
        self,
        skip: int,
        limit: int,
        search: str | None,
        context: AuthContext,
    ) -> tuple[list[StationOut], int]:
        items, total = self.repo.list(skip, limit, search, scoped_station_ids(context))
        return [StationOut.model_validate(item) for item in items], total

    def get(self, station_id: UUID, context: AuthContext) -> StationOut:
        station = self.repo.get_or_404(station_id)
        ensure_station_access(context, station.station_id)
        return StationOut.model_validate(station)

    def create(self, payload: StationCreate, context: AuthContext) -> StationOut:
        # A station has no parent scope: only the system admin may create one.
        if not context.is_super_admin:
            raise ForbiddenError()
        station = self.repo.create(payload.model_dump())
        return StationOut.model_validate(station)

    def update(self, station_id: UUID, payload: StationUpdate, context: AuthContext) -> StationOut:
        station = self.repo.get_or_404(station_id)
        ensure_station_access(context, station.station_id)
        values = payload.model_dump(exclude_unset=True)
        if values:
            station = self.repo.update(station, values)
        return StationOut.model_validate(station)

    def set_status(self, station_id: UUID, payload: StationStatusUpdate, context: AuthContext) -> StationOut:
        station = self.repo.get_or_404(station_id)
        ensure_station_access(context, station.station_id)
        if payload.access_status == "suspended":
            values = {
                "access_status": "suspended",
                "suspended_reason": payload.suspended_reason,
                "suspended_at": datetime.now(tz=timezone.utc),
                "suspended_by_user_id": context.user.user_id,
            }
        else:
            values = {
                "access_status": "active",
                "suspended_reason": None,
                "suspended_at": None,
                "suspended_by_user_id": None,
            }
        station = self.repo.update(station, values)
        return StationOut.model_validate(station)
