"""Boundary regression tests use the actual census and local POI snapshot."""

import pytest
from fastapi.testclient import TestClient
from api.main import app
from src.geographic_engine import Location, province, areas, project
from shapely import Point
from scripts.shared.api_examples import profile

client = TestClient(app)
url = "/api/v2/locations"


def test_catalog():
    rows = client.get(url + "/provinces").json()["provinces"]
    assert {r["province_code"] for r in rows} == set(range(1, 26))
    assert {r["name_en"] for r in rows} == set(areas)
    assert client.get(url + "/provinces/26").status_code == 404


@pytest.mark.parametrize("code", range(1, 26))
def test_reference(code):
    ref = client.get(f"{url}/provinces/{code}").json()
    name = ref["name_en"]
    lat, lon = ref["reference_latitude"], ref["reference_longitude"]
    assert ref["name_km"] and ref["boundary_available"]
    assert areas[name].contains(Point(*project.transform(lon, lat)))
    if code != 12:
        assert lat != 11.5564 and lon != 104.9282
    q = dict(latitude=lat, longitude=lon, radius_m=5000)
    assert province(Location(province=name, **q)) == name
    response = client.post(url + "/resolve", json=q)
    assert response.status_code == 200
    data = response.json()
    assert data["province_code"] == code
    actual = client.post(
        "/api/v2/location-analysis", json=q | {"province": name}
    ).json()
    assert actual["nearby_pois"] == data["selected_coverage"]["nearby_pois"]
    assert len(data["businesses"]) == min(actual["nearby_pois"], 150)
    mismatch = (
        profile | q | dict(province="Phnom Penh" if code != 12 else "Mondul Kiri")
    )
    assert client.post("/api/v2/recommend", json=mismatch).status_code == 422


def test_mondul_kiri():
    q = dict(latitude=12.4558, longitude=107.1881, radius_m=5000)
    data = client.post(url + "/resolve", json=q).json()
    assert (
        data["name_en"] == "Mondul Kiri"
        and data["selected_coverage"]["nearby_pois"] == 139
    )
    assert (
        client.post(
            "/api/v2/recommend", json=profile | q | dict(province="Mondul Kiri")
        ).status_code
        == 200
    )


def test_empty_coverage():
    q = dict(latitude=12.4558, longitude=107.1881, radius_m=1)
    data = client.post(url + "/resolve", json=q).json()
    assert (
        data["selected_coverage"]["coverage"] == "NO_RECORDS" and not data["businesses"]
    )
    assert (
        client.post(url + "/resolve", json=dict(latitude=0, longitude=0)).status_code
        == 422
    )


def test_private_locations(monkeypatch):
    monkeypatch.setenv("SMARTROBOR_TOKEN", "test")
    assert client.get(url + "/provinces").status_code == 401
    assert client.get(url + "/provinces/11").status_code == 401
    assert client.post(url + "/resolve", json={}).status_code == 401
