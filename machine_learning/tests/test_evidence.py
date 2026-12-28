"""Additional boundary cases and research integrity checks."""

import hashlib
import json
from pathlib import Path
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from api.main import app
from scripts.shared.api_examples import profile, financial, location
from src.financial_engine import Finance, calculate
from src.geographic_engine import Location, province, areas, project
from pyproj.enums import TransformDirection

c = TestClient(app)


@pytest.mark.parametrize("name", list(areas))
def test_census_interior(name):
    p = areas[name].representative_point()
    lon, lat = project.transform(p.x, p.y, direction=TransformDirection.INVERSE)
    assert province(Location(province=name, longitude=lon, latitude=lat)) == name


def test_no_revenue_no_estimate():
    f = Finance(**(financial | dict(monthly_revenue=None, monthly_cogs=None)))
    for k in [
        "operating_profit",
        "net_profit",
        "gross_profit",
        "roi_annual_pct",
        "monthly_cash_flow",
        "closing_cash_12m",
        "income_compatible",
    ]:
        assert calculate(f)[k] is None


def test_zero_capital():
    r = c.post(
        "/api/v2/recommend",
        json=profile | dict(investment_budget=0, emergency_reserve=0),
    )
    assert r.status_code == 200 and r.json()["recommendations"] == []


def test_user_example():
    r = c.post(
        "/api/v2/recommend",
        json=profile
        | dict(
            district=None,
            commune=None,
            currency="USD",
            experience_years=0,
            experience_level="BEGINNER",
            business_type="PHYSICAL",
            business_goal="MAIN_INCOME",
            risk_tolerance="MEDIUM",
            preferred_categories=["cafe", "fast_food"],
            excluded_categories=[],
            working_capital_months=3,
            radius_m=1000,
            top_n=5,
            language="km",
        ),
    )
    assert r.status_code == 200
    rows = r.json()["recommendations"]
    assert len(rows) == 3 and all(i["evidence_coverage_pct"] == 30 for i in rows)
    assert all(
        i["financial"]["net_profit"] is None and i["score_breakdown"]["demand"] is None
        for i in rows
    )


def test_rent_exclusion():
    assert not c.post(
        "/api/v2/recommend", json=profile | dict(max_monthly_rent=0)
    ).json()["recommendations"]


def test_bad_json_number():
    r = c.post(
        "/api/v2/recommend",
        content='{"investment_budget": NaN}',
        headers={"Content-Type": "application/json"},
    )
    assert r.status_code == 422 and "NaN" not in r.text


def test_high_rent_and_gap():
    r = c.post(
        "/api/v2/risk-assessment", json=financial | dict(monthly_rent=5000)
    ).json()["risk"]
    assert r["level"] == "HIGH" and {"GAP", "FIXED", "RENT"} <= {
        i["code"] for i in r["factors"]
    }


def test_no_duplicate_comparison():
    assert (
        c.post(
            "/api/v2/compare-businesses",
            json=profile | dict(categories_to_compare=["bar", "bar"]),
        ).status_code
        == 422
    )


def test_manifest():
    m = json.loads(Path("models/v2/experiment.json").read_text())
    assert not m["deployment"]
    for name, digest in m["files"].items():
        assert (
            hashlib.sha256(Path(name.replace(chr(92), "/")).read_bytes()).hexdigest()
            == digest
        )


def test_fold_coverage():
    p = pd.read_csv("reports/v2/predictions.csv")
    assert p.groupby(["model", "scheme"]).size().eq(1515).all()
    assert not p.duplicated(["model", "scheme", "row"]).any()


def test_distance_outside():
    r = c.post(
        "/api/v2/competition-analysis",
        json=location | dict(category="cafe", radius_m=50),
    ).json()["market"]
    assert r["nearby_competitors"] == 0 and r["nearest_recorded_m"] > 50
