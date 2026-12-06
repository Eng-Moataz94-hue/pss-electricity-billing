from uuid import UUID

from sqlalchemy.orm import Session

from app.exceptions.api import NotFoundError
from app.policies.rbac import AuthContext, ensure_station_access, scoped_station_ids
from app.repositories.rbac_repository import RbacRepository
from app.repositories.station_repository import StationRepository
from app.repositories.subscriber_repository import SubscriberRepository
from app.schemas.subscriber import SubscriberCreate, SubscriberOut, SubscriberUpdate


class SubscriberService:
    def __init__(self, db: Session):
        self.repo = SubscriberRepository(db)
        self.stations = StationRepository(db)
        self.users = RbacRepository(db)

    def _validate_station(self, station_id: UUID, context: AuthContext) -> None:
        station = self.stations.get(station_id)
        if station is None:
            raise NotFoundError()
        ensure_station_access(context, station_id)

    def _validate_user(self, user_id: UUID | None) -> None:
        if user_id is not None and self.users.get_user(user_id) is None:
            raise NotFoundError()

    def list(
        self,
        skip: int,
        limit: int,
        search: str | None,
        station_id: UUID | None,
        context: AuthContext,
    ) -> tuple[list[SubscriberOut], int]:
        if station_id is not None:
            ensure_station_access(context, station_id)
        items, total = self.repo.list(skip, limit, search, station_id, scoped_station_ids(context))
        return [SubscriberOut.model_validate(item) for item in items], total

    def get(self, subscriber_id: UUID, context: AuthContext) -> SubscriberOut:
        subscriber = self.repo.get_or_404(subscriber_id)
        ensure_station_access(context, subscriber.station_id)
        return SubscriberOut.model_validate(subscriber)

    def create(self, payload: SubscriberCreate, context: AuthContext) -> SubscriberOut:
        self._validate_station(payload.station_id, context)
        self._validate_user(payload.user_id)
        subscriber = self.repo.create(payload.model_dump())
        return SubscriberOut.model_validate(subscriber)

    def update(self, subscriber_id: UUID, payload: SubscriberUpdate, context: AuthContext) -> SubscriberOut:
        subscriber = self.repo.get_or_404(subscriber_id)
        ensure_station_access(context, subscriber.station_id)
        values = payload.model_dump(exclude_unset=True)
        if "user_id" in values:
            self._validate_user(values["user_id"])
        if values:
            subscriber = self.repo.update(subscriber, values)
        return SubscriberOut.model_validate(subscriber)
