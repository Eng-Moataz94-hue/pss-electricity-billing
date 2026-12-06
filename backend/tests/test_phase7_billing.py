import uuid
from datetime import date, datetime, timezone
from decimal import Decimal as D
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.api.v1.deps import get_billing_period_service, get_invoice_service, get_reading_service
from app.core.database import get_db
from app.exceptions.api import ConflictError
from app.main import app
from app.policies.rbac import get_auth_context
from app.schemas.reading import ManualReadingCreate
from app.schemas.invoice import InvoiceIssue
from app.services.billing_calculator import SlabInput, compute_invoice, compute_slab_charges
from app.services.invoice_service import InvoiceService
from app.services.reading_service import ReadingService
from tests.test_phase5_core import make_context

SLABS = [
    SlabInput(1, D("0"), D("100"), D("10")),
    SlabInput(2, D("100"), D("300"), D("20")),
    SlabInput(3, D("300"), None, D("30")),
]


def test_slabs_within_first():
    charges = compute_slab_charges(D("50"), SLABS)
    assert len(charges) == 1 and charges[0].amount == D("500")


def test_slabs_across_all():
    charges = compute_slab_charges(D("400"), SLABS)
    assert [c.kwh for c in charges] == [D("100"), D("200"), D("100")]
    assert sum(c.amount for c in charges) == D("1000") + D("4000") + D("3000")


def test_slabs_zero_consumption():
    assert compute_slab_charges(D("0"), SLABS) == []


def test_invoice_phase_fixed_fee():
    one = compute_invoice(D("50"), SLABS, "1-phase", D("100"), D("200"))
    three = compute_invoice(D("50"), SLABS, "3-phase", D("100"), D("200"))
    assert one.total_amount == D("600")
    assert three.total_amount == D("700")


def test_invoice_extras_discount_previous():
    r = compute_invoice(D("50"), SLABS, None, D("100"), D("200"), D("5"), D("20"), D("300"), D("50"))
    assert r.total_amount == D("500") + D("105") + D("20") + D("300") - D("50")


def test_invoice_total_clamped():
    r = compute_invoice(D("0"), SLABS, None, D("0"), D("0"), discount_amount=D("99"))
    assert r.total_amount == D("0")


def test_negative_consumption_rejected():
    with pytest.raises(ValueError):
        compute_invoice(D("-1"), SLABS, None, D("0"), D("0"))


class FakeMeters:
    def __init__(self, meter):
        self.meter = meter

    def get(self, _id):
        return self.meter


class FakePeriods:
    def __init__(self, period):
        self.period = period

    def current_for(self, station_id, day):
        return self.period


class FakeReadings:
    def __init__(self, last=None):
        self.last = last
        self.created = None

    def last_for_meter(self, meter_id):
        return self.last

    def create(self, data):
        self.created = data
        return SimpleNamespace(
            reading_id=uuid.uuid4(), created_at=datetime.now(tz=timezone.utc), **data
        )


def make_service(meter, period, last=None):
    svc = ReadingService.__new__(ReadingService)
    svc.meters, svc.periods, svc.repo = FakeMeters(meter), FakePeriods(period), FakeReadings(last)
    return svc


def make_meter(station_id):
    return SimpleNamespace(meter_id=uuid.uuid4(), station_id=station_id, ct_ratio=D("2"),
                           initial_reading_kwh=D("100"))


def test_manual_reading_consumption_uses_ct_ratio():
    ctx = make_context(is_super_admin=True)
    meter = make_meter(uuid.uuid4())
    svc = make_service(meter, SimpleNamespace(period_id=uuid.uuid4()))
    try:
        svc.manual_entry(ManualReadingCreate(meter_id=meter.meter_id, current_reading_kwh=D("150")), ctx)
    except Exception:
        pass
    data = svc.repo.created
    assert data["consumed_kwh"] == D("100")
    assert data["is_exceptional"] is False
    assert data["reading_source"] == "manual"


def test_manual_reading_rollover_flagged():
    ctx = make_context(is_super_admin=True)
    meter = make_meter(uuid.uuid4())
    last = SimpleNamespace(current_reading_kwh=D("500"))
    svc = make_service(meter, SimpleNamespace(period_id=uuid.uuid4()), last)
    try:
        svc.manual_entry(ManualReadingCreate(meter_id=meter.meter_id, current_reading_kwh=D("10")), ctx)
    except Exception:
        pass
    data = svc.repo.created
    assert data["is_exceptional"] is True and data["consumed_kwh"] == D("0")


def test_manual_reading_requires_open_period():
    ctx = make_context(is_super_admin=True)
    meter = make_meter(uuid.uuid4())
    svc = make_service(meter, None)
    with pytest.raises(ConflictError):
        svc.manual_entry(ManualReadingCreate(meter_id=meter.meter_id, current_reading_kwh=D("150")), ctx)


def test_manual_reading_station_scope_enforced():
    ctx = make_context(permissions=["readings.manual_entry"], station_ids=[uuid.uuid4()])
    meter = make_meter(uuid.uuid4())
    svc = make_service(meter, SimpleNamespace(period_id=uuid.uuid4()))
    with pytest.raises(Exception):
        svc.manual_entry(ManualReadingCreate(meter_id=meter.meter_id, current_reading_kwh=D("150")), ctx)


@pytest.fixture
def client():
    app.dependency_overrides[get_db] = lambda: None
    yield TestClient(app)
    app.dependency_overrides.clear()


class StubSvc:
    def list(self, *a, **k):
        return [], 0


def test_billing_routes_require_permissions(client):
    app.dependency_overrides[get_auth_context] = lambda: make_context(permissions=[])
    app.dependency_overrides[get_invoice_service] = lambda: StubSvc()
    app.dependency_overrides[get_billing_period_service] = lambda: StubSvc()
    app.dependency_overrides[get_reading_service] = lambda: StubSvc()
    for path in ["/api/v1/invoices/", "/api/v1/billing-periods/", "/api/v1/readings/"]:
        assert client.get(path).status_code == 403
    r = client.post("/api/v1/invoices/issue", json={})
    assert r.status_code in (403, 422)


def test_invoice_list_allowed_with_permission(client):
    app.dependency_overrides[get_auth_context] = lambda: make_context(permissions=["invoices.view"])
    app.dependency_overrides[get_invoice_service] = lambda: StubSvc()
    assert client.get("/api/v1/invoices/").status_code == 200



@pytest.mark.parametrize("existing_status", ["issued", "void"])
def test_invoice_cannot_be_issued_twice_for_same_reading(existing_status):
    """The live UNIQUE(invoices.reading_id) constraint also applies to void rows."""
    station_id = uuid.uuid4()
    subscription_id = uuid.uuid4()
    period_id = uuid.uuid4()
    reading_id = uuid.uuid4()
    meter_id = uuid.uuid4()

    subscription = SimpleNamespace(
        subscription_id=subscription_id,
        station_id=station_id,
        tariff_id=uuid.uuid4(),
        phase_type="1-phase",
    )
    period = SimpleNamespace(period_id=period_id, station_id=station_id)
    reading = SimpleNamespace(
        reading_id=reading_id,
        station_id=station_id,
        period_id=period_id,
        meter_id=meter_id,
    )
    meter = SimpleNamespace(meter_id=meter_id, subscription_id=subscription_id)

    service = InvoiceService.__new__(InvoiceService)
    service.subscriptions = SimpleNamespace(get=lambda _id: subscription)
    service.periods = SimpleNamespace(get=lambda _id: period)
    service.readings = SimpleNamespace(get=lambda _id: reading)
    service.meters = SimpleNamespace(get=lambda _id: meter)
    service.repo = SimpleNamespace(
        find_by_reading=lambda _id: SimpleNamespace(status=existing_status)
    )

    payload = InvoiceIssue(
        subscription_id=subscription_id,
        period_id=period_id,
        reading_id=reading_id,
    )
    with pytest.raises(ConflictError):
        service.issue(payload, make_context(is_super_admin=True))
