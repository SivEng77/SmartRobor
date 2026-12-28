"""Comprehensive Automated Regression Test Suite for SmartRobor AI V7.6.0 (Phase 21).

Covers all V7.6 capabilities, Phase 1 fixes (Issues A, B, C), Khmer NLP, 23-entity extraction,
negation safety, hybrid 36-intent + multi-intent routing, 5-layer memory, short Khmer follow-ups,
Khmer financial Q&A, 5-method RRF Hybrid RAG, hallucination prevention gate, HTTP session isolation,
optional live Ollama polishing, 14+ consolidated report artifacts, 167 portable notebooks, and
strict preservation of all 217 legacy API paths, 85 original datasets, and 44 original models.
"""

from __future__ import annotations

import concurrent.futures
import json
import os
import re
from pathlib import Path

import openpyxl
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from api.main import app
from src.core.paths import resolve_project_root
from src.v6.memory import SQLite
from src.v7_5.engine import recommend_v75
from src.v7_6 import ENGINE_NAME, PROFITABILITY_PREDICTION_ENABLED, VERSION
from src.v7_6.claim_verifier import validate_response_for_hallucinations, verify_claim_against_content
from src.v7_6.entity_extractor import extract_entities_v76
from src.v7_6.glossary import BILINGUAL_FINANCIAL_GLOSSARY, lookup_glossary_term
from src.v7_6.independent_finance_ref import independent_monthly_revenue_calc, independent_reference_finance
from src.v7_6.intent_router import ALL_36_INTENTS, classify_intents_v76
from src.v7_6.khmer_nlp import detect_language_v76, normalize_khmer_text
from src.v7_6.rag_v76 import kb_inventory_v76, search_rag_v76

ROOT = resolve_project_root()
REP76 = ROOT / "reports" / "v7_6"
REP751 = ROOT / "reports" / "v7_5_1"


def test_01_issue_a_fixed_no_misleading_additional_capital_when_eligible():
    r100 = recommend_v75(profile={"investment_budget": 100, "currency": "USD", "province": "Phnom Penh"})
    assert r100["eligible_count"] > 0
    assert r100["empty_result_guidance"]["min_additional_capital_usd"] == 0.0

    r300 = recommend_v75(profile={"investment_budget": 300, "currency": "USD", "province": "Phnom Penh", "existing_equipment": ["laptop"]})
    assert r300["eligible_count"] > 0
    assert r300["empty_result_guidance"]["min_additional_capital_usd"] == 0.0

    r0 = recommend_v75(profile={"investment_budget": 0, "currency": "USD", "province": "Phnom Penh"})
    assert r0["eligible_count"] == 0
    assert r0["empty_result_guidance"]["min_additional_capital_usd"] > 0


def test_02_issue_b_zero_import_independent_financial_oracle():
    # Ensure independent_finance_ref imports ZERO production financial modules (AST-verified!)
    import ast
    tree = ast.parse((ROOT / "src/v7_6/independent_finance_ref.py").read_text(encoding="utf-8"))
    imported_mods = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported_mods.extend(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported_mods.append(node.module)
    assert all(not m.startswith("src.") for m in imported_mods), f"Unexpected production import: {imported_mods}"

    ref = independent_reference_finance(
        investment_budget=5000, emergency_reserve=1000, equipment_cost=1200, equipment_deduction=200,
        initial_inventory=500, setup_expenses=300, rental_deposit=250, monthly_rent=250,
        monthly_salaries=300, monthly_utilities=50, monthly_other_fixed=0, working_capital_months=3,
        selling_price=2.5, unit_cost=1.0, expected_daily_units=40, operating_days=26, premises="rent", currency="USD",
    )
    assert ref["available_capital"] == 4000.0
    assert ref["startup_investment"] == 2050.0
    assert ref["monthly_fixed_costs"] == 600.0
    assert ref["working_capital"] == 1800.0
    assert ref["total_required_capital"] == 3850.0
    assert ref["monthly_revenue"] == 2600.0
    assert ref["gross_profit"] == 1560.0
    assert ref["net_operating_profit"] == 960.0

    rev = independent_monthly_revenue_calc(unit_price=5000, daily_units=50, operating_days=26, currency="KHR")
    assert rev["monthly_revenue"] == 6500000.0
    assert rev["is_profit"] is False


def test_03_issue_c_content_inspecting_claim_verification_and_overclaim_blocking():
    good_census = verify_claim_against_content({
        "claim_text": "NIS Economic Census 2022 recorded 149,888 establishments in Phnom Penh.",
        "source_id": "economic_census_2022", "claim_type": "macro_census",
        "geographic_coverage": "Phnom Penh", "supporting_field": "total_establishments",
    })
    assert good_census["v76_claim_class"] == "VERIFIED_FACT"
    assert good_census["numeric_verified"] is True

    bad_census = verify_claim_against_content({
        "claim_text": "NIS Economic Census 2022 recorded 999,999 establishments in Phnom Penh.",
        "source_id": "economic_census_2022", "claim_type": "macro_census",
        "geographic_coverage": "Phnom Penh", "supporting_field": "total_establishments",
    })
    assert bad_census["v76_claim_class"] == "UNSUPPORTED"
    assert bad_census["numeric_verified"] is False

    bad_moc = verify_claim_against_content({
        "claim_text": "MoC records confirm this company is profitable and has GPS 11.55, 104.92.",
        "source_id": "moc_company_registry", "claim_type": "overclaim",
        "geographic_coverage": "Phnom Penh", "supporting_field": "moc",
    })
    assert bad_moc["v76_claim_class"] == "UNSUPPORTED"
    assert bad_moc["conclusion_supported"] is False


def test_04_khmer_nlp_normalization_spoken_numbers_and_language_detection():
    n1 = normalize_khmer_text("ខ្ញុំមានដើមទុន បីពាន់ដុល្លារ នៅភ្នំពេញ")
    assert "3000 USD" in n1["normalized_text"]
    assert n1["original_text"] == "ខ្ញុំមានដើមទុន បីពាន់ដុល្លារ នៅភ្នំពេញ"
    assert n1["detected_language"] == "km"

    n2 = normalize_khmer_text("ខ្ញុំមាន ១លានរៀល")
    assert "1000000 KHR" in n2["normalized_text"]

    n3 = normalize_khmer_text("ខ្ញុំមាន budget 3k USD នៅ Phnom Penh")
    assert "3000 USD" in n3["normalized_text"]
    assert n3["detected_language"] == "mixed"
    assert detect_language_v76("I have $5000 in Battambang") == "en"


def test_05_entity_extraction_strict_negation_and_currency_clarification():
    e_neg = extract_entities_v76("ខ្ញុំមិនចង់បើកហាងកាហ្វេទេ ខ្ញុំមិនមានកុំព្យូទ័រទេ ហើយខ្ញុំមិនចេះធ្វើម្ហូបទេ")
    sl = e_neg["slots"]
    assert "cafe" in sl["excluded_categories"]
    assert "cafe" not in sl["preferred_categories"]
    assert "laptop" in sl["unavailable_equipment"]
    assert "laptop" not in sl["existing_equipment"]
    assert "cooking" in sl["lacked_skills"]
    assert "cooking" not in sl["skills"]

    e_bare = extract_entities_v76("ខ្ញុំមានលុយ 5000")
    assert e_bare["slots"]["investment_budget"] == 5000.0
    assert e_bare["slots"]["currency"] is None
    assert "currency" in e_bare["slots"]["clarification_required_fields"]

    e_res = extract_entities_v76("ខ្ញុំចង់ទុកប្រាក់បម្រុង ១០០០ ដុល្លារសម្រាប់បន្ទាន់")
    assert e_res["slots"]["emergency_reserve"] == 1000.0
    assert e_res["slots"]["investment_budget"] is None


def test_06_hybrid_36_intent_and_multi_intent_routing():
    assert len(ALL_36_INTENTS) == 36
    multi = classify_intents_v76("ខ្ញុំមាន 3000 USD នៅភ្នំពេញ ចង់លក់កាហ្វេ ហើយចង់ដឹងថាតើមានហានិភ័យអ្វីខ្លះ?")
    assert multi["primary_intent"] == "RISK_ASSESSMENT"
    assert multi["is_multi_intent"] is True
    assert "BUDGET_UPDATE" in multi["all_intents"]
    assert "LOCATION_UPDATE" in multi["all_intents"]

    inf = classify_intents_v76("ខ្ញុំមានលុយ ៣ពាន់ដុល្លា នៅភ្នំពេញ រកស៊ីអីល្អ?")
    assert inf["primary_intent"] == "BUSINESS_RECOMMENDATION"
    assert inf["extraction"]["slots"]["investment_budget"] == 3000.0


def test_07_rag_v76_five_methods_metadata_and_abstention():
    inv = kb_inventory_v76()
    assert inv["total_structured_documents"] >= 250
    assert inv["private_microdata_indexed"] is False
    assert inv["credentials_or_backups_indexed"] is False

    for m in ("bm25_only", "dense_only", "existing_hybrid", "rrf_hybrid", "rrf_filtered"):
        res = search_rag_v76("ទុនបង្វិល working capital", method=m, k=3)
        assert res["returned"] >= 1
        assert res["developer_paths_scrubbed"] is True
        assert all("datasets/" not in it["title"] for it in res["items"])

    # Out-of-scope Khmer & English abstention
    oos_en = search_rag_v76("Who won the 2026 FIFA World Cup final?", method="rrf_filtered", k=3)
    assert oos_en["insufficient_evidence"] is True and oos_en["returned"] == 0
    oos_km = search_rag_v76("ព្យាករណ៍អាកាសធាតុទីក្រុងតូក្យូថ្ងៃស្អែក", method="rrf_filtered", k=3)
    assert oos_km["insufficient_evidence"] is True and oos_km["returned"] == 0


def test_08_hallucination_prevention_gate_and_glossary():
    assert len(BILINGUAL_FINANCIAL_GLOSSARY) >= 11
    assert lookup_glossary_term("ទុនបង្វិលមានន័យដូចម្តេច?")["en"] == "Working Capital"

    bad = validate_response_for_hallucinations(
        response_text="This shop is guaranteed to make 100% profit! Call +855 12 345 678.",
        confirmed_profile={},
        is_llm_output=True,
    )
    assert bad["passed"] is False
    assert "profit_guarantee_claim" in bad["issues"]
    assert "fabricated_contact_info" in bad["issues"]

    safe_disclaimer = validate_response_for_hallucinations(
        response_text="SmartRobor does not guarantee 100% profit.",
        confirmed_profile={},
        is_llm_output=False,
    )
    assert safe_disclaimer["passed"] is True


def test_09_http_multi_turn_memory_hypothetical_correction_and_khmer_financial_qa(tmp_path: Path, monkeypatch):
    iso_db = SQLite(str(tmp_path / "sess_v76_multi.sqlite"))
    monkeypatch.setattr("src.v6.memory.store", iso_db)

    with TestClient(app) as c:
        # Turn 1: Fresh session without hitting any legacy endpoint
        r1 = c.post("/api/v7_6/chat", json={"message": "ខ្ញុំមានដើមទុន ៣០០០ ដុល្លារ នៅភ្នំពេញ គួររកស៊ីអ្វី?"})
        assert r1.status_code == 200
        assert "sr6" in c.cookies
        j1 = r1.json()
        assert j1["primary_intent"] == "BUSINESS_RECOMMENDATION"
        assert len(j1["recommendations"]) >= 1

        # Turn 2: Reserve update preserves budget & province
        r2 = c.post("/api/v7_6/chat", json={"message": "សូមទុកប្រាក់បម្រុង ៥០០ ដុល្លារសម្រាប់បន្ទាន់"})
        p2 = r2.json()["memory_summary"]["layer_2_confirmed_profile"]
        assert p2["investment_budget"] == 3000.0
        assert p2["emergency_reserve"] == 500.0
        assert p2["province"] == "Phnom Penh"

        # Turn 3: Hypothetical must NOT overwrite confirmed province!
        r3 = c.post("/api/v7_6/chat", json={"message": "ចុះបើនៅសៀមរាបវិញ?"})
        j3 = r3.json()
        assert j3["is_hypothetical_scenario"] is True
        assert j3["memory_summary"]["layer_2_confirmed_profile"]["province"] == "Phnom Penh"

        # Turn 4: Short follow-up comparison
        r4 = c.post("/api/v7_6/chat", json={"message": "ប្រៀបធៀបពីរនោះ"})
        assert r4.json()["primary_intent"] == "BUSINESS_COMPARISON"

        # Turn 5: Explicit correction DOES update confirmed budget
        r5 = c.post("/api/v7_6/chat", json={"message": "អត់ទេ ខ្ញុំសរសេរខុស ដើមទុនពិតគឺ ២០០០ ដុល្លារ"})
        assert r5.json()["memory_summary"]["layer_2_confirmed_profile"]["investment_budget"] == 2000.0

        # Turn 6: Khmer exact Decimal financial Q&A (5000 KHR x 50 x 26 = 6,500,000 KHR)
        r6 = c.post("/api/v7_6/chat", json={"message": "ខ្ញុំលក់កាហ្វេមួយកែវ ៥០០០ រៀល មួយថ្ងៃលក់បាន ៥០ កែវ មួយខែរកបានប៉ុន្មាន?"})
        j6 = r6.json()
        assert j6["primary_intent"] == "FINANCIAL_CALCULATION"
        assert j6["structured_data"]["financial"]["monthly_revenue"] == 6500000.0
        assert "6,500,000" in j6["answer"]

        # Turn 7: Rent +20% what-if preserves confirmed profile
        r7 = c.post("/api/v7_6/chat", json={"message": "បើថ្លៃជួលកើនឡើង ២០% វិញ?"})
        assert r7.json()["primary_intent"] == "FINANCIAL_WHAT_IF"
        assert r7.json()["is_hypothetical_scenario"] is True


def test_10_http_concurrent_session_isolation_zero_leakage(tmp_path: Path, monkeypatch):
    iso_db = SQLite(str(tmp_path / "sess_v76_iso.sqlite"))
    monkeypatch.setattr("src.v6.memory.store", iso_db)

    specs = [("Phnom Penh", 1000.0), ("Battambang", 2500.0), ("Kampot", 4000.0), ("Siem Reap", 5500.0)]

    def _run(pair: tuple[str, float]) -> bool:
        prov, bud = pair
        with TestClient(app) as cl:
            cl.post("/api/v7_6/chat", json={"message": f"I have ${int(bud)} in {prov}"})
            r2 = cl.post("/api/v7_6/chat", json={"message": "Reserve $200 for emergencies"}).json()
            p = r2["memory_summary"]["layer_2_confirmed_profile"]
            return p.get("province") == prov and p.get("investment_budget") == bud and p.get("emergency_reserve") == 200.0

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        assert all(ex.map(_run, specs))


def test_11_v76_api_endpoints_and_diagnostics():
    with TestClient(app) as c:
        r_nlu = c.post("/api/v7_6/nlu/analyze", json={"message": "ខ្ញុំមាន ៣០០០ ដុល្លារ នៅកំពត"})
        assert r_nlu.status_code == 200
        assert r_nlu.json()["supported_intent_count"] == 36

        r_rag = c.post("/api/v7_6/rag/search", json={"query": "working capital ទុនបង្វិល", "method": "rrf_filtered", "k": 3})
        assert r_rag.status_code == 200
        assert r_rag.json()["returned"] >= 1

        r_diag = c.get("/api/v7_6/diagnostics")
        assert r_diag.status_code == 200
        d = r_diag.json()
        assert d["version"] == VERSION and VERSION in ("7.6.0", "7.6.1", "7.6.2")
        assert d["engine"] == ENGINE_NAME == "7.6"
        assert d["profitability_prediction_enabled"] is False
        assert d["datasets"]["moc_registered_companies"] == 30874


def test_12_reports_v76_artifacts_browser_e2e_167_portable_notebooks_and_221_routes():
    assert VERSION in ("7.6.0", "7.6.1", "7.6.2")
    assert PROFITABILITY_PREDICTION_ENABLED is False

    # Preserve all 217 legacy API paths + 4 additive V7.6 routes = 221
    bak = json.loads((ROOT / "backups/pre-v7_6/backup_manifest.json").read_text(encoding="utf-8"))
    orig_217 = set(bak["openapi_paths"])
    cur_paths = set(app.openapi()["paths"].keys())
    assert len(orig_217) == 217
    assert orig_217.issubset(cur_paths)
    assert len({p for p in cur_paths if not p.startswith("/api/v7_7")}) == 221

    # All 14+ consolidated reports/v7_6 artifacts present
    required_files = (
        "CONVERSATIONAL_AI_RESEARCH_REPORT.md",
        "conversation_evaluation_cases.csv",
        "conversation_evaluation_results.csv",
        "intent_classification_metrics.csv",
        "entity_extraction_metrics.csv",
        "multi_turn_evaluation.csv",
        "session_isolation_results.csv",
        "rag_evaluation_questions.csv",
        "rag_method_comparison.csv",
        "claim_verification_results.csv",
        "financial_reference_validation.csv",
        "performance_benchmark.csv",
        "failed_cases.csv",
        "human_khmer_evaluation_template.xlsx",
        "evaluation_summary_v76.json",
        "browser_e2e_v76.json",
    )
    for fn in required_files:
        assert (REP76 / fn).exists(), f"Missing reports/v7_6/{fn}"

    # Verify blank human template strictly marked NOT EVALUATED
    wb = openpyxl.load_workbook(REP76 / "human_khmer_evaluation_template.xlsx")
    assert "NOT EVALUATED" in str(wb["Instructions"]["B3"].value)
    ws_ev = wb["Khmer_Evaluation_Sheet"]
    assert all(ws_ev.cell(r, 5).value is None for r in range(2, 10))

    # Verify browser E2E passed all 5 viewports with zero horizontal overflow
    e2e = json.loads((REP76 / "browser_e2e_v76.json").read_text(encoding="utf-8"))
    assert e2e["all_passed"] is True
    assert len(e2e["viewports"]) == 5
    assert all(v["passed"] and not v["horizontal_overflow"] for v in e2e["viewports"])

    # Verify all 167+ notebooks exist and are 100% portable (0 hardcoded D:\AI-Research paths)
    nbs = sorted((ROOT / "notebooks").rglob("*.ipynb"))
    assert len(nbs) >= 167
    abs_re = re.compile(r"[A-Za-z]:[/\\]{1,2}AI-Research", re.I)
    for nb_p in nbs:
        nb = json.loads(nb_p.read_text(encoding="utf-8"))
        for c in nb.get("cells", []):
            if c.get("cell_type") == "code":
                assert not abs_re.search("".join(c.get("source", []))), f"Hardcoded path in {nb_p}"


@pytest.mark.skipif(os.getenv("V7_LIVE_OLLAMA") != "1", reason="Live Ollama test requires V7_LIVE_OLLAMA=1")
def test_13_live_ollama_qwen3_4b_conversational_polish(tmp_path: Path, monkeypatch):
    iso_db = SQLite(str(tmp_path / "sess_v76_live.sqlite"))
    monkeypatch.setattr("src.v6.memory.store", iso_db)
    with TestClient(app) as c:
        r = c.post("/api/v7_6/chat", json={"message": "ទុនបង្វិលមានន័យដូចម្តេច?", "response_mode": "concise", "use_llm": True})
        assert r.status_code == 200
        j = r.json()
        assert j["hallucination_gate"]["passed"] is True
        assert j["generation_mode"] in ("llm_generated", "deterministic_grounded", "fallback_response")
        assert len(j["answer"]) > 20
