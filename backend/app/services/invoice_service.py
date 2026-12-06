import logging
import secrets
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from app.exceptions.api import ConflictError, NotFoundError
from app.policies.rbac import AuthContext, ensure_station_access, scoped_station_ids
from app.repositories.billing_period_repository import BillingPeriodRepository
from app.repositories.invoice_repository import InvoiceRepository
from app.repositories.reading_repository import ReadingRepository
from app.repositories.meter_repository import MeterRepository
from app.repositories.subscription_repository import SubscriptionRepository
from app.repositories.tariff_repository import TariffRepository
from app.schemas.invoice import InvoiceIssue, InvoiceOut, InvoiceVoid
from app.services.billing_calculator import SlabInput, compute_invoice

DEFAULT_DUE_DAYS = 15
logger = logging.getLogger("pss.invoice")


def _jsonable_slabs(charges) -> list:
    return [
        {
            "slab_order": c.slab_order,
            "from_kwh": str(c.from_kwh),
            "to_kwh": str(c.to_kwh) if c.to_kwh is not None else None,
            "kwh": str(c.kwh),
            "price_per_kwh": str(c.price_per_kwh),
            "amount": str(c.amount),
        }
        for c in charges
    ]


class InvoiceService:
    def __init__(self, db: Session):
        self.repo = InvoiceRepository(db)
        self.meters = MeterRepository(db)
        self.subscriptions = SubscriptionRepository(db)
        self.tariffs = TariffRepository(db)
        self.readings = ReadingRepository(db)
        self.periods = BillingPeriodRepository(db)

    def list(self, skip, limit, station_id, subscription_id, period_id, context: AuthContext):
        if station_id is not None:
            ensure_station_access(context, station_id)
        items, total = self.repo.list(skip, limit, station_id, subscription_id, period_id, scoped_station_ids(context))
        return [InvoiceOut.model_validate(i) for i in items], total

    def get(self, invoice_id: UUID, context: AuthContext) -> InvoiceOut:
        invoice = self.repo.get_or_404(invoice_id)
        ensure_station_access(context, invoice.station_id)
        return InvoiceOut.model_validate(invoice)

    def issue(self, payload: InvoiceIssue, context: AuthContext) -> InvoiceOut:
        subscription = self.subscriptions.get(payload.subscription_id)
        if subscription is None:
            raise NotFoundError()
        ensure_station_access(context, subscription.station_id)
        period = self.periods.get(payload.period_id)
        if period is None or period.station_id != subscription.station_id:
            raise NotFoundError()
        reading = self.readings.get(payload.reading_id)
        if reading is None or reading.station_id != subscription.station_id:
            raise NotFoundError()
        if reading.period_id != period.period_id:
            raise ConflictError()
        # P1-1: القراءة يجب أن تخص عداد الاشتراك نفسه لا أي عداد في المحطة.
        meter = self.meters.get(reading.meter_id)
        if meter is None or meter.subscription_id != subscription.subscription_id:
            raise ConflictError()
        # One invoice per reading: prevents double billing.
        existing = self.repo.find_by_reading(reading.reading_id)
        # invoices.reading_id has a live UNIQUE constraint. A void invoice
        # remains historical and still owns that reading; re-issuing it would
        # pass this check but fail later at INSERT with a database conflict.
        if existing is not None:
            raise ConflictError()
        tariff = self.tariffs.get_or_404(subscription.tariff_id)
        slabs = [
            SlabInput(s.slab_order, Decimal(str(s.from_kwh)),
                      Decimal(str(s.to_kwh)) if s.to_kwh is not None else None,
                      Decimal(str(s.price_per_kwh)))
            for s in self.tariffs.list_slabs(tariff.tariff_id)
        ]
        calc = compute_invoice(
            Decimal(str(reading.consumed_kwh)),
            slabs,
            subscription.phase_type,
            Decimal(str(tariff.fixed_fee_1phase)),
            Decimal(str(tariff.fixed_fee_3phase)),
            Decimal(str(tariff.other_fixed_fees)) if tariff.other_fixed_fees is not None else None,
            payload.extra_fines_or_services,
            payload.previous_balance,
            payload.discount_amount,
        )
        # P1-2: رفض الإصدار إذا لم تغطِّ الشرائح كامل الاستهلاك (تعرفة ناقصة).
        covered = sum((c.kwh for c in calc.slabs), Decimal("0"))
        if covered < Decimal(str(reading.consumed_kwh)):
            raise ConflictError()
        now = datetime.now(tz=timezone.utc)
        due = payload.due_date or (now.date() + timedelta(days=DEFAULT_DUE_DAYS))
        token = secrets.token_hex(4).upper()
        number = f"INV-{period.period_code}-{token}"
        invoice = self.repo.create({
            "station_id": subscription.station_id,
            "invoice_number": number,
            "barcode": number,
            "subscription_id": subscription.subscription_id,
            "tariff_id": tariff.tariff_id,
            "period_id": period.period_id,
            "reading_id": reading.reading_id,
            "issue_date": now,
            "due_date": due,
            "consumed_kwh": calc.consumed_kwh,
            "slabs_breakdown": _jsonable_slabs(calc.slabs),
            "energy_charge": calc.energy_charge,
            "fixed_service_charge": calc.fixed_service_charge,
            "extra_fines_or_services": calc.extra_fines_or_services,
            "previous_balance": calc.previous_balance,
            "discount_amount": calc.discount_amount,
            "total_amount": calc.total_amount,
            "status": "issued",
        })
        self._notify_subscriber(invoice, subscription)
        return InvoiceOut.model_validate(invoice)

    def _notify_subscriber(self, invoice, subscription) -> None:
        """5-E2: إشعار للمشترك إن كان له user_id، وإلا سجل بعدم وجود مستلم. لا يُفشل الإصدار أبدًا."""
        db = getattr(self.repo, "db", None)
        if db is None:
            return
        try:
            from sqlalchemy import text
            from app.services.alert_rules import AlertEngine
            uid = db.execute(text("SELECT user_id FROM subscribers WHERE subscriber_id = :s"),
                             {"s": subscription.subscriber_id}).scalar()
            if uid is None:
                logger.info("invoice %s issued: subscriber has no user account, no notification recipient", invoice.invoice_number)
                return
            engine = AlertEngine(db)
            if engine.notify(uid, invoice.station_id, "صدرت فاتورة جديدة",
                             f"فاتورة {invoice.invoice_number} بإجمالي {invoice.total_amount} ريال", "invoice", invoice.invoice_id):
                db.commit()
        except Exception:
            logger.exception("invoice notification failed (invoice already issued)")
            try:
                db.rollback()
            except Exception:
                pass

    def void(self, invoice_id: UUID, payload: InvoiceVoid, context: AuthContext) -> InvoiceOut:
        invoice = self.repo.get_or_404(invoice_id)
        ensure_station_access(context, invoice.station_id)
        if invoice.status == "void":
            raise ConflictError()
        if invoice.status in ("paid", "partially_paid"):
            raise ConflictError()
        invoice = self.repo.update(invoice, {"status": "void", "void_reason": payload.void_reason})
        return InvoiceOut.model_validate(invoice)
