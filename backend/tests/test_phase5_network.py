import uuid
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.api.v1.deps import get_area_service, get_distribution_box_service, get_station_service
from app.core.database import get_db
from app.core.security import Identity
from app.exceptions.api import ConflictError, ForbiddenError, NotFoundError
from app.main import app
from app.policies.rbac import AuthContext, get_auth_context
from app.services.area_service import AreaService
from app.services.distribution_box_service import DistributionBoxService
from app.services.station_service import StationService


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
    values = dict(
        station_id=uuid.uuid4(),
        station_code="ST-01",
        station_name="محطة الاختبار",
        city="إب",
        complaints_phone=None,
        grace_period_days=10,
        access_status="active",
        suspended_reason=None,
        suspended_at=None,
        suspended_by_user_id=None,
        created_at=None,
    )
    values.update(overrides)
    return SimpleNamespace(**values)


def make_area(station_id, **overrides):
    values = dict(
        area_id=uuid.uuid4(),
        station_id=station_id,
        area_code="AR-01",
        area_name="منطقة الاختبار",
        parent_area_id=None,
        is_active=True,
    )
    values.update(overrides)
    return SimpleNamespace(**values)


def make_box(station_id, **overrides):
    values = dict(
        box_id=uuid.uuid4(),
        station_id=station_id,
        area_id=None,
        box_code="BX-01",
        area_name="منطقة الاختبار",
        neighborhood="حي الاختبار",
        street_address="شارع 1",
        cable_type="underground",
        gateway_mac=None,
        gps_lat=None,
        gps_lng=None,
        feeder_meter_id=None,
    )
    values.update(overrides)
    return SimpleNamespace(**values)


class FakeStationRepo:
    def __init__(self):
        self.store = {}

    def seed(self, station):
        self.store[station.station_id] = station
        return station

    def get(self, station_id):
        return self.store.get(station_id)

    def get_or_404(self, station_id):
        station = self.get(station_id)
        if station is None:
            raise NotFoundError()
        return station

    def list(self, skip, limit, search, scoped_ids):
        items = list(self.store.values())
        if scoped_ids is not None:
            items = [item for item in items if item.station_id in scoped_ids]
        if search:
            items = [item for item in items if search in item.station_code or search in item.station_name]
        return items[skip:skip + limit], len(items)

    def create(self, values):
        station = make_station(**values)
        self.store[station.station_id] = station
        return station

    def update(self, station, values):
        for key, value in values.items():
            setattr(station, key, value)
        return station


class FakeAreaRepo:
    def __init__(self):
        self.store = {}

    def seed(self, area):
        self.store[area.area_id] = area
        return area

    def get(self, area_id):
        return self.store.get(area_id)

    def get_or_404(self, area_id):
        area = self.get(area_id)
        if area is None:
            raise NotFoundError()
        return area

    def list(self, skip, limit, search, station_id, scoped_ids):
        items = list(self.store.values())
        if station_id is not None:
            items = [item for item in items if item.station_id == station_id]
        elif scoped_ids is not None:
            items = [item for item in items if item.station_id in scoped_ids]
        return items[skip:skip + limit], len(items)

    def create(self, values):
        area = make_area(**values)
        self.store[area.area_id] = area
        return area

    def update(self, area, values):
        for key, value in values.items():
            setattr(area, key, value)
        return area


class FakeBoxRepo:
    def __init__(self):
        self.store = {}
        self.fail_on_create = None

    def seed(self, box):
        self.store[box.box_id] = box
        return box

    def get(self, box_id):
        return self.store.get(box_id)

    def get_or_404(self, box_id):
        box = self.get(box_id)
        if box is None:
            raise NotFoundError()
        return box

    def list(self, skip, limit, search, station_id, area_id, scoped_ids):
        items = list(self.store.values())
        if station_id is not None:
            items = [item for item in items if item.station_id == station_id]
        elif scoped_ids is not None:
            items = [item for item in items if item.station_id in scoped_ids]
        if area_id is not None:
            items = [item for item in items if item.area_id == area_id]
        return items[skip:skip + limit], len(items)

    def create(self, values):
        if self.fail_on_create is not None:
            raise self.fail_on_create
        box = make_box(**values)
        self.store[box.box_id] = box
        return box

    def update(self, box, values):
        for key, value in values.items():
            setattr(box, key, value)
        return box


def make_station_service(stations=None):
    service = StationService(None)
    service.repo = stations or FakeStationRepo()
    return service


def make_area_service(areas=None, stations=None):
    service = AreaService(None)
    service.repo = areas or FakeAreaRepo()
    service.stations = stations or FakeStationRepo()
    return service


def make_box_service(boxes=None, stations=None, areas=None):
    service = DistributionBoxService(None)
    service.repo = boxes or FakeBoxRepo()
    service.stations = stations or FakeStationRepo()
    service.areas = areas or FakeAreaRepo()
    return service


@pytest.fixture
def client():
    station_repo = FakeStationRepo()
    area_repo = FakeAreaRepo()
    box_repo = FakeBoxRepo()
    app.dependency_overrides[get_db] = lambda: None
    app.dependency_overrides[get_auth_context] = lambda: make_context(["network.view"])
    app.dependency_overrides[get_station_service] = lambda: make_station_service(station_repo)
    app.dependency_overrides[get_area_service] = lambda: make_area_service(area_repo, station_repo)
    app.dependency_overrides[get_distribution_box_service] = lambda: make_box_service(box_repo, station_repo, area_repo)
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


# --- API-level tests ---

def test_stations_list_ok(client):
    response = client.get("/api/v1/stations/")
    assert response.status_code == 200
    assert response.json() == []


def test_stations_list_requires_view_permission(client):
    app.dependency_overrides[get_auth_context] = lambda: make_context([])
    response = client.get("/api/v1/stations/")
    assert response.status_code == 403
    assert response.json()["code"] == "forbidden"


def test_areas_create_requires_manage_permission(client):
    app.dependency_overrides[get_auth_context] = lambda: make_context(["network.view"])
    response = client.post("/api/v1/areas/", json={
        "station_id": str(uuid.uuid4()),
        "area_code": "AR-1",
        "area_name": "منطقة",
    })
    assert response.status_code == 403
    assert response.json()["code"] == "forbidden"


def test_boxes_list_ok(client):
    response = client.get("/api/v1/distribution-boxes/")
    assert response.status_code == 200
    assert response.json() == []


def test_station_create_validation_error(client):
    app.dependency_overrides[get_auth_context] = lambda: make_context(["network.manage"], is_super_admin=True)
    response = client.post("/api/v1/stations/", json={"station_name": "بدون رمز"})
    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"


def test_station_create_super_admin_via_api(client):
    app.dependency_overrides[get_auth_context] = lambda: make_context(["network.manage"], is_super_admin=True)
    response = client.post("/api/v1/stations/", json={
        "station_code": "ST-99",
        "station_name": "محطة جديدة",
        "city": "إب",
    })
    assert response.status_code == 201
    data = response.json()
    assert data["station_code"] == "ST-99"
    assert data["access_status"] == "active"


# --- Station service tests ---

def test_station_create_forbidden_for_non_super_admin():
    service = make_station_service()
    context = make_context(["network.manage"], station_ids=[uuid.uuid4()])
    payload = SimpleNamespace(model_dump=lambda: {"station_code": "X", "station_name": "Y"})
    with pytest.raises(ForbiddenError):
        service.create(payload, context)


def test_station_get_scoped_access():
    stations = FakeStationRepo()
    own = stations.seed(make_station())
    other = stations.seed(make_station(station_code="ST-02"))
    service = make_station_service(stations)
    context = make_context(["network.view"], station_ids=[own.station_id])
    assert service.get(own.station_id, context).station_id == own.station_id
    with pytest.raises(ForbiddenError):
        service.get(other.station_id, context)


def test_station_list_scoped():
    stations = FakeStationRepo()
    own = stations.seed(make_station())
    stations.seed(make_station(station_code="ST-02"))
    service = make_station_service(stations)
    context = make_context(["network.view"], station_ids=[own.station_id])
    items, total = service.list(0, 50, None, context)
    assert total == 1
    assert items[0].station_id == own.station_id


def test_station_suspend_and_activate():
    stations = FakeStationRepo()
    station = stations.seed(make_station())
    service = make_station_service(stations)
    context = make_context(["network.manage"], is_super_admin=True)
    payload = SimpleNamespace(access_status="suspended", suspended_reason="صيانة")
    updated = service.set_status(station.station_id, payload, context)
    assert updated.access_status == "suspended"
    assert updated.suspended_reason == "صيانة"
    assert updated.suspended_at is not None
    assert updated.suspended_by_user_id == context.user.user_id
    reactivated = service.set_status(station.station_id, SimpleNamespace(access_status="active", suspended_reason=None), context)
    assert reactivated.access_status == "active"
    assert reactivated.suspended_reason is None
    assert reactivated.suspended_at is None
    assert reactivated.suspended_by_user_id is None


def test_station_get_missing_is_404():
    service = make_station_service()
    context = make_context(["network.view"], is_super_admin=True)
    with pytest.raises(NotFoundError):
        service.get(uuid.uuid4(), context)


# --- Area service tests ---

def test_area_create_validates_station_and_scope():
    stations = FakeStationRepo()
    station = stations.seed(make_station())
    service = make_area_service(stations=stations)
    context = make_context(["network.manage"], station_ids=[station.station_id])
    payload = SimpleNamespace(station_id=station.station_id, parent_area_id=None,
                              model_dump=lambda: {"station_id": station.station_id, "area_code": "A1", "area_name": "منطقة"})
    created = service.create(payload, context)
    assert created.station_id == station.station_id
    with pytest.raises(NotFoundError):
        service.create(SimpleNamespace(station_id=uuid.uuid4(), parent_area_id=None,
                                       model_dump=lambda: {}), context)


def test_area_create_out_of_scope_station_forbidden():
    stations = FakeStationRepo()
    station = stations.seed(make_station())
    service = make_area_service(stations=stations)
    context = make_context(["network.manage"], station_ids=[uuid.uuid4()])
    payload = SimpleNamespace(station_id=station.station_id, parent_area_id=None, model_dump=lambda: {})
    with pytest.raises(ForbiddenError):
        service.create(payload, context)


def test_area_parent_must_be_same_station():
    stations = FakeStationRepo()
    station_a = stations.seed(make_station())
    station_b = stations.seed(make_station(station_code="ST-02"))
    areas = FakeAreaRepo()
    foreign_parent = areas.seed(make_area(station_b.station_id))
    service = make_area_service(areas=areas, stations=stations)
    context = make_context(["network.manage"], is_super_admin=True)
    payload = SimpleNamespace(station_id=station_a.station_id, parent_area_id=foreign_parent.area_id,
                              model_dump=lambda: {})
    with pytest.raises(NotFoundError):
        service.create(payload, context)


def test_area_update_rejects_parent_cycle():
    stations = FakeStationRepo()
    station = stations.seed(make_station())
    areas = FakeAreaRepo()
    parent = areas.seed(make_area(station.station_id, area_code="P"))
    child = areas.seed(make_area(station.station_id, area_code="C", parent_area_id=parent.area_id))
    service = make_area_service(areas=areas, stations=stations)
    context = make_context(["network.manage"], is_super_admin=True)
    payload = SimpleNamespace(model_dump=lambda exclude_unset: {"parent_area_id": child.area_id})
    with pytest.raises(ConflictError):
        service.update(parent.area_id, payload, context)


def test_area_list_station_out_of_scope_forbidden():
    stations = FakeStationRepo()
    station = stations.seed(make_station())
    service = make_area_service(stations=stations)
    context = make_context(["network.view"], station_ids=[uuid.uuid4()])
    with pytest.raises(ForbiddenError):
        service.list(0, 50, None, station.station_id, context)


def test_area_deactivate():
    stations = FakeStationRepo()
    station = stations.seed(make_station())
    areas = FakeAreaRepo()
    area = areas.seed(make_area(station.station_id))
    service = make_area_service(areas=areas, stations=stations)
    context = make_context(["network.manage"], station_ids=[station.station_id])
    payload = SimpleNamespace(model_dump=lambda exclude_unset: {"is_active": False})
    updated = service.update(area.area_id, payload, context)
    assert updated.is_active is False


# --- Distribution box service tests ---

def test_box_create_validates_area_station_match():
    stations = FakeStationRepo()
    station_a = stations.seed(make_station())
    station_b = stations.seed(make_station(station_code="ST-02"))
    areas = FakeAreaRepo()
    foreign_area = areas.seed(make_area(station_b.station_id))
    service = make_box_service(stations=stations, areas=areas)
    context = make_context(["network.manage"], is_super_admin=True)
    payload = SimpleNamespace(station_id=station_a.station_id, area_id=foreign_area.area_id,
                              model_dump=lambda: {})
    with pytest.raises(NotFoundError):
        service.create(payload, context)


def test_box_create_conflict_propagates():
    stations = FakeStationRepo()
    station = stations.seed(make_station())
    boxes = FakeBoxRepo()
    boxes.fail_on_create = ConflictError()
    service = make_box_service(boxes=boxes, stations=stations)
    context = make_context(["network.manage"], is_super_admin=True)
    payload = SimpleNamespace(station_id=station.station_id, area_id=None, model_dump=lambda: {})
    with pytest.raises(ConflictError):
        service.create(payload, context)


def test_box_update_validates_area():
    stations = FakeStationRepo()
    station = stations.seed(make_station())
    other = stations.seed(make_station(station_code="ST-02"))
    boxes = FakeBoxRepo()
    box = boxes.seed(make_box(station.station_id))
    areas = FakeAreaRepo()
    foreign_area = areas.seed(make_area(other.station_id))
    service = make_box_service(boxes=boxes, stations=stations, areas=areas)
    context = make_context(["network.manage"], is_super_admin=True)
    payload = SimpleNamespace(model_dump=lambda exclude_unset: {"area_id": foreign_area.area_id})
    with pytest.raises(NotFoundError):
        service.update(box.box_id, payload, context)


def test_box_get_scoped_access():
    stations = FakeStationRepo()
    station = stations.seed(make_station())
    other = stations.seed(make_station(station_code="ST-02"))
    boxes = FakeBoxRepo()
    own_box = boxes.seed(make_box(station.station_id))
    foreign_box = boxes.seed(make_box(other.station_id))
    service = make_box_service(boxes=boxes, stations=stations)
    context = make_context(["network.view"], station_ids=[station.station_id])
    assert service.get(own_box.box_id, context).box_id == own_box.box_id
    with pytest.raises(ForbiddenError):
        service.get(foreign_box.box_id, context)
