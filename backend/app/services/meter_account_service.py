"""G4: حسابات العدادات — قراءة فقط، بلا DDL ولا كتابة.

لكل اشتراك في نطاق المستخدم نحسب:
- الاستهلاك غير المفوتر: مجموع consumed_kwh لقراءات العدادات المرتبطة بالاشتراك
  التي لم تصدر لها فاتورة بعد (لا فاتورة بنفس reading_id، والفواتير الملغاة لا تحجب).
- القيمة التقديرية: بإعادة استعمال محرك الشرائح الموجود compute_invoice نفسه،
  لا إعادة تنفيذ للاحتساب المالي (مصدر واحد للحقيقة).
- المتأخرات: المتبقي على الفواتير غير الملغاة المستحقة قبل اليوم.
- المسدد: مجموع المخصصات على غير الملغاة.
- المطلوب: إجمالي الفواتير غير الملغاة ناقص المسدد (لا يقل عن صفر).

كل المبالغ Decimal وتُعاد نصوصًا. لا تُنشأ فواتير هنا — الإصدار يبقى للمسار
الموجود POST /api/v1/invoices/issue بصلاحية invoices.issue.
"""
from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.invoice import Invoice
from app.models.meter import Meter
from app.models.meter_reading import MeterReading
from app.models.payment import PaymentAllocation
from app.models.subscriber import Subscriber
from app.models.subscription import Subscription
from app.models.tariff import Tariff
from app.policies.rbac import AuthContext, ensure_station_access, scoped_station_ids
from app.schemas.reading import MeterAccountOut
from app.services.billing_calculator import SlabInput, compute_invoice

ZERO = Decimal("0")
PAGE_SIZE = 200


def _money(value) -> Decimal:
    return Decimal(str(value)) if value is not None else ZERO


class MeterAccountService:
    def __init__(self, db: Session):
        self.db = db

    # --- استعلامات مساعدة محدودة النطاق -------------------------------------------------

    def _subscriptions(self, station_id, scoped) -> list[Subscription]:
        query = self.db.query(Subscription)
        if station_id is not None:
            query = query.filter(Subscription.station_id == station_id)
        elif scoped is not None:
            if not scoped:
                return []
            query = query.filter(Subscription.station_id.in_(scoped))
        return query.order_by(Subscription.station_id, Subscription.route_sequence).all()

    def _meters_by_subscription(self, subscription_ids: list[UUID]) -> dict[UUID, Meter]:
        if not subscription_ids:
            return {}
        rows = (
            self.db.query(Meter)
            .filter(Meter.subscription_id.in_(subscription_ids))
            .order_by(Meter.meter_serial)
            .all()
        )
        return {meter.subscription_id: meter for meter in rows}

    def _invoices_by_subscription(self, subscription_ids: list[UUID]) -> dict[UUID, list[Invoice]]:
        grouped: dict[UUID, list[Invoice]] = {}
        if not subscription_ids:
            return grouped
        rows = (
            self.db.query(Invoice)
            .filter(Invoice.subscription_id.in_(subscription_ids))
            .order_by(Invoice.issue_date.desc().nullslast())
            .all()
        )
        for invoice in rows:
            grouped.setdefault(invoice.subscription_id, []).append(invoice)
        return grouped

    def _unbilled_readings(self, meter_ids: list[UUID], invoiced_reading_ids: set[UUID]):
        """قراءات العدادات التي لا تملك فاتورة صادرة (الملغاة لا تحجب)."""
        if not meter_ids:
            return []
        query = self.db.query(MeterReading).filter(MeterReading.meter_id.in_(meter_ids))
        if invoiced_reading_ids:
            query = query.filter(~MeterReading.reading_id.in_(invoiced_reading_ids))
        return query.order_by(MeterReading.recorded_at.desc().nullslast()).all()

    def _slabs(self, tariff: Tariff | None) -> list[SlabInput]:
        if tariff is None:
            return []
        rows = tariff_slabs_of(self.db, tariff.tariff_id)
        return [
            SlabInput(s.slab_order, Decimal(str(s.from_kwh)),
                      Decimal(str(s.to_kwh)) if s.to_kwh is not None else None,
                      Decimal(str(s.price_per_kwh)))
            for s in rows
        ]

    # --- البناء -------------------------------------------------------------------------

    def build(self, station_id: UUID | None, context: AuthContext,
              account_number: str | None = None, only_unbilled: bool = False) -> list[MeterAccountOut]:
        if station_id is not None:
            ensure_station_access(context, station_id)
        scoped = scoped_station_ids(context)

        subscriptions = self._subscriptions(station_id, scoped)
        if account_number:
            needle = account_number.strip().lower()
            subscriptions = [s for s in subscriptions if needle in (s.account_number or "").lower()]
        if not subscriptions:
            return []

        subscription_ids = [s.subscription_id for s in subscriptions]
        meters = self._meters_by_subscription(subscription_ids)
        invoices = self._invoices_by_subscription(subscription_ids)

        invoiced_reading_ids: set[UUID] = set()
        for items in invoices.values():
            for invoice in items:
                if invoice.reading_id is not None:
                    invoiced_reading_ids.add(invoice.reading_id)

        meter_ids = [m.meter_id for m in meters.values()]
        unbilled = self._unbilled_readings(meter_ids, invoiced_reading_ids)
        unbilled_by_meter: dict[UUID, list[MeterReading]] = {}
        for reading in unbilled:
            unbilled_by_meter.setdefault(reading.meter_id, []).append(reading)

        payments = self._paid_by_invoice([i.invoice_id for items in invoices.values() for i in items])
        subscribers = self._subscribers([s.subscriber_id for s in subscriptions])
        tariffs = self._tariffs([s.tariff_id for s in subscriptions])

        today = date.today()
        result: list[MeterAccountOut] = []
        for subscription in subscriptions:
            meter = meters.get(subscription.subscription_id)
            readings = unbilled_by_meter.get(meter.meter_id, []) if meter is not None else []
            consumed = sum((_money(r.consumed_kwh) for r in readings), ZERO)
            reading_ids = {r.reading_id for r in readings}

            tariff = tariffs.get(subscription.tariff_id)
            estimated, breakdown, reason = self._estimate(consumed, subscription, tariff)

            subscription_invoices = invoices.get(subscription.subscription_id, [])
            live_invoices = [i for i in subscription_invoices if i.status != "void"]
            arrears = sum(
                (_money(i.total_amount) - payments.get(i.invoice_id, ZERO)
                 for i in live_invoices
                 if i.due_date is not None and i.due_date < today and i.status in ("issued", "overdue", "partially_paid")),
                ZERO,
            )
            paid = sum((payments.get(i.invoice_id, ZERO) for i in live_invoices), ZERO)
            due = max(sum((_money(i.total_amount) for i in live_invoices), ZERO) - paid, ZERO)

            # الفاتورة القائمة إن وُجدت لآخر قراءة غير مفوترة (عادةً لا توجد — تُصدر من الزر).
            linked_invoice = next(
                (i for i in subscription_invoices if i.reading_id in reading_ids), None
            )
            if only_unbilled and consumed <= 0:
                continue

            subscriber = subscribers.get(subscription.subscriber_id)
            result.append(MeterAccountOut(
                subscription_id=subscription.subscription_id,
                subscriber_id=subscription.subscriber_id,
                station_id=subscription.station_id,
                account_number=subscription.account_number,
                subscriber_code=getattr(subscriber, "subscriber_code", None),
                subscriber_name=getattr(subscriber, "full_name", None),
                meter_id=meter.meter_id if meter is not None else None,
                meter_serial=meter.meter_serial if meter is not None else None,
                tariff_id=subscription.tariff_id,
                tariff_name=getattr(tariff, "tariff_name", None),
                reading_id=readings[0].reading_id if readings else None,
                period_id=readings[0].period_id if readings else None,
                period_code=None,
                consumed_kwh=consumed,
                unbilled_kwh=consumed,
                estimated_amount=estimated,
                estimated_breakdown=breakdown,
                arrears=_money(arrears),
                paid=paid,
                due=due,
                estimation_unavailable_reason=reason,
                invoice_id=linked_invoice.invoice_id if linked_invoice is not None else None,
                invoice_number=linked_invoice.invoice_number if linked_invoice is not None else None,
            ))
        return result

    def _estimate(self, consumed: Decimal, subscription: Subscription, tariff: Tariff | None):
        if tariff is None:
            return None, [], "tariff_missing"
        if consumed <= 0:
            return ZERO, [], None
        slabs = self._slabs(tariff)
        if not slabs:
            return None, [], "tariff_has_no_slabs"
        calc = compute_invoice(
            consumed,
            slabs,
            subscription.phase_type,
            Decimal(str(tariff.fixed_fee_1phase)),
            Decimal(str(tariff.fixed_fee_3phase)),
            Decimal(str(tariff.other_fixed_fees)) if tariff.other_fixed_fees is not None else None,
        )
        breakdown = [
            {
                "slab_order": c.slab_order,
                "from_kwh": str(c.from_kwh),
                "to_kwh": str(c.to_kwh) if c.to_kwh is not None else None,
                "kwh": str(c.kwh),
                "price_per_kwh": str(c.price_per_kwh),
                "amount": str(c.amount),
            }
            for c in calc.slabs
        ]
        return calc.total_amount, breakdown, None

    def _paid_by_invoice(self, invoice_ids: list[UUID]) -> dict[UUID, Decimal]:
        if not invoice_ids:
            return {}
        rows = (
            self.db.query(PaymentAllocation.invoice_id, PaymentAllocation.allocated_amount)
            .filter(PaymentAllocation.invoice_id.in_(invoice_ids))
            .all()
        )
        paid: dict[UUID, Decimal] = {}
        for invoice_id, amount in rows:
            paid[invoice_id] = paid.get(invoice_id, ZERO) + _money(amount)
        return paid

    def _subscribers(self, subscriber_ids: list[UUID]) -> dict[UUID, Subscriber]:
        if not subscriber_ids:
            return {}
        return {s.subscriber_id: s for s in self.db.query(Subscriber)
                .filter(Subscriber.subscriber_id.in_(subscriber_ids)).all()}

    def _tariffs(self, tariff_ids: list[UUID]) -> dict[UUID, Tariff]:
        if not tariff_ids:
            return {}
        return {t.tariff_id: t for t in self.db.query(Tariff).filter(Tariff.tariff_id.in_(tariff_ids)).all()}


def tariff_slabs_of(db: Session, tariff_id: UUID):
    from app.models.tariff import TariffSlab
    return (db.query(TariffSlab).filter(TariffSlab.tariff_id == tariff_id)
            .order_by(TariffSlab.slab_order).all())
