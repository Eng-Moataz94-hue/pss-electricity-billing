import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.core.database import get_db
from app.main import app
from app.models.station import Station
from app.policies.rbac import get_auth_context
from test_phase4 import make_context


@pytest.fixture
def stations_client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Station.__table__.create(engine)
    first, second = uuid.uuid4(), uuid.uuid4()
    with Session(engine) as db:
        db.add_all([
            Station(station_id=first, station_code="A", station_name="First", access_status="active"),
            Station(station_id=second, station_code="B", station_name="Second", access_status="active"),
        ])
        db.commit()

    def db_override():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[get_db] = db_override
    with TestClient(app) as client:
        yield client, first, second
    app.dependency_overrides.clear()
    engine.dispose()


def test_scope_and_schema(stations_client):
    client, first, _ = stations_client
    app.dependency_overrides[get_auth_context] = lambda: make_context(["stations.view"], station_ids=[first])
    response = client.get("/api/v1/stations/")
    assert response.status_code == 200
    assert [row["station_id"] for row in response.json()] == [str(first)]
    assert response.json()[0]["station_code"] == "A"
    assert "area_id" not in response.json()[0]


def test_empty_scope_and_super_admin_pagination(stations_client):
    client, _, second = stations_client
    app.dependency_overrides[get_auth_context] = lambda: make_context(["stations.view"])
    assert client.get("/api/v1/stations/").json() == []
    app.dependency_overrides[get_auth_context] = lambda: make_context(is_super_admin=True)
    assert client.get("/api/v1/stations/?skip=1&limit=1").json()[0]["station_id"] == str(second)
    assert client.get("/api/v1/stations/?limit=101").status_code == 422


def test_permission_and_auth_required(stations_client):
    client, _, _ = stations_client
    assert client.get("/api/v1/stations/").status_code == 401
    app.dependency_overrides[get_auth_context] = lambda: make_context()
    assert client.get("/api/v1/stations/").status_code == 403


def test_station_create_superadmin_validation_and_conflict(stations_client):
    client, _, _ = stations_client
    payload = {"station_code": "C", "station_name": "Third", "access_status": "active"}
    app.dependency_overrides[get_auth_context] = lambda: make_context(["stations.create"])
    assert client.post("/api/v1/stations/", json=payload).status_code == 403
    app.dependency_overrides[get_auth_context] = lambda: make_context(is_super_admin=True)
    created = client.post("/api/v1/stations/", json=payload)
    assert created.status_code == 201
    assert created.json()["station_code"] == "C"
    assert client.post("/api/v1/stations/", json=payload).status_code == 409
    assert client.post("/api/v1/stations/", json={**payload, "area_id": 1}).status_code == 422


def test_station_detail_and_update_scope(stations_client):
    client, first, second = stations_client
    app.dependency_overrides[get_auth_context] = lambda: make_context(
        ["stations.view", "stations.update"], station_ids=[first]
    )
    assert client.get(f"/api/v1/stations/{first}").status_code == 200
    assert client.get(f"/api/v1/stations/{second}").status_code == 403
    assert client.patch(f"/api/v1/stations/{second}", json={"station_name": "x"}).status_code == 403
    assert client.patch(f"/api/v1/stations/{first}", json={"station_name": None}).status_code == 422
    assert client.patch(f"/api/v1/stations/{first}", json={"access_status": "suspended"}).status_code == 422
    result = client.patch(f"/api/v1/stations/{first}", json={"station_name": "Updated"})
    assert result.status_code == 200 and result.json()["station_name"] == "Updated"
    app.dependency_overrides[get_auth_context] = lambda: make_context(is_super_admin=True)
    assert client.get(f"/api/v1/stations/{uuid.uuid4()}").status_code == 404


def test_station_write_requires_permission(stations_client):
    client, first, _ = stations_client
    app.dependency_overrides[get_auth_context] = lambda: make_context(["stations.view"], station_ids=[first])
    assert client.patch(f"/api/v1/stations/{first}", json={"station_name": "x"}).status_code == 403
    assert client.post("/api/v1/stations/", json={"station_code": "D", "station_name": "D", "access_status": "active"}).status_code == 403
