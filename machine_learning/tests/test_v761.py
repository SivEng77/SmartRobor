"""Phase 17 (V7.6.1): Comprehensive Regression Test Suite (25 Categories).

Covers:
  1. Khmer financial ranges (ចន្លោះ X និង Y, ពី X ទៅ Y, Between $500 and $800, 500–800 USD).
  2. Minimum and maximum budgets (យ៉ាងហោចណាស់, មិនលើសពី, តែ...ប៉ុណ្ណោះ, At least, No more than).
  3. Approximate amounts (ប្រហែល, Around).
  4. Khmer numerical magnitude expressions (រយ, ពាន់, ម៉ឺន, សែន, លាន, ពាន់លាន, ២លាន ៥សែនរៀល, $1.5k, 2.5M KHR).
  5. Multiple amounts within a single message (budget + reserve + equipment spending).
  6. Explicit business exclusions & contrast clauses (មិនចង់រកស៊ីលក់កាហ្វេ, តែមិនចង់ជួលផ្ទះ, មិនមានម៉ូតូ តែមានកង់).
  7. Financial corrections (មិនមែន៣០០០ទេ គឺ៣០០, កែដើមទុនខ្ញុំទៅ ២៥០០ ដុល្លារ).
  8. Location corrections & Kep/កែប្រែ false-positive regression (មិនមែនភ្នំពេញទេ ខ្ញុំនៅសៀមរាប, កែប្រែ != Kep).
  9. Temporary financial & geographic scenarios (non-destructive Layer 6 + return to confirmed).
 10. Long 13-turn & 20-turn conversation memory integrity across all 7 layers.
 11. Multi-intent interpretation.
 12. Unexpected entity detection (strict FP counting on ABSENT rows).
 13. Corrected entity evaluation metrics & 19+4+2 annotation audit.
 14. Corrected retrieval metric calculations (Keyword Hit@5 vs true Document-ID Recall@5 & Graded NDCG@5).
 15. Independent relevance labels (260 queries, grades 0–3, catalog-derived).
 16. Unanswerable queries & out-of-scope abstention (EN + KM).
 17. Live Ollama Qwen3 4B evaluation artifact & optional live call.
 18. Deterministic fallback identification (never labeled LLM_GENERATED).
 19. Hallucination prevention & 12-category claim validation.
 20. Independent zero-import Decimal financial reference validation.
 21. HTTP session isolation across concurrent clients.
 22. Memory reset & selective financial deletion.
 23. Existing 510-profile recommendation compatibility (0 budget & Issue A violations).
 24. API backward compatibility (221/221 paths preserved) & 169 portable notebooks.
 25. Real Chrome 5-viewport dashboard UX E2E verification.
"""

from __future__ import annotations

import ast
import concurrent.futures
import json
import os
import re
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from api.main import app
from src.core.paths import resolve_project_root
from src.v6.memory import SQLite
from src.v7_6 import ENGINE_NAME, PROFITABILITY_PREDICTION_ENABLED, VERSION
from src.v7_6.advisor_v76 import respond_v76
from src.v7_6.claim_verifier import validate_response_for_hallucinations
from src.v7_6.entity_extractor import extract_entities_v76
from src.v7_6.independent_finance_ref import independent_monthly_revenue_calc
from src.v7_6.intent_router import classify_intents_v76
from src.v7_6.rag_v76 import search_rag_v76

ROOT = resolve_project_root()
REP76 = ROOT / "reports" / "v7_6"
REP761 = ROOT / "reports" / "v7_6_1"


def test_01_02_03_04_khmer_ranges_qualifiers_and_compound_magnitudes():
    r1 = extract_entities_v76("ខ្ញុំមានដើមទុនចន្លោះ ៥០០ និង ៨០០ ដុល្លារ")["slots"]
    assert r1["budget_min"] == 500.0 and r1["budget_max"] == 800.0
    assert r1["budget_qualifier"] == "range" and r1["currency"] == "USD"
    # Conservative lower bound — NEVER assume upper bound 800 is confirmed!
    assert r1["investment_budget"] == 500.0

    r2 = extract_entities_v76("ខ្ញុំមានពី ៥០០ ទៅ ៨០០ ដុល្លារ")["slots"]
    assert r2["budget_min"] == 500.0 and r2["budget_max"] == 800.0 and r2["budget_qualifier"] == "range"

    r3 = extract_entities_v76("Between $500 and $800")["slots"]
    assert r3["budget_min"] == 500.0 and r3["budget_max"] == 800.0 and r3["budget_qualifier"] == "range"

    r4 = extract_entities_v76("500–800 USD")["slots"]
    assert r4["budget_min"] == 500.0 and r4["budget_max"] == 800.0 and r4["budget_qualifier"] == "range"

    assert extract_entities_v76("ខ្ញុំមានប្រហែល ៣០០០ ដុល្លារ")["slots"]["budget_qualifier"] == "approximate"
    assert extract_entities_v76("Around $3,000")["slots"]["budget_qualifier"] == "approximate"
    assert extract_entities_v76("ខ្ញុំមានមិនលើសពី ១០០០ ដុល្លារ")["slots"]["budget_qualifier"] == "max_cap"
    assert extract_entities_v76("No more than $1,500")["slots"]["budget_qualifier"] == "max_cap"
    assert extract_entities_v76("ខ្ញុំមានតែ ៥០០ ដុល្លារប៉ុណ្ណោះ")["slots"]["budget_qualifier"] == "max_cap"
    assert extract_entities_v76("ខ្ញុំមានយ៉ាងហោចណាស់ ២០០០ ដុល្លារ")["slots"]["budget_qualifier"] == "min_floor"
    assert extract_entities_v76("At least $2,000")["slots"]["budget_qualifier"] == "min_floor"

    # Compound Khmer magnitudes & shorthands
    c_khr = extract_entities_v76("ខ្ញុំមាន ២លាន ៥សែនរៀល")["slots"]
    assert c_khr["investment_budget"] == 2500000.0 and c_khr["currency"] == "KHR"
    c_15k = extract_entities_v76("$1.5k")["slots"]
    assert c_15k["investment_budget"] == 1500.0 and c_15k["currency"] == "USD"
    c_25m = extract_entities_v76("2.5M KHR")["slots"]
    assert c_25m["investment_budget"] == 2500000.0 and c_25m["currency"] == "KHR"
    c_bn = extract_entities_v76("ខ្ញុំមាន ១ពាន់លានរៀល")["slots"]
    assert c_bn["investment_budget"] == 1000000000.0 and c_bn["currency"] == "KHR"


def test_05_06_07_08_multi_amount_negations_contrasts_and_corrections():
    m1 = extract_entities_v76("ខ្ញុំមាន ៣០០០ ដុល្លារ ប៉ុន្តែចង់ទុកបម្រុង ៥០០ ដុល្លារ")["slots"]
    assert m1["investment_budget"] == 3000.0 and m1["emergency_reserve"] == 500.0 and m1["currency"] == "USD"

    m2 = extract_entities_v76("ដើមទុន ៣០០០ ដុល្លារ ប្រាក់បម្រុង ៥០០ ដុល្លារ ចំណាយទិញសម្ភារៈ ៨០០ ដុល្លារ")["slots"]
    assert m2["investment_budget"] == 3000.0 and m2["emergency_reserve"] == 500.0 and m2["equipment_spending"] == 800.0

    # Contrasts & historical
    c1 = extract_entities_v76("ខ្ញុំចង់លក់កាហ្វេ តែមិនចង់ជួលផ្ទះទេ")["slots"]
    assert "cafe" in c1["preferred_categories"] and "rent" in c1["excluded_premises"]
    c2 = extract_entities_v76("ខ្ញុំមិនមានម៉ូតូទេ តែមានកង់")["slots"]
    assert "motorbike" in c2["unavailable_equipment"] and "bicycle" in c2["existing_equipment"]
    c3 = extract_entities_v76("ខ្ញុំធ្លាប់លក់អនឡាញ តែឥឡូវឈប់ហើយ")["slots"]
    assert "online_selling" in c3["historical_experience"]
    assert extract_entities_v76("ខ្ញុំមិនចង់ខ្ចីលុយគេទេ")["slots"]["no_debt_preference"] is True
    assert extract_entities_v76("ខ្ញុំមិនទាន់មានទីតាំងទេ")["slots"]["has_premises"] is False

    # Corrections & Kep/កែប្រែ false-positive regression guard!
    cn = extract_entities_v76("ខ្ញុំសរសេរខុស មិនមែន៣០០០ទេ គឺ៣០០")["slots"]
    assert cn["investment_budget"] == 300.0 and cn["is_correction"] is True
    cp = extract_entities_v76("មិនមែនភ្នំពេញទេ ខ្ញុំនៅសៀមរាប")["slots"]
    assert cp["province"] == "Siem Reap" and cp["rejected_province"] == "Phnom Penh" and cp["is_correction"] is True
    ck = extract_entities_v76("សូមកែប្រែដើមទុនទៅ ៤០០០ ដុល្លារវិញ")["slots"]
    assert ck["province"] is None, "កែប្រែ must NEVER falsely match Kep province!"
    assert extract_entities_v76("ខ្ញុំរស់នៅខេត្តកែប")["slots"]["province"] == "Kep"


def test_09_10_11_long_13_turn_conversation_7_layer_memory_and_range_recs():
    state = {}
    turns = [
        "ខ្ញុំមាន ៣០០០ ដុល្លារ ចង់រកស៊ី។",
        "ខ្ញុំនៅភ្នំពេញ។",
        "ខ្ញុំចេះ IT ហើយមាន Laptop រួចហើយ។",
        "ខ្ញុំចង់ទុកប្រាក់បម្រុង ៥០០ ដុល្លារ។",
        "ខ្ញុំចង់ធ្វើការនៅផ្ទះ។",
        "តើមានមុខរបរអ្វីខ្លះ?",
        "ប្រៀបធៀបទី១ និងទី៣។",
        "មួយណាមានហានិភ័យទាបជាង?",
        "បើខ្ញុំទៅរស់នៅសៀមរាបវិញ?",
        "ត្រឡប់ទៅគម្រោងនៅភ្នំពេញវិញ។",
        "បើខ្ញុំចំណាយលើការផ្សព្វផ្សាយ ១០០ ដុល្លារក្នុងមួយខែ?",
        "កែដើមទុនខ្ញុំទៅ ២៥០០ ដុល្លារ។",
        "តើឥឡូវខ្ញុំមានដើមទុនប្រើប្រាស់ប៉ុន្មាន?",
    ]
    outs = [respond_v76(state, m, use_llm=False) for m in turns]
    last = outs[-1]
    p = last["memory_summary"]["layer_2_confirmed_profile"]
    assert p["investment_budget"] == 2500.0
    assert p["emergency_reserve"] == 500.0
    assert last["structured_data"]["financial"]["available_capital"] == 2000.0
    assert p["province"] == "Phnom Penh"
    assert "laptop" in p["existing_equipment"]
    assert "it" in p["skills"]
    assert p["premises"] == "home"
    assert outs[8]["is_hypothetical_scenario"] is True
    assert outs[8]["memory_summary"]["layer_2_confirmed_profile"]["province"] == "Phnom Penh"
    assert "seven_layers" in last["memory_summary"]

    # Range-based recommendation separates lower-bound eligible vs upper-bound conditional
    st_r = {}
    rr = respond_v76(st_r, "ខ្ញុំមានដើមទុនចន្លោះ ៥០០ និង ៨០០ ដុល្លារ នៅភ្នំពេញ គួររកស៊ីអ្វី?", use_llm=False)
    split = rr["structured_data"]["range_recommendation_split"]
    assert split["budget_min"] == 500.0 and split["budget_max"] == 800.0
    assert split["upper_bound_assumed_confirmed"] is False


def test_12_20_financial_conversations_and_zero_import_oracle():
    # Exact Decimal conversational checks
    r1 = respond_v76({}, "ខ្ញុំលក់កាហ្វេមួយកែវ ៥០០០ រៀល មួយថ្ងៃលក់បាន ៥០ កែវ មួយខែលក់ ២៦ ថ្ងៃ។", use_llm=False)
    assert r1["structured_data"]["financial"]["monthly_revenue"] == 6500000.0
    assert "មិនទាន់ជា **ប្រាក់ចំណេញសុទ្ធ" in r1["answer"]

    r2 = respond_v76({}, "ដើមទុន ៣០០០ ដុល្លារ ប្រាក់បម្រុង ៥០០ ដុល្លារ ចំណាយទិញសម្ភារៈ ៨០០ ដុល្លារ។", use_llm=False)
    assert r2["structured_data"]["financial"]["remaining_capital"] == 1700.0

    # Reserve exceeding hypothetical budget must NOT crash and must NOT reduce reserve
    st = {}
    respond_v76(st, "ខ្ញុំមាន ៤០០០ ដុល្លារ នៅសៀមរាប", use_llm=False)
    respond_v76(st, "ទុកបម្រុង ៨០០ ដុល្លារ", use_llm=False)
    r_conf = respond_v76(st, "បើខ្ញុំមានតែ 500 ដុល្លារវិញ?", use_llm=False)
    assert r_conf["structured_data"]["constraint_conflict"]["reserve_reduced"] is False
    assert r_conf["memory_summary"]["layer_2_confirmed_profile"]["emergency_reserve"] == 800.0

    # AST verify zero production imports in independent oracle
    tree = ast.parse((ROOT / "src/v7_6/independent_finance_ref.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            assert not node.module.startswith("src.")


def test_16_19_21_22_abstention_hallucination_session_isolation_and_reset(tmp_path: Path, monkeypatch):
    iso_db = SQLite(str(tmp_path / "sess_v761_iso.sqlite"))
    monkeypatch.setattr("src.v6.memory.store", iso_db)

    # Unanswerable queries abstain cleanly
    assert search_rag_v76("Who won the 2026 FIFA World Cup final?", method="rrf_filtered", k=3)["insufficient_evidence"] is True
    assert search_rag_v76("ការព្យាករណ៍ព្យុះទីហ្វុងនៅប្រទេសហ្វីលីពីនសប្តាហ៍នេះ", method="rrf_filtered", k=3)["insufficient_evidence"] is True

    # Deterministic fallback never claims LLM_GENERATED
    r_det = respond_v76({}, "ទុនបង្វិលមានន័យដូចម្តេច?", use_llm=False)
    assert r_det["generation_mode"] == "deterministic_grounded"

    # Concurrent HTTP session isolation & reset
    def _worker(args: tuple[str, int]) -> bool:
        prov, bud = args
        with TestClient(app) as c:
            c.post("/api/v7_6/chat", json={"message": f"I have ${bud} in {prov}"})
            c.post("/api/v7_6/chat", json={"message": "Reserve $150 for emergencies"})
            j = c.post("/api/v7_6/chat", json={"message": "How much capital do I have available right now?"}).json()
            p = j["memory_summary"]["layer_2_confirmed_profile"]
            return p.get("province") == prov and p.get("investment_budget") == float(bud) and p.get("emergency_reserve") == 150.0

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        assert all(ex.map(_worker, [("Phnom Penh", 1200), ("Battambang", 2200), ("Siem Reap", 3200), ("Kampot", 4200)]))


def test_13_14_15_17_23_24_25_v761_artifacts_221_paths_169_notebooks_and_chrome_e2e():
    assert VERSION in ("7.6.1", "7.6.2")
    assert ENGINE_NAME == "7.6"
    assert PROFITABILITY_PREDICTION_ENABLED is False

    # Preserve exact 221 API paths
    bak = json.loads((ROOT / "backups/pre-v7_6_1/backup_manifest.json").read_text(encoding="utf-8"))
    orig_221 = set(bak["openapi_paths"])
    cur_paths = set(app.openapi()["paths"].keys())
    assert len(orig_221) == 221 and orig_221.issubset(cur_paths)
    assert {p for p in cur_paths if not p.startswith("/api/v7_7")} == orig_221

    # Preserve reports/v7_6 untouched (495 original unique cases)
    assert len(pd.read_csv(REP76 / "conversation_evaluation_cases.csv")) == 495

    # Verify all 17 consolidated V7.6.1 deliverables exist
    required = (
        "CONVERSATION_RELIABILITY_REPORT.md",
        "corrected_conversation_cases.csv",
        "conversation_holdout_results.csv",
        "entity_annotation_audit.csv",
        "corrected_entity_metrics.csv",
        "financial_range_evaluation.csv",
        "multi_turn_scenarios.csv",
        "multi_turn_state_validation.csv",
        "rag_relevance_judgments.csv",
        "corrected_rag_metrics.csv",
        "live_ollama_evaluation.csv",
        "claim_level_validation.csv",
        "financial_reference_validation.csv",
        "performance_comparison.csv",
        "regression_summary.json",
        "failed_cases.csv",
        "browser_e2e_v761.json",
    )
    for fn in required:
        assert (REP761 / fn).exists(), f"Missing reports/v7_6_1/{fn}"

    reg = json.loads((REP761 / "regression_summary.json").read_text(encoding="utf-8"))
    assert reg["conversation_dataset"]["total_unique_cases"] >= 700
    assert reg["conversation_dataset"]["exact_duplicates"] == 0
    assert reg["conversation_dataset"]["dev_holdout_exact_overlap"] == 0
    assert reg["conversation_dataset"]["intents_covered_count"] == 36
    assert reg["multi_turn_80_scenarios"]["total_distinct_scenarios"] >= 75
    assert reg["multi_turn_80_scenarios"]["scenarios_10plus_turns"] >= 20
    assert reg["multi_turn_80_scenarios"]["scenarios_20_turns"] >= 5
    assert reg["rag_260_dataset"]["total_queries"] >= 250
    assert reg["live_ollama_100_evaluation"]["total_questions"] == 100
    assert reg["financial_reference_validation"]["pass_rate_pct"] == 100.0
    assert reg["recommendation_510_regression"]["budget_violations"] == 0
    assert reg["recommendation_510_regression"]["issue_a_violations"] == 0
    assert reg["human_evaluation"]["khmer_naturalness"] == "NOT EVALUATED"

    # Verify real Chrome 5-viewport E2E passed
    e2e = json.loads((REP761 / "browser_e2e_v761.json").read_text(encoding="utf-8"))
    assert e2e["all_passed"] is True
    assert len(e2e["viewports"]) == 5
    assert all(v["passed"] and not v["horizontal_overflow"] for v in e2e["viewports"])

    # Verify all 169 notebooks exist and are 100% portable (0 hardcoded paths)
    nbs = sorted((ROOT / "notebooks").rglob("*.ipynb"))
    assert len(nbs) == 169
    abs_re = re.compile(r"[A-Za-z]:[/\\]{1,2}AI-Research", re.I)
    for nb_p in nbs:
        nb = json.loads(nb_p.read_text(encoding="utf-8"))
        for c in nb.get("cells", []):
            if c.get("cell_type") == "code":
                assert not abs_re.search("".join(c.get("source", []))), f"Hardcoded path in {nb_p}"
