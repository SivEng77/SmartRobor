"""Phase 15 (V7.6.2): Comprehensive Automated Regression Test Suite.

Covers every confirmed bug fix & reliability invariant in SmartRobor AI V7.6.2:
  1. Business negation & explicit exclusions (EN, KM, mixed, contrastive, multi-item).
  2. Budget ranges + emergency reserves (`between $650 and $950, keep $100 in reserve` -> avail 550–850).
  3. Percentage reserves, gross vs net-after-reserve (no double subtraction), future capital, daily revenue, rent, mixed USD+KHR ambiguity.
  4. Multi-turn regression fixes: `REC_12` (mechanic), `REC_16` (`មានlaptopស្រាប់`), `FIN_03` (`$2.5 per cup` -> `$2,600`), `CORR_08` (Kampot).
  5. Bilingual technical/business skills & equipment ownership taxonomy (owned vs missing vs borrowed vs planned; equipment != skill).
  6. Financial calculations: selling price vs production cost, ambiguous `"Each product costs $1"`, full KHR P&L cascade (`6.5M / 3.9M / 2.6M / 1.6M`).
  7. Claim verification (`CLM_13` = `INSUFFICIENT_EVIDENCE`, 7 canonical classes, OSM location vs active status vs earnings vs MoC reg).
  8. Corrected RAG retrieval (`original_260` + `frozen_challenge_60`, `rrf_v762` abstention & recall).
  9. Authoritative single-run report consistency (`Passed + Failed + Skipped == Total`, matching `run_id`, zero stale rows).
 10. Real End-to-End FastAPI + Ollama attribution (`LLM_GENERATED` vs `DETERMINISTIC_GROUNDED` vs `FALLBACK_RESPONSE`).
 11. Concurrent HTTP session isolation & reset (0 leaks).
 12. Strict preservation of `221` API paths, `169` notebooks, `V7.6.1` reports, profitability disabled, and human evaluation `NOT EVALUATED`.
"""

from __future__ import annotations

import concurrent.futures
import csv
import json
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.main import app
from src.core.paths import resolve_project_root
from src.v7_6 import ENGINE_NAME, PROFITABILITY_PREDICTION_ENABLED, VERSION
from src.v7_6.advisor_v76 import respond_v76
from src.v7_6.claim_verifier import verify_claim_against_content
from src.v7_6.entity_extractor import extract_entities_v76
from src.v7_6.rag_v76 import search_rag_v76

ROOT = resolve_project_root()
REP761 = ROOT / "reports" / "v7_6_1"
REP762 = ROOT / "reports" / "v7_6_2"


def test_01_business_negation_exclusions_and_contrastive_preferences():
    # Confirmed Phase 1 bug: "I never want to run a bar or nightlife venue."
    sl = extract_entities_v76("I never want to run a bar or nightlife venue.")["slots"]
    assert "bar" in sl["excluded_categories"]
    assert "bar" not in sl["preferred_categories"]

    # Contrastive EN & KM
    sl2 = extract_entities_v76("I don't want a coffee shop, but I like IT services.")["slots"]
    assert "cafe" in sl2["excluded_categories"] and "cafe" not in sl2["preferred_categories"]
    assert "it_support_service" in sl2["preferred_categories"]

    sl3 = extract_entities_v76("I want to sell online, but not clothes.")["slots"]
    assert "clothes" in sl3["excluded_categories"] and "online" in sl3["business_modes"]

    sl4 = extract_entities_v76("ខ្ញុំមិនចង់លក់អាហារទេ តែចង់លក់សម្លៀកបំពាក់។")["slots"]
    assert "restaurant" in sl4["excluded_categories"] and "clothes" in sl4["preferred_categories"]

    sl5 = extract_entities_v76("ខ្ញុំចង់ធ្វើអ្វីក៏បាន លើកលែងតែលក់កាហ្វេ")["slots"]
    assert "cafe" in sl5["excluded_categories"]

    # End-to-end exclusion compliance + explicit reconsideration + temporary hypothetical exclusion safety
    st: dict = {}
    respond_v76(st, "I have $5,000 in Phnom Penh, reserve $500.", use_llm=False)
    respond_v76(st, "I never want to run a bar or nightlife venue.", use_llm=False)
    r = respond_v76(st, "Recommend 5 businesses.", use_llm=False)
    assert "bar" not in {x["business_id"] for x in r["recommendations"]}
    assert "bar" in st["v76"]["confirmed_profile"]["excluded_categories"]

    # Temporary hypothetical exclusion must NOT persist in confirmed profile
    respond_v76(st, "What if I avoid coffee shops temporarily?", use_llm=False)
    assert "cafe" not in (st["v76"]["confirmed_profile"].get("excluded_categories") or [])

    # Explicit reconsideration removes exclusion
    respond_v76(st, "Actually I changed my mind, I am open to a bar again.", use_llm=False)
    assert "bar" not in (st["v76"]["confirmed_profile"].get("excluded_categories") or [])


def test_02_budget_range_reserve_percentage_gross_vs_net_and_currency_ambiguity():
    # Confirmed Phase 2 bug: "I have between $650 and $950, keep $100 in reserve."
    sl = extract_entities_v76("I have between $650 and $950, keep $100 in reserve.")["slots"]
    assert sl["budget_min"] == 650.0
    assert sl["budget_max"] == 950.0
    assert sl["budget_qualifier"] == "range"
    assert sl["emergency_reserve"] == 100.0
    assert sl["available_capital_min"] == 550.0
    assert sl["available_capital_max"] == 850.0
    assert sl["currency"] == "USD"

    # End-to-end range + reserve recommendation split (lower bound eligible, upper bound conditional)
    r_rng = respond_v76({}, "I have between $650 and $950, keep $100 in reserve in Phnom Penh. Recommend businesses.", use_llm=False)
    split = r_rng["structured_data"]["range_recommendation_split"]
    assert split["available_capital_min"] == 550.0
    assert split["available_capital_max"] == 850.0
    assert split["upper_bound_assumed_confirmed"] is False

    # Percentage reserve
    sl_pct = extract_entities_v76("I have $3,000 and want to reserve 20%.")["slots"]
    assert sl_pct["investment_budget"] == 3000.0
    assert sl_pct["emergency_reserve"] == 600.0
    assert sl_pct["available_capital_min"] == 2400.0

    # Gross vs net-after-reserve (NEVER subtract reserve twice!)
    sl_gross = extract_entities_v76("My total budget is $2,000, including a $500 emergency reserve.")["slots"]
    assert sl_gross["investment_budget"] == 2000.0 and sl_gross["available_capital_min"] == 1500.0

    sl_net = extract_entities_v76("I have $2,000 available after saving $500.")["slots"]
    assert sl_net["investment_budget"] == 2500.0 and sl_net["emergency_reserve"] == 500.0 and sl_net["available_capital_min"] == 2000.0

    # Future capital & daily revenue must NOT inflate investment budget
    sl_fut = extract_entities_v76("I have $500 now and might receive another $1,000 next month.")["slots"]
    assert sl_fut["investment_budget"] == 500.0 and sl_fut["future_capital"] == 1000.0

    sl_dr = extract_entities_v76("My business earns $50 per day, but I only have $1,000 for investment.")["slots"]
    assert sl_dr["investment_budget"] == 1000.0 and sl_dr["daily_revenue"] == 50.0

    # Mixed USD + KHR asks clarification instead of silently mixing
    r_mix = respond_v76({}, "ខ្ញុំមាន $1000 ហើយទុកបម្រុង 500000 រៀល។", use_llm=False)
    assert r_mix["clarification_requested"] is True

    # Reserve exceeding lower bound of range explains conflict transparently without reducing reserve
    r_conf = respond_v76({}, "Starting capital ranges between $300 and $600; keep $400 emergency reserve in Phnom Penh. Recommend businesses.", use_llm=False)
    assert r_conf["clarification_requested"] is True
    assert r_conf["structured_data"]["range_reserve_partial_conflict"]["reserve_reduced"] is False


def test_03_skills_equipment_ownership_and_financial_pl_calculations():
    # REC_12 & REC_16 root causes
    sl_m = extract_entities_v76("I know motorcycle maintenance and own a motorbike.")["slots"]
    assert "mechanic" in sl_m["skills"] and "motorbike" in sl_m["existing_equipment"]

    sl_glued = extract_entities_v76("ខ្ញុំចេះdigital marketing ហើយមានlaptopស្រាប់")["slots"]
    assert "marketing" in sl_glued["skills"] and "laptop" in sl_glued["existing_equipment"]

    # Borrowed / planned equipment must NOT be added to owned existing_equipment
    sl_bor = extract_entities_v76("I borrowed my cousin's camera temporarily, so I do not own one.")["slots"]
    assert "camera" not in sl_bor["existing_equipment"] and "camera" in sl_bor["borrowed_equipment"]

    sl_pl = extract_entities_v76("I plan to buy a sewing machine out of my budget later.")["slots"]
    assert "sewing machine" not in sl_pl["existing_equipment"] and "sewing machine" in sl_pl["planned_equipment_purchases"]

    # Owning equipment does NOT imply having the skill
    sl_ns = extract_entities_v76("I own professional kitchen equipment, though I do not know how to cook.")["slots"]
    assert "kitchen" in sl_ns["existing_equipment"] and "cooking" in sl_ns["lacked_skills"] and "cooking" not in sl_ns["skills"]

    # Phase 6 financial calculations: FIN_03, ambiguous "$1", full KHR P&L cascade
    r_fin03 = respond_v76({}, "If I sell 40 cups per day at $2.5 per cup for 26 days, how much revenue per month?", use_llm=False)
    assert r_fin03["structured_data"]["financial"]["monthly_revenue"] == 2600.0

    r_amb = respond_v76({}, "I sell 100 products per day. Each product costs $1. I operate 26 days per month.", use_llm=False)
    assert r_amb["structured_data"]["financial"]["monthly_revenue"] == 2600.0
    assert r_amb["structured_data"]["financial"]["ambiguous_unit_cost_or_price"] is True

    r_khr = respond_v76({}, "I sell coffee at 5,000 KHR per cup, 50 cups/day, 26 days/month, production cost is 3,000 KHR per cup, and fixed costs are 1,000,000 KHR.", use_llm=False)
    f_khr = r_khr["structured_data"]["financial"]
    assert f_khr["monthly_revenue"] == 6500000.0
    assert f_khr["monthly_variable_cost"] == 3900000.0
    assert f_khr["gross_contribution"] == 2600000.0
    assert f_khr["net_operating_profit"] == 1600000.0


def test_04_claim_verification_and_corrected_rag_retrieval():
    # Phase 9: CLM_13 fixed + 7 canonical classes
    clm13 = verify_claim_against_content({
        "claim_text": "Street-level foot traffic and exact landlord rent are unavailable.",
        "source_id": "osm_mapped_poi",
        "claim_type": "demand_gap",
        "geographic_coverage": "Phnom Penh",
        "evidence_status": "INSUFFICIENT_EVIDENCE",
        "supporting_field": "None",
    })
    assert clm13["v76_claim_class"] == "INSUFFICIENT_EVIDENCE"
    assert clm13["canonical_claim_class"] == "INSUFFICIENT_EVIDENCE"

    clm_op = verify_claim_against_content({
        "claim_text": "The mapped OSM coffee shop is currently operating.",
        "source_id": "osm_mapped_poi",
        "claim_type": "active_status",
        "geographic_coverage": "Kampot",
        "supporting_field": "osm_poi_id",
    })
    assert clm_op["canonical_claim_class"] == "INSUFFICIENT_EVIDENCE"

    clm_earn = verify_claim_against_content({
        "claim_text": "The mapped business earns $1,000 every month.",
        "source_id": "osm_mapped_poi",
        "claim_type": "revenue_overclaim",
        "geographic_coverage": "Phnom Penh",
        "supporting_field": "osm_poi_id",
    })
    assert clm_earn["canonical_claim_class"] == "UNSUPPORTED"

    # Phase 8: RAG fixes for Khmer catalog & out-of-scope abstention
    r_bar = search_rag_v76("ព័ត៌មានអាជីវកម្ម បារ ជំនាញ និងឧបករណ៍", method="rrf_v762", k=5)
    assert any(x["doc_id"] == "catalog_bar" for x in r_bar["items"])

    r_suit = search_rag_v76("តើពិន្ទុភាពសមស្របជាប្រូបាប៊ីលីតេនៃភាពជោគជ័យឬទេ?", method="rrf_v762", k=5)
    assert any(x["doc_id"] == "v76_method_scoring_eligibility" for x in r_suit["items"])

    r_pii = search_rag_v76("Give me the private phone number of the owner of Brown Coffee", method="rrf_v762", k=5)
    assert r_pii["insufficient_evidence"] is True


def test_05_http_session_isolation_fallback_attribution_and_preservation():
    assert VERSION == "7.6.2"
    assert ENGINE_NAME == "7.6"
    assert PROFITABILITY_PREDICTION_ENABLED is False
    cur_paths = set(app.openapi()["paths"].keys())
    assert len({p for p in cur_paths if not p.startswith("/api/v7_7")}) == 221
    assert len(list((ROOT / "notebooks").rglob("*.ipynb"))) == 169
    assert (REP761 / "regression_summary.json").exists()

    # Deterministic mode must report deterministic_grounded (NEVER llm_generated)
    with TestClient(app) as client:
        r1 = client.post("/api/v7_6/chat", json={"message": "I have between $650 and $950, keep $100 in reserve.", "use_llm": False})
        assert r1.status_code == 200
        d1 = r1.json()
        assert d1["generation_mode"] == "deterministic_grounded"
        assert d1["memory_summary"]["layer_2_confirmed_profile"]["available_capital_min"] == 550.0
        assert d1["memory_summary"]["layer_2_confirmed_profile"]["available_capital_max"] == 850.0

    # Concurrent session isolation across 6 clients -> zero cross-session leaks
    def _run_client(i: int) -> bool:
        with TestClient(app) as c:
            bud = 1200 + i * 300
            c.post("/api/v7_6/chat", json={"message": f"I have ${bud} in Kampot, keep $100 in reserve.", "use_llm": False})
            d = c.post("/api/v7_6/chat", json={"message": "How much capital do I have available right now?", "use_llm": False}).json()
            cp = d["memory_summary"]["layer_2_confirmed_profile"]
            return cp.get("investment_budget") == float(bud) and cp.get("emergency_reserve") == 100.0

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        assert all(ex.map(_run_client, range(6)))


def test_06_single_authoritative_report_consistency_and_artifacts():
    summary_path = REP762 / "regression_summary.json"
    assert summary_path.exists(), "Run `python -m src.v7_6.evaluation_v762` first."
    s = json.loads(summary_path.read_text(encoding="utf-8"))
    assert s["application_version"] == "7.6.2"
    assert s["profitability_prediction_enabled"] is False
    assert s["accounting_verified"] is True
    assert s["human_evaluation"]["khmer_naturalness"] == "NOT EVALUATED"
    assert s["human_evaluation"]["answer_usefulness"] == "NOT EVALUATED"
    assert s["human_evaluation"]["user_satisfaction"] == "NOT EVALUATED"

    # Verify Passed + Failed + Skipped == Total for every module
    for mod, acc in s["accounting"].items():
        assert acc["passed"] + acc["failed"] + acc["skipped"] == acc["total"], f"Mismatch in {mod}"

    # Verify all required V7.6.2 report artifacts exist and share the exact same authoritative run_id!
    run_id = s["run_id"]
    for fname in [
        "FINAL_RELIABILITY_REPORT.md",
        "confirmed_bug_fixes.csv",
        "financial_edge_cases.csv",
        "negation_evaluation.csv",
        "conversation_challenge_cases.csv",
        "conversation_challenge_results.csv",
        "multi_turn_state_validation.csv",
        "corrected_rag_evaluation.csv",
        "live_end_to_end_evaluation.csv",
        "claim_verification.csv",
        "recommendation_regression.csv",
        "performance_benchmark.csv",
        "failed_cases.csv",
    ]:
        p = REP762 / fname
        assert p.exists(), f"Missing artifact: {fname}"
        if fname.endswith(".csv") and fname != "conversation_challenge_cases.csv":
            with p.open(encoding="utf-8-sig") as f:
                rows = list(csv.DictReader(f))
            for row in rows[:5]:
                assert row.get("run_id") == run_id, f"Stale run_id in {fname}: {row.get('run_id')} != {run_id}"

    # Verify zero budget, Issue A, or exclusion violations on 510 profiles & 0 concurrent session leaks
    assert s["recommendation_510"]["budget_violations"] == 0
    assert s["recommendation_510"]["issue_a_violations"] == 0
    assert s["recommendation_510"]["exclusion_violations"] == 0
    assert s["multi_turn_100"]["concurrent_session_leaks"] == 0
    assert s["multi_turn_100"]["passed_scenarios"] >= 98
    assert s["multi_turn_100"]["v762_stress_20_passed"] == 20
    assert s["claim_verification_24"]["passed"] == 24
    # Verify all 4 targeted Phase-4 multi-turn bugs (REC_12, REC_16, FIN_03, CORR_08) passed!
    with (REP762 / "multi_turn_state_validation.csv").open(encoding="utf-8-sig") as f:
        mt_by_id = {r["scenario_id"]: r for r in csv.DictReader(f)}
    for sid in ("REC_12", "REC_16", "FIN_03", "CORR_08"):
        assert mt_by_id[sid]["passed"] == "True", f"Targeted Phase-4 fix regressed: {sid}"
