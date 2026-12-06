import uuid
from decimal import Decimal
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.api.v1.deps import (
    get_meter_service,
    get_subscriber_service,
    get_subscription_service,
    get_tariff_service,
)
from app.core.database import get_db
from app.core.security import Identity
from app.exceptions.api import ConflictError, ForbiddenError, NotFoundError
from app.main import app
from app.policies.rbac import AuthContext, get_auth_context
from app.services.meter_service import MeterService
from app.services.subscriber_service import SubscriberService
from app.services.subscription_service import SubscriptionService
from app.services.tariff_service import TariffService


def make_context(permissions=(), is_super_admin=False, station_ids=()):
    user_id = uuid.uuid4()
    return AuthContext(
        identity=Identity(user_id=str(user_id)),
        user=SimpleNamespace(
            user_id=user_id,
            username="tester",
            full_name="Tester",
            user_type="employee",
            is_super_admin=is_super_admin,
            status="active",
        ),
        roles=[],
        permissions=list(permissions),
        station_ids=list(station_ids),
        is_super_admin=is_super_admin,
    )


def make_station(**overrides):
    values = dict(station_id=uuid.uuid4(), station_code="ST-01", station_name="محطة", city=None,
                  complaints_phone=None, grace_period_days=None, access_status="active",
                  suspended_reason=None, suspended_at=None, suspended_by_user_id=None, created_at=None)
    values.update(overrides)
    return SimpleNamespace(**values)


def make_tariff(station_id=None, **overrides):
    values = dict(tariff_id=uuid.uuid4(), station_id=station_id, tariff_code="T-01", tariff_name="تعرفة",
                  pricing_type="tiered", fixed_fee_1phase=Decimal("100"), fixed_fee_3phase=Decimal("200"),
                  other_fixed_fees=None, max_expected_increase_pct=None, effective_from=None,
                  effective_to=None, is_active=True)
    values.update(overrides)
    return SimpleNamespace(**values)


def make_slab(tariff_id, order, from_kwh, to_kwh, price):
    return SimpleNamespace(slab_id=uuid.uuid4(), tariff_id=tariff_id, slab_order=order,
                           from_kwh=Decimal(str(from_kwh)),
                           to_kwh=Decimal(str(to_kwh)) if to_kwh is not None else None,
                           price_per_kwh=Decimal(str(price)))


def make_subscriber(station_id, **overrides):
    values = dict(subscriber_id=uuid.uuid4(), station_id=station_id, user_id=None,
                  subscriber_code="SUB-01", full_name="مشترك", national_id_or_cr=None,
                  id_card_photo_url=None, primary_mobile="770000001", secondary_phone=None,
                  occupancy_type=None, address_details=None, created_at=None)
    values.update(overrides)
    return SimpleNamespace(**values)


def make_subscription(station_id, subscriber_id, tariff_id, **overrides):
    values = dict(subscription_id=uuid.uuid4(), station_id=station_id, account_number="ACC-01",
                  subscriber_id=subscriber_id, tariff_id=tariff_id, route_sequence=1,
                  neighbor_account_no=None, phase_type=None, insurance_deposit=None,
                  opening_balance=None, budget_cap_amount=None, budget_mode=None,
                  is_away_mode=False, away_since=None, status="active", created_at=None)
    values.update(overrides)
    return SimpleNamespace(**values)


def make_meter(station_id, **overrides):
    values = dict(meter_id=uuid.uuid4(), station_id=station_id, box_id=None, subscription_id=None,
                  meter_serial="MTR-01", product_key=None, iot_device_name=None, meter_model="ADL200",
                  is_feeder_meter=False, ct_ratio=Decimal("1"), pt_ratio=Decimal("1"), digits_count=6,
                  security_seal_no=None, initial_reading_kwh=None, relay_status=None,
                  last_seen_at=None, rssi=None, status=None, installed_at=None)
    values.update(overrides)
    return SimpleNamespace(**values)


def make_box(station_id, **overrides):
    values = dict(box_id=uuid.uuid4(), station_id=station_id, area_id=None, box_code="BX-01",
                  area_name="منطقة", neighborhood="حي", street_address="شارع", cable_type="ug",
                  gateway_mac=None, gps_lat=None, gps_lng=None, feeder_meter_id=None)
    values.update(overrides)
    return SimpleNamespace(**values)


class FakeRepo:
    def __init__(self, key, factory):
        self.store = {}
        self.key = key
        self.factory = factory

    def seed(self, item):
        self.store[getattr(item, self.key)] = item
        return item

    def get(self, item_id):
        return self.store.get(item_id)

    def get_or_404(self, item_id):
        item = self.get(item_id)
        if item is None:
            raise NotFoundError()
        return item

    def create(self, values):
        item = self.factory(**values)
        self.store[getattr(item, self.key)] = item
        return item

    def update(self, item, values):
        for k, v in values.items():
            setattr(item, k, v)
        return item

    def list(self, skip, limit, search, *args):
        scoped_ids = args[-1] if args else None
        items = list(self.store.values())
        if scoped_ids is not None:
            items = [i for i in items if getattr(i, "station_id", None) is None or i.station_id in scoped_ids]
        return items[skip:skip + limit], len(items)


class FakeTariffRepo(FakeRepo):
    def __init__(self):
        super().__init__("tariff_id", make_tariff)
        self.slabs = {}

    def seed_slab(self, slab):
        self.slabs[slab.slab_id] = slab
        return slab

    def list_slabs(self, tariff_id):
        return sorted([s for s in self.slabs.values() if s.tariff_id == tariff_id], key=lambda s: s.slab_order)

    def get_slab(self, slab_id):
        return self.slabs.get(slab_id)

    def get_slab_or_404(self, slab_id):
        slab = self.get_slab(slab_id)
        if slab is None:
            raise NotFoundError()
        return slab

    def create_slab(self, values):
        slab = make_slab(values["tariff_id"], values["slab_order"], values["from_kwh"],
                         values["to_kwh"], values["price_per_kwh"])
        self.slabs[slab.slab_id] = slab
        return slab

    def update_slab(self, slab, values):
        for k, v in values.items():
            setattr(slab, k, v)
        return slab

    def delete_slab(self, slab):
        self.slabs.pop(slab.slab_id, None)


def make_tariff_service(tariffs=None, stations=None):
    service = TariffService(None)
    service.repo = tariffs or FakeTariffRepo()
    service.stations = stations or FakeRepo("station_id", make_station)
    return service


def make_subscriber_service(subscribers=None, stations=None, users=None):
    service = SubscriberService(None)
    service.repo = subscribers or FakeRepo("subscriber_id", make_subscriber)
    service.stations = stations or FakeRepo("station_id", make_station)
    service.users = users
    return service


def make_subscription_service(subscriptions=None, stations=None, subscribers=None, tariffs=None):
    service = SubscriptionService(None)
    service.repo = subscriptions or FakeRepo("subscription_id", make_subscription)
    service.stations = stations or FakeRepo("station_id", make_station)
    service.subscribers = subscribers or FakeRepo("subscriber_id", make_subscriber)
    service.tariffs = tariffs or FakeRepo("tariff_id", make_tariff)
    return service


def make_meter_service(meters=None, stations=None, boxes=None, subscriptions=None):
    service = MeterService(None)
    service.repo = meters or FakeRepo("meter_id", make_meter)
    service.stations = stations or FakeRepo("station_id", make_station)
    service.boxes = boxes or FakeRepo("box_id", make_box)
    service.subscriptions = subscriptions or FakeRepo("subscription_id", make_subscription)
    return service


class FakeUserRepo:
    def __init__(self, existing=()):
        self.existing = set(existing)

    def get_user(self, user_id):
        return SimpleNamespace(user_id=uuid.UUID(str(user_id))) if uuid.UUID(str(user_id)) in self.existing else None


@pytest.fixture
def client():
    app.dependency_overrides[get_db] = lambda: None
    app.dependency_overrides[get_auth_context] = lambda: make_context(["tariffs.view", "subscribers.view", "meters.view"])
    app.dependency_overrides[get_tariff_service] = lambda: make_tariff_service()
    app.dependency_overrides[get_subscriber_service] = lambda: make_subscriber_service(users=FakeUserRepo())
    app.dependency_overrides[get_subscription_service] = lambda: make_subscription_service()
    app.dependency_overrides[get_meter_service] = lambda: make_meter_service()
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


# --- API-level tests ---

def test_tariffs_list_ok(client):
    assert client.get("/api/v1/tariffs/").status_code == 200


def test_tariff_create_requires_manage(client):
    response = client.post("/api/v1/tariffs/", json={
        "tariff_code": "T-1", "tariff_name": "تعرفة", "pricing_type": "flat",
        "fixed_fee_1phase": 10, "fixed_fee_3phase": 20,
    })
    assert response.status_code == 403


def test_slab_route_not_captured_as_tariff_id(client):
    response = client.get("/api/v1/tariffs/slabs/" + str(uuid.uuid4()))
    assert response.status_code == 405 or response.status_code == 200 or response.status_code == 404
    assert response.status_code != 422


def test_subscribers_list_ok(client):
    assert client.get("/api/v1/subscribers/").status_code == 200


def test_meters_list_ok(client):
    assert client.get("/api/v1/meters/").status_code == 200


# --- Tariff service tests ---

def test_global_tariff_create_requires_super_admin():
    service = make_tariff_service()
    context = make_context(["tariffs.manage"], station_ids=[uuid.uuid4()])
    payload = SimpleNamespace(station_id=None, model_dump=lambda: {})
    with pytest.raises(ForbiddenError):
        service.create(payload, context)


def test_global_tariff_visible_to_scoped_user_but_not_writable():
    tariffs = FakeTariffRepo()
    global_tariff = tariffs.seed(make_tariff(station_id=None))
    service = make_tariff_service(tariffs)
    context = make_context(["tariffs.view"], station_ids=[uuid.uuid4()])
    assert service.get(global_tariff.tariff_id, context).tariff_id == global_tariff.tariff_id
    payload = SimpleNamespace(model_dump=lambda exclude_unset: {"tariff_name": "جديد"})
    with pytest.raises(ForbiddenError):
        service.update(global_tariff.tariff_id, payload, context)


def test_slab_overlap_rejected():
    tariffs = FakeTariffRepo()
    tariff = tariffs.seed(make_tariff())
    tariffs.seed_slab(make_slab(tariff.tariff_id, 1, 0, 100, 5))
    service = make_tariff_service(tariffs)
    context = make_context(["tariffs.manage"], is_super_admin=True)
    payload = SimpleNamespace(slab_order=2, from_kwh=Decimal("50"), to_kwh=Decimal("200"),
                              price_per_kwh=Decimal("7"), model_dump=lambda: {})
    with pytest.raises(ConflictError):
        service.create_slab(tariff.tariff_id, payload, context)


def test_slab_invalid_range_rejected():
    tariffs = FakeTariffRepo()
    tariff = tariffs.seed(make_tariff())
    service = make_tariff_service(tariffs)
    context = make_context(["tariffs.manage"], is_super_admin=True)
    payload = SimpleNamespace(slab_order=1, from_kwh=Decimal("100"), to_kwh=Decimal("50"),
                              price_per_kwh=Decimal("7"), model_dump=lambda: {})
    with pytest.raises(ConflictError):
        service.create_slab(tariff.tariff_id, payload, context)


def test_slab_duplicate_order_rejected():
    tariffs = FakeTariffRepo()
    tariff = tariffs.seed(make_tariff())
    tariffs.seed_slab(make_slab(tariff.tariff_id, 1, 0, 100, 5))
    service = make_tariff_service(tariffs)
    context = make_context(["tariffs.manage"], is_super_admin=True)
    payload = SimpleNamespace(slab_order=1, from_kwh=Decimal("100"), to_kwh=Decimal("200"),
                              price_per_kwh=Decimal("7"), model_dump=lambda: {})
    with pytest.raises(ConflictError):
        service.create_slab(tariff.tariff_id, payload, context)


def test_slab_adjacent_ranges_accepted():
    tariffs = FakeTariffRepo()
    tariff = tariffs.seed(make_tariff())
    tariffs.seed_slab(make_slab(tariff.tariff_id, 1, 0, 100, 5))
    service = make_tariff_service(tariffs)
    context = make_context(["tariffs.manage"], is_super_admin=True)
    values = {"slab_order": 2, "from_kwh": Decimal("100"), "to_kwh": None, "price_per_kwh": Decimal("7")}
    payload = SimpleNamespace(**values, model_dump=lambda: values)
    slab = service.create_slab(tariff.tariff_id, payload, context)
    assert slab.to_kwh is None


def test_slab_update_overlap_checks_exclude_self():
    tariffs = FakeTariffRepo()
    tariff = tariffs.seed(make_tariff())
    slab = tariffs.seed_slab(make_slab(tariff.tariff_id, 1, 0, 100, 5))
    service = make_tariff_service(tariffs)
    context = make_context(["tariffs.manage"], is_super_admin=True)
    payload = SimpleNamespace(model_dump=lambda exclude_unset: {"price_per_kwh": Decimal("6")})
    updated = service.update_slab(slab.slab_id, payload, context)
    assert updated.price_per_kwh == Decimal("6")


# --- Subscriber service tests ---

def test_subscriber_create_validates_user_exists():
    stations = FakeRepo("station_id", make_station)
    station = stations.seed(make_station())
    service = make_subscriber_service(stations=stations, users=FakeUserRepo())
    context = make_context(["subscribers.create"], is_super_admin=True)
    payload = SimpleNamespace(station_id=station.station_id, user_id=uuid.uuid4(), model_dump=lambda: {})
    with pytest.raises(NotFoundError):
        service.create(payload, context)


def test_subscriber_get_scoped():
    stations = FakeRepo("station_id", make_station)
    station = stations.seed(make_station())
    other = stations.seed(make_station(station_code="ST-02"))
    subscribers = FakeRepo("subscriber_id", make_subscriber)
    own = subscribers.seed(make_subscriber(station.station_id))
    foreign = subscribers.seed(make_subscriber(other.station_id, subscriber_code="SUB-02"))
    service = make_subscriber_service(subscribers=subscribers, stations=stations, users=FakeUserRepo())
    context = make_context(["subscribers.view"], station_ids=[station.station_id])
    assert service.get(own.subscriber_id, context).subscriber_id == own.subscriber_id
    with pytest.raises(ForbiddenError):
        service.get(foreign.subscriber_id, context)


# --- Subscription service tests ---

def test_subscription_create_validates_subscriber_station():
    stations = FakeRepo("station_id", make_station)
    station = stations.seed(make_station())
    other = stations.seed(make_station(station_code="ST-02"))
    subscribers = FakeRepo("subscriber_id", make_subscriber)
    foreign_subscriber = subscribers.seed(make_subscriber(other.station_id))
    tariffs = FakeRepo("tariff_id", make_tariff)
    tariff = tariffs.seed(make_tariff(station_id=None))
    service = make_subscription_service(stations=stations, subscribers=subscribers, tariffs=tariffs)
    context = make_context(["subscribers.create"], is_super_admin=True)
    payload = SimpleNamespace(station_id=station.station_id, subscriber_id=foreign_subscriber.subscriber_id,
                              tariff_id=tariff.tariff_id, model_dump=lambda: {})
    with pytest.raises(NotFoundError):
        service.create(payload, context)


def test_subscription_create_rejects_other_station_tariff():
    stations = FakeRepo("station_id", make_station)
    station = stations.seed(make_station())
    other = stations.seed(make_station(station_code="ST-02"))
    subscribers = FakeRepo("subscriber_id", make_subscriber)
    subscriber = subscribers.seed(make_subscriber(station.station_id))
    tariffs = FakeRepo("tariff_id", make_tariff)
    foreign_tariff = tariffs.seed(make_tariff(station_id=other.station_id))
    service = make_subscription_service(stations=stations, subscribers=subscribers, tariffs=tariffs)
    context = make_context(["subscribers.create"], is_super_admin=True)
    payload = SimpleNamespace(station_id=station.station_id, subscriber_id=subscriber.subscriber_id,
                              tariff_id=foreign_tariff.tariff_id, model_dump=lambda: {})
    with pytest.raises(NotFoundError):
        service.create(payload, context)


def test_subscription_away_mode_sets_and_clears_timestamp():
    stations = FakeRepo("station_id", make_station)
    station = stations.seed(make_station())
    subscribers = FakeRepo("subscriber_id", make_subscriber)
    subscriber = subscribers.seed(make_subscriber(station.station_id))
    tariffs = FakeRepo("tariff_id", make_tariff)
    tariff = tariffs.seed(make_tariff(station_id=station.station_id))
    subscriptions = FakeRepo("subscription_id", make_subscription)
    subscription = subscriptions.seed(make_subscription(station.station_id, subscriber.subscriber_id, tariff.tariff_id))
    service = make_subscription_service(subscriptions=subscriptions, stations=stations,
                                        subscribers=subscribers, tariffs=tariffs)
    context = make_context(["subscribers.update"], station_ids=[station.station_id])
    updated = service.update(subscription.subscription_id,
                             SimpleNamespace(model_dump=lambda exclude_unset: {"is_away_mode": True}), context)
    assert updated.is_away_mode is True
    assert updated.away_since is not None
    cleared = service.update(subscription.subscription_id,
                             SimpleNamespace(model_dump=lambda exclude_unset: {"is_away_mode": False}), context)
    assert cleared.is_away_mode is False
    assert cleared.away_since is None


# --- Meter service tests ---

def test_feeder_meter_cannot_link_subscription():
    stations = FakeRepo("station_id", make_station)
    station = stations.seed(make_station())
    subscriptions = FakeRepo("subscription_id", make_subscription)
    subscription = subscriptions.seed(make_subscription(station.station_id, uuid.uuid4(), uuid.uuid4()))
    service = make_meter_service(stations=stations, subscriptions=subscriptions)
    context = make_context(["meters.manage"], is_super_admin=True)
    payload = SimpleNamespace(station_id=station.station_id, box_id=None,
                              subscription_id=subscription.subscription_id, is_feeder_meter=True,
                              model_dump=lambda: {})
    with pytest.raises(ConflictError):
        service.create(payload, context)


def test_meter_create_validates_box_station():
    stations = FakeRepo("station_id", make_station)
    station = stations.seed(make_station())
    other = stations.seed(make_station(station_code="ST-02"))
    boxes = FakeRepo("box_id", make_box)
    foreign_box = boxes.seed(make_box(other.station_id))
    service = make_meter_service(stations=stations, boxes=boxes)
    context = make_context(["meters.manage"], is_super_admin=True)
    payload = SimpleNamespace(station_id=station.station_id, box_id=foreign_box.box_id,
                              subscription_id=None, is_feeder_meter=False, model_dump=lambda: {})
    with pytest.raises(NotFoundError):
        service.create(payload, context)


def test_meter_get_scoped():
    stations = FakeRepo("station_id", make_station)
    station = stations.seed(make_station())
    other = stations.seed(make_station(station_code="ST-02"))
    meters = FakeRepo("meter_id", make_meter)
    own = meters.seed(make_meter(station.station_id))
    foreign = meters.seed(make_meter(other.station_id, meter_serial="MTR-02"))
    service = make_meter_service(meters=meters, stations=stations)
    context = make_context(["meters.view"], station_ids=[station.station_id])
    assert service.get(own.meter_id, context).meter_id == own.meter_id
    with pytest.raises(ForbiddenError):
        service.get(foreign.meter_id, context)


def test_meter_create_happy_path_with_links():
    stations = FakeRepo("station_id", make_station)
    station = stations.seed(make_station())
    boxes = FakeRepo("box_id", make_box)
    box = boxes.seed(make_box(station.station_id))
    subscriptions = FakeRepo("subscription_id", make_subscription)
    subscription = subscriptions.seed(make_subscription(station.station_id, uuid.uuid4(), uuid.uuid4()))
    service = make_meter_service(stations=stations, boxes=boxes, subscriptions=subscriptions)
    context = make_context(["meters.manage"], station_ids=[station.station_id])
    values = {"station_id": station.station_id, "box_id": box.box_id,
              "subscription_id": subscription.subscription_id, "meter_serial": "MTR-100",
              "meter_model": "ADL200", "is_feeder_meter": False, "ct_ratio": Decimal("1"),
              "pt_ratio": Decimal("1"), "digits_count": 6}
    payload = SimpleNamespace(**values, model_dump=lambda: values)
    meter = service.create(payload, context)
    assert meter.box_id == box.box_id
    assert meter.subscription_id == subscription.subscription_id
