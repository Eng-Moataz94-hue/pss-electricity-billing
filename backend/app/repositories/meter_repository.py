import uuid
from datetime import datetime, timezone
from collections.abc import Sequence

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.exceptions.api import NotFoundError
from app.models.meter import Meter
from app.repositories.common import commit_or_conflict


class MeterRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, meter_id: uuid.UUID) -> Meter | None:
        return self.db.get(Meter, meter_id)

    def get_or_404(self, meter_id: uuid.UUID) -> Meter:
        meter = self.get(meter_id)
        if meter is None:
            raise NotFoundError()
        return meter

    def list(
        self,
        skip: int,
        limit: int,
        search: str | None,
        station_id: uuid.UUID | None,
        box_id: uuid.UUID | None,
        subscription_id: uuid.UUID | None,
        scoped_ids: list[uuid.UUID] | None,
    ) -> tuple[Sequence[Meter], int]:
        query = self.db.query(Meter)
        if station_id is not None:
            query = query.filter(Meter.station_id == station_id)
        elif scoped_ids is not None:
            if not scoped_ids:
                return [], 0
            query = query.filter(Meter.station_id.in_(scoped_ids))
        if box_id is not None:
            query = query.filter(Meter.box_id == box_id)
        if subscription_id is not None:
            query = query.filter(Meter.subscription_id == subscription_id)
        if search:
            pattern = f"%{search}%"
            query = query.filter(
                or_(
                    Meter.meter_serial.ilike(pattern),
                    Meter.iot_device_name.ilike(pattern),
                )
            )
        total = query.count()
        items = query.order_by(Meter.station_id, Meter.meter_serial).offset(skip).limit(limit).all()
        return items, total

    def create(self, values: dict) -> Meter:
        values.setdefault("installed_at", datetime.now(tz=timezone.utc))
        meter = Meter(**values)
        self.db.add(meter)
        commit_or_conflict(self.db)
        self.db.refresh(meter)
        return meter

    def update(self, meter: Meter, values: dict) -> Meter:
        for key, value in values.items():
            setattr(meter, key, value)
        commit_or_conflict(self.db)
        self.db.refresh(meter)
        return meter
