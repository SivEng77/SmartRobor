import pytest
from fastapi.testclient import TestClient

from api.locations import references
from api.main import app
from src.opportunity import cfg

client = TestClient(app)


def query(code=11):
    ref = references()[code]
    return {
        "province": ref.name_en,
        "latitude": ref.reference_latitude,
        "longitude": ref.reference_longitude,
        "investment_budget": 5000,
        "emergency_reserve": 500,
        "max_monthly_rent": 1500,
        "available_space": 200,
        "radius_m": 1000,
    }


@pytest.mark.parametrize("code", range(1, 26))
def test_live_ranking(code):
    q = query(code)
    result = client.post("/api/v3/recommend", json=q)
    assert result.status_code == 200
    d = result.json()
    assert d == client.post("/api/v3/recommend", json=q).json()
    legacy = client.post("/api/v2/recommend", json=q).json()
    assert d["recommendations"] and d["engine_version"] == "3.0.0"
    for item in d["recommendations"]:
        geo = item["location_evidence"]
        assert geo["province"] == q["province"] and geo["direct_demand"] is None
        counts = [geo["radii"][str(r)]["competitors"] for r in (500, 1000, 3000, 5000)]
        assert counts == sorted(counts)
        assert counts[1] == item["market"]["nearby_competitors"]
        w = item["effective_weights"]
        assert sum(w.values()) == pytest.approx(1)
        assert item["evidence_coverage_pct"] == sum(cfg["weights"][k] for k in w)
        assert not w.keys() & {"demand", "profitability"}
        assert item["suitability_score"] == pytest.approx(
            sum(item["score_breakdown"][k] * v for k, v in w.items()), abs=0.006
        )
        assert (
            item["reasons"]
            and item["recommended_actions"]
            and not item["prediction"]["available"]
        )
        for old in legacy["recommendations"]:
            if item["category"] == old["category"]:
                assert item["financial"] == old["financial"]


def test_sparse():
    q = query() | {"latitude": 12.52, "longitude": 107.18, "radius_m": 500}
    row = client.post("/api/v3/recommend", json=q).json()["recommendations"][0]
    assert list(row["effective_weights"]) == ["budget"]
    assert (
        client.post(
            "/api/v3/recommend", json=q | {"province": "Phnom Penh"}
        ).status_code
        == 422
    )
    assert (
        client.post("/api/v3/recommend", json=q | {"currency": "KHR"}).json()["status"]
        == "unavailable"
    )


def test_inventory():
    d = client.get("/api/v3/datasets").json()
    assert not d["profitability_enabled"]
    assert any(
        r["status"] == "DUPLICATE" and r["records"] == 30874 for r in d["datasets"]
    )
    assert sum(d["weights"].values()) == 100
