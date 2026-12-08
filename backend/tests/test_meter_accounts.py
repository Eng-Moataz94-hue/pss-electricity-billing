"""G4: حسابات العدادات — بوابة الصلاحية + وحدة لحساب المبالغ وعلم الإصدار.

استعلامات SQL تُستبدل بمخابيب (seams) — لا اتصال بقاعدة حية.
"""
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.api.v1.deps import get_invoice_service
from app.core.database import get_db
from app.main import app
from app.policies.rbac import get_auth_context
from app.schemas.invoice import MeterAccountRow
from app.services.invoice_service import InvoiceService
from tests.test_phase5_core import make_context

STATION = uuid.UUID("11111111-1111-4111-8111-111111111111")
SUB = uuid.UUID("22222222-2222-4222-8222-222222222222")
METER = uuid.UUID("33333333-3333-4333-8333-333333333333")
READING = uuid.UUID("44444444-4444-4444-8444-444444444444")
PERIOD = uuid.UUID("55555555-5555-4555-8555-555555555555")
TARIFF = uuid.UUID("66666666-6666-4666-8666-666666666666")
NOW = datetime(2026, 12, 7, 9, 0, tzinfo=timezone.utc)


def fake_tariffs():
    tariff = SimpleNamespace(tariff_id=TARIFF, fixed_fee_1phase=Decimal("100"),
                             fixed_fee_3phase=Decimal("150"), other_fixed_fees=None)
    slab = SimpleNamespace(slab_order=1, from_kwh=Decimal("0"), to_kwh=None,
                           price_per_kwh=Decimal("50"))
    return SimpleNamespace(get_or_404=lambda tid: tariff,
                           list_slabs=lambda tid: [slab])


def account_row():
    return {
        "meter_id": METER, "meter_serial": "SIM-MTR-0901", "station_id": STATION,
        "subscription_id": SUB, "account_number": "ACC-1", "subscriber_id": None,
        "tariff_id": TARIFF, "phase_type": "1-phase", "subscriber_name": "أحمد",
    }


def make_service(accounts=None, last_readings=None, last_invoiced=None,
                 unbilled=None, money=None, invoiced_ids=None):
    svc = InvoiceService.__new__(InvoiceService)
    svc._q_accounts = lambda scoped: [account_row()] if accounts is None else accounts
    svc._q_last_readings = lambda mids: (last_readings if last_readings is not None else {
        METER: {"meter_id": METER, "reading_id": READING, "period_id": PERIOD,
                "current_reading_kwh": Decimal("120"), "recorded_at": NOW}})
    svc._q_last_invoiced = lambda sids: (last_invoiced if last_invoiced is not None else {
        SUB: {"current_reading_kwh": Decimal("100"), "recorded_at": NOW}})
    svc._q_unbilled = lambda mids: unbilled if unbilled is not None else {METER: Decimal("20")}
    svc._q_money = lambda sids: (money if money is not None else {
        SUB: {"open_total": Decimal("300"), "open_paid": Decimal("100"),
              "paid_nonvoid": Decimal("150")}})
    svc._q_invoiced_reading_ids = lambda rids: invoiced_ids if invoiced_ids is not None else set()
    svc.tariffs = fake_tariffs()
    return svc


# ---- الوحدة ----

def test_amounts_and_issue_flag():
    svc = make_service()
    (row,) = svc.meter_accounts(make_context(permissions=["invoices.view"]))
    # تقديرية: 20 kWh × 50 = 1000 (طاقة فقط — بلا رسم ثابت)
    assert row.unbilled_kwh == Decimal("20")
    assert row.estimated_amount == Decimal("1000")
    assert row.arrears_amount == Decimal("200")   # 300 - 100
    assert row.paid_amount == Decimal("150")
    assert row.total_due_amount == Decimal("1200")  # متأخرات + تقديرية
    assert row.last_reading_kwh == Decimal("120")
    assert row.last_invoiced_reading_kwh == Decimal("100")
    assert row.issue_reading_id == READING
    assert row.issue_period_id == PERIOD
    assert row.issue_reason is None
    assert row.subscriber_name == "أحمد"


def test_already_invoiced_reading_has_no_issue_target():
    svc = make_service(invoiced_ids={READING})
    (row,) = svc.meter_accounts(make_context(permissions=["invoices.view"]))
    assert row.issue_reading_id is None
    assert row.issue_period_id is None
    assert row.issue_reason == "already_invoiced"


def test_no_reading_yields_no_issue_and_zero_last():
    svc = make_service(last_readings={}, unbilled={METER: Decimal("0")})
    (row,) = svc.meter_accounts(make_context(permissions=["invoices.view"]))
    assert row.issue_reason == "no_reading"
    assert row.last_reading_kwh is None
    assert row.unbilled_kwh == Decimal("0")
    assert row.estimated_amount == Decimal("0")
    assert row.total_due_amount == row.arrears_amount


def test_negative_remaining_clamps_to_zero():
    svc = make_service(money={SUB: {"open_total": Decimal("100"), "open_paid": Decimal("400"),
                                    "paid_nonvoid": Decimal("400")}})
    (row,) = svc.meter_accounts(make_context(permissions=["invoices.view"]))
    assert row.arrears_amount == Decimal("0")


def test_scope_passed_to_account_query():
    captured = {}
    svc = make_service(accounts=[])
    original = svc._q_accounts

    def spy(scoped):
        captured["scoped"] = scoped
        return original(scoped)

    svc._q_accounts = spy
    ctx = make_context(permissions=["invoices.view"], station_ids=[STATION])
    assert svc.meter_accounts(ctx) == []
    assert captured["scoped"] == [STATION]


# ---- التكامل (بوابة الصلاحية والشكل) ----

def test_route_requires_invoices_view():
    app.dependency_overrides[get_db] = lambda: None
    app.dependency_overrides[get_auth_context] = lambda: make_context(permissions=[])
    app.dependency_overrides[get_invoice_service] = lambda: object()
    try:
        c = TestClient(app)
        assert c.get("/api/v1/invoices/meter-accounts").status_code == 403
    finally:
        app.dependency_overrides.clear()


def test_route_returns_rows_with_decimal_strings():
    stub = SimpleNamespace(meter_accounts=lambda ctx: [MeterAccountRow(
        subscription_id=SUB, station_id=STATION, account_number="ACC-1",
        meter_id=METER, meter_serial="SIM-MTR-0901",
        unbilled_kwh=Decimal("20"), estimated_amount=Decimal("1000"),
        arrears_amount=Decimal("200"), paid_amount=Decimal("150"),
        total_due_amount=Decimal("1200"), issue_reading_id=READING,
        issue_period_id=PERIOD, issue_reason=None,
    )])
    app.dependency_overrides[get_db] = lambda: None
    app.dependency_overrides[get_auth_context] = lambda: make_context(permissions=["invoices.view"])
    app.dependency_overrides[get_invoice_service] = lambda: stub
    try:
        c = TestClient(app)
        res = c.get("/api/v1/invoices/meter-accounts")
        assert res.status_code == 200
        body = res.json()
        assert len(body) == 1
        assert body[0]["meter_serial"] == "SIM-MTR-0901"
        assert body[0]["total_due_amount"] == "1200"
        assert body[0]["issue_reading_id"] == str(READING)
        assert body[0]["issue_reason"] is None
    finally:
        app.dependency_overrides.clear()
