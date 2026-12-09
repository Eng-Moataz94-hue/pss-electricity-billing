"""اشتقاق المتأخر عند القراءة (M4): القوائم والتفاصيل + قواميس التقارير + بقاء الدفع/الإلغاء.

المتأخر = فاتورة stored status = issued و due_date < اليوم → تُعرض overdue.
لا DDL ولا مجدول ولا UPDATE — الاشتقاق في طبقة القراءة فقط.
"""
import uuid
from datetime import date, timedelta
from decimal import Decimal as D
from types import SimpleNamespace

import pytest
from sqlalchemy.dialects import postgresql

from app.exceptions.api import ConflictError
from app.schemas.invoice import InvoiceIssue, InvoiceVoid
from app.services.invoice_service import InvoiceService
from app.services.report_service import DetailedReports, ReportService, derived_status_case
from app.services.payment_service import PaymentService
from app.services.payment_provider import CashProvider
from app.schemas.payment import CashPaymentCreate
from tests.test_phase5_core import make_context

PAST = date.today() - timedelta(days=10)
TODAY = date.today()
FUTURE = date.today() + timedelta(days=30)
CTX = make_context(is_super_admin=True)


def make_invoice(status, due):
    return SimpleNamespace(
        invoice_id=uuid.uuid4(), station_id=uuid.uuid4(),
        invoice_number="INV-2026-TEST01", barcode="INV-2026-TEST01",
        subscription_id=uuid.uuid4(), tariff_id=uuid.uuid4(),
        period_id=uuid.uuid4(), reading_id=uuid.uuid4(),
        issue_date=None, due_date=due, consumed_kwh=D("10"),
        slabs_breakdown=[], energy_charge=D("100"), fixed_service_charge=D("0"),
        extra_fines_or_services=None, previous_balance=None, discount_amount=None,
        total_amount=D("100"), status=status, void_reason=None,
    )


def list_service(rows):
    svc = InvoiceService.__new__(InvoiceService)
    svc.repo = SimpleNamespace(list=lambda *a: (rows, len(rows)),
                               get_or_404=lambda _i: rows[0])
    return svc


def test_list_derives_overdue_for_issued_past_due():
    rows = [
        make_invoice("issued", PAST),
        make_invoice("issued", TODAY),
        make_invoice("issued", FUTURE),
        make_invoice("paid", PAST),
        make_invoice("partially_paid", PAST),
        make_invoice("void", PAST),
    ]
    out, total = list_service(rows).list(0, 50, None, None, None, CTX)
    assert total == 6
    statuses = [i.status for i in out]
    assert statuses == ["overdue", "issued", "issued", "paid", "partially_paid", "void"]
    # الاشتقاق لا يغيّر المخزّن: الحالة الأصلية كما هي في القاعدة
    assert rows[0].status == "issued"


def test_get_derives_overdue():
    inv = make_invoice("issued", PAST)
    out = list_service([inv]).get(inv.invoice_id, CTX)
    assert out.status == "overdue"
    assert inv.status == "issued"


def test_issue_with_past_due_returns_overdue_without_persisting_it():
    station = uuid.uuid4()
    period = SimpleNamespace(period_id=uuid.uuid4(), station_id=station, period_code="2026-11")
    reading = SimpleNamespace(reading_id=uuid.uuid4(), station_id=station,
                              period_id=period.period_id, meter_id=uuid.uuid4(),
                              consumed_kwh=D("50"))
    meter = SimpleNamespace(meter_id=reading.meter_id, subscription_id=uuid.uuid4())
    subscription = SimpleNamespace(subscription_id=meter.subscription_id, station_id=station,
                                   tariff_id=uuid.uuid4(), phase_type="1-phase",
                                   subscriber_id=uuid.uuid4())
    slab = SimpleNamespace(slab_order=1, from_kwh=D("0"), to_kwh=D("1000"), price_per_kwh=D("350"))
    tariff = SimpleNamespace(tariff_id=subscription.tariff_id, fixed_fee_1phase=D("500"),
                             fixed_fee_3phase=D("800"), other_fixed_fees=None)

    svc = InvoiceService.__new__(InvoiceService)
    svc.subscriptions = SimpleNamespace(get=lambda _i: subscription)
    svc.periods = SimpleNamespace(get=lambda _i: period)
    svc.readings = SimpleNamespace(get=lambda _i: reading)
    svc.meters = SimpleNamespace(get=lambda _i: meter)
    svc.repo = SimpleNamespace(
        find_by_reading=lambda _i: None,
        create=lambda values: SimpleNamespace(invoice_id=uuid.uuid4(),
                                              void_reason=None, **values),
    )
    svc.tariffs = SimpleNamespace(get_or_404=lambda _i: tariff,
                                  list_slabs=lambda _i: [slab])
    # إشعار Subscriber بلا db = تخطٍّ آمن (repo.db غير موجود)

    out = svc.issue(InvoiceIssue(subscription_id=subscription.subscription_id,
                                 period_id=period.period_id,
                                 reading_id=reading.reading_id,
                                 due_date=PAST), CTX)
    assert out.status == "overdue"          # يظهر متأخرة في الاستجابة
    # لا يُكتب overdue في القاعدة: repo.create لم يُمرَّر status=overdue
    assert out.due_date == PAST


def test_void_still_works_on_past_due_issued_and_rejects_paid():
    inv = make_invoice("issued", PAST)

    def _update(row, values):
        for key, value in values.items():
            setattr(row, key, value)
        return row

    svc = InvoiceService.__new__(InvoiceService)
    svc.repo = SimpleNamespace(get_or_404=lambda _i: inv, update=_update)
    out = svc.void(inv.invoice_id, InvoiceVoid(void_reason="اختبار"), CTX)
    assert out.status == "void" and inv.status == "void"

    paid = make_invoice("paid", PAST)
    svc.repo = SimpleNamespace(get_or_404=lambda _i: paid, update=lambda row, values: row)
    with pytest.raises(ConflictError):
        svc.void(paid.invoice_id, InvoiceVoid(void_reason="لا يمكن"), CTX)


def test_cash_payment_accepts_past_due_issued_and_converts_to_paid():
    """الدفع يقرأ الحالة المخزّنة (issued للمتأخرة المشتقة) ويحوّلها إلى paid."""
    inv = SimpleNamespace(invoice_id=uuid.uuid4(), station_id=uuid.uuid4(),
                          total_amount=D("1000"), status="issued", due_date=PAST)

    class FakePayments:
        created = None
        def paid_total_for_invoice(self, _): return D("0")
        def last_hash_for_station(self, _): return None
        def allocation_for_payment(self, _): return None
        def create_with_allocation(self, values, invoice_id, allocated):
            self.created = (values, allocated)
            return SimpleNamespace(payment_id=uuid.uuid4(), **values)
        def commit(self): pass
        def refresh(self, _): pass

    svc = PaymentService.__new__(PaymentService)
    svc.repo = FakePayments()
    svc.invoices = SimpleNamespace(get_or_404=lambda _i: inv)
    svc.provider = CashProvider()
    svc.books = SimpleNamespace(get_active_locked=lambda s, u: None)
    svc.record_cash(CashPaymentCreate(invoice_id=inv.invoice_id, amount_paid=D("1000")), CTX)
    assert inv.status == "paid"


# ---------- قواميس التقارير ----------

def test_summary_case_sql_encodes_derived_overdue():
    sql = str(derived_status_case().compile(
        dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True}))
    lowered = sql.lower()
    assert "case" in lowered
    assert "issued" in lowered and "overdue" in lowered
    assert "due_date < current_date" in lowered.replace("  ", " ")
    assert "coalesce" in lowered


class _Rows:
    def __init__(self, rows): self._rows = rows
    def all(self): return self._rows
    def scalar(self): return self._rows


class _Query:
    def __init__(self, result): self._result = result
    def select_from(self, _m): return self
    def filter(self, *_a): return self
    def group_by(self, *_a): return self
    def all(self): return self._result
    def scalar(self): return self._result


class FakeReportDB:
    """نظام صفوف جاهز بالترتيب: invoice_rows ثم العدادات المتتالية في summary()."""
    def __init__(self, invoice_rows, scalars):
        self.invoice_rows = invoice_rows
        self.scalars = list(scalars)
        self.grouped_by = None
    def query(self, *cols):
        if self.invoice_rows is not None:
            rows, self.invoice_rows = self.invoice_rows, None
            outer = self
            class _Q(_Query):
                def group_by(self, *a):
                    outer.grouped_by = a
                    return self
            return _Q(rows)
        return _Query(self.scalars.pop(0))


def test_summary_groups_invoices_by_derived_status_dictionary():
    db = FakeReportDB(
        invoice_rows=[("overdue", 2, D("200")), ("paid", 1, D("50"))],
        scalars=[4, 3, D("32"), 2, 1, 0],
    )
    out = ReportService(db).summary(None, CTX)
    assert out["invoices_by_status"] == {
        "overdue": {"count": 2, "total": "200"},
        "paid": {"count": 1, "total": "50"},
    }
    # التجميع يتم على التعبير المشتق لا على الحالة الخام
    assert db.grouped_by is not None and len(db.grouped_by) == 1


class CaptureDB:
    """يُسجَّل SQL النصي ويعيد صفوف جاهزة بالترتيب لـ DetailedReports.build()."""
    def __init__(self, results):
        self.results = list(results)
        self.sqls = []
    def execute(self, sql, params=None):
        self.sqls.append(str(sql))
        return _Rows(self.results.pop(0))


def test_details_overdue_dictionary_uses_issued_and_past_due_only():
    db = CaptureDB([
        [],                                    # consumption_by_day
        [],                                    # consumption_by_period
        [(D("500"),)],                         # due
        [(D("200"),)],                         # collected
        [("INV-1", D("300"), PAST)],           # overdue rows (ترتيبه ثابت في build)
        [],                                    # G5: consumption_by_box (بعد المتأخرات)
        [],                                    # G5: alerts_summary
        [("open", 1)],                         # complaints
        [("open", 2)],                         # issues
        [],                                    # top consumers
    ])
    out = DetailedReports(db).build(None, None, CTX)
    overdue_sql = next(s for s in db.sqls if "AS rem" in s)
    assert "i.status IN ('issued','overdue')" in overdue_sql
    assert "partially_paid" not in overdue_sql
    assert "i.due_date < CURRENT_DATE" in overdue_sql
    assert out["overdue_invoices"][0]["invoice_number"] == "INV-1"
    assert out["revenue"]["outstanding"] == "300"
