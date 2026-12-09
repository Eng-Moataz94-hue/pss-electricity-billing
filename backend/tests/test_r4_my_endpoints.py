"""R4: خدمة المشترك الذاتية /api/v1/my/* — الحلقة عبر subscribers.user_id فقط.

تُختبر هنا: بوابة subscriber.self، الاستخراج بحساب المشترك التجريبي،
عدم قبول أي subscriber_id من العميل، واشتقاق المتأخر في فواتيره (M4).
"""
import uuid
from datetime import date, timedelta
from decimal import Decimal as D
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.api.v1 import my
from app.core.database import get_db
from app.exceptions.api import NotFoundError
from app.main import app
from app.policies.rbac import get_auth_context
from tests.test_phase5_core import make_context

USER_ID = uuid.uuid4()
SUBSCRIBER = SimpleNamespace(
    subscriber_id=uuid.uuid4(),
    station_id=uuid.uuid4(),
    user_id=USER_ID,
    full_name="مشترك تجريبي",
    primary_mobile="779100099",
    subscriber_code="DEMO-SUB-099",
)
SUBSCRIPTION = SimpleNamespace(
    subscription_id=uuid.uuid4(),
    station_id=SUBSCRIBER.station_id,
    subscriber_id=SUBSCRIBER.subscriber_id,
    account_number="DEMO-ACC-099",
    tariff_id=uuid.uuid4(),
    route_sequence=1,
    phase_type="single",
    status="active",
    neighbor_account_no=None,
    insurance_deposit=None,
    opening_balance=None,
    budget_cap_amount=None,
    budget_mode=None,
    is_away_mode=False,
    away_since=None,
    created_at=None,
)
METER = SimpleNamespace(
    meter_id=uuid.uuid4(),
    station_id=SUBSCRIBER.station_id,
    box_id=None,
    subscription_id=SUBSCRIPTION.subscription_id,
    meter_serial="SIM-MTR-0999",
    product_key=None,
    iot_device_name="SIM-MTR-0999",
    meter_model="ADL300-EYNK-WIFI",
    is_feeder_meter=False,
    ct_ratio=D("1"),
    pt_ratio=D("1"),
    digits_count=6,
    security_seal_no=None,
    initial_reading_kwh=D("1000"),
    relay_status=None,
    last_seen_at=None,
    rssi=None,
    status="active",
    installed_at=None,
)
PAST_DUE = date.today() - timedelta(days=5)


@pytest.fixture
def fakes(monkeypatch):
    """مستودعات وهمية: حساب تجريبي مرتبط ب المشترك DEMO-، وبقية الجداول مملوءة."""
    state = {"complaints": [], "invoice_rows": [], "payments": [], "readings": []}

    class SubRepo:
        def __init__(self, db): pass
        def find_by_user_id(self, uid):
            return SUBSCRIBER if uid == USER_ID else None

    class SubsRepo:
        def __init__(self, db): pass
        def list(self, skip, limit, search, station_id, subscriber_id, scoped):
            assert subscriber_id == SUBSCRIBER.subscriber_id  # الفلترة بالمشترك لا بالعميل
            return [SUBSCRIPTION], 1

    class MeterRepo:
        def __init__(self, db): pass
        def list(self, skip, limit, search, station_id, box_id, subscription_id, scoped):
            assert subscription_id == SUBSCRIPTION.subscription_id
            return [METER], 1

    class ReadRepo:
        def __init__(self, db): pass
        def last_for_meter(self, meter_id):
            return SimpleNamespace(
                reading_id=uuid.uuid4(), meter_id=meter_id, station_id=SUBSCRIBER.station_id,
                period_id=uuid.uuid4(), entered_by_user_id=None,
                previous_reading_kwh=D("1189"), current_reading_kwh=D("1234.5"),
                ct_ratio_applied=D("1"), consumed_kwh=D("45.5"), reading_source="mqtt",
                is_blind_mode=False, is_exceptional=False, exception_reason=None,
                recorded_at=None,
            )
        def list(self, skip, limit, meter_id, station_id, scoped):
            assert station_id is None and scoped is None  # بلا نطاق محطة: الملكية تكفي
            return state["readings"], len(state["readings"])

    class InvoiceRepo:
        def __init__(self, db): pass
        def list(self, skip, limit, station_id, subscription_id, period_id, scoped):
            assert subscription_id == SUBSCRIPTION.subscription_id
            return state["invoice_rows"], len(state["invoice_rows"])

    class PayRepo:
        def __init__(self, db): pass
        def list_for_invoice_ids(self, invoice_ids):
            return state["payments"]

    class OpsRepo:
        def __init__(self, db, model, pk, order): pass
        def list(self, skip, limit, station_id, scoped, filters=None):
            assert filters == {"subscriber_id": SUBSCRIBER.subscriber_id}
            return state["complaints"], len(state["complaints"])
        def create(self, values):
            state["complaints"].append(SimpleNamespace(
                complaint_id=uuid.uuid4(), created_at=None,
                meter_id=None, handled_by_user_id=None, **values))
            return state["complaints"][-1]

    class InvoiceSvc:
        def __init__(self, db): pass
        def _out(self, row):
            # نفس منطق M4: issued +due ماضٍ → overdue
            status = "overdue" if (row.status == "issued" and row.due_date < date.today()) else row.status
            return SimpleNamespace(**{**row.__dict__, "status": status})

    class PaymentSvc:
        def __init__(self, db): pass
        def _out(self, row):
            return row

    monkeypatch.setattr(my, "SubscriberRepository", SubRepo)
    monkeypatch.setattr(my, "SubscriptionRepository", SubsRepo)
    monkeypatch.setattr(my, "MeterRepository", MeterRepo)
    monkeypatch.setattr(my, "ReadingRepository", ReadRepo)
    monkeypatch.setattr(my, "InvoiceRepository", InvoiceRepo)
    monkeypatch.setattr(my, "PaymentRepository", PayRepo)
    monkeypatch.setattr(my, "OpsRepository", OpsRepo)
    monkeypatch.setattr(my, "InvoiceService", InvoiceSvc)
    monkeypatch.setattr(my, "PaymentService", PaymentSvc)
    return state


def ctx():
    """سياق بمعرّف حساب المشترك التجريبي (make_context يولّد user_id عشوائيًا)."""
    context = make_context(permissions=["subscriber.self"], is_super_admin=False)
    context.user.user_id = USER_ID
    return context


def test_resolve_requires_linked_subscriber(monkeypatch):
    class NoSub:
        def __init__(self, db): pass
        def find_by_user_id(self, uid): return None
    monkeypatch.setattr(my, "SubscriberRepository", NoSub)
    with pytest.raises(NotFoundError):
        my._resolve_subscriber(None, SimpleNamespace(user=SimpleNamespace(user_id=USER_ID)))


def test_subscription_resolves_through_user_id(fakes):
    out = my.my_subscription(db=None, context=ctx())
    assert out.subscriber_id == SUBSCRIBER.subscriber_id
    assert out.account_number == "DEMO-ACC-099"


def test_meter_returns_link_status_and_last_reading(fakes):
    out = my.my_meter(db=None, context=ctx())
    assert out["linked"] is True
    assert out["meter"].meter_serial == "SIM-MTR-0999"
    assert out["last_reading"].current_reading_kwh == D("1234.5")


def test_readings_scoped_to_own_meter_only(fakes):
    fakes["readings"] = [SimpleNamespace(reading_id=uuid.uuid4())]
    out = my.my_readings(db=None, context=ctx())
    assert len(out) == 1


def test_invoices_derive_overdue_like_admin_lists(fakes):
    fakes["invoice_rows"] = [
        SimpleNamespace(invoice_id=uuid.uuid4(), status="issued", due_date=PAST_DUE),
        SimpleNamespace(invoice_id=uuid.uuid4(), status="issued",
                        due_date=date.today() + timedelta(days=20)),
    ]
    out = my.my_invoices(db=None, context=ctx())
    assert [i.status for i in out] == ["overdue", "issued"]


def test_complaint_post_derives_subscriber_and_station_from_account(fakes, monkeypatch):
    captured = {}

    class OpsRepoCapture:
        def __init__(self, db, model, pk, order): pass
        def create(self, values):
            captured.update(values)
            return SimpleNamespace(complaint_id=uuid.uuid4(), created_at=None,
                                   meter_id=None, handled_by_user_id=None, **values)
        def list(self, *a, **k): return [], 0

    monkeypatch.setattr(my, "OpsRepository", OpsRepoCapture)
    payload = my.MyComplaintCreate(complaint_type="عداد معطل", description="لا يعرض القراءة")
    out = my.create_my_complaint(payload=payload, db=None, context=ctx())
    # العميل لا يرسل subscriber_id أبدًا — يُشتق من الحساب
    assert captured["subscriber_id"] == SUBSCRIBER.subscriber_id
    assert captured["station_id"] == SUBSCRIBER.station_id
    assert captured["subscription_id"] == SUBSCRIPTION.subscription_id
    assert captured["status"] == "open"
    assert captured["ticket_number"].startswith("CMP-")
    assert captured["applicant_name"] == SUBSCRIBER.full_name
    assert out.subscriber_id == SUBSCRIBER.subscriber_id


# ---------- بوابات المسارات (TestClient) ----------

def test_my_routes_require_subscriber_self():
    app.dependency_overrides[get_db] = lambda: None
    app.dependency_overrides[get_auth_context] = lambda: make_context(permissions=[])
    c = TestClient(app)
    try:
        for path in ["/api/v1/my/subscription", "/api/v1/my/meter", "/api/v1/my/readings",
                     "/api/v1/my/invoices", "/api/v1/my/payments", "/api/v1/my/complaints"]:
            assert c.get(path).status_code == 403, path
        assert c.post("/api/v1/my/complaints",
                      json={"complaint_type": "x", "description": "y"}).status_code == 403
    finally:
        app.dependency_overrides.clear()


def test_my_complaint_post_validates_body():
    app.dependency_overrides[get_db] = lambda: None
    app.dependency_overrides[get_auth_context] = lambda: make_context(permissions=["subscriber.self"])
    c = TestClient(app)
    try:
        r = c.post("/api/v1/my/complaints", json={"complaint_type": "نوع"})
        assert r.status_code == 422  # description مطلوب
    finally:
        app.dependency_overrides.clear()
