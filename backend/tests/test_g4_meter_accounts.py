"""G4: حسابات العدادات — تكامل على SQLite حقيقية (رسم بياني كامل، بلا شبكة).

نُنشئ قاعدة SQLite في الذاكرة بنفس النماذج، ونزرع: محطة، مشترك، اشتراك، تعرفة بشرائح،
عدادين وقراءات، فاتورة صادرة + مخصص دفع. ثم نتحقق من:
- الاستهلاك غير المفوتر = مجموع قراءات غير مفوترة فقط.
- التقدير = نفس محرك الشرائح الموجود (compute_invoice) لا حساب موازٍ.
- المتأخرات/المسدد/المطلوب دقيقة Decimal.
- الفلترة والنطاق (station) والصلاحية.
- لا فواتير تُنشأ من هذا المسار (قراءة فقط).
"""
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal as D

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.v1.deps import get_meter_account_service
from app.core.database import get_db
from app.main import app
from app.models.base import Base
from app.models.billing_period import BillingPeriod
from app.models.invoice import Invoice
from app.models.meter import Meter
from app.models.meter_reading import MeterReading
from app.models.payment import Payment, PaymentAllocation
from app.models.station import Station
from app.models.subscriber import Subscriber
from app.models.subscription import Subscription
from app.models.tariff import Tariff, TariffSlab
from app.policies.rbac import get_auth_context
from app.services.billing_calculator import SlabInput, compute_invoice
from app.services.meter_account_service import MeterAccountService
from tests.test_phase5_core import make_context


def _sqlite_now():
    # PostgreSQL: now() — SQLite المحلية تحتاج بديلاً لاختبارات القراءة فقط.
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


@pytest.fixture()
def db():
    # StaticPool: القاعدة في الذاكرة تبقى نفسها لكل الجلسات (وإلا كل اتصال قاعدة فارغة).
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False},
                           poolclass=StaticPool)

    @event.listens_for(engine, "connect")
    def _register_now(dbapi_connection, _record):
        dbapi_connection.create_function("now", 0, _sqlite_now)

    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def seed(session):
    station = Station(station_id=uuid.uuid4(), station_code="IBB-01", station_name="محطة إب",
                      access_status="active")
    session.add(station)
    subscriber = Subscriber(subscriber_id=uuid.uuid4(), station_id=station.station_id,
                            user_id=None, subscriber_code="SUB-01", full_name="أحمد محمد",
                            primary_mobile="770000001")
    session.add(subscriber)
    tariff = Tariff(tariff_id=uuid.uuid4(), station_id=station.station_id, tariff_code="HOME",
                    tariff_name="عامة", pricing_type="tiered",
                    fixed_fee_1phase=D("500"), fixed_fee_3phase=D("800"), is_active=True)
    session.add(tariff)
    for order, (lo, hi, price) in enumerate(
            [("0", "100", "30"), ("100", "200", "55"), ("200", None, "90")], start=1):
        session.add(TariffSlab(slab_id=uuid.uuid4(), tariff_id=tariff.tariff_id, slab_order=order,
                               from_kwh=D(lo), to_kwh=D(hi) if hi else None,
                               price_per_kwh=D(price)))
    subscription = Subscription(subscription_id=uuid.uuid4(), station_id=station.station_id,
                                account_number="ACC-0001", subscriber_id=subscriber.subscriber_id,
                                tariff_id=tariff.tariff_id, route_sequence=1,
                                phase_type="1-phase", status="active")
    session.add(subscription)
    period = BillingPeriod(period_id=uuid.uuid4(), station_id=station.station_id,
                           period_code="2026-12", period_name="ديسمبر", fiscal_year=2026,
                           period_number=12, start_date=date(2026, 12, 1),
                           end_date=date(2026, 12, 31), status="open")
    session.add(period)
    meter = Meter(meter_id=uuid.uuid4(), station_id=station.station_id, box_id=None,
                  subscription_id=subscription.subscription_id, meter_serial="SIM-0001",
                  meter_model="ADL200", is_feeder_meter=False, ct_ratio=D("1"),
                  pt_ratio=D("1"), digits_count=6, status="active")
    session.add(meter)

    def reading(kwh, when, consumed):
        return MeterReading(
            reading_id=uuid.uuid4(), station_id=station.station_id, meter_id=meter.meter_id,
            period_id=period.period_id, previous_reading_kwh=D("0"),
            current_reading_kwh=D(str(kwh)), ct_ratio_applied=D("1"),
            consumed_kwh=D(str(consumed)), reading_source="mqtt",
            is_exceptional=False, recorded_at=when,
        )

    invoiced_reading = reading(100, datetime(2026, 12, 2, tzinfo=timezone.utc), 100)
    unbilled_a = reading(250, datetime(2026, 12, 5, tzinfo=timezone.utc), 150)
    unbilled_b = reading(300, datetime(2026, 12, 7, tzinfo=timezone.utc), 50)
    session.add_all([invoiced_reading, unbilled_a, unbilled_b])

    invoice = Invoice(
        invoice_id=uuid.uuid4(), station_id=station.station_id, invoice_number="INV-2026-1",
        barcode="INV-2026-1", subscription_id=subscription.subscription_id,
        tariff_id=tariff.tariff_id, period_id=period.period_id,
        reading_id=invoiced_reading.reading_id,
        issue_date=datetime(2026, 12, 3, tzinfo=timezone.utc),
        due_date=date.today() - timedelta(days=5), consumed_kwh=D("100"),
        slabs_breakdown=[], energy_charge=D("3000"), fixed_service_charge=D("500"),
        total_amount=D("3500"), status="issued",
    )
    session.add(invoice)
    payment = Payment(
        payment_id=uuid.uuid4(), station_id=station.station_id, receipt_number="R-1",
        recorded_by_user_id=uuid.uuid4(), amount_paid=D("1500"), payment_method="cash",
        tamper_chain_hash="hash-1", paid_at=datetime(2026, 12, 4, tzinfo=timezone.utc),
    )
    session.add(payment)
    session.add(PaymentAllocation(allocation_id=uuid.uuid4(), payment_id=payment.payment_id,
                                  invoice_id=invoice.invoice_id, allocated_amount=D("1500"),
                                  allocation_order=1))
    session.commit()
    return {
        "station": station, "subscriber": subscriber, "tariff": tariff,
        "subscription": subscription, "meter": meter, "invoice": invoice,
    }


def test_unbilled_consumption_excludes_invoiced_reading(db):
    data = seed(db)
    rows = MeterAccountService(db).build(None, make_context(is_super_admin=True))
    assert len(rows) == 1
    row = rows[0]
    # قراءتان غير مفوترتين: 150 + 50 = 200؛ القراءة المفوترة (100) مستبعدة
    assert row.unbilled_kwh == D("200")
    assert row.consumed_kwh == D("200")
    assert row.account_number == "ACC-0001"
    assert row.subscriber_name == "أحمد محمد"
    assert row.meter_serial == "SIM-0001"


def test_estimate_reuses_existing_slab_engine(db):
    data = seed(db)
    row = MeterAccountService(db).build(None, make_context(is_super_admin=True))[0]
    # نفس المحرك ونفس المدخلات ⇒ نفس الرقم تمامًا، لا حساب موازٍ في الخدمة
    expected = compute_invoice(
        D("200"),
        [SlabInput(1, D("0"), D("100"), D("30")),
         SlabInput(2, D("100"), D("200"), D("55")),
         SlabInput(3, D("200"), None, D("90"))],
        "1-phase", D("500"), D("800"),
    )
    assert row.estimated_amount == expected.total_amount
    # 100×30 + 100×55 + 500 = 9000
    assert row.estimated_amount == D("9000")
    assert [D(line["kwh"]) for line in row.estimated_breakdown] == [D("100"), D("100")]
    assert row.estimation_unavailable_reason is None


def test_arrears_paid_and_due_are_decimal_and_consistent(db):
    data = seed(db)
    row = MeterAccountService(db).build(None, make_context(is_super_admin=True))[0]
    # فاتورة واحدة 3500، مسدد 1500، استحقاقها ماضٍ ⇒ متأخرات 2000
    assert row.arrears == D("2000")
    assert row.paid == D("1500")
    assert row.due == D("2000")
    assert isinstance(row.arrears, D)


def test_only_unbilled_filter(db):
    data = seed(db)
    rows = MeterAccountService(db).build(None, make_context(is_super_admin=True), only_unbilled=True)
    assert len(rows) == 1
    # بعد «إصدار» وهمي لكل القراءات لا يبقى شيء غير مفوتر — نتحقق بإضافة قراءة مفوترة أخرى
    db.query(MeterReading).filter(MeterReading.reading_id != data["invoice"].reading_id).delete()
    db.commit()
    assert MeterAccountService(db).build(None, make_context(is_super_admin=True), only_unbilled=True) == []


def test_account_number_filter(db):
    seed(db)
    svc = MeterAccountService(db)
    ctx = make_context(is_super_admin=True)
    assert len(svc.build(None, ctx, account_number="ACC-0001")) == 1
    assert svc.build(None, ctx, account_number="ACC-9999") == []


def test_station_scope_is_enforced(db):
    data = seed(db)
    other_station = uuid.uuid4()
    ctx = make_context(["invoices.view"], station_ids=[other_station])
    assert MeterAccountService(db).build(None, ctx) == []
    ctx_ok = make_context(["invoices.view"], station_ids=[data["station"].station_id])
    assert len(MeterAccountService(db).build(None, ctx_ok)) == 1


def test_missing_tariff_slabs_reported_not_guessed(db):
    data = seed(db)
    db.query(TariffSlab).delete()
    db.commit()
    row = MeterAccountService(db).build(None, make_context(is_super_admin=True))[0]
    assert row.estimated_amount is None
    assert row.estimation_unavailable_reason == "tariff_has_no_slabs"


def test_build_is_read_only(db):
    seed(db)
    before = (db.query(Invoice).count(), db.query(MeterReading).count(), db.query(Payment).count())
    MeterAccountService(db).build(None, make_context(is_super_admin=True))
    after = (db.query(Invoice).count(), db.query(MeterReading).count(), db.query(Payment).count())
    assert before == after


# --- HTTP: الصلاحية والشكل -------------------------------------------------------------

@pytest.fixture()
def client_and_db(db):
    app.dependency_overrides[get_db] = lambda: None
    app.dependency_overrides[get_meter_account_service] = lambda: MeterAccountService(db)
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def test_meter_accounts_route_requires_invoices_view(client_and_db, db):
    seed(db)
    app.dependency_overrides[get_auth_context] = lambda: make_context(permissions=["reports.view"])
    assert client_and_db.get("/api/v1/invoices/meter-accounts").status_code == 403
    app.dependency_overrides[get_auth_context] = lambda: make_context(permissions=["invoices.view"], is_super_admin=True)
    response = client_and_db.get("/api/v1/invoices/meter-accounts")
    assert response.status_code == 200
    body = response.json()
    assert body[0]["unbilled_kwh"] == "200.0000000000" or body[0]["unbilled_kwh"].startswith("200")
    assert body[0]["estimated_amount"].startswith("9000")
    assert body[0]["reading_id"] is not None
