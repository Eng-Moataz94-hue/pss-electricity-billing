from uuid import UUID

from sqlalchemy.orm import Session

from app.exceptions.api import ConflictError, NotFoundError
from app.policies.rbac import AuthContext, ensure_station_access, scoped_station_ids
from app.repositories.distribution_box_repository import DistributionBoxRepository
from app.repositories.meter_repository import MeterRepository
from app.repositories.station_repository import StationRepository
from app.repositories.subscription_repository import SubscriptionRepository
from app.schemas.meter import MeterCreate, MeterOut, MeterUpdate


class MeterService:
    def __init__(self, db: Session):
        self.repo = MeterRepository(db)
        self.stations = StationRepository(db)
        self.boxes = DistributionBoxRepository(db)
        self.subscriptions = SubscriptionRepository(db)

    def _validate_station(self, station_id: UUID, context: AuthContext) -> None:
        station = self.stations.get(station_id)
        if station is None:
            raise NotFoundError()
        ensure_station_access(context, station_id)

    def _validate_links(self, box_id: UUID | None, subscription_id: UUID | None, station_id: UUID, is_feeder: bool) -> None:
        if box_id is not None:
            box = self.boxes.get(box_id)
            if box is None or box.station_id != station_id:
                raise NotFoundError()
        if subscription_id is not None:
            if is_feeder:
                raise ConflictError()
            subscription = self.subscriptions.get(subscription_id)
            if subscription is None or subscription.station_id != station_id:
                raise NotFoundError()

    def list(
        self,
        skip: int,
        limit: int,
        search: str | None,
        station_id: UUID | None,
        box_id: UUID | None,
        subscription_id: UUID | None,
        context: AuthContext,
    ) -> tuple[list[MeterOut], int]:
        if station_id is not None:
            ensure_station_access(context, station_id)
        items, total = self.repo.list(skip, limit, search, station_id, box_id, subscription_id, scoped_station_ids(context))
        return [MeterOut.model_validate(item) for item in items], total

    def get(self, meter_id: UUID, context: AuthContext) -> MeterOut:
        meter = self.repo.get_or_404(meter_id)
        ensure_station_access(context, meter.station_id)
        return MeterOut.model_validate(meter)

    def create(self, payload: MeterCreate, context: AuthContext) -> MeterOut:
        self._validate_station(payload.station_id, context)
        self._validate_links(payload.box_id, payload.subscription_id, payload.station_id, payload.is_feeder_meter)
        meter = self.repo.create(payload.model_dump())
        return MeterOut.model_validate(meter)

    def update(self, meter_id: UUID, payload: MeterUpdate, context: AuthContext) -> MeterOut:
        meter = self.repo.get_or_404(meter_id)
        ensure_station_access(context, meter.station_id)
        values = payload.model_dump(exclude_unset=True)
        box_id = values.get("box_id", meter.box_id)
        subscription_id = values.get("subscription_id", meter.subscription_id)
        if "box_id" in values or "subscription_id" in values:
            self._validate_links(box_id, subscription_id, meter.station_id, bool(meter.is_feeder_meter))
        if values:
            meter = self.repo.update(meter, values)
        return MeterOut.model_validate(meter)
