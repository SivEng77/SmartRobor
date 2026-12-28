import json

import pytest
from fastapi.testclient import TestClient

from api.main import app
from scripts.shared.api_examples import financial, location, profile, requests
from src.financial_engine import Finance, calculate
from src.recommendation_engine_v2 import catalog, validate_weights, weights
from src.risk_engine import assess

c = TestClient(app)
prefix = "/api/v2/"


def post(data, path="recommend", code=200):
    r = c.post(prefix + path, json=data)
    assert r.status_code == code, r.text
    assert r.headers["x-request-id"]
    json.dumps(r.json(), allow_nan=False)
    return r.json()


@pytest.mark.parametrize(
    "url",
    ["/", "/health", "/provinces", "/categories"]
    + [prefix + s for s in ["health", "model-info", "provinces", "categories"]],
)
def test_get(url):
    assert c.get(url).status_code == 200


@pytest.mark.parametrize("path", requests)
def test_routes(path):
    a = post(requests[path], path)
    assert a["dataset_version"] and a["engine_version"]
    if path == "profitability-prediction":
        assert not a["prediction"]["available"] and a["status"] == "unavailable"
    if path == "compare-businesses":
        assert a["ineligible"]["hotel"]["funding_gap"] > 0
    if path == "competition-analysis":
        assert a["market"]["counts_by_radius"] == dict(
            zip(["500", "1000", "3000", "5000"], [30, 111, 373, 499])
        )
    if path == "location-analysis":
        assert a["establishments"] == 149888
    if path == "financial-analysis":
        assert [v["monthly_revenue"] for v in a["scenarios"].values()] == [
            1600,
            2000,
            2400,
        ]


@pytest.mark.parametrize(
    "k,v",
    [
        ("latitude", 91),
        ("longitude", 190),
        ("province", "Siem Reap"),
        ("province", "unknown"),
        ("latitude", 0),
        ("latitude", "NaN"),
        ("available_space", "Infinity"),
        ("currency", "EUR"),
        ("working_capital_months", 61),
        ("radius_m", 0),
        ("radius_m", 50001),
        ("experience_years", -1),
        ("max_monthly_rent", -1),
        ("investment_budget", -1),
        ("emergency_reserve", 5001),
        ("top_n", 13),
        ("top_n", 0),
        ("preferred_categories", ["missing"]),
        ("excluded_categories", ["cafe"]),
        ("language", "fr"),
        ("extra", 1),
        ("risk_tolerance", "bad"),
    ],
)
def test_invalid(k, v):
    post(profile | {k: v}, code=422)


@pytest.mark.parametrize(
    "k,v",
    [
        ("contribution_margin", -1),
        ("contribution_margin", 1.1),
        ("unit_price", 0),
        ("monthly_cogs", 901),
        ("monthly_salary", -2),
        ("equipment_cost", None),
        ("monthly_rent", "nan"),
        ("currency", "THB"),
        ("optimistic_factor", 0.3),
        ("conservative_factor", 2),
        ("setup_cost", 1.234),
    ],
)
def test_money_invalid(k, v):
    post(financial | {k: v}, "financial-analysis", 422)


@pytest.mark.parametrize(
    "field,expected",
    dict(
        available_budget=4000,
        startup_cost=2100,
        monthly_fixed_cost=560,
        total_required=3780,
        working_capital=1680,
        remaining_available_budget=220,
        operating_profit=540,
        net_profit=500,
        variable_expenses=900,
        gross_profit=1400,
        break_even_revenue=1018.18,
        break_even_units=340,
        payback_months=7.56,
        roi_annual_pct=158.73,
        income_compatible=True,
        monthly_cash_flow=500,
    ).items(),
)
def test_formula(field, expected):
    assert calculate(Finance(**financial))[field] == expected


@pytest.mark.parametrize(
    "budget,n", [(1000, 0), (2000, 0), (5000, 3), (10000, 4), (100000, 4)]
)
def test_budget(budget, n):
    a = post(profile | dict(investment_budget=budget))
    assert len(a["recommendations"]) == n


def test_all():
    p = profile | dict(
        investment_budget=100000, max_monthly_rent=3000, available_space=500, top_n=12
    )
    a = post(p)["recommendations"]
    assert len({v["category"] for v in a}) == 12
    assert [i["rank"] for i in a] == list(range(1, 13))
    assert all(
        0 <= i["suitability_score"] <= 100 and not i["prediction"]["available"]
        for i in a
    )
    assert (
        a
        == post(p)["recommendations"]
        == sorted(a, key=lambda i: -i["suitability_score"])
    )


def test_preference():
    assert post(profile)["recommendations"][0]["category"] == "cafe"
    assert (
        post(profile | dict(preferred_categories=[]))["recommendations"][0]["category"]
        == "fast_food"
    )


def test_km():
    assert (
        "នៅសល់"
        in post(profile | dict(language="km"))["recommendations"][0]["reasons"][0]
    )


def test_missing_profile(monkeypatch):
    monkeypatch.setitem(catalog["cafe"], "monthly_salary", None)
    assert post(profile)["excluded"]["cafe"] == ["MISSING_PROFILE"]


def test_currency():
    assert post(profile | dict(currency="KHR"))["status"] == "unavailable"
    assert (
        post(financial | dict(currency="KHR"), "financial-analysis")["scenarios"][
            "base"
        ]["currency"]
        == "KHR"
    )


def test_loss():
    a = calculate(Finance(**(financial | dict(monthly_revenue=0, monthly_cogs=0))))
    assert (
        a["operating_profit"] == -560
        and a["payback_months"] is None
        and a["runway_months"] == 3.17
        and a["closing_cash_12m"][-1] == -5300
    )


def test_goal():
    assert not calculate(Finance(**(financial | dict(expected_monthly_income=99999))))[
        "income_compatible"
    ]


def test_margin():
    assert (
        calculate(Finance(**(financial | dict(contribution_margin=0))))[
            "break_even_revenue"
        ]
        is None
    )


def test_risk():
    a = calculate(Finance(**financial))
    assert (
        assess(a, 250, tolerance="LOW")["level"] == "MEDIUM"
        and assess(a, 250, tolerance="HIGH")["level"] == "LOW"
    )
    assert (
        assess(a, 250, dict(nearby_pois=100, local_share=0.2))["factors"][0]["code"]
        == "CONCENTRATION"
    )
    assert not assess(a, 250, dict(nearby_pois=100, local_share=0.01))["factors"]


def test_no_records():
    assert post(profile | dict(radius_m=1))["status"] == "unavailable"


def test_legacy():
    a = c.post(
        "/recommend",
        json=dict(
            investment_budget=100000, max_rent=3000, available_space=500, top_n=12
        ),
    ).json()
    assert len(a["recommendations"]) == 12 and all(
        i["budget_score"] == 100 for i in a["recommendations"]
    )


def test_unknown():
    post(location, "competition-analysis", 422)


def test_model():
    post(dict(city=2), "profitability-prediction", 422)


def test_weights():
    with pytest.raises(ValueError):
        validate_weights(weights | dict(budget=1))


def test_auth(monkeypatch):
    monkeypatch.setenv("SMARTROBOR_TOKEN", "test")
    assert c.get("/health").status_code == 401
    assert c.get("/health", headers={"Authorization": "Bearer test"}).status_code == 200
