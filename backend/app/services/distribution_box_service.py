from uuid import UUID

from sqlalchemy.orm import Session

from app.exceptions.api import NotFoundError
from app.policies.rbac import AuthContext, ensure_station_access, scoped_station_ids
from app.repositories.area_repository import AreaRepository
from app.repositories.distribution_box_repository import DistributionBoxRepository
from app.repositories.station_repository import StationRepository
from app.schemas.distribution_box import DistributionBoxCreate, DistributionBoxOut, DistributionBoxUpdate


class DistributionBoxService:
    def __init__(self, db: Session):
        self.repo = DistributionBoxRepository(db)
        self.stations = StationRepository(db)
        self.areas = AreaRepository(db)

    def _validate_station(self, station_id: UUID, context: AuthContext) -> None:
        station = self.stations.get(station_id)
        if station is None:
            raise NotFoundError()
        ensure_station_access(context, station_id)

    def _validate_area(self, area_id: UUID | None, station_id: UUID) -> None:
        if area_id is None:
            return
        area = self.areas.get(area_id)
        if area is None or area.station_id != station_id:
            raise NotFoundError()

    def list(
        self,
        skip: int,
        limit: int,
        search: str | None,
        station_id: UUID | None,
        area_id: UUID | None,
        context: AuthContext,
    ) -> tuple[list[DistributionBoxOut], int]:
        if station_id is not None:
            ensure_station_access(context, station_id)
        items, total = self.repo.list(skip, limit, search, station_id, area_id, scoped_station_ids(context))
        return [DistributionBoxOut.model_validate(item) for item in items], total

    def get(self, box_id: UUID, context: AuthContext) -> DistributionBoxOut:
        box = self.repo.get_or_404(box_id)
        ensure_station_access(context, box.station_id)
        return DistributionBoxOut.model_validate(box)

    def create(self, payload: DistributionBoxCreate, context: AuthContext) -> DistributionBoxOut:
        self._validate_station(payload.station_id, context)
        self._validate_area(payload.area_id, payload.station_id)
        box = self.repo.create(payload.model_dump())
        return DistributionBoxOut.model_validate(box)

    def update(self, box_id: UUID, payload: DistributionBoxUpdate, context: AuthContext) -> DistributionBoxOut:
        box = self.repo.get_or_404(box_id)
        ensure_station_access(context, box.station_id)
        values = payload.model_dump(exclude_unset=True)
        if "area_id" in values:
            self._validate_area(values["area_id"], box.station_id)
        if values:
            box = self.repo.update(box, values)
        return DistributionBoxOut.model_validate(box)
