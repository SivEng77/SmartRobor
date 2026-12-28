import sqlite3

import pytest
from fastapi.testclient import TestClient

import src.directory as directory
from api.locations import references
from api.main import app
from src.directory import connect, norm

client = TestClient(app)
base = "/api/v4/"
site = dict(latitude=11.5564, longitude=104.9282, province="Phnom Penh")


def get(path="businesses", **params):
    response = client.get(base + path, params=params)
    assert response.status_code == 200, response.text
    return response.json()


@pytest.mark.parametrize("code", range(1, 26))
def test_province(code):
    ref = references()[code]
    result = get(province=ref.name_en, source="MoC", has_coordinates=False, page_size=1)
    assert result["total"] and result["items"][0]["province"] == ref.name_en
    assert result["items"][0]["distance_m"] is None
    nearby = get(
        "businesses/nearby",
        province=ref.name_en,
        latitude=ref.reference_latitude,
        longitude=ref.reference_longitude,
    )
    assert all(0 <= r["distance_m"] <= 1000 for r in nearby["items"])


@pytest.mark.parametrize(
    "suffix", ["Co., Ltd.", "Company Limited", "PLC", "Ltd.", "ឯ.ក"]
)
def test_norm(suffix):
    assert norm("ក្រុមហ៊ុន    A\u200bBC ១២٣ " + suffix) == "abc 123"


def test_names():
    r = get(registration_id="1000000083")["items"][0]
    assert r["id"] == "M1000000083"
    for s in (r["name_en"][:10].lower(), r["name_km"][:10], r["registration_id"]):
        assert any(i["id"] == r["id"] for i in get("businesses/search", q=s)["items"])
    assert get(q="zzz' OR 1=1 -- 987654321")["total"] == 0
    assert get(q="IN HAI DECORATON CAMBODIA", fuzzy=True)["total"]
    assert get(location_precision="UNKNOWN", source="MoC")["total"] == 4
    assert not get("businesses/M1000013261/activities")
    assert get("businesses/M1000013261")["categories"] == "Unclassified"
    assert get("businesses/M1000000083/locations")[0]["latitude"] is None
    assert get("businesses/M1000011092/similar")


def test_filters():
    r = get(source="MoC", category="Wholesale", registration_status="REGISTERED")[
        "items"
    ][0]
    f = {k: r[k] for k in ["province", "district", "commune", "registration_id"]}
    assert get(**f, category="Wholesale", source="MoC")["total"] == 1
    assert not get(**f, source="OSM")["total"]
    assert get("locations/districts", province=f["province"])
    assert get("locations/communes", province=f["province"], district=f["district"])
    for p in [
        "business-categories",
        "business-subcategories",
        "business-sources",
        "supplier-candidates",
        "evaluation",
    ]:
        assert get(p)
    assert len(get("locations/provinces")) == 25
    assert get("businesses/nearby", **site, source="MoC")["total"] == 0
    assert get(**site, source="MoC")["items"][0]["distance_m"] is None
    assert get("businesses/nearby", **site)["total"] > 0


@pytest.mark.parametrize(
    "args",
    [
        {},
        dict(latitude=0, longitude=0),
        dict(latitude=91, longitude=105),
        dict(latitude=11),
        dict(**site, radius_m=0),
    ],
)
def test_invalid(args):
    assert client.get(base + "businesses/nearby", params=args).status_code == 422


def test_counts_and_order():
    data = get("businesses/statistics")
    with connect() as c:
        assert (
            data["total"] == c.execute("select count(*) from businesses").fetchone()[0]
        )
        assert data["companies_without_gps"] == 30874 and data["registered"] == 30776
        assert not c.execute("pragma foreign_key_check").fetchall()
        assert (
            data["mapped"]
            == c.execute(
                "select count(*) from locations where location_precision='MAPPED_LOCATION'"
            ).fetchone()[0]
        )
    a, b = [
        get(page=n, page_size=5, sort_by="name", source="MoC")["items"] for n in (1, 2)
    ]
    assert len({r["id"] for r in a + b}) == 10
    names = [r["name_en"] for r in a + b]
    assert names == sorted(names)
    assert client.get("/ui-static/js/directory.js").status_code == 200


def test_reviews_isolated(monkeypatch, tmp_path):
    monkeypatch.delenv("SMARTROBOR_REVIEW_TOKEN", raising=False)
    assert client.get(base + "matches").status_code == 403
    assert (
        client.post(
            base + "matches/review",
            json=dict(moc="M", osm="O", decision="VERIFIED_MATCH"),
        ).status_code
        == 403
    )
    monkeypatch.setenv("SMARTROBOR_REVIEW_TOKEN", "test-only")
    monkeypatch.setattr(directory, "DB", tmp_path / "test.sqlite")
    c = sqlite3.connect(directory.DB)
    c.executescript((directory.ROOT / "scripts/v4_business_directory/business_directory_schema.sql").read_text(encoding="utf8"))
    for i in ["M1", "M2", "O1", "O2"]:
        c.execute(
            "insert into businesses(id,source,source_id) values(?,?,?)", (i, i[0], i)
        )
        c.execute("insert into names values(?,'en','Same','same')", [i])
        c.execute(
            "insert into locations(id,location_precision) values(?,'UNKNOWN')", [i]
        )
    for m, o in [("M1", "O1"), ("M1", "O2"), ("M2", "O1")]:
        c.execute("insert into matches values(?,?,100,'{}','MANUAL_REVIEW')", (m, o))
    c.execute(
        "update locations set location_precision='VERIFIED_GPS',latitude=11.5564,longitude=104.9282 where id='O1'"
    )
    c.commit()
    c.close()
    assert get(q="Same")["total"] == 4
    assert get(match_status="VERIFIED_MATCH")["total"] == 0
    assert get("businesses/nearby", latitude=11.5564, longitude=104.9282)["total"] == 1
    headers = {"X-Review-Token": "test-only"}
    for m, o, d, status in [
        ("M1", "O1", "VERIFIED_MATCH", 200),
        ("M1", "O2", "VERIFIED_MATCH", 200),
        ("M2", "O1", "VERIFIED_MATCH", 409),
        ("M2", "O1", "REJECTED", 200),
    ]:
        assert (
            client.post(
                base + "matches/review",
                headers=headers,
                json=dict(moc=m, osm=o, decision=d),
            ).status_code
            == status
        )
    assert len(get("businesses/M1/locations")) == 3
    assert get("businesses/M1")["latitude"] is None
    assert len(client.get(base + "matches", headers=headers).json()) == 3
    with connect() as c:
        assert c.execute("select count(*) from reviews").fetchone()[0] == 3


@pytest.mark.parametrize(
    "path", ["competition-analysis", "location-intelligence", "market-intelligence"]
)
def test_context(path):
    result = client.post(base + path, json=site | dict(category="cafe")).json()
    assert result["registry"]["registered"] == result["registry"]["without_gps"]
    assert result["mapped"]["selected"]["competitors"] > 0


@pytest.mark.parametrize("path", ["recommend", "compare-businesses"])
def test_score(path):
    payload = site | dict(
        investment_budget=15000,
        emergency_reserve=500,
        available_space=120,
        max_monthly_rent=800,
    )
    if path.startswith("compare"):
        payload.update(categories_to_compare=["restaurant", "cafe"])
    data = client.post(base + path, json=payload).json()
    assert data["recommendations"] and not data["profitability_enabled"]
    assert len({r["evidence_coverage_pct"] for r in data["recommendations"]}) == 1
    for r in data["recommendations"]:
        assert r["score_breakdown"]["profitability"] is None
        assert (
            round(
                sum(
                    v * r["score_breakdown"][k]
                    for k, v in r["effective_weights"].items()
                ),
                2,
            )
            == r["suitability_score"]
        )
        assert r["financial"]["funding_gap"] == 0
        assert r["registry"]["registered"] >= 0
