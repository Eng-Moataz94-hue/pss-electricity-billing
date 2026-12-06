import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.exceptions.api import NotFoundError
from app.models.ops import TicketStatusHistory
from app.repositories.common import commit_or_conflict


class OpsRepository:
    """Generic repository for station-scoped operational tables."""

    def __init__(self, db: Session, model, pk_name: str, order_by: str):
        self.db, self.model, self.pk_name, self.order_by = db, model, pk_name, order_by

    def get(self, item_id: uuid.UUID):
        return self.db.get(self.model, item_id)

    def get_or_404(self, item_id: uuid.UUID):
        item = self.get(item_id)
        if item is None:
            raise NotFoundError()
        return item

    def list(self, skip: int, limit: int, station_id, scoped_ids, filters: dict | None = None):
        query = self.db.query(self.model)
        if station_id is not None:
            query = query.filter(self.model.station_id == station_id)
        elif scoped_ids is not None:
            if not scoped_ids:
                return [], 0
            query = query.filter(self.model.station_id.in_(scoped_ids))
        for key, value in (filters or {}).items():
            if value is not None:
                query = query.filter(getattr(self.model, key) == value)
        total = query.count()
        order = getattr(self.model, self.order_by).desc().nullslast()
        return query.order_by(order).offset(skip).limit(limit).all(), total

    def create(self, values: dict):
        now = datetime.now(tz=timezone.utc)
        for col in ("created_at", "executed_at"):
            if hasattr(self.model, col):
                values.setdefault(col, now)
        item = self.model(**values)
        self.db.add(item)
        commit_or_conflict(self.db)
        self.db.refresh(item)
        return item

    def update(self, item, values: dict):
        for key, value in values.items():
            setattr(item, key, value)
        commit_or_conflict(self.db)
        self.db.refresh(item)
        return item

    def add_history(self, values: dict):
        values.setdefault("changed_at", datetime.now(tz=timezone.utc))
        self.db.add(TicketStatusHistory(**values))
        commit_or_conflict(self.db)
