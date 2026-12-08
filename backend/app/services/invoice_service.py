import logging
import secrets
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.exceptions.api import ConflictError, NotFoundError
from app.policies.rbac import AuthContext, ensure_station_access, scoped_station_ids
from app.repositories.billing_period_repository import BillingPeriodRepository
from app.repositories.invoice_repository import InvoiceRepository
from app.repositories.reading_repository import ReadingRepository
from app.repositories.meter_repository import MeterRepository
from app.repositories.subscription_repository import SubscriptionRepository
from app.repositories.tariff_repository import TariffRepository
from app.schemas.invoice import InvoiceBatchIssue, InvoiceBatchResult, InvoiceBatchSkip, InvoiceIssue, InvoiceOut, InvoiceVoid, MeterAccountRow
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

    # ---- G4: حسابات العدادات (قراءة فقط — لا كتابة على القاعدة) ----

    def _q_accounts(self, scoped):
        """اشتراكات فعّال مربوطة بعداد، ضمن نطاق محطات المستخدم (أو كلها للمدير الأعلى)."""
        sql = """
            SELECT m.meter_id, m.meter_serial, m.station_id, s.subscription_id,
                   s.account_number, s.subscriber_id, s.tariff_id, s.phase_type,
                   sb.full_name AS subscriber_name
            FROM meters m
            JOIN subscriptions s ON s.subscription_id = m.subscription_id
            LEFT JOIN subscribers sb ON sb.subscriber_id = s.subscriber_id
            WHERE s.status = 'active'
        """
        params: dict = {}
        if scoped is not None:
            sql += " AND m.station_id = ANY(:scoped)"
            params["scoped"] = list(scoped or [None])
        sql += " ORDER BY s.account_number"
        return [dict(r) for r in self.db.execute(text(sql), params).mappings().all()]

    def _q_last_readings(self, meter_ids):
        """آخر قراءة لكل عداد (مرشح لزر الإصدار إن لم تكن مفوترة)."""
        if not meter_ids:
            return {}
        sql = """
            SELECT DISTINCT ON (r.meter_id) r.meter_id, r.reading_id, r.period_id,
                   r.current_reading_kwh, r.recorded_at
            FROM meter_readings r
            WHERE r.meter_id = ANY(:meter_ids)
            ORDER BY r.meter_id, r.recorded_at DESC NULLS LAST
        """
        rows = self.db.execute(text(sql), {"meter_ids": list(meter_ids)}).mappings().all()
        return {r["meter_id"]: dict(r) for r in rows}

    def _q_last_invoiced(self, sub_ids):
        """آخر قراءة مفوترة لكل اشتراك (قراءة الفاتورة الأحدث)."""
        if not sub_ids:
            return {}
        sql = """
            SELECT DISTINCT ON (i.subscription_id) i.subscription_id,
                   r.current_reading_kwh, r.recorded_at
            FROM invoices i
            JOIN meter_readings r ON r.reading_id = i.reading_id
            WHERE i.subscription_id = ANY(:sub_ids)
            ORDER BY i.subscription_id, i.issue_date DESC NULLS LAST
        """
        rows = self.db.execute(text(sql), {"sub_ids": list(sub_ids)}).mappings().all()
        return {r["subscription_id"]: dict(r) for r in rows}

    def _q_unbilled(self, meter_ids):
        """مجموع استهلاك القراءات التي لا تملك فاتورة بعد (غير المفوتر)."""
        if not meter_ids:
            return {}
        sql = """
            SELECT r.meter_id, COALESCE(SUM(r.consumed_kwh), 0) AS unbilled
            FROM meter_readings r
            WHERE r.meter_id = ANY(:meter_ids)
              AND NOT EXISTS (SELECT 1 FROM invoices i WHERE i.reading_id = r.reading_id)
            GROUP BY r.meter_id
        """
        rows = self.db.execute(text(sql), {"meter_ids": list(meter_ids)}).mappings().all()
        return {r["meter_id"]: r["unbilled"] for r in rows}

    def _q_money(self, sub_ids):
        """أرقام المال لكل اشتراك: المفتوح (issued/overdue/partially_paid) والمسدد على غير الملغاة."""
        if not sub_ids:
            return {}
        sql = """
            SELECT i.subscription_id,
              COALESCE(SUM(CASE WHEN i.status IN ('issued','overdue','partially_paid')
                                THEN i.total_amount ELSE 0 END), 0) AS open_total,
              COALESCE(SUM(CASE WHEN i.status IN ('issued','overdue','partially_paid')
                                THEN (SELECT COALESCE(SUM(pa.allocated_amount), 0)
                                      FROM payment_allocations pa WHERE pa.invoice_id = i.invoice_id)
                                ELSE 0 END), 0) AS open_paid,
              COALESCE(SUM(CASE WHEN i.status <> 'void'
                                THEN (SELECT COALESCE(SUM(pa.allocated_amount), 0)
                                      FROM payment_allocations pa WHERE pa.invoice_id = i.invoice_id)
                                ELSE 0 END), 0) AS paid_nonvoid
            FROM invoices i
            WHERE i.subscription_id = ANY(:sub_ids)
            GROUP BY i.subscription_id
        """
        rows = self.db.execute(text(sql), {"sub_ids": list(sub_ids)}).mappings().all()
        return {r["subscription_id"]: dict(r) for r in rows}

    def _q_invoiced_reading_ids(self, reading_ids):
        if not reading_ids:
            return set()
        sql = "SELECT i.reading_id FROM invoices i WHERE i.reading_id = ANY(:reading_ids)"
        rows = self.db.execute(text(sql), {"reading_ids": list(reading_ids)}).all()
        return {r[0] for r in rows}

    def _estimate_energy(self, tariff_id, phase_type, kwh: Decimal) -> Decimal:
        """قيمة تقديرية للاستهلاك غير المفوتر عبر نفس خدمة الشرائح — لا تُصدر فاتورة."""
        if kwh <= 0:
            return Decimal("0")
        tariff = self.tariffs.get_or_404(tariff_id)
        slabs = [
            SlabInput(s.slab_order, Decimal(str(s.from_kwh)),
                      Decimal(str(s.to_kwh)) if s.to_kwh is not None else None,
                      Decimal(str(s.price_per_kwh)))
            for s in self.tariffs.list_slabs(tariff.tariff_id)
        ]
        calc = compute_invoice(
            Decimal(str(kwh)), slabs, phase_type,
            Decimal(str(tariff.fixed_fee_1phase)),
            Decimal(str(tariff.fixed_fee_3phase)),
            Decimal(str(tariff.other_fixed_fees)) if tariff.other_fixed_fees is not None else None,
        )
        return Decimal(str(calc.energy_charge))

    def meter_accounts(self, context: AuthContext) -> "list[MeterAccountRow]":
        """G4: حسابات العدادات — لكل اشتراك فعّال مربوط بعداد.

        المتأخرات = المتبقي في فواتير issued/overdue/partially_paid؛ المسدد =
        تخصيصات الفواتير غير الملغاة؛ المطلوب = المتأخرات + القيمة التقديرية
        للاستهلاك غير المفوتر. زر الإصدار يستدعي /invoices/issue لنفس القراءة.
        """
        scoped = scoped_station_ids(context)
        accounts = self._q_accounts(scoped)
        if not accounts:
            return []
        meter_ids = [a["meter_id"] for a in accounts]
        sub_ids = [a["subscription_id"] for a in accounts]
        last_readings = self._q_last_readings(meter_ids)
        last_invoiced = self._q_last_invoiced(sub_ids)
        unbilled = self._q_unbilled(meter_ids)
        money = self._q_money(sub_ids)
        candidate_ids = [r["reading_id"] for r in last_readings.values()]
        invoiced_ids = self._q_invoiced_reading_ids(candidate_ids)

        rows: list[MeterAccountRow] = []
        for a in accounts:
            last = last_readings.get(a["meter_id"])
            invoiced = last_invoiced.get(a["subscription_id"])
            m = money.get(a["subscription_id"], {})
            open_total = Decimal(str(m.get("open_total", 0) or 0))
            open_paid = Decimal(str(m.get("open_paid", 0) or 0))
            arrears = open_total - open_paid
            if arrears < 0:
                arrears = Decimal("0")
            kwh = Decimal(str(unbilled.get(a["meter_id"], 0) or 0))
            estimated = self._estimate_energy(a["tariff_id"], a["phase_type"], kwh)
            if last is None:
                issue_reading_id = issue_period_id = None
                issue_reason = "no_reading"
            elif last["reading_id"] in invoiced_ids:
                issue_reading_id = issue_period_id = None
                issue_reason = "already_invoiced"
            else:
                issue_reading_id = last["reading_id"]
                issue_period_id = last["period_id"]
                issue_reason = None
            rows.append(MeterAccountRow(
                subscription_id=a["subscription_id"],
                station_id=a["station_id"],
                account_number=a["account_number"],
                subscriber_id=a["subscriber_id"],
                subscriber_name=a["subscriber_name"],
                meter_id=a["meter_id"],
                meter_serial=a["meter_serial"],
                last_reading_kwh=Decimal(str(last["current_reading_kwh"])) if last else None,
                last_reading_at=last["recorded_at"] if last else None,
                last_invoiced_reading_kwh=Decimal(str(invoiced["current_reading_kwh"])) if invoiced else None,
                last_invoiced_at=invoiced["recorded_at"] if invoiced else None,
                unbilled_kwh=kwh,
                estimated_amount=estimated,
                arrears_amount=arrears,
                paid_amount=Decimal(str(m.get("paid_nonvoid", 0) or 0)),
                total_due_amount=arrears + estimated,
                issue_reading_id=issue_reading_id,
                issue_period_id=issue_period_id,
                issue_reason=issue_reason,
            ))
        return rows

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
