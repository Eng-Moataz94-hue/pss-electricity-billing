"""اختبارات الإصدار الجماعي (M3): وحدة لمنطق issue_batch + تكامل عبر TestClient."""
import uuid
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.api.v1.deps import get_invoice_service
from app.core.database import get_db
from app.exceptions.api import ForbiddenError, NotFoundError
from app.main import app
from app.policies.rbac import get_auth_context
from app.schemas.invoice import InvoiceBatchIssue, InvoiceBatchResult, InvoiceBatchSkip
from app.services.invoice_service import InvoiceService
from tests.test_phase5_core import make_context


def build_service(station_id, period_id, plan, invoiced=()):
    """plan: قائمة (meter_id, subscription_id, subscriber_id, reading_or_None).

    issue() مُستبدل بمسجّل بسيط — المُختبر هنا تنسيق الدفعة نفسه
    (إصدار/تخطي/خطأ)؛ منطق الإصدار المفرد مُختبر في test_phase7.
    """
    period = SimpleNamespace(period_id=period_id, station_id=station_id, period_code="2026-12")
    meters = [SimpleNamespace(meter_id=mid, subscription_id=sid) for mid, sid, _, _ in plan]
    subs = {
        sid: SimpleNamespace(subscription_id=sid, subscriber_id=sub_id,
                             station_id=station_id, tariff_id=uuid.uuid4(),
                             phase_type="1-phase")
        for _, sid, sub_id, _ in plan
    }
    readings = {
        mid: (SimpleNamespace(reading_id=reading, station_id=station_id, period_id=period_id,
                              meter_id=mid)
              if reading is not None else None)
        for mid, _, _, reading in plan
    }
    invoiced = set(invoiced)

    svc = InvoiceService.__new__(InvoiceService)
    svc.periods = SimpleNamespace(get=lambda pid: period if pid == period_id else None)
    svc.meters = SimpleNamespace(
        list=lambda skip, limit, search, st, box, sub, scoped: (meters[skip:skip + limit], len(meters))
    )
    svc.subscriptions = SimpleNamespace(get=lambda sid: subs.get(sid))
    svc.readings = SimpleNamespace(latest_for_meter_period=lambda mid, pid: readings.get(mid))
    svc.repo = SimpleNamespace(
        find_by_reading=lambda rid: SimpleNamespace(status="issued") if rid in invoiced else None
    )
    svc.issued_payloads = []
    svc.issue = lambda payload, ctx: svc.issued_payloads.append(payload) or SimpleNamespace()
    return svc


def make_plan(n=3):
    station = uuid.uuid4()
    period = uuid.uuid4()
    rows = []
    for i in range(n):
        rows.append((uuid.uuid4(), uuid.uuid4(), uuid.uuid4(), uuid.uuid4()))  # meter, sub, subscriber, reading
    return station, period, rows


def test_batch_issues_uninvoiced_and_skips_each_reason():
    station, period, rows = make_plan(3)
    # 0: بلا قراءة → تخطي | 1: قراءة غير مفوترة → إصدار | 2: قراءة مفوترة → تخطي
    plan = [
        (rows[0][0], rows[0][1], rows[0][2], None),
        (rows[1][0], rows[1][1], rows[1][2], rows[1][3]),
        (rows[2][0], rows[2][1], rows[2][2], rows[2][3]),
    ]
    svc = build_service(station, period, plan, invoiced=[rows[2][3]])
    result = svc.issue_batch(InvoiceBatchIssue(period_id=period), make_context(is_super_admin=True))

    assert result.issued_count == 1
    assert len(result.skipped) == 2
    reasons = {s.reason for s in result.skipped}
    assert reasons == {"no_reading_in_period", "already_invoiced"}
    assert result.errors == []
    # الإصدار استُدعي بالقراءة الصحيحة للاشتراك الصحيح فقط
    assert [p.reading_id for p in svc.issued_payloads] == [rows[1][3]]
    assert svc.issued_payloads[0].subscription_id == rows[1][1]
    assert svc.issued_payloads[0].period_id == period


def test_batch_is_idempotent_second_run():
    """تشغيل ثانٍ على نفس الفترة: لا إصدار جديد — كل شيء مُتخطًى بالفعل."""
    station, period, rows = make_plan(2)
    plan = [(m, s, sub, r) for m, s, sub, r in rows]
    svc = build_service(station, period, plan, invoiced=[rows[0][3], rows[1][3]])
    result = svc.issue_batch(InvoiceBatchIssue(period_id=period), make_context(is_super_admin=True))
    assert result.issued_count == 0
    assert len(result.skipped) == 2
    assert all(s.reason == "already_invoiced" for s in result.skipped)
    assert svc.issued_payloads == []


def test_batch_one_invoice_per_subscription_even_with_two_meters():
    station, period, rows = make_plan(1)
    sid, sub_id = rows[0][1], rows[0][2]
    meter_a, meter_b = uuid.uuid4(), uuid.uuid4()
    reading = rows[0][3]
    plan = [
        (meter_a, sid, sub_id, reading),
        (meter_b, sid, sub_id, uuid.uuid4()),  # عداد ثانٍ للاشتراك نفسه
    ]
    svc = build_service(station, period, plan)
    result = svc.issue_batch(InvoiceBatchIssue(period_id=period), make_context(is_super_admin=True))
    assert result.issued_count == 1
    assert len(svc.issued_payloads) == 1


def test_batch_issue_failure_recorded_in_errors_not_raised():
    station, period, rows = make_plan(1)
    plan = [(rows[0][0], rows[0][1], rows[0][2], rows[0][3])]
    svc = build_service(station, period, plan)
    svc.issue = lambda payload, ctx: (_ for _ in ()).throw(ConflictErrorLike())
    result = svc.issue_batch(InvoiceBatchIssue(period_id=period), make_context(is_super_admin=True))
    assert result.issued_count == 0
    assert len(result.errors) == 1
    assert result.errors[0].subscriber_id == rows[0][2]
    assert result.errors[0].reason


class ConflictErrorLike(Exception):
    message = "تعارض اختباري"


def test_batch_respects_station_access():
    station, period, rows = make_plan(1)
    other_station = uuid.uuid4()
    svc = build_service(station, period, [(rows[0][0], rows[0][1], rows[0][2], rows[0][3])])
    ctx = make_context(permissions=["invoices.issue"], station_ids=[other_station])
    with pytest.raises(ForbiddenError):
        svc.issue_batch(InvoiceBatchIssue(period_id=period, station_id=station), ctx)


def test_batch_rejects_period_of_another_station():
    station, period, rows = make_plan(1)
    svc = build_service(station, period, [(rows[0][0], rows[0][1], rows[0][2], rows[0][3])])
    # station_id مذكور لكن الفترة تخص محطة أخرى → 404
    with pytest.raises(NotFoundError):
        svc.issue_batch(
            InvoiceBatchIssue(period_id=period, station_id=uuid.uuid4()),
            make_context(is_super_admin=True),
        )


def test_batch_missing_period_404():
    station, period, rows = make_plan(1)
    svc = build_service(station, period, [])
    svc.periods = SimpleNamespace(get=lambda pid: None)
    with pytest.raises(NotFoundError):
        svc.issue_batch(InvoiceBatchIssue(period_id=uuid.uuid4()), make_context(is_super_admin=True))


# ---------- تكامل (TestClient) ----------

@pytest.fixture
def client():
    app.dependency_overrides[get_db] = lambda: None
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_issue_batch_route_requires_invoices_issue(client):
    app.dependency_overrides[get_auth_context] = lambda: make_context(permissions=["invoices.view"])
    app.dependency_overrides[get_invoice_service] = lambda: SimpleNamespace()
    r = client.post("/api/v1/invoices/issue-batch", json={"period_id": str(uuid.uuid4())})
    assert r.status_code == 403


def test_issue_batch_validates_period_id(client):
    app.dependency_overrides[get_auth_context] = lambda: make_context(permissions=["invoices.issue"])
    app.dependency_overrides[get_invoice_service] = lambda: SimpleNamespace()
    r = client.post("/api/v1/invoices/issue-batch", json={})
    assert r.status_code == 422


def test_issue_batch_returns_result_shape(client):
    subscriber = uuid.uuid4()
    stub = SimpleNamespace(issue_batch=lambda payload, ctx: InvoiceBatchResult(
        issued_count=2,
        skipped=[InvoiceBatchSkip(subscriber_id=subscriber, reason="already_invoiced")],
        errors=[],
    ))
    app.dependency_overrides[get_auth_context] = lambda: make_context(permissions=["invoices.issue"])
    app.dependency_overrides[get_invoice_service] = lambda: stub
    r = client.post("/api/v1/invoices/issue-batch", json={"period_id": str(uuid.uuid4())})
    assert r.status_code == 201
    body = r.json()
    assert set(body) == {"issued_count", "skipped", "errors"}
    assert body["issued_count"] == 2
    assert body["skipped"][0]["reason"] == "already_invoiced"
    assert body["skipped"][0]["subscriber_id"] == str(subscriber)
    assert body["errors"] == []
