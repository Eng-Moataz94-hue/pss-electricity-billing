from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from app.exceptions.api import NotFoundError
from app.policies.rbac import AuthContext, ensure_station_access, scoped_station_ids
from app.repositories.station_repository import StationRepository
from app.repositories.subscriber_repository import SubscriberRepository
from app.repositories.subscription_repository import SubscriptionRepository
from app.repositories.tariff_repository import TariffRepository
from app.schemas.subscription import SubscriptionCreate, SubscriptionOut, SubscriptionUpdate


class SubscriptionService:
    def __init__(self, db: Session):
        self.repo = SubscriptionRepository(db)
        self.stations = StationRepository(db)
        self.subscribers = SubscriberRepository(db)
        self.tariffs = TariffRepository(db)

    def _validate_station(self, station_id: UUID, context: AuthContext) -> None:
        station = self.stations.get(station_id)
        if station is None:
            raise NotFoundError()
        ensure_station_access(context, station_id)

    def _validate_subscriber(self, subscriber_id: UUID, station_id: UUID) -> None:
        subscriber = self.subscribers.get(subscriber_id)
        if subscriber is None or subscriber.station_id != station_id:
            raise NotFoundError()

    def _validate_tariff(self, tariff_id: UUID, station_id: UUID) -> None:
        tariff = self.tariffs.get(tariff_id)
        if tariff is None or (tariff.station_id is not None and tariff.station_id != station_id):
            raise NotFoundError()

    def list(
        self,
        skip: int,
        limit: int,
        search: str | None,
        station_id: UUID | None,
        subscriber_id: UUID | None,
        context: AuthContext,
    ) -> tuple[list[SubscriptionOut], int]:
        if station_id is not None:
            ensure_station_access(context, station_id)
        items, total = self.repo.list(skip, limit, search, station_id, subscriber_id, scoped_station_ids(context))
        return [SubscriptionOut.model_validate(item) for item in items], total

    def get(self, subscription_id: UUID, context: AuthContext) -> SubscriptionOut:
        subscription = self.repo.get_or_404(subscription_id)
        ensure_station_access(context, subscription.station_id)
        return SubscriptionOut.model_validate(subscription)

    def create(self, payload: SubscriptionCreate, context: AuthContext) -> SubscriptionOut:
        self._validate_station(payload.station_id, context)
        self._validate_subscriber(payload.subscriber_id, payload.station_id)
        self._validate_tariff(payload.tariff_id, payload.station_id)
        values = payload.model_dump()
        if values.get("is_away_mode"):
            values["away_since"] = datetime.now(tz=timezone.utc)
        subscription = self.repo.create(values)
        return SubscriptionOut.model_validate(subscription)

    def update(self, subscription_id: UUID, payload: SubscriptionUpdate, context: AuthContext) -> SubscriptionOut:
        subscription = self.repo.get_or_404(subscription_id)
        ensure_station_access(context, subscription.station_id)
        values = payload.model_dump(exclude_unset=True)
        if "tariff_id" in values:
            self._validate_tariff(values["tariff_id"], subscription.station_id)
        if "is_away_mode" in values:
            if values["is_away_mode"] and not subscription.is_away_mode:
                values["away_since"] = datetime.now(tz=timezone.utc)
            elif not values["is_away_mode"]:
                values["away_since"] = None
        if values:
            subscription = self.repo.update(subscription, values)
        return SubscriptionOut.model_validate(subscription)
