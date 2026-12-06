import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal as D

from app.services.alert_rules import (
    ALERT_REGRESSION, ALERT_SILENT, ALERT_SPIKE, AlertConfig, AlertEngine,
    rule_consumption_spike, rule_meter_silent, rule_reading_regression,
)

NOW = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)


class _Res:
    def __init__(self, rows): self.rows = rows
    def first(self): return self.rows[0] if self.rows else None
    def all(self): return self.rows
    def mappings(self): return self
    


class FakeDB:
    """يحاكي الاستعلامات بحسب نص SQL؛ يسجل الكتابات."""
    def __init__(self, open_alerts=(), history=(), managers=(), admins=(), meters=(), notified=()):
        self.open_alerts = set(open_alerts); self.history = list(history)
        self.managers = list(managers); self.admins = list(admins); self.meters = list(meters)
        self.notified = set(notified); self.inserted_alerts = []; self.inserted_notifs = []; self.commits = 0
        self.ledger = []

    def execute(self, stmt, params=None):
        sql = str(stmt); p = params or {}
        if "FROM alerts WHERE meter_id" in sql:
            return _Res([(1,)] if (p["m"], p["t"]) in self.open_alerts else [])
        if "INSERT INTO alerts" in sql:
            aid = uuid.uuid4(); self.inserted_alerts.append((aid, p)); self.open_alerts.add((p["m"], p["t"])); return _Res([(aid,)])
        if "FROM meter_readings" in sql:
            return _Res([(h,) for h in self.history])
        if "FROM user_stations" in sql:
            return _Res([(m,) for m in self.managers])
        if "FROM users WHERE is_super_admin" in sql:
            return _Res([(a,) for a in self.admins])
        if "FROM notifications" in sql:
            return _Res([(1,)] if (p["u"], p["rt"], p["ri"]) in self.notified else [])
        if "INSERT INTO notifications" in sql:
            self.inserted_notifs.append(p); self.notified.add((p["u"], p["rt"], p["ri"])); return _Res([])
        if "FROM meters" in sql:
            return _Res(self.meters)
        if "FROM users WHERE is_super_admin = TRUE AND COALESCE" in sql:
            return _Res([(uuid.uuid4(),)])
        if "FROM tamper_audit_ledger" in sql:
            last = self.ledger[-1] if self.ledger else None
            return _Res([(last["ch"],)] if last else [])
        if "INSERT INTO tamper_audit_ledger" in sql:
            self.ledger.append(p); return _Res([])
        raise AssertionError(sql)

    def commit(self): self.commits += 1


def test_regression_rule():
    assert rule_reading_regression(D("200"), D("150"))
    assert not rule_reading_regression(D("200"), D("200"))
    assert not rule_reading_regression(None, D("5"))


def test_spike_rule_needs_history_and_positive_average():
    h = [D("2"), D("2"), D("2")]
    assert rule_consumption_spike(D("11"), h, D("5"), 3)
    assert not rule_consumption_spike(D("10"), h, D("5"), 3)      # 10 = 5x لا أكبر
    assert not rule_consumption_spike(D("100"), h[:2], D("5"), 3)  # سجل غير كافٍ
    assert not rule_consumption_spike(D("100"), [D("0")] * 3, D("5"), 3)


def test_silent_rule_never_seen_is_not_silent():
    assert not rule_meter_silent(None, NOW, 15)
    assert rule_meter_silent(NOW - timedelta(minutes=16), NOW, 15)
    assert not rule_meter_silent(NOW - timedelta(minutes=14), NOW, 15)


def test_regression_creates_one_high_alert_and_notifies_manager():
    m, s, mgr = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    db = FakeDB(managers=[mgr]); e = AlertEngine(db, AlertConfig())
    out = e.on_reading(meter_id=m, station_id=s, reading_id=uuid.uuid4(), previous=D("200"), current=D("150"), consumed=D("0"), serial="MTR-0003")
    assert len(out) == 1 and out[0]["alert_type"] == ALERT_REGRESSION and out[0]["severity"] == "high"
    assert "MTR-0003" in out[0]["message"]
    assert len(db.inserted_notifs) == 1 and db.inserted_notifs[0]["u"] == mgr


def test_regression_not_duplicated_while_open():
    m, s = uuid.uuid4(), uuid.uuid4()
    db = FakeDB(managers=[uuid.uuid4()]); e = AlertEngine(db, AlertConfig())
    kw = dict(meter_id=m, station_id=s, reading_id=uuid.uuid4(), previous=D("200"), current=D("150"), consumed=D("0"), serial="X")
    assert len(e.on_reading(**kw)) == 1
    assert e.on_reading(**kw) == []
    assert len(db.inserted_alerts) == 1


def test_spike_alert_medium_and_can_be_disabled():
    m, s = uuid.uuid4(), uuid.uuid4()
    kw = dict(meter_id=m, station_id=s, reading_id=uuid.uuid4(), previous=D("10"), current=D("60"), consumed=D("50"), serial="X")
    db = FakeDB(history=[D("2")] * 3, managers=[uuid.uuid4()])
    out = AlertEngine(db, AlertConfig()).on_reading(**kw)
    assert out and out[0]["alert_type"] == ALERT_SPIKE and out[0]["severity"] == "medium"
    db2 = FakeDB(history=[D("2")] * 3, managers=[uuid.uuid4()])
    assert AlertEngine(db2, AlertConfig(spike_enabled=False)).on_reading(**kw) == []


def test_normal_reading_creates_nothing():
    db = FakeDB(history=[D("2")] * 3)
    out = AlertEngine(db, AlertConfig()).on_reading(meter_id=uuid.uuid4(), station_id=uuid.uuid4(), reading_id=uuid.uuid4(),
                                                    previous=D("10"), current=D("12"), consumed=D("2"), serial="X")
    assert out == [] and db.inserted_alerts == []


def test_silent_check_creates_alert_only_for_stale_seen_meter():
    s = uuid.uuid4()
    stale = {"meter_id": uuid.uuid4(), "station_id": s, "meter_serial": "A", "last_seen_at": NOW - timedelta(minutes=30)}
    fresh = {"meter_id": uuid.uuid4(), "station_id": s, "meter_serial": "B", "last_seen_at": NOW - timedelta(minutes=1)}
    db = FakeDB(meters=[stale, fresh], managers=[uuid.uuid4()])
    out = AlertEngine(db, AlertConfig()).check_silent(NOW)
    assert [a["alert_type"] for a in out] == [ALERT_SILENT]
    assert AlertEngine(db, AlertConfig()).check_silent(NOW) == []  # لا تكرار


def test_notifications_fall_back_to_super_admins_and_dedupe():
    admin = uuid.uuid4(); db = FakeDB(managers=[], admins=[admin]); e = AlertEngine(db, AlertConfig())
    ref = uuid.uuid4()
    assert e.notify_station_managers(uuid.uuid4(), ref, "t", "b") == 1
    assert e.notify_station_managers(uuid.uuid4(), ref, "t", "b") == 0  # نفس المرجع
    assert db.inserted_notifs[0]["u"] == admin


def test_config_from_env():
    c = AlertConfig.from_env({"ALERT_SPIKE_FACTOR": "7", "ALERT_SILENT_MINUTES": "3", "ALERT_SPIKE_ENABLED": "false"})
    assert c.spike_factor == D("7") and c.silent_minutes == 3 and not c.spike_enabled


def test_report_helpers_decimal_strings_and_outstanding():
    from app.services.report_service import decimal_str, revenue_summary
    assert decimal_str(None) == "0"
    assert decimal_str(D("41850.00")) == "41850.00"
    r = revenue_summary(D("41850.00"), D("40000.00"))
    assert r == {"due": "41850.00", "collected": "40000.00", "outstanding": "1850.00"}
    assert revenue_summary(D("10"), D("12"))["outstanding"] == "0"   # لا سالب


def test_tamper_ledger_row_written_with_hash_chain():
    """G7b-4: إنذار التلاعب يكتب صف دفتر بسلسلة هاش، والثاني يربط بالأول."""
    from app.services.alert_rules import ALERT_REGRESSION, AlertEngine
    m, r, s_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    db = FakeDB()
    engine = AlertEngine(db, dry_run=False)
    engine._create(m, s_id, r, ALERT_REGRESSION, "high", "تراجع أول")
    engine2 = AlertEngine(db, dry_run=False)
    m2, r2 = uuid.uuid4(), uuid.uuid4()
    engine2._create(m2, s_id, r2, ALERT_REGRESSION, "high", "تراجع ثان")
    assert len(db.ledger) == 2
    first, second = db.ledger
    assert first["ph"] == "0" * 64 and first["ch"]
    assert second["ph"] == first["ch"]
    assert first["now"] is not None
