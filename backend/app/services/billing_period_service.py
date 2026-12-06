from uuid import UUID

from sqlalchemy.orm import Session

from app.exceptions.api import ConflictError, NotFoundError
from app.policies.rbac import AuthContext, ensure_station_access, scoped_station_ids
from app.repositories.billing_period_repository import BillingPeriodRepository
from app.repositories.station_repository import StationRepository
from app.schemas.billing_period import BillingPeriodCreate, BillingPeriodOut, BillingPeriodUpdate


class BillingPeriodService:
    def __init__(self, db: Session):
        self.repo = BillingPeriodRepository(db)
        self.stations = StationRepository(db)

    def list(
        self,
        skip: int,
        limit: int,
        station_id: UUID | None,
        context: AuthContext,
    ) -> tuple[list[BillingPeriodOut], int]:
        if station_id is not None:
            ensure_station_access(context, station_id)
        items, total = self.repo.list(skip, limit, station_id, scoped_station_ids(context))
        return [BillingPeriodOut.model_validate(item) for item in items], total

    def get(self, period_id: UUID, context: AuthContext) -> BillingPeriodOut:
        period = self.repo.get_or_404(period_id)
        ensure_station_access(context, period.station_id)
        return BillingPeriodOut.model_validate(period)

    def create(self, payload: BillingPeriodCreate, context: AuthContext) -> BillingPeriodOut:
        station = self.stations.get(payload.station_id)
        if station is None:
            raise NotFoundError()
        ensure_station_access(context, payload.station_id)
        if payload.end_date <= payload.start_date:
            raise ConflictError()
        values = payload.model_dump()
        values["period_days"] = (payload.end_date - payload.start_date).days
        values["status"] = "open"
        period = self.repo.create(values)
        return BillingPeriodOut.model_validate(period)

    def update(self, period_id: UUID, payload: BillingPeriodUpdate, context: AuthContext) -> BillingPeriodOut:
        period = self.repo.get_or_404(period_id)
        ensure_station_access(context, period.station_id)
        values = payload.model_dump(exclude_unset=True)
        if values.get("status") == "open" and period.status == "closed":
            raise ConflictError()
        if values:
            period = self.repo.update(period, values)
        return BillingPeriodOut.model_validate(period)
