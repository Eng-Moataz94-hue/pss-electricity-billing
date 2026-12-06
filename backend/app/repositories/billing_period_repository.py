import uuid
from collections.abc import Sequence
from datetime import date

from sqlalchemy.orm import Session

from app.exceptions.api import NotFoundError
from app.models.billing_period import BillingPeriod
from app.repositories.common import commit_or_conflict


class BillingPeriodRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, period_id: uuid.UUID) -> BillingPeriod | None:
        return self.db.get(BillingPeriod, period_id)

    def get_or_404(self, period_id: uuid.UUID) -> BillingPeriod:
        period = self.get(period_id)
        if period is None:
            raise NotFoundError()
        return period

    def current_for(self, station_id: uuid.UUID, day: date) -> BillingPeriod | None:
        return (
            self.db.query(BillingPeriod)
            .filter(
                BillingPeriod.station_id == station_id,
                BillingPeriod.start_date <= day,
                BillingPeriod.end_date >= day,
            )
            .filter((BillingPeriod.status.is_(None)) | (BillingPeriod.status != "closed"))
            .order_by(BillingPeriod.start_date.desc())
            .first()
        )

    def list(
        self,
        skip: int,
        limit: int,
        station_id: uuid.UUID | None,
        scoped_ids: list[uuid.UUID] | None,
    ) -> tuple[Sequence[BillingPeriod], int]:
        query = self.db.query(BillingPeriod)
        if station_id is not None:
            query = query.filter(BillingPeriod.station_id == station_id)
        elif scoped_ids is not None:
            if not scoped_ids:
                return [], 0
            query = query.filter(BillingPeriod.station_id.in_(scoped_ids))
        total = query.count()
        items = (
            query.order_by(BillingPeriod.station_id, BillingPeriod.start_date.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )
        return items, total

    def create(self, values: dict) -> BillingPeriod:
        period = BillingPeriod(**values)
        self.db.add(period)
        commit_or_conflict(self.db)
        self.db.refresh(period)
        return period

    def update(self, period: BillingPeriod, values: dict) -> BillingPeriod:
        for key, value in values.items():
            setattr(period, key, value)
        commit_or_conflict(self.db)
        self.db.refresh(period)
        return period
