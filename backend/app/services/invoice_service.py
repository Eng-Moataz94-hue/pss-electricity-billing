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
from app.schemas.invoice import InvoiceBatchIssue, InvoiceBatchResult, InvoiceBatchSkip, InvoiceIssue, InvoiceOut, InvoiceVoid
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

    @staticmethod
    def _derived_status(invoice) -> str:
        """المتأخر يُشتق عند القراءة فقط (M4): issued و due_date < اليوم → overdue.

        لا DDL ولا مجدول ولا تحديث للقاعدة — الحفظ يبقى issued كما هو،
        والاشتقاق يظهر في القوائم والتفاصيل واستجابات الإصدار/الإلغاء.
        """
        status = invoice.status
        due = getattr(invoice, "due_date", None)
        if status == "issued" and due is not None and due < date.today():
            return "overdue"
        return status

    def _out(self, invoice) -> InvoiceOut:
        out = InvoiceOut.model_validate(invoice)
        out.status = self._derived_status(invoice)
        return out

    def list(self, skip, limit, station_id, subscription_id, period_id, context: AuthContext):
        if station_id is not None:
            ensure_station_access(context, station_id)
        items, total = self.repo.list(skip, limit, station_id, subscription_id, period_id, scoped_station_ids(context))
        return [self._out(i) for i in items], total

    def get(self, invoice_id: UUID, context: AuthContext) -> InvoiceOut:
        invoice = self.repo.get_or_404(invoice_id)
        ensure_station_access(context, invoice.station_id)
        return self._out(invoice)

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
        return self._out(invoice)

    def issue_batch(self, payload: InvoiceBatchIssue, context: AuthContext) -> InvoiceBatchResult:
        """إصدار جماعي لفترة (M3): فاتورة واحدة لكل اشتراك مربوط لديه قراءة فيها.

        - يستعيد نفس منطق الإصدار لكل قراءة عبر self.issue (بما فيها كل الحواجز).
        - idempotent: الاشتراك الذي صدرت فوترته لهذه القراءة يُتخطى بدل الفشل.
        - station_id اختياري مع ensure_station_access؛ النتيجة: عدد + تخطي + أخطاء.
        """
        period = self.periods.get(payload.period_id)
        if period is None:
            raise NotFoundError()
        station_id = payload.station_id or period.station_id
        ensure_station_access(context, station_id)
        if period.station_id != station_id:
            raise NotFoundError()

        issued_count = 0
        skipped: list[InvoiceBatchSkip] = []
        errors: list[InvoiceBatchSkip] = []

        def _subscriber_of(subscription) -> UUID | None:
            return getattr(subscription, "subscriber_id", None)

        # عدادات المحطة المرتبطة باشتراك — مسطحة من صفحات المستودع (200/صفحة).
        meters: list = []
        skip = 0
        while True:
            page, _ = self.meters.list(skip, 200, None, station_id, None, None,
                                       scoped_station_ids(context))
            meters.extend(page)
            if len(page) < 200:
                break
            skip += 200

        seen_subscriptions: set[UUID] = set()
        for meter in meters:
            subscription_id = getattr(meter, "subscription_id", None)
            if subscription_id is None or subscription_id in seen_subscriptions:
                continue
            seen_subscriptions.add(subscription_id)
            subscription = self.subscriptions.get(subscription_id)
            if subscription is None:
                continue
            subscriber_id = _subscriber_of(subscription)
            reading = self.readings.latest_for_meter_period(meter.meter_id, period.period_id)
            if reading is None:
                skipped.append(InvoiceBatchSkip(subscriber_id=subscriber_id,
                                                reason="no_reading_in_period"))
                continue
            if self.repo.find_by_reading(reading.reading_id) is not None:
                skipped.append(InvoiceBatchSkip(subscriber_id=subscriber_id,
                                                reason="already_invoiced"))
                continue
            try:
                self.issue(InvoiceIssue(
                    subscription_id=subscription.subscription_id,
                    period_id=period.period_id,
                    reading_id=reading.reading_id,
                ), context)
                issued_count += 1
            except Exception as exc:  # فشل بند لا يوقف الدفعة
                reason = getattr(exc, "message", None) or str(exc) or exc.__class__.__name__
                errors.append(InvoiceBatchSkip(subscriber_id=subscriber_id, reason=reason))

        return InvoiceBatchResult(issued_count=issued_count, skipped=skipped, errors=errors)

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
        return self._out(invoice)
