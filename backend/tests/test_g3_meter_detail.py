"""G3: تفاصيل العداد من القيم المخزّنة فقط.

المُختبر هنا سلوك الخدمة (بلا قاعدة حية):
- آخر قراءة تُعاد كما هي، والقيم الغائبة تبقى None.
- الحقول الفارغة تُسمّى صراحةً في stored_fields_missing لتُعرض «غير متوفر».
- عزل المحطة والصلاحية يبقيان كما في بقية مسارات العدادات.
- لا أطوار B/C ولا phase_loss في الاستجابة إطلاقًا.
"""
import uuid
from datetime import datetime, timezone
from decimal import Decimal as D
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.api.v1.deps import get_meter_service
from app.core.database import get_db
from app.exceptions.api import ForbiddenError, NotFoundError
from app.main import app
from app.policies.rbac import get_auth_context
from app.schemas.reading import ReadingOut
from app.services.meter_service import MeterService
from tests.test_phase5_core import make_context, make_meter

STATION = uuid.uuid4()


def make_reading(**overrides):
    values = dict(
        reading_id=uuid.uuid4(), station_id=STATION, meter_id=uuid.uuid4(), period_id=uuid.uuid4(),
        entered_by_user_id=None, previous_reading_kwh=D("100"), current_reading_kwh=D("140"),
        ct_ratio_applied=D("1"), consumed_kwh=D("40"), reading_source="mqtt",
        is_blind_mode=None, is_exceptional=False, exception_reason=None,
        recorded_at=datetime(2026, 12, 7, 9, 30, tzinfo=timezone.utc),
        voltage_ua=D("231.4"), current_ia=D("5.62"), power_factor=D("0.97"),
    )
    values.update(overrides)
    return SimpleNamespace(**values)


def build_service(meter=None, reading=None):
    svc = MeterService.__new__(MeterService)
    svc.repo = SimpleNamespace(
        get_or_404=lambda _i: meter if meter is not None else (_ for _ in ()).throw(NotFoundError()),
    )
    svc.readings = SimpleNamespace(last_for_meter=lambda _m: reading)
    return svc


def test_detail_returns_stored_electrical_values():
    meter = make_meter(STATION, last_seen_at=datetime(2026, 12, 7, 9, 31, tzinfo=timezone.utc), rssi=-63)
    reading = make_reading(meter_id=meter.meter_id)
    out = build_service(meter, reading).detail(meter.meter_id, make_context(["meters.view"], station_ids=[STATION]))
    assert out.has_readings is True
    assert out.last_reading is not None
    assert out.last_reading.voltage_ua == D("231.4")
    assert out.last_reading.current_ia == D("5.62")
    assert out.last_reading.power_factor == D("0.97")
    assert out.meter.meter_serial == meter.meter_serial
    # القيم الكهربائية موجودة كلها → لا تُسمّى ناقصة
    assert "voltage_ua" not in out.stored_fields_missing


def test_detail_marks_missing_values_instead_of_inventing_them():
    meter = make_meter(STATION)  # بلا last_seen_at/rssi/relay_status/installed_at/initial
    reading = make_reading(meter_id=meter.meter_id, voltage_ua=None, current_ia=D("5.62"), power_factor=None)
    out = build_service(meter, reading).detail(meter.meter_id, make_context(["meters.view"], station_ids=[STATION]))
    assert out.last_reading.voltage_ua is None
    assert out.last_reading.power_factor is None
    assert out.last_reading.current_ia == D("5.62")
    missing = set(out.stored_fields_missing)
    assert {"voltage_ua", "power_factor", "last_seen_at", "rssi", "relay_status"} <= missing
    assert "current_ia" not in missing


def test_detail_without_any_reading_is_honest():
    meter = make_meter(STATION)
    out = build_service(meter, None).detail(meter.meter_id, make_context(["meters.view"], station_ids=[STATION]))
    assert out.has_readings is False
    assert out.last_reading is None
    assert {"voltage_ua", "current_ia", "power_factor", "recorded_at"} <= set(out.stored_fields_missing)


def test_detail_is_station_scoped():
    meter = make_meter(uuid.uuid4())
    other_station_ctx = make_context(["meters.view"], station_ids=[STATION])
    with pytest.raises(ForbiddenError):
        build_service(meter, None).detail(meter.meter_id, other_station_ctx)


def test_detail_never_exposes_phase_b_c_or_phase_loss():
    meter = make_meter(STATION)
    out = build_service(meter, make_reading(meter_id=meter.meter_id)).detail(
        meter.meter_id, make_context(["meters.view"], station_ids=[STATION]))
    payload = out.model_dump(mode="json")
    text = repr(payload).lower()
    for forbidden in ("voltage_ub", "voltage_uc", "current_ib", "phase_loss", "phases"):
        assert forbidden not in text
    assert set(payload["last_reading"].keys()) >= {"voltage_ua", "current_ia", "power_factor"}


def test_reading_out_exposes_electrical_fields_with_defaults():
    reading = make_reading(voltage_ua=None, current_ia=None, power_factor=None)
    out = ReadingOut.model_validate(reading)
    assert out.voltage_ua is None and out.current_ia is None and out.power_factor is None


# --- مسار HTTP: الصلاحية والمخرجات ---

def test_detail_route_requires_permission_and_returns_payload():
    meter = make_meter(STATION)
    stub = build_service(meter, make_reading(meter_id=meter.meter_id))
    app.dependency_overrides[get_db] = lambda: None
    app.dependency_overrides[get_meter_service] = lambda: stub
    try:
        app.dependency_overrides[get_auth_context] = lambda: make_context(permissions=[])
        c = TestClient(app)
        assert c.get(f"/api/v1/meters/{meter.meter_id}/detail").status_code == 403

        app.dependency_overrides[get_auth_context] = lambda: make_context(
            permissions=["meters.view"], station_ids=[STATION])
        c = TestClient(app)
        response = c.get(f"/api/v1/meters/{meter.meter_id}/detail")
        assert response.status_code == 200
        body = response.json()
        assert body["has_readings"] is True
        assert body["last_reading"]["voltage_ua"] == "231.4"
        assert body["last_reading"]["power_factor"] == "0.97"
        # لا يُعاد أي حقل أطوار غير مخزّن
        assert "voltage_ub" not in body["last_reading"]
    finally:
        app.dependency_overrides.clear()
