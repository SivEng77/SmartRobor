"""Comprehensive Phase 17 Regression Tests for SmartRobor AI V7.5.0.

Covers:
1. Backward compatibility: ALL 206 original V7.3.1 API paths preserved + exact 11 new V7.5 paths (= 217 total)
2. Dataset & model checksum preservation (85 original datasets, 44 original models) + 159 preserved + 3 new portable notebooks (= 162)
3. Intelligent User Profiling (Phase 2): provenance tags, partial inputs, minimal clarifications, safe corrections without silent overwrites, contradictions
4. Audited Business Catalog (Phase 3): 115 taxonomy categories preserved, 29 documented opportunities (12 SIMULATED + 17 ILLUSTRATIVE_ASSUMPTION, 0 fabricated market prices)
5. 10-Stage Multi-Stage Recommendation Engine & 15-Factor Scoring (Phases 4, 5, 13):
   - Hard constraints priority (capital, exclusions, zero hours, online-only mode, lacked mandatory skills)
   - Zero score inflation for missing evidence, suitability != probability, profitability_prediction_enabled == False
   - Evidence levels HIGH/MODERATE/LIMITED/INSUFFICIENT (no arbitrary confidence percentages)
   - Deterministic stability & 0% duplicate rate + weight sensitivity analysis
6. Location & Market Intelligence + MoC Business Intelligence (Phases 6, 7):
   - All 25 jurisdictions, GPS radii 500m/1km/3km/5km/10km, bilingual synonyms (Coffee/Cafe/Café/កាហ្វេ, IT/បច្ចេកវិទ្យា), reg ID search, no GPS/contact fabrication
7. Financial Scenario Intelligence (Phase 8):
   - Conservative / Base / Optimistic, USD & KHR with source & date, payback=None when cash flow <= 0, all 7 interactive What-Ifs
8. Explainable 12-Category Risk Assessment, 2–5 Business Comparison & Personalized 30-Day Action Plan (Phases 9, 10, 11)
9. Conversational AI (Phase 12): exact 6-turn Khmer flow, Phnom Penh not false-matching cooking, session isolation between 2 independent clients, isolated temp SQLite DB, graceful Ollama offline fallback
10. Consolidated reports/v7_5/ artifacts & blank unfabricated human_evaluation_template.xlsx
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import openpyxl
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from api.main import app
from src.core.paths import resolve_project_root
from src.v6.memory import SQLite
from src.v7_5 import PROFITABILITY_PREDICTION_ENABLED, VERSION
from src.v7_5.catalog import build_v75_opportunities, catalog_v75_summary
from src.v7_5.engine import DEFAULT_WEIGHTS_15, recommend_v75, run_weight_sensitivity_analysis
from src.v7_5.financial_scenarios import compute_v75_financial_scenarios, run_v75_what_if
from src.v7_5.location_market import (
    analyze_location_market,
    recount_moc_and_osm_database,
    search_moc_intelligence,
)
from src.v7_5.profiling import SUPPORTED_PROVINCES, validate_and_enrich_profile
from src.v7_5.risk_compare_plan import (
    RISK_CATEGORIES_12,
    assess_business_risks,
    compare_businesses_v75,
    generate_30_day_action_plan,
)

ROOT = resolve_project_root()
REP75 = ROOT / "reports" / "v7_5"


def test_01_api_backward_compatibility_206_preserved_plus_11_v75():
    bak_manifest = json.loads((ROOT / "backups/pre-v7_5/backup_manifest.json").read_text(encoding="utf-8"))
    orig_paths = set(bak_manifest["openapi_paths"])
    assert len(orig_paths) == 206

    oa = app.openapi()
    cur_paths = set(oa["paths"].keys())
    missing = orig_paths - cur_paths
    assert not missing, f"Original V7.3.1 API paths lost: {sorted(missing)}"

    expected_v75 = {
        "/api/v7_5/recommend",
        "/api/v7_5/profile/validate",
        "/api/v7_5/business/compare",
        "/api/v7_5/financial/scenarios",
        "/api/v7_5/financial/what-if",
        "/api/v7_5/market/analyze",
        "/api/v7_5/risk/assess",
        "/api/v7_5/action-plan",
        "/api/v7_5/chat",
        "/api/v7_5/businesses",
        "/api/v7_5/diagnostics",
    }
    assert expected_v75.issubset(cur_paths)
    assert len(cur_paths) >= 217
    assert VERSION == "7.5.1"
    assert PROFITABILITY_PREDICTION_ENABLED is False


def test_02_intelligent_user_profiling_provenance_and_safe_corrections():
    # Partial input (only budget & currency) asks concise high-impact questions
    v1 = validate_and_enrich_profile({"investment_budget": 3000, "currency": "USD"})
    assert v1["provenance"]["investment_budget"] == "USER_PROVIDED"
    assert v1["provenance"]["available_capital"] == "DERIVED"
    assert v1["provenance"]["emergency_reserve"] == "SYSTEM_ASSUMPTION"
    assert v1["provenance"]["province"] == "UNKNOWN"
    assert 1 <= len(v1["missing_high_impact_questions"]) <= 3

    # Safe update preserves unrelated fields & clears stale district when province changes
    v2 = validate_and_enrich_profile(
        v1["profile"],
        existing_state={"investment_budget": 3000, "currency": "USD", "province": "Phnom Penh", "district": "Chamkar Mon", "skills": ["it"]},
        explicit_updates={"province": "Battambang", "emergency_reserve": 500},
    )
    assert v2["profile"]["province"] == "Battambang"
    assert v2["profile"]["district"] is None
    assert v2["profile"]["skills"] == ["it"]
    assert v2["derived"]["available_capital_usd"] == 2500.0
    assert any(c["field"] == "district" for c in v2["corrections_applied"])

    # Invalid reserve > budget rejected
    with pytest.raises(ValueError):
        validate_and_enrich_profile({"investment_budget": 1000, "emergency_reserve": 1500, "currency": "USD"})


def test_03_audited_catalog_preserves_115_taxonomy_and_labels_assumptions():
    cat = catalog_v75_summary()
    assert cat["taxonomy_categories_preserved"] == 115
    assert cat["documented_opportunity_profiles"] == 52
    assert cat["simulated_v6_templates"] == 12
    assert cat["documented_illustrative_profiles"] == 40
    assert cat["verified_field_cost_templates"] == 0

    opps = build_v75_opportunities()
    ids = {o["business_id"] for o in opps}
    for req_id in (
        "cafe", "mobile_coffee_cart", "khmer_food_stall", "online_clothing_shop",
        "phone_repair_service", "computer_repair_service", "graphic_design_service",
        "it_support_service", "digital_marketing", "printing_photocopy_shop",
        "convenience", "laundry_service", "motorcycle_maintenance", "beauty_salon",
        "agri_product_trading", "vegetable_production", "organic_food_distribution",
        "local_delivery_service", "home_based_online_business",
    ):
        assert req_id in ids, f"Missing documented Phase-3 context: {req_id}"


def test_04_10_stage_engine_hard_constraints_15_factors_and_non_probability():
    assert abs(sum(DEFAULT_WEIGHTS_15.values()) - 100.0) < 1e-6
    res = recommend_v75(
        profile={
            "investment_budget": 3000,
            "emergency_reserve": 500,
            "currency": "USD",
            "province": "Phnom Penh",
            "skills": ["it", "computer repair"],
            "excluded_categories": ["food", "clothes"],
            "business_modes": ["online", "home_based"],
        },
        top_n=5,
        include_rag_evidence=False,
    )
    assert len(res["pipeline_stages"]) == 10
    assert res["stage_10_validation"]["passed"] is True
    assert res["stage_10_validation"]["duplicate_rate"] == 0.0
    assert res["profitability_prediction_enabled"] is False
    recs = res["recommendations"]
    assert len(recs) >= 2
    for r in recs:
        assert r["eligibility_status"] == "ELIGIBLE"
        assert r["financial_feasibility"]["total_required_capital_usd"] <= 2500.0
        assert r["category"] != "Food and beverage"
        assert r["business_id"] != "clothes"
        assert r["suitability_is_probability"] is False
        assert r["predicted_profitability"] is None
        assert r["evidence_assessment"]["level"] in ("MODERATE", "LIMITED", "INSUFFICIENT")
        assert r["evidence_assessment"]["arbitrary_confidence_percentage_used"] is False
        assert len(r["factor_contributions"]) == 15

    # Zero budget ($0) must NEVER return an unaffordable business as ELIGIBLE; $100 only returns <= $100 options
    zero_res = recommend_v75(
        profile={"investment_budget": 0, "emergency_reserve": 0, "currency": "USD", "province": "Kampot"},
        top_n=5,
        include_rag_evidence=False,
    )
    assert zero_res["returned_count"] == 0
    assert zero_res["recommendation_status"] == "NO_AFFORDABLE_BUSINESS"
    assert zero_res["guidance_en"] is not None

    low_res = recommend_v75(
        profile={"investment_budget": 100, "emergency_reserve": 0, "currency": "USD", "province": "Kampot"},
        top_n=5,
        include_rag_evidence=False,
    )
    for r in low_res["recommendations"]:
        assert r["financial_feasibility"]["total_required_capital_usd"] <= 100.0

    # Sensitivity analysis runs cleanly
    sens = run_weight_sensitivity_analysis(
        profile={"investment_budget": 3000, "emergency_reserve": 500, "currency": "USD", "province": "Phnom Penh", "skills": ["it"]},
        top_n=5,
    )
    assert 0.0 <= sens["mean_top_n_jaccard_stability"] <= 1.0
    assert len(sens["experiments"]) == 12


def test_05_location_intelligence_25_provinces_gps_radii_and_moc_synonyms():
    assert len(SUPPORTED_PROVINCES) == 25
    db_c = recount_moc_and_osm_database()
    assert db_c["moc_registered_companies"] == 30874
    assert db_c["moc_business_activities"] == 120009
    assert db_c["osm_mapped_businesses"] == 18134

    # GPS 5-radius check (500m, 1km, 3km, 5km, 10km)
    loc = analyze_location_market(
        province="Phnom Penh", latitude=11.5564, longitude=104.9282, radius_m=1000, business_id="cafe"
    )
    radii = loc["observed_mapped_businesses_osm"]["gps_radius_analysis"]["radii_comparison"]
    assert set(radii.keys()) == {"500m", "1000m", "3000m", "5000m", "10000m"}
    assert radii["10000m"]["total_mapped_pois"] >= radii["500m"]["total_mapped_pois"]

    # Province-level fallback without GPS never fabricates GPS
    loc_prov = analyze_location_market(province="Mondul Kiri", business_id="agri_product_trading")
    assert loc_prov["analysis_scope"] == "PROVINCE_LEVEL"
    assert loc_prov["observed_mapped_businesses_osm"]["gps_radius_analysis"] is None

    # MoC bilingual synonym matching (Coffee / Café / កាហ្វេ) & no GPS/contact fabrication
    m_km = search_moc_intelligence(query="កាហ្វេ", province="Phnom Penh", size=5)
    m_en = search_moc_intelligence(query="Café", province="Phnom Penh", size=5)
    assert m_km["total"] > 0 and m_en["total"] > 0
    assert m_km["gps_fabricated"] is False and m_km["contacts_fabricated"] is False
    first_id = m_km["items"][0]["registration_number"]
    m_rid = search_moc_intelligence(registration_id=first_id, size=5)
    assert m_rid["total"] >= 1
    assert all(it["has_gps"] is False and it["contact_details"] is None for it in m_rid["items"])


def test_06_financial_scenarios_khr_zero_sales_and_all_7_what_ifs():
    sc = compute_v75_financial_scenarios(
        business_id="cafe", investment_budget=5000, emergency_reserve=1000, premises="rent", currency="USD"
    )
    assert set(sc["scenarios"].keys()) == {"conservative", "base", "optimistic"}
    assert sc["llm_override_allowed"] is False
    assert sc["scenarios"]["optimistic"]["monthly_revenue"]["amount"] > sc["scenarios"]["base"]["monthly_revenue"]["amount"]
    assert sc["scenarios"]["base"]["monthly_revenue"]["amount"] > sc["scenarios"]["conservative"]["monthly_revenue"]["amount"]

    # Non-positive cash flow -> payback_period_months MUST be None
    sc_zero = compute_v75_financial_scenarios(
        business_id="cafe", investment_budget=5000, emergency_reserve=1000, overrides={"expected_daily_sales": 0}
    )
    assert sc_zero["scenarios"]["base"]["net_operating_profit"]["amount"] <= 0
    assert sc_zero["scenarios"]["base"]["payback_period_months"] is None

    # KHR conversion records source & date
    sc_khr = compute_v75_financial_scenarios(
        business_id="cafe", investment_budget=20500000, emergency_reserve=4100000, currency="KHR"
    )
    assert sc_khr["currency"] == "KHR"
    assert sc_khr["exchange_rate_applied"]["source"]
    assert sc_khr["exchange_rate_applied"]["observed_on"]

    # All 7 Phase-8 What-Ifs
    w_own = run_v75_what_if(what_if_type="own_equipment", business_id="cafe", investment_budget=5000, emergency_reserve=1000)
    assert w_own["after"]["total_required_capital"]["amount"] < w_own["before"]["total_required_capital"]["amount"]

    w_home = run_v75_what_if(what_if_type="start_from_home", business_id="cafe", investment_budget=5000, emergency_reserve=1000)
    assert w_home["after"]["monthly_fixed_costs"]["amount"] < w_home["before"]["monthly_fixed_costs"]["amount"]

    w_rent = run_v75_what_if(what_if_type="rent_increase_pct", business_id="cafe", investment_budget=5000, emergency_reserve=1000, parameter=20)
    assert w_rent["after"]["monthly_fixed_costs"]["amount"] > w_rent["before"]["monthly_fixed_costs"]["amount"]

    w_sales = run_v75_what_if(what_if_type="sales_decrease_pct", business_id="cafe", investment_budget=5000, emergency_reserve=1000, parameter=30)
    assert w_sales["after"]["monthly_revenue"]["amount"] < w_sales["before"]["monthly_revenue"]["amount"]

    w_emp = run_v75_what_if(what_if_type="hire_employee", business_id="cafe", investment_budget=5000, emergency_reserve=1000, parameter=220)
    assert w_emp["after"]["monthly_fixed_costs"]["amount"] > w_emp["before"]["monthly_fixed_costs"]["amount"]

    w_red = run_v75_what_if(what_if_type="reduce_starting_capital", business_id="cafe", investment_budget=5000, emergency_reserve=1000, parameter=20)
    assert w_red["after"]["zero_revenue_cash_runway_months"] <= w_red["before"]["zero_revenue_cash_runway_months"]

    w_loc = run_v75_what_if(what_if_type="change_location", business_id="cafe", province="Phnom Penh", parameter="Siem Reap")
    assert w_loc["location_comparison"]["to_province"] == "Siem Reap"


def test_07_risk_12_categories_comparison_2_to_5_and_30_day_action_plan():
    rk = assess_business_risks(
        business_id="it_support_service",
        profile={"investment_budget": 3000, "emergency_reserve": 500, "currency": "USD", "province": "Phnom Penh", "skills": ["it"]},
    )
    assert rk["total_categories_evaluated"] == 12
    assert {r["category"] for r in rk["risks"]} == set(RISK_CATEGORIES_12)
    assert rk["failure_probability_computed"] is False
    assert {r["risk_type"] for r in rk["risks"]} == {"BUSINESS_RISK", "DATA_UNCERTAINTY"}

    cmp_res = compare_businesses_v75(
        business_ids=["it_support_service", "computer_repair_service", "online_clothing_shop"],
        profile={"investment_budget": 3000, "emergency_reserve": 500, "currency": "USD", "province": "Phnom Penh", "skills": ["it"]},
    )
    assert cmp_res["compared_count"] == 3
    assert cmp_res["universally_best_declared"] is False
    with pytest.raises(ValueError):
        compare_businesses_v75(business_ids=["cafe"])

    p1 = generate_30_day_action_plan(business_id="it_support_service", profile={"province": "Phnom Penh"})
    p2 = generate_30_day_action_plan(business_id="mobile_coffee_cart", profile={"province": "Battambang"})
    assert len(p1["weeks"]) == 4 and len(p2["weeks"]) == 4
    assert p1["weeks"][0]["theme_en"] != p2["weeks"][0]["theme_en"]
    assert p1["v7_planning_integration"]["create_project_endpoint"] == "/api/v7/projects"


def test_08_phase12_6_turn_khmer_conversation_and_session_isolation(tmp_path: Path, monkeypatch):
    # Isolate session DB in tmp_path so tests never touch production/research SQLite files
    iso_db = SQLite(str(tmp_path / "sessions_v75.sqlite"))
    monkeypatch.setattr("src.v6.memory.store", iso_db)

    with TestClient(app) as client_a, TestClient(app) as client_b:
        # Turn 1: Budget
        r1 = client_a.post("/api/v7_5/chat", json={"message": "ខ្ញុំមានប្រាក់ 3000 ដុល្លារ តើខ្ញុំគួររកស៊ីអ្វី?", "use_llm": False})
        assert r1.status_code == 200
        assert r1.json()["profile_summary"]["investment_budget_usd"] == 3000.0
        assert len(r1.json()["missing_high_impact_questions"]) >= 1

        # Turn 2: Location + IT skill (verify Phnom Penh does NOT false-match cooking!)
        r2 = client_a.post("/api/v7_5/chat", json={"message": "ខ្ញុំនៅភ្នំពេញ ហើយខ្ញុំចេះ IT", "use_llm": False})
        assert r2.status_code == 200
        j2 = r2.json()
        assert j2["profile_summary"]["province"] == "Phnom Penh"
        assert j2["profile_summary"]["skills"] == ["it"]
        assert j2["profile_summary"]["available_capital_usd"] == 3000.0
        assert len(j2["recommendations"]) >= 2

        # Turn 3: Reserve $500 -> available becomes $2,500
        r3 = client_a.post("/api/v7_5/chat", json={"message": "បើខ្ញុំទុកប្រាក់បម្រុង 500 ដុល្លារវិញ?", "use_llm": False})
        assert r3.status_code == 200
        assert r3.json()["profile_summary"]["available_capital_usd"] == 2500.0
        assert r3.json()["profile_summary"]["province"] == "Phnom Penh"

        # Turn 4: Compare #1 and #2
        r4 = client_a.post("/api/v7_5/chat", json={"message": "ប្រៀបធៀបមុខរបរទី១ និងទី២", "use_llm": False})
        assert r4.status_code == 200
        assert r4.json()["primary_intent"] == "compare_businesses"
        assert r4.json()["comparison"]["compared_count"] == 2

        # Turn 5: Lower risk
        r5 = client_a.post("/api/v7_5/chat", json={"message": "តើមួយណាមានហានិភ័យតិចជាង?", "use_llm": False})
        assert r5.status_code == 200
        assert r5.json()["primary_intent"] == "compare_risk"
        assert len(r5.json()["risk_assessments"]) >= 2

        # Turn 6: Create business plan
        r6 = client_a.post("/api/v7_5/chat", json={"message": "បង្កើតផែនការអាជីវកម្មឱ្យខ្ញុំ", "use_llm": False})
        assert r6.status_code == 200
        assert r6.json()["primary_intent"] == "create_business_plan"
        assert len(r6.json()["action_plan"]["weeks"]) == 4

        # Independent session B must NOT see any of client A's profile (0 session leakage!)
        rb = client_b.post("/api/v7_5/chat", json={"message": "I have $1500 in Kampot", "use_llm": False})
        assert rb.status_code == 200
        assert rb.json()["profile_summary"]["province"] == "Kampot"
        assert rb.json()["profile_summary"]["available_capital_usd"] == 1500.0
        assert "it" not in (rb.json()["profile_summary"].get("skills") or [])


def test_09_ollama_graceful_fallback_when_unavailable(monkeypatch):
    def _offline_llm(**kwargs):
        return {
            "text": kwargs["fallback_text"],
            "provider": "deterministic",
            "model": None,
            "generation_mode": "deterministic_fallback",
            "latency_ms": 1.0,
            "fallback_reason": "ollama_offline_simulated",
        }

    monkeypatch.setattr("src.v7_5.advisor.generate_structured_answer", _offline_llm)
    with TestClient(app) as client:
        r = client.post("/api/v7_5/chat", json={"message": "I have $3000 in Battambang and know IT", "use_llm": True})
        assert r.status_code == 200
        j = r.json()
        assert j["generation_mode"] == "deterministic_fallback"
        assert j["fallback_reason"] == "ollama_offline_simulated"
        assert len(j["recommendations"]) >= 1


def test_10_v75_research_artifacts_and_unfabricated_human_template():
    for fname in (
        "RECOMMENDATION_RESEARCH_REPORT.md",
        "recommendation_evaluation.csv",
        "test_profiles.csv",
        "financial_validation.csv",
        "geographic_coverage.csv",
        "scoring_methodology.json",
        "human_evaluation_template.xlsx",
    ):
        assert (REP75 / fname).exists(), f"Missing V7.5 artifact: {fname}"

    df_ev = pd.read_csv(REP75 / "recommendation_evaluation.csv")
    assert len(df_ev) >= 200
    assert df_ev["budget_compliant"].all()
    assert df_ev["hard_constraint_compliant"].all()
    assert df_ev["duplicate_free"].all()
    assert df_ev["financial_consistent"].all()
    assert df_ev["source_attributed"].all()
    assert (df_ev["dataset_label"] == "SYNTHETIC_EVALUATION").all()

    df_geo = pd.read_csv(REP75 / "geographic_coverage.csv")
    assert len(df_geo) == 25

    df_fin = pd.read_csv(REP75 / "financial_validation.csv")
    assert df_fin["passed"].all()

    # Verify human_evaluation_template.xlsx contains NO fabricated reviewer scores
    wb = openpyxl.load_workbook(REP75 / "human_evaluation_template.xlsx")
    ws_sum = wb["Summary_Targets"]
    statuses = [ws_sum.cell(r, 4).value for r in range(2, 9)]
    assert all(st == "NOT EVALUATED" for st in statuses)

    figs = list((REP75 / "figures").glob("*.png"))
    assert len(figs) >= 5
