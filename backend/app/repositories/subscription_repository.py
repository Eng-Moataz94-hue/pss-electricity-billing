import uuid
from datetime import datetime, timezone
from collections.abc import Sequence

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.exceptions.api import NotFoundError
from app.models.subscription import Subscription
from app.repositories.common import commit_or_conflict


class SubscriptionRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, subscription_id: uuid.UUID) -> Subscription | None:
        return self.db.get(Subscription, subscription_id)

    def get_or_404(self, subscription_id: uuid.UUID) -> Subscription:
        subscription = self.get(subscription_id)
        if subscription is None:
            raise NotFoundError()
        return subscription

    def list(
        self,
        skip: int,
        limit: int,
        search: str | None,
        station_id: uuid.UUID | None,
        subscriber_id: uuid.UUID | None,
        scoped_ids: list[uuid.UUID] | None,
    ) -> tuple[Sequence[Subscription], int]:
        query = self.db.query(Subscription)
        if station_id is not None:
            query = query.filter(Subscription.station_id == station_id)
        elif scoped_ids is not None:
            if not scoped_ids:
                return [], 0
            query = query.filter(Subscription.station_id.in_(scoped_ids))
        if subscriber_id is not None:
            query = query.filter(Subscription.subscriber_id == subscriber_id)
        if search:
            pattern = f"%{search}%"
            query = query.filter(Subscription.account_number.ilike(pattern))
        total = query.count()
        items = (
            query.order_by(Subscription.station_id, Subscription.route_sequence)
            .offset(skip)
            .limit(limit)
            .all()
        )
        return items, total

    def create(self, values: dict) -> Subscription:
        values.setdefault("created_at", datetime.now(tz=timezone.utc))
        subscription = Subscription(**values)
        self.db.add(subscription)
        commit_or_conflict(self.db)
        self.db.refresh(subscription)
        return subscription

    def update(self, subscription: Subscription, values: dict) -> Subscription:
        for key, value in values.items():
            setattr(subscription, key, value)
        commit_or_conflict(self.db)
        self.db.refresh(subscription)
        return subscription
