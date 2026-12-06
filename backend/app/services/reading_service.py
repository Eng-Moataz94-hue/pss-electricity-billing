from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from app.exceptions.api import ConflictError, NotFoundError
from app.policies.rbac import AuthContext, ensure_station_access, scoped_station_ids
from app.repositories.billing_period_repository import BillingPeriodRepository
from app.repositories.meter_repository import MeterRepository
from app.repositories.reading_repository import ReadingRepository
from app.schemas.reading import ManualReadingCreate, ReadingOut

FUTURE_TOLERANCE_SECONDS = 300


class ReadingService:
    def __init__(self, db: Session):
        self.repo = ReadingRepository(db)
        self.meters = MeterRepository(db)
        self.periods = BillingPeriodRepository(db)

    def list(
        self,
        skip: int,
        limit: int,
        meter_id: UUID | None,
        station_id: UUID | None,
        context: AuthContext,
    ) -> tuple[list[ReadingOut], int]:
        if station_id is not None:
            ensure_station_access(context, station_id)
        if meter_id is not None:
            meter = self.meters.get(meter_id)
            if meter is None:
                raise NotFoundError()
            ensure_station_access(context, meter.station_id)
        items, total = self.repo.list(skip, limit, meter_id, station_id, scoped_station_ids(context))
        return [ReadingOut.model_validate(item) for item in items], total

    def get(self, reading_id: UUID, context: AuthContext) -> ReadingOut:
        reading = self.repo.get_or_404(reading_id)
        ensure_station_access(context, reading.station_id)
        return ReadingOut.model_validate(reading)

    def manual_entry(self, payload: ManualReadingCreate, context: AuthContext) -> ReadingOut:
        meter = self.meters.get(payload.meter_id)
        if meter is None:
            raise NotFoundError()
        ensure_station_access(context, meter.station_id)

        recorded_at = payload.recorded_at or datetime.now(tz=timezone.utc)
        if recorded_at.tzinfo is None:
            recorded_at = recorded_at.replace(tzinfo=timezone.utc)
        if (recorded_at - datetime.now(tz=timezone.utc)).total_seconds() > FUTURE_TOLERANCE_SECONDS:
            raise ConflictError()

        period = self.periods.current_for(meter.station_id, recorded_at.date())
        if period is None:
            raise ConflictError()

        last = self.repo.last_for_meter(meter.meter_id)
        if last is not None:
            previous = last.current_reading_kwh
        elif meter.initial_reading_kwh is not None:
            previous = meter.initial_reading_kwh
        else:
            previous = Decimal("0")

        is_exceptional = payload.current_reading_kwh < previous
        if is_exceptional:
            consumed = Decimal("0")
        else:
            consumed = (payload.current_reading_kwh - previous) * meter.ct_ratio

        reading = self.repo.create({
            "station_id": meter.station_id,
            "meter_id": meter.meter_id,
            "period_id": period.period_id,
            "entered_by_user_id": context.user.user_id,
            "previous_reading_kwh": previous,
            "current_reading_kwh": payload.current_reading_kwh,
            "ct_ratio_applied": meter.ct_ratio,
            "consumed_kwh": consumed,
            "reading_source": "manual",
            "is_blind_mode": payload.is_blind_mode,
            "is_exceptional": is_exceptional,
            "exception_reason": "reading_below_previous" if is_exceptional else None,
            "meter_image_url": payload.meter_image_url,
            "gps_lat": payload.gps_lat,
            "gps_lng": payload.gps_lng,
            "recorded_at": recorded_at,
        })
        return ReadingOut.model_validate(reading)
