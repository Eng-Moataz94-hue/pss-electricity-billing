from uuid import UUID

from sqlalchemy.orm import Session

from app.exceptions.api import ConflictError, NotFoundError
from app.policies.rbac import AuthContext, ensure_station_access, scoped_station_ids
from app.repositories.distribution_box_repository import DistributionBoxRepository
from app.repositories.meter_repository import MeterRepository
from app.repositories.reading_repository import ReadingRepository
from app.repositories.station_repository import StationRepository
from app.repositories.subscription_repository import SubscriptionRepository
from app.schemas.meter import MeterCreate, MeterOut, MeterUpdate
from app.schemas.reading import MeterDetailOut, ReadingOut


class MeterService:
    def __init__(self, db: Session):
        self.repo = MeterRepository(db)
        self.stations = StationRepository(db)
        self.boxes = DistributionBoxRepository(db)
        self.subscriptions = SubscriptionRepository(db)
        self.readings = ReadingRepository(db)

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

    def detail(self, meter_id: UUID, context: AuthContext) -> MeterDetailOut:
        """G3: تفاصيل العداد من المخزَّن فقط (قراءة، بلا DDL ولا استنتاج).

        نُعيد آخر قراءة كما هي في القاعدة (بما فيها voltage_ua/current_ia/power_factor
        أو None)، ونسمّي الحقول الفارغة صراحةً لتُعرض «غير متوفر» بدل اختلاق قيم.
        لا أطوار B/C ولا phase_loss: المخطط يخزّن طورًا واحدًا فقط.
        """
        meter = self.repo.get_or_404(meter_id)
        ensure_station_access(context, meter.station_id)
        last = self.readings.last_for_meter(meter.meter_id)
        missing = [
            name for name, value in (
                ("last_seen_at", meter.last_seen_at),
                ("rssi", meter.rssi),
                ("relay_status", meter.relay_status),
                ("installed_at", meter.installed_at),
                ("initial_reading_kwh", meter.initial_reading_kwh),
            ) if value is None
        ]
        if last is None:
            missing.extend(["voltage_ua", "current_ia", "power_factor", "recorded_at"])
        else:
            for name in ("voltage_ua", "current_ia", "power_factor", "recorded_at"):
                if getattr(last, name, None) is None:
                    missing.append(name)
        return MeterDetailOut(
            meter=MeterOut.model_validate(meter),
            last_reading=ReadingOut.model_validate(last) if last is not None else None,
            has_readings=last is not None,
            stored_fields_missing=missing,
        )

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
