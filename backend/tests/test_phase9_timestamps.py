"""G7a-ج: إثبات أن مسارات الإنشاء تملأ الطوابع الزمنية في الكود (بلا DEFAULT خادمي)."""
import uuid
from datetime import datetime

from app.models.meter import Meter
from app.models.rbac import UserStation
from app.models.station import Station
from app.models.subscriber import Subscriber
from app.models.subscription import Subscription
from app.repositories.meter_repository import MeterRepository
from app.repositories.station_repository import StationRepository
from app.repositories.subscriber_repository import SubscriberRepository
from app.repositories.subscription_repository import SubscriptionRepository


class FakeDb:
    def __init__(self):
        self.added = []

    def add(self, obj):
        self.added.append(obj)

    def commit(self):
        pass

    def rollback(self):
        pass

    def refresh(self, _):
        pass

    def flush(self):
        pass


def test_station_create_fills_created_at():
    repo = StationRepository(FakeDb())
    station = repo.create({"station_code": "X", "station_name": "x"})
    assert isinstance(station, Station)
    assert station.created_at is not None


def test_subscriber_create_fills_created_at():
    repo = SubscriberRepository(FakeDb())
    sub = repo.create({"subscriber_code": "S", "full_name": "s", "station_id": uuid.uuid4()})
    assert isinstance(sub, Subscriber)
    assert sub.created_at is not None


def test_subscription_create_fills_created_at():
    repo = SubscriptionRepository(FakeDb())
    s = repo.create({"subscriber_id": uuid.uuid4(),
                     "station_id": uuid.uuid4(), "tariff_id": uuid.uuid4()})
    assert isinstance(s, Subscription)
    assert s.created_at is not None


def test_meter_create_fills_installed_at():
    repo = MeterRepository(FakeDb())
    m = repo.create({"meter_serial": "M", "station_id": uuid.uuid4()})
    assert isinstance(m, Meter)
    assert m.installed_at is not None


def test_user_station_grant_fills_granted_at():
    from app.repositories.rbac_repository import RbacRepository
    db = FakeDb()
    db.query = lambda *a, **k: type("Q", (), {"filter": lambda self, *x: self,
                                             "delete": lambda self: 0})()
    repo = RbacRepository(db)
    repo.replace_user_stations(uuid.uuid4(), [uuid.uuid4()], uuid.uuid4())
    grants = [o for o in db.added if isinstance(o, UserStation)]
    assert grants and grants[0].granted_at is not None


class CaptureDb:
    def __init__(self):
        self.calls = []

    def execute(self, clause, params=None):
        self.calls.append((str(clause), params or {}))
        sql = str(clause)
        if sql.startswith("SELECT 1 FROM alerts") or sql.startswith("SELECT 1 FROM notifications"):
            return type("R", (), {"first": lambda self: None})()
        if sql.startswith("INSERT INTO alerts"):
            return type("R", (), {"first": lambda self: (uuid.uuid4(),)})()
        if sql.startswith("SELECT DISTINCT us.user_id"):
            return type("R", (), {"all": lambda self: []})()
        if sql.startswith("SELECT user_id FROM users"):
            return type("R", (), {"all": lambda self: [], "first": lambda self: None})()
        return type("R", (), {"first": lambda self: None, "all": lambda self: []})()

    def commit(self):
        pass


def test_alert_insert_fills_created_at_and_notification_sent_at():
    from app.services.alert_rules import AlertEngine
    db = CaptureDb()
    engine = AlertEngine(db, dry_run=False)
    engine._create(uuid.uuid4(), uuid.uuid4(), uuid.uuid4(), "reading_regression", "high", "msg")
    insert_alert = next(c for c in db.calls if c[0].startswith("INSERT INTO alerts"))
    assert "created_at" in insert_alert[0] and "now" in insert_alert[1]
    assert isinstance(insert_alert[1]["now"], datetime)
    insert_notif = [c for c in db.calls if c[0].startswith("INSERT INTO notifications")]
    assert not insert_notif or ("sent_at" in insert_notif[0][0] and "now" in insert_notif[0][1])
