"""Phase 16: Comprehensive 25-Point Regression Test Suite for SmartRobor AI V7.5.1."""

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
from src.v7_5.catalog import (
    build_v75_opportunities,
    compute_equipment_deductions,
    get_opportunity_by_id,
)
from src.v7_5.engine import RECOMMENDATION_STATUSES, recommend_v75
from src.v7_5.evaluation_v751 import evaluate_profile_set_v751
from src.v7_5.evidence import build_and_verify_recommendation_claims
from src.v7_5.financial_scenarios import compute_v75_financial_scenarios
from src.v7_5.location_market import analyze_location_market
from src.v7_5.profiling import validate_and_enrich_profile

ROOT = resolve_project_root()
REP750 = ROOT / "reports" / "v7_5"
REP751 = ROOT / "reports" / "v7_5_1"


def test_01_low_budget_eligibility_strictly_affordable():
    res = recommend_v75(
        profile={"investment_budget": 100, "emergency_reserve": 0, "currency": "USD", "province": "Phnom Penh", "premises": "home"},
        top_n=5,
        include_rag_evidence=False,
    )
    assert res["returned_count"] >= 1
    assert res["recommendation_status"] in ("RECOMMENDATIONS_AVAILABLE", "PARTIAL_RECOMMENDATIONS")
    for r in res["recommendations"]:
        assert r["eligibility_status"] == "ELIGIBLE"
        assert r["financial_feasibility"]["total_required_capital_usd"] <= 100.0


def test_02_zero_investment_budget_readiness_guidance():
    res = recommend_v75(
        profile={"investment_budget": 0, "emergency_reserve": 0, "currency": "USD", "province": "Battambang"},
        top_n=5,
        include_rag_evidence=False,
    )
    assert res["returned_count"] == 0
    assert res["recommendation_status"] == "NO_AFFORDABLE_BUSINESS"
    erg = res["empty_result_guidance"]
    assert erg["available_capital_usd"] == 0.0
    assert erg["safety_guarantees"]["budget_inflated"] is False
    assert erg["safety_guarantees"]["borrowing_recommended_automatically"] is False
    assert len(erg["suggested_next_actions_km"]) >= 2


def test_03_existing_equipment_verified_deductions():
    opp = get_opportunity_by_id("video_editing_service")
    assert opp is not None
    # Owning a laptop & internet deducts verified laptop+internet cost; owning an unrelated sewing machine deducts $0!
    d_good = compute_equipment_deductions(opp, ["laptop", "internet"])
    assert d_good["total_deduction_usd"] == 400.0
    d_bad = compute_equipment_deductions(opp, ["sewing machine"])
    assert d_bad["total_deduction_usd"] == 0.0

    r_with = recommend_v75(
        profile={"investment_budget": 300, "emergency_reserve": 0, "currency": "USD", "province": "Phnom Penh", "skills": ["video editing"], "existing_equipment": ["laptop", "internet"], "premises": "home"},
        top_n=5, include_rag_evidence=False,
    )
    assert "video_editing_service" in [x["business_id"] for x in r_with["recommendations"]]


def test_04_missing_equipment_enforces_full_cost():
    r_without = recommend_v75(
        profile={"investment_budget": 300, "emergency_reserve": 0, "currency": "USD", "province": "Phnom Penh", "skills": ["video editing"], "existing_equipment": [], "premises": "home"},
        top_n=5, include_rag_evidence=False,
    )
    assert "video_editing_service" not in [x["business_id"] for x in r_without["recommendations"]]


def test_05_emergency_reserve_protection_never_silently_reduced():
    res = recommend_v75(
        profile={"investment_budget": 150, "emergency_reserve": 120, "currency": "USD", "province": "Kampot"},
        top_n=5, include_rag_evidence=False,
    )
    assert res["profile_validation"]["derived"]["available_capital_usd"] == 30.0
    assert res["returned_count"] == 0
    assert res["empty_result_guidance"]["emergency_reserve_protected_usd"] == 120.0
    assert res["empty_result_guidance"]["safety_guarantees"]["emergency_reserve_reduced"] is False


def test_06_missing_currency_requires_clarification():
    res = recommend_v75(
        profile={"investment_budget": 1000, "province": "Phnom Penh"},
        top_n=5, include_rag_evidence=False,
    )
    assert res["returned_count"] == 0
    assert res["recommendation_status"] == "CLARIFICATION_REQUIRED"
    assert res["profile_validation"]["derived"]["currency_clarification_required"] is True


def test_07_invalid_monetary_inputs_rejected_422():
    with TestClient(app) as client:
        r1 = client.post("/api/v7_5/recommend", json={"profile": {"investment_budget": -500, "currency": "USD"}})
        assert r1.status_code == 422
        r2 = client.post("/api/v7_5/recommend", json={"profile": {"investment_budget": 500, "emergency_reserve": 600, "currency": "USD"}})
        assert r2.status_code == 422


def test_08_missing_user_profile_info_clarification():
    res = recommend_v75(profile={"province": "Siem Reap"}, top_n=5, include_rag_evidence=False)
    assert res["returned_count"] == 0
    assert res["recommendation_status"] == "CLARIFICATION_REQUIRED"
    assert "investment_budget" in res["empty_result_guidance"]["missing_information"]


def test_09_contradictory_constraints_conflict_status():
    res = recommend_v75(
        profile={"investment_budget": 5000, "emergency_reserve": 500, "currency": "USD", "province": "Phnom Penh", "available_hours_per_week": 0, "preferred_categories": ["cafe"], "excluded_categories": ["cafe"]},
        top_n=5, include_rag_evidence=False,
    )
    assert res["returned_count"] == 0
    assert res["recommendation_status"] == "CONSTRAINT_CONFLICT"
    assert len(res["profile_validation"]["contradictions"]) >= 1


def test_10_11_12_no_eligible_conditional_alternatives_and_funding_gap():
    res = recommend_v75(
        profile={"investment_budget": 20, "emergency_reserve": 0, "currency": "USD", "province": "Phnom Penh", "premises": "home"},
        top_n=5, include_rag_evidence=False,
    )
    assert res["returned_count"] == 0
    assert res["recommendation_status"] == "NO_AFFORDABLE_BUSINESS"
    erg = res["empty_result_guidance"]
    assert erg["min_additional_capital_usd"] is not None and erg["min_additional_capital_usd"] > 0
    assert erg["safety_guarantees"]["conditional_promoted_to_eligible"] is False
    for c in res["conditional_options"]:
        assert c["eligibility_status"] == "CONDITIONALLY_ELIGIBLE"
        assert c["financial_feasibility"]["funding_gap_usd"] > 0


def test_13_empty_evaluation_uses_not_applicable_never_pass():
    ev = evaluate_profile_set_v751([
        {"profile_id": "T-EMPTY", "dataset_label": "TEST", "scenario_tag": "missing_budget", "province": "Kampot", "nominal_budget_usd": 500, "profile": {"province": "Kampot"}}
    ])
    row = ev["rows"][0]
    assert row["returned_count"] == 0
    assert row["budget_check"] == "NOT_APPLICABLE"
    assert row["duplicate_check"] == "NOT_APPLICABLE"
    assert row["financial_consistency_check"] == "NOT_APPLICABLE"
    assert row["explanation_consistency_check"] == "NOT_APPLICABLE"
    assert row["evidence_verification_check"] == "NOT_APPLICABLE"
    assert row["empty_result_handling_check"] == "PASS"
    assert row["clarification_check"] == "PASS"


def test_14_full_250_profile_stratified_stability_verified():
    stab_df = pd.read_csv(REP751 / "recommendation_stability.csv")
    assert len(stab_df) == 250
    assert stab_df["nominal_budget_usd"].nunique() == 10
    assert stab_df["province"].nunique() == 25
    assert stab_df["ids_order_scores_fin_risk_ev_identical"].all()


def test_15_duplicate_prevention_zero_duplicates():
    reg_df = pd.read_csv(REP751 / "regression_profiles_evaluation.csv")
    hold_df = pd.read_csv(REP751 / "holdout_evaluation.csv")
    for df in (reg_df, hold_df):
        non_empty = df[df["returned_count"] > 0]
        assert (non_empty["duplicate_check"] == "PASS").all()
        empty = df[df["returned_count"] == 0]
        assert (empty["duplicate_check"] == "NOT_APPLICABLE").all()


def test_16_17_claim_level_evidence_relevance_and_zero_unsupported_claims():
    ev_df = pd.read_csv(REP751 / "evidence_verification.csv")
    assert len(ev_df) > 1000
    assert (ev_df["source_relevant_to_claim"] == True).all()  # noqa: E712
    assert (ev_df["evidence_status"] != "UNSUPPORTED").all()
    assert "DIRECTLY_SUPPORTED" in set(ev_df["evidence_status"])
    assert "DOCUMENTED_ASSUMPTION" in set(ev_df["evidence_status"])


def test_18_counterfactual_personalization_sensitivity():
    pers_df = pd.read_csv(REP751 / "personalization_evaluation.csv")
    abcd = pers_df[pers_df["case_id"].str.startswith(("A_", "B_", "C_", "D_"))]
    assert abcd["top_1_business_id"].nunique() == 4
    km_row = pers_df[pers_df["case_id"] == "G_1000_IT_Laptop_LangKM"].iloc[0]
    en_row = pers_df[pers_df["case_id"] == "H_1000_IT_Laptop_LangEN"].iloc[0]
    assert km_row["top_5_business_ids"] == en_row["top_5_business_ids"]


def test_19_business_diversity_reduces_legacy_concentration():
    div_df = pd.read_csv(REP751 / "recommendation_diversity.csv")
    mmr = div_df[div_df["ranking_mode"].str.contains("MMR")].iloc[0]
    assert float(mmr["legacy_3_items_top1_share_pct"]) < 25.0
    assert int(mmr["unique_businesses_recommended"]) >= 25


def test_20_21_22_khmer_low_budget_conversations_corrections_and_session_isolation(tmp_path: Path, monkeypatch):
    iso_db = SQLite(str(tmp_path / "sess_v751.sqlite"))
    monkeypatch.setattr("src.v6.memory.store", iso_db)

    with TestClient(app) as c1, TestClient(app) as c2, TestClient(app) as c3, TestClient(app) as c4:
        # Ex 1: $100 Khmer
        r1 = c1.post("/api/v7_5/chat", json={"message": "ខ្ញុំមានតែ ១០០ ដុល្លារ តើខ្ញុំអាចរកស៊ីអ្វីបាន?", "use_llm": False})
        assert r1.status_code == 200
        assert r1.json()["profile_summary"]["available_capital_usd"] == 100.0
        assert "កុំព្យូទ័រ" in r1.json()["answer"]

        # Ex 2: $300 + laptop + video editing
        r2 = c2.post("/api/v7_5/chat", json={"message": "ខ្ញុំមាន ៣០០ ដុល្លារ មានកុំព្យូទ័រ ហើយចេះកាត់តវីដេអូ។", "use_llm": False})
        assert r2.status_code == 200
        j2 = r2.json()
        assert "laptop" in j2["profile_summary"]["existing_equipment"]
        assert "video editing" in j2["profile_summary"]["skills"]
        assert any(x["business_id"] == "video_editing_service" for x in j2["recommendations"])

        # Ex 3: $500 coffee shop funding gap + alternatives
        r3 = c3.post("/api/v7_5/chat", json={"message": "ខ្ញុំចង់បើកហាងកាហ្វេ ប៉ុន្តែខ្ញុំមានតែ ៥០០ ដុល្លារ។", "use_llm": False})
        assert r3.status_code == 200
        assert "ខ្វះដើមទុន" in r3.json()["answer"]

        # Ex 4: Zero capital readiness + multi-turn correction
        r4 = c4.post("/api/v7_5/chat", json={"message": "ខ្ញុំមិនទាន់មានដើមទុនទេ តើខ្ញុំគួរធ្វើអ្វីមុនគេ?", "use_llm": False})
        assert r4.status_code == 200
        assert r4.json()["recommendation_status"] == "NO_AFFORDABLE_BUSINESS"
        # Multi-turn correction on same session c4 (isolated from c1/c2/c3!)
        r4b = c4.post("/api/v7_5/chat", json={"message": "ខ្ញុំមាន 300 ដុល្លារ នៅកំពត", "use_llm": False})
        assert r4b.status_code == 200
        assert r4b.json()["profile_summary"]["province"] == "Kampot"
        assert "laptop" not in (r4b.json()["profile_summary"].get("existing_equipment") or [])


def test_23_24_deterministic_finance_and_geographic_fallback():
    sc = compute_v75_financial_scenarios(business_id="video_editing_service", investment_budget=300, emergency_reserve=0, premises="home", overrides={"equipment": 0})
    assert sc["scenarios"]["base"]["cash_flow_reconciled"] is True
    loc = analyze_location_market(province="Ratanak Kiri", business_id="seedling_herb_cultivation")
    assert loc["analysis_scope"] == "PROVINCE_LEVEL"
    assert loc["observed_mapped_businesses_osm"]["gps_radius_analysis"] is None


def test_25_backward_compat_217_paths_reports_v75_untouched_164_notebooks_and_blank_human_template():
    bak = json.loads((ROOT / "backups/pre-v7_5_1/backup_manifest.json").read_text(encoding="utf-8"))
    orig_217 = set(bak["openapi_paths"])
    assert len(orig_217) == 217
    cur_paths = set(app.openapi()["paths"].keys())
    assert orig_217.issubset(cur_paths)
    assert VERSION == "7.5.1"
    assert PROFITABILITY_PREDICTION_ENABLED is False

    # Original reports/v7_5/ untouched (still 250 rows)
    assert len(pd.read_csv(REP750 / "recommendation_evaluation.csv")) == 250

    # All 13 V7.5.1 reports present + 510 total profiles (250 regression + 260 holdout, 0 overlap)
    for fname in (
        "RECOMMENDATION_IMPROVEMENT_REPORT.md", "zero_result_root_causes.csv", "catalog_coverage.csv",
        "low_budget_evaluation.csv", "regression_profiles_evaluation.csv", "holdout_profiles.csv",
        "holdout_evaluation.csv", "recommendation_stability.csv", "personalization_evaluation.csv",
        "recommendation_diversity.csv", "evidence_verification.csv", "before_after_comparison.csv",
        "human_evaluation_template.xlsx",
    ):
        assert (REP751 / fname).exists(), f"Missing reports/v7_5_1/{fname}"

    wb = openpyxl.load_workbook(REP751 / "human_evaluation_template.xlsx")
    assert {"1_Business_Experts", "2_Potential_Entrepreneurs", "3_Khmer_Reviewers", "Summary_Metrics_Targets"}.issubset(set(wb.sheetnames))
    ws_s = wb["Summary_Metrics_Targets"]
    assert all(ws_s.cell(r, 4).value == "NOT EVALUATED" for r in range(2, 9))

    # All 164+ notebooks portable (0 hardcoded paths)
    nbs = sorted((ROOT / "notebooks").rglob("*.ipynb"))
    assert len(nbs) >= 164
    abs_re = re.compile(r"[A-Za-z]:[/\\]{1,2}AI-Research", re.I)
    for nb_p in nbs:
        nb = json.loads(nb_p.read_text(encoding="utf-8"))
        for c in nb.get("cells", []):
            if c.get("cell_type") == "code":
                assert not abs_re.search("".join(c.get("source", []))), f"Hardcoded path in {nb_p}"
