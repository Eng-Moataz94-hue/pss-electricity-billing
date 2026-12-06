from uuid import UUID

from sqlalchemy.orm import Session

from app.exceptions.api import ConflictError, NotFoundError
from app.models.area import Area
from app.policies.rbac import AuthContext, ensure_station_access, scoped_station_ids
from app.repositories.area_repository import AreaRepository
from app.repositories.station_repository import StationRepository
from app.schemas.area import AreaCreate, AreaOut, AreaUpdate


class AreaService:
    def __init__(self, db: Session):
        self.repo = AreaRepository(db)
        self.stations = StationRepository(db)

    def _validate_station(self, station_id: UUID, context: AuthContext) -> None:
        station = self.stations.get(station_id)
        if station is None:
            raise NotFoundError()
        ensure_station_access(context, station_id)

    def _validate_parent(self, parent_area_id: UUID | None, station_id: UUID, own_area_id: UUID | None = None) -> None:
        if parent_area_id is None:
            return
        parent = self.repo.get(parent_area_id)
        if parent is None or parent.station_id != station_id:
            raise NotFoundError()
        if own_area_id is not None and parent_area_id == own_area_id:
            raise ConflictError()
        # Walk up the chain to prevent cycles.
        seen = {own_area_id} if own_area_id is not None else set()
        current = parent
        while current is not None:
            if current.area_id in seen:
                raise ConflictError()
            seen.add(current.area_id)
            current = self.repo.get(current.parent_area_id) if current.parent_area_id else None

    def list(
        self,
        skip: int,
        limit: int,
        search: str | None,
        station_id: UUID | None,
        context: AuthContext,
    ) -> tuple[list[AreaOut], int]:
        if station_id is not None:
            ensure_station_access(context, station_id)
        items, total = self.repo.list(skip, limit, search, station_id, scoped_station_ids(context))
        return [AreaOut.model_validate(item) for item in items], total

    def get(self, area_id: UUID, context: AuthContext) -> AreaOut:
        area = self.repo.get_or_404(area_id)
        ensure_station_access(context, area.station_id)
        return AreaOut.model_validate(area)

    def create(self, payload: AreaCreate, context: AuthContext) -> AreaOut:
        self._validate_station(payload.station_id, context)
        self._validate_parent(payload.parent_area_id, payload.station_id)
        area = self.repo.create(payload.model_dump())
        return AreaOut.model_validate(area)

    def update(self, area_id: UUID, payload: AreaUpdate, context: AuthContext) -> AreaOut:
        area = self.repo.get_or_404(area_id)
        ensure_station_access(context, area.station_id)
        values = payload.model_dump(exclude_unset=True)
        if "parent_area_id" in values:
            self._validate_parent(values["parent_area_id"], area.station_id, own_area_id=area.area_id)
        if values:
            area = self.repo.update(area, values)
        return AreaOut.model_validate(area)
