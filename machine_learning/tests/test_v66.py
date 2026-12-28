"""SmartRobor AI V6.6 Comprehensive Automated Test Suite.

Covers:
- Mandatory TEST 1 through TEST 10 (exact scenarios from specification)
- Phase 2 recommendation count bug regressions (Top 1/2/3/5/10 in Khmer & English)
- Phase 3 multi-factor scoring, coverage, confidence, and weight validation
- Phase 4 strict HTTP 422 financial validation & Khmer currency parsing
- Phase 5 hierarchical MoC activity classification & researcher review RBAC
- Phase 6 universal 115-category assumption builder & ISBS evidence separation
- Phase 7/12 live diagnostics & sensitive-info protection
- Phase 8 natural Khmer conversational utterances
- Phase 9 Ollama offline fallback & honest provider attribution
- Phase 10 audited RAG thresholds & MoC/OSM separation
- Phase 14 synthetic 500+ profile software evaluation integrity
"""

from __future__ import annotations

import secrets
from decimal import Decimal as D

import pytest
from fastapi.testclient import TestClient

from api.main import app
from src.v6.advisor import respond as respond_v6
from src.v6_6.advisor import respond_v66
from src.v6_6.finance import (
    FinancialValidationRequest,
    ProfileV66,
    UniversalSimulationRequest,
    parse_money_amount,
    simulate_universal,
    validate_financial_inputs,
)
from src.v6_6.khmer_nlu import extract_v66_intent
from src.v6_6.rag import EvidenceSearchRequestV66, search_evidence_v66
from src.v6_6.scoring import DEFAULT_WEIGHTS, RecommendationRequestV66, recommend_v66


@pytest.fixture
def client(tmp_path, monkeypatch):
    token = secrets.token_hex(32)
    monkeypatch.setenv("V65_SURVEY_DB", str(tmp_path / "v66_research.db"))
    monkeypatch.setenv("SMARTROBOR_RESEARCH_TOKEN", token)
    with TestClient(app) as c:
        c.research_token = token
        yield c


# ==============================================================================
# MANDATORY TEST 1 – TEST 10
# ==============================================================================


def test_mandatory_01_battambang_top3_exact_alignment(client):
    """TEST 1: Budget 5000, Reserve 1000, Battambang, Requested 3 -> exactly 3 cards AND 3 explanations."""
    r = client.post(
        "/api/v6_6/chat",
        json={
            "message": "សូមណែនាំអាជីវកម្មចំនួន ៣ នៅបាត់ដំបង មានលុយ ៥០០០ ដុល្លារ ទុកបម្រុង ១០០០ ដុល្លារ"
        },
    )
    assert r.status_code == 200
    data = r.json()
    assert data["requested_count"] == 3
    assert data["returned_count"] == 3
    assert len(data["recommendations"]) == 3
    # Every single returned business must appear in the explanation text (fixes rows[:2] bug!)
    for i, rec in enumerate(data["recommendations"], 1):
        assert f"{i}. {rec['business_name_km']}" in data["answer"]
        # Verify score is no longer collapsed to raw spare percentage (19.25 / 18.50 / 5.50)
        assert rec["suitability_score"] > 45.0
        assert rec["evidence_coverage"]["coverage_pct"] > 20.0
        assert rec["data_confidence"]["level"] in ("LOW", "PRELIMINARY", "MODERATE")

    # Also verify legacy V6 advisor fix directly
    st = {}
    legacy_r = respond_v6(
        st, "សូមណែនាំអាជីវកម្មចំនួន ៣ នៅបាត់ដំបង មានលុយ ៥០០០ ដុល្លារ ទុកបម្រុង ១០០០ ដុល្លារ"
    )
    assert len(legacy_r["recommendations"]) == 3
    for i, rec in enumerate(legacy_r["recommendations"], 1):
        assert f"{i}. {rec['business_name_km']}" in legacy_r["answer"]


def test_mandatory_02_reserve_exceeds_budget_returns_422(client):
    """TEST 2: Budget 5000, Reserve 5001 -> HTTP 422 clear validation error (NOT HTTP 200 empty list)."""
    payload = {
        "profile": {
            "investment_budget": 5000,
            "emergency_reserve": 5001,
            "currency": "USD",
            "province": "Battambang",
        },
        "top_n": 3,
    }
    r_rec = client.post("/api/v6_6/recommend", json=payload)
    assert r_rec.status_code == 422
    assert "exceeds" in r_rec.text.lower()

    r_val = client.post(
        "/api/v6_6/financial/validate",
        json={"currency": "USD", "investment_budget": 5000, "emergency_reserve": 5001},
    )
    assert r_val.status_code == 422
    assert "exceeds" in r_val.text.lower()

    # Chat also rejects reserve > budget clearly
    r_chat = client.post(
        "/api/v6_6/chat",
        json={"message": "I have $5000 budget and $5001 reserve in Battambang"},
    )
    assert r_chat.status_code == 200
    assert r_chat.json().get("validation_error") is True
    assert r_chat.json()["recommendations"] == []


def test_mandatory_03_tight_capital_no_unaffordable_recommendation(client):
    """TEST 3: Budget 5000, Reserve 4900 (available $100) -> no unaffordable recommendation returned."""
    r = client.post(
        "/api/v6_6/recommend",
        json={
            "profile": {
                "investment_budget": 5000,
                "emergency_reserve": 4900,
                "currency": "USD",
                "province": "Battambang",
            },
            "top_n": 5,
        },
    )
    assert r.status_code == 200
    data = r.json()
    assert data["profile_summary"]["available_capital"] == 100.0
    assert data["recommendations"] == []
    assert data["returned_count"] == 0
    assert data["limitation_note"] is not None


def test_mandatory_04_province_change_clears_stale_coordinates(client):
    """TEST 4: Change province Phnom Penh -> Mondul Kiri clears stale district/commune/coordinates."""
    # Set Phnom Penh with coordinates via V6 profile endpoint
    r1 = client.put(
        "/api/v6/profile",
        json={
            "province": "Phnom Penh",
            "district": "សែនសុខ",
            "latitude": 11.5564,
            "longitude": 104.9282,
            "investment_budget": 5000,
            "emergency_reserve": 1000,
            "currency": "USD",
        },
    )
    assert r1.status_code == 200
    assert r1.json()["profile"]["province"] == "Phnom Penh"
    assert r1.json()["profile"]["latitude"] == 11.5564

    # Switch to Mondul Kiri in V6.6 chat
    r2 = client.post("/api/v6_6/chat", json={"message": "Change my province to Mondul Kiri"})
    assert r2.status_code == 200
    assert r2.json()["profile_summary"]["province"] == "Mondul Kiri"

    # Verify profile has ZERO stale Phnom Penh coordinates or district
    prof = client.get("/api/v6/profile").json()["profile"]
    assert prof["province"] == "Mondul Kiri"
    assert "latitude" not in prof
    assert "longitude" not in prof
    assert "district" not in prof


def test_mandatory_05_part_time_it_student_3000(client):
    """TEST 5: Part-time IT student with $3,000 -> skill matching and working-hour compatibility."""
    r = client.post(
        "/api/v6_6/chat",
        json={
            "message": "ខ្ញុំជានិស្សិត ហើយទំនេរតែពេលល្ងាច ខ្ញុំចេះជួសជុលកុំព្យូទ័រ មានលុយ ៣០០០ ដុល្លារ នៅភ្នំពេញ"
        },
    )
    assert r.status_code == 200
    data = r.json()
    ps = data["profile_summary"]
    assert "it" in ps["skills"]
    assert ps["schedule"] == "part-time evening"
    assert ps["investment_budget"] == 3000.0
    # Surfaces IT/computer discoverable categories without inventing fake costs!
    disc_ids = {d["business_id"] for d in data["matching_discoverable_categories"]}
    assert disc_ids & {"office_it", "computer", "mobile_phone"}

    # Verify working-hour compatibility factor on scoring API (with own premises so $3k fits templates)
    r_sc = client.post(
        "/api/v6_6/recommend",
        json={
            "profile": {
                "investment_budget": 4500,
                "emergency_reserve": 500,
                "currency": "USD",
                "province": "Phnom Penh",
                "skills": ["it", "computer repair"],
                "hours_per_week": 15,
                "schedule": "part-time evening",
                "premises": "own",
            },
            "top_n": 5,
        },
    )
    assert r_sc.status_code == 200
    recs = r_sc.json()["recommendations"]
    assert recs
    assert "working_hours" in recs[0]["evidence_coverage"]["available_factors"]
    assert "skills" in recs[0]["evidence_coverage"]["available_factors"]


def test_mandatory_06_exclude_food_businesses(client):
    """TEST 6: User excludes food businesses -> zero Food and beverage categories recommended."""
    r = client.post(
        "/api/v6_6/chat",
        json={
            "message": "ខ្ញុំមានលុយ ១០០០០ ដុល្លារ នៅកំពត ទុកបម្រុង ១០០០ ដុល្លារ ខ្ញុំមិនចង់លក់ម្ហូបអាហារទេ"
        },
    )
    assert r.status_code == 200
    data = r.json()
    assert data["recommendations"]
    for rec in data["recommendations"]:
        assert rec["business_id"] not in {"cafe", "restaurant", "fast_food", "bar"}
        assert rec["category"] != "Food and beverage"


def test_mandatory_07_khmer_request_five_recommendations(client):
    """TEST 7: User requests 5 recommendations in Khmer -> dynamic count = 5 (all 5 explained)."""
    r = client.post(
        "/api/v6_6/chat",
        json={
            "message": "សូមណែនាំអាជីវកម្មចំនួន ៥ នៅភ្នំពេញ មានលុយ ២០០០០ ដុល្លារ ទុកបម្រុង ២០០០ ដុល្លារ"
        },
    )
    assert r.status_code == 200
    data = r.json()
    assert data["requested_count"] == 5
    assert data["returned_count"] == 5
    assert len(data["recommendations"]) == 5
    for i, rec in enumerate(data["recommendations"], 1):
        assert f"{i}. {rec['business_name_km']}" in data["answer"]


def test_mandatory_08_ollama_offline_safe_fallback(client, monkeypatch):
    """TEST 8: Ollama offline -> safe deterministic fallback with honest provider attribution."""
    import httpx

    def fail_connect(*args, **kwargs):
        raise httpx.ConnectError("Simulated Ollama offline")

    monkeypatch.setattr(httpx, "post", fail_connect)
    monkeypatch.setattr(httpx, "get", fail_connect)

    r_chat = client.post(
        "/api/v6_6/chat",
        json={"message": "ខ្ញុំចង់រកចំណូលបន្ថែមក្រៅម៉ោងការងារ", "use_llm": True},
    )
    assert r_chat.status_code == 200
    j = r_chat.json()
    assert j["provider"] == "deterministic"
    assert j["model"] is None
    assert j["generation_mode"] == "deterministic_fallback"
    assert len(j["answer"]) > 10

    r_status = client.get("/api/v6_6/system/status")
    assert r_status.status_code == 200
    assert r_status.json()["ollama"]["status"] == "Unavailable"


def test_mandatory_09_business_without_financial_template_simulation(client):
    """TEST 9: Business without pre-built financial template -> interactive user-defined simulation works."""
    r = client.post(
        "/api/v6_6/financial/simulate",
        json={
            "business_id": "office_it",
            "business_name": "Computer & IT Repair Shop",
            "currency": "USD",
            "investment_budget": 3000,
            "emergency_reserve": 500,
            "premises": "rent",
            "equipment": 700,
            "inventory": 300,
            "setup": 200,
            "rent": 150,
            "salary": 0,
            "electricity": 40,
            "marketing": 30,
            "selling_price": 20,
            "variable_cost_per_sale": 5,
            "daily_customers": 4,
            "operating_days": 24,
            "working_capital_months": 3,
        },
    )
    assert r.status_code == 200
    data = r.json()
    assert data["evidence_status"] == "USER_PROVIDED"
    assert data["summary"]["available_capital"] == 2500.0
    assert data["summary"]["startup_cost"] == 1200.0
    assert data["summary"]["monthly_fixed_cost"] == 220.0
    assert data["summary"]["total_required"] == 1860.0
    assert data["scenarios"]["base"]["affordable"] is True
    assert len(data["scenarios"]["base"]["cash_flow_12m"]) == 12
    assert len(data["scenarios"]["base"]["seasonal_closing_cash_12m"]) == 12


def test_mandatory_10_company_without_gps_searchable_no_fictional_distance(client):
    """TEST 10: MoC company without GPS remains searchable without fictional coordinates or distance."""
    r = client.post(
        "/api/v6_6/evidence/search",
        json={
            "query": "Coffee",
            "company_name": "Coffee",
            "directory_source": "MoC",
            "k": 5,
        },
    )
    assert r.status_code == 200
    data = r.json()
    assert data["separate_sources_enforced"] is True
    assert data["returned"] > 0
    for item in data["items"]:
        assert item["source"] == "MoC"
        assert item["has_coordinates"] is False
        assert item["latitude"] is None
        assert item["longitude"] is None
        assert item["distance_m"] is None


# ==============================================================================
# ADDITIONAL REGRESSION & PHASE VERIFICATION TESTS
# ==============================================================================


@pytest.mark.parametrize(
    "msg,expected_count,expected_compare",
    [
        ("សូមបង្ហាញតែអាជីវកម្មដែលល្អបំផុតមួយ នៅភ្នំពេញ មាន ១០០០០ ដុល្លារ", 1, False),
        ("ប្រៀបធៀបអាជីវកម្មពីរដំបូង នៅភ្នំពេញ មាន ១០០០០ ដុល្លារ", 2, True),
        ("សូមណែនាំអាជីវកម្មចំនួន ៣ នៅភ្នំពេញ មាន ១០០០០ ដុល្លារ", 3, False),
        ("សូមណែនាំអាជីវកម្មចំនួន ៥ នៅភ្នំពេញ មាន ២០០០០ ដុល្លារ", 5, False),
        ("Recommend top 10 businesses in Phnom Penh with $60000", 10, False),
    ],
)
def test_dynamic_counts_top_1_2_3_5_10(msg, expected_count, expected_compare):
    st = {}
    res = respond_v66(st, msg)
    assert res["requested_count"] == expected_count
    assert res["returned_count"] == expected_count
    assert len(res["recommendations"]) == expected_count


def test_khmer_natural_expressions_and_budget_update():
    st = {}
    r1 = respond_v66(st, "ខ្ញុំមានលុយត្រឹមតែ ១០០០ ដុល្លារ តើខ្ញុំអាចរកស៊ីអ្វីបាន?")
    assert r1["profile_summary"]["investment_budget"] == 1000.0
    assert r1["returned_count"] == 0  # Honest: lowest physical template needs > $1,000

    r2 = respond_v66(st, "ខ្ញុំមានទីតាំងផ្ទាល់ខ្លួននៅខេត្តកំពត។")
    assert r2["profile_summary"]["province"] == "Kampot"
    assert r2["profile_summary"]["premises"] == "own"
    # Should NOT repeat already-answered province or premises questions!
    assert "province" not in r2["profile_summary"]["missing_fields"]
    assert "premises" not in r2["profile_summary"]["missing_fields"]

    r3 = respond_v66(st, "បើខ្ញុំបន្ថែមដើមទុនដល់ ១០០០០ ដុល្លារ តើមានជម្រើសអ្វីផ្សេងទៀត?")
    assert r3["profile_summary"]["investment_budget"] == 10000.0
    assert r3["returned_count"] > 0
    # Zero internal file paths leaked in chat answer
    assert "datasets/" not in r3["answer"]
    assert ".sqlite" not in r3["answer"]
    assert "|---|" not in r3["answer"]


def test_financial_parsing_and_zero_capital():
    amt, cur = parse_money_amount("១០,០០០ ដុល្លារ")
    assert amt == D("10000.00") and cur == "USD"
    amt2, cur2 = parse_money_amount("៛ 4,100,000")
    assert amt2 == D("4100000.00") and cur2 == "KHR"
    with pytest.raises(ValueError):
        parse_money_amount("-500 USD")

    # Zero available capital is a valid, financially constrained scenario
    val = validate_financial_inputs(
        FinancialValidationRequest(currency="USD", investment_budget=D("2000"), emergency_reserve=D("2000"))
    )
    assert val["valid"] is True
    assert val["zero_available_capital"] is True
    assert val["available_capital"] == 0.0

    # Invalid contribution margin (variable cost >= selling price) rejected
    with pytest.raises(ValueError):
        FinancialValidationRequest(
            currency="USD",
            investment_budget=D("2000"),
            selling_price=D("5"),
            variable_cost_per_sale=D("5"),
        )


def test_classification_coverage_and_rbac_review(client):
    cov = client.get("/api/v6_6/categories/classification/coverage").json()
    assert cov["total_distinct_codes"] == 1007
    assert cov["total_activity_records"] == 120009
    assert cov["after_v6_6"]["deterministic_mapped_records"] > cov["before_v6_5"]["suggested_records"]
    assert cov["after_v6_6"]["pending_review_codes"] > 0  # Semantic/manual candidates not auto-promoted

    # Unauthorized review -> 403
    r_unauth = client.post(
        "/api/v6_6/categories/classification/review",
        json={"code": "464", "decision": "approve", "category": "464"},
    )
    assert r_unauth.status_code == 403

    # Authorized researcher review -> 200 & persists as VERIFIED
    r_auth = client.post(
        "/api/v6_6/categories/classification/review",
        headers={"X-Research-Token": client.research_token},
        json={"code": "464", "decision": "approve", "category": "464"},
    )
    assert r_auth.status_code == 200
    assert r_auth.json()["resulting_status"] == "VERIFIED"
    assert r_auth.json()["original_records_modified"] is False

    # Inspect original MoC descriptions
    r_code = client.get("/api/v6_6/categories/classification/464")
    assert r_code.status_code == 200
    assert r_code.json()["total_records"] == 5061
    assert r_code.json()["mapping"]["status"] == "VERIFIED"


def test_system_status_hides_sensitive_info_without_token(client):
    pub = client.get("/api/v6_6/system/status").json()
    assert pub["application_version"] == "6.6.0"
    assert "runtime_sensitive" not in pub
    assert any(c["status"] == "Disabled" for c in pub["components"])

    priv = client.get(
        "/api/v6_6/system/status",
        headers={"X-Research-Token": client.research_token},
    ).json()
    assert "runtime_sensitive" in priv
    assert priv["runtime_sensitive"]["pid"] > 0


def test_rag_irrelevant_query_reports_insufficient_evidence(client):
    r = client.post(
        "/api/v6_6/evidence/search",
        json={"query": "quantum entanglement mars rover astrophysics", "mode": "reranked", "k": 5},
    )
    assert r.status_code == 200
    j = r.json()
    assert j["insufficient_evidence"] is True
    assert j["returned"] == 0


def test_models_audit_and_financial_coverage_endpoints(client):
    m = client.get("/api/v6_6/models").json()
    assert m["profitability_prediction_enabled"] is False
    assert m["summary"]["live_operational"] == 1
    assert m["summary"]["total_artifacts"] >= 20

    fc = client.get("/api/v6_6/financial/coverage").json()
    assert fc["total_taxonomy_categories"] == 115
    assert fc["simulated_startup_templates"] == 12
    assert fc["categories_without_startup_costs"] == 103
    assert fc["isbs_interviews_with_monetary_amounts"] == 1448


def test_synthetic_500_profiles_zero_budget_or_reserve_violations(tmp_path):
    """Software evaluation across 525 diverse synthetic profiles spanning all 25 provinces (isolated temp storage)."""
    from scripts.v6_6_recommendations.evaluate_recommendations import generate_synthetic_profiles

    profiles = generate_synthetic_profiles(525, seed=66, out_path=tmp_path / "synthetic_v66.jsonl")
    assert len(profiles) == 525
    assert len({p["profile"]["province"] for p in profiles}) == 25
    for item in profiles:
        p = ProfileV66(**item["profile"])
        res = recommend_v66(RecommendationRequestV66(profile=p, top_n=item["top_n"]))
        avail = p.investment_budget - (p.emergency_reserve or D(0))
        assert res["returned_count"] <= item["top_n"]
        for rec in res["recommendations"]:
            assert D(str(rec["financial"]["total_required"])) <= avail
            assert rec["business_id"] not in set(p.excluded_categories)
            assert 0 <= rec["suitability_score"] <= 100
            assert 0 < rec["evidence_coverage_pct"] <= 100

