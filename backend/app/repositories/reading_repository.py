import uuid
from collections.abc import Sequence

from sqlalchemy.orm import Session

from app.exceptions.api import NotFoundError
from app.models.meter_reading import MeterReading
from app.repositories.common import commit_or_conflict


class ReadingRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, reading_id: uuid.UUID) -> MeterReading | None:
        return self.db.get(MeterReading, reading_id)

    def get_or_404(self, reading_id: uuid.UUID) -> MeterReading:
        reading = self.get(reading_id)
        if reading is None:
            raise NotFoundError()
        return reading

    def last_for_meter(self, meter_id: uuid.UUID) -> MeterReading | None:
        return (
            self.db.query(MeterReading)
            .filter(MeterReading.meter_id == meter_id)
            .order_by(MeterReading.recorded_at.desc().nullslast())
            .first()
        )

    def latest_for_meter_period(self, meter_id: uuid.UUID, period_id: uuid.UUID) -> MeterReading | None:
        """آخر قراءة للعداد داخل فترة فوترة معينة (للاصدار الجماعي M3)."""
        return (
            self.db.query(MeterReading)
            .filter(MeterReading.meter_id == meter_id, MeterReading.period_id == period_id)
            .order_by(MeterReading.recorded_at.desc().nullslast())
            .first()
        )

    def list(
        self,
        skip: int,
        limit: int,
        meter_id: uuid.UUID | None,
        station_id: uuid.UUID | None,
        scoped_ids: list[uuid.UUID] | None,
    ) -> tuple[Sequence[MeterReading], int]:
        query = self.db.query(MeterReading)
        if meter_id is not None:
            query = query.filter(MeterReading.meter_id == meter_id)
        if station_id is not None:
            query = query.filter(MeterReading.station_id == station_id)
        elif scoped_ids is not None:
            if not scoped_ids:
                return [], 0
            query = query.filter(MeterReading.station_id.in_(scoped_ids))
        total = query.count()
        items = query.order_by(MeterReading.recorded_at.desc().nullslast()).offset(skip).limit(limit).all()
        return items, total

    def create(self, values: dict) -> MeterReading:
        reading = MeterReading(**values)
        self.db.add(reading)
        commit_or_conflict(self.db)
        self.db.refresh(reading)
        return reading
