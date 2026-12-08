import uuid
from datetime import datetime, timezone
from collections.abc import Sequence

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.exceptions.api import NotFoundError
from app.models.subscriber import Subscriber
from app.repositories.common import commit_or_conflict


class SubscriberRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, subscriber_id: uuid.UUID) -> Subscriber | None:
        return self.db.get(Subscriber, subscriber_id)

    def find_by_user_id(self, user_id: uuid.UUID) -> Subscriber | None:
        """المشترك المرتبط بحساب مستخدم (R4: حلقة الخدمة الذاتية عبر user_id)."""
        return self.db.query(Subscriber).filter(Subscriber.user_id == user_id).first()

    def get_or_404(self, subscriber_id: uuid.UUID) -> Subscriber:
        subscriber = self.get(subscriber_id)
        if subscriber is None:
            raise NotFoundError()
        return subscriber

    def list(
        self,
        skip: int,
        limit: int,
        search: str | None,
        station_id: uuid.UUID | None,
        scoped_ids: list[uuid.UUID] | None,
    ) -> tuple[Sequence[Subscriber], int]:
        query = self.db.query(Subscriber)
        if station_id is not None:
            query = query.filter(Subscriber.station_id == station_id)
        elif scoped_ids is not None:
            if not scoped_ids:
                return [], 0
            query = query.filter(Subscriber.station_id.in_(scoped_ids))
        if search:
            pattern = f"%{search}%"
            query = query.filter(
                or_(
                    Subscriber.subscriber_code.ilike(pattern),
                    Subscriber.full_name.ilike(pattern),
                    Subscriber.primary_mobile.ilike(pattern),
                )
            )
        total = query.count()
        items = query.order_by(Subscriber.subscriber_code).offset(skip).limit(limit).all()
        return items, total

    def create(self, values: dict) -> Subscriber:
        values.setdefault("created_at", datetime.now(tz=timezone.utc))
        subscriber = Subscriber(**values)
        self.db.add(subscriber)
        commit_or_conflict(self.db)
        self.db.refresh(subscriber)
        return subscriber

    def update(self, subscriber: Subscriber, values: dict) -> Subscriber:
        for key, value in values.items():
            setattr(subscriber, key, value)
        commit_or_conflict(self.db)
        self.db.refresh(subscriber)
        return subscriber
