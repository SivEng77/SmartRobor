"""SmartRobor AI V7.3 Comprehensive Automated Test & 2,000-Profile Evaluation Suite.

Covers Phases 2–13:
- Local LLM health separation, cancellation, timeout/offline fallback & live qwen3:4b verification
- All 16 Phase 3 Khmer utterances, 11-field financial disambiguation & 520-utterance NLU benchmark
- Fresh HTTP /api/v7_3/chat & /api/v7_3/chat/stream session memory, references, explain & risk compare
- 15-factor explainable recommendations, personalization diversity & hard-constraint invariants
- 115-category knowledge catalog (12 simulated / 0 verified / 103 unknown) & 10 business models
- Fast indexed FTS5 MoC search (no GPS fabrication), data lineage & 166 entity-matching review inspector
- Phase 9 Hybrid RAG path scrubbing & traceable evaluation metrics
- Phase 10 AI Response Self-Checker (rejection, single retry, grounded deterministic fallback)
- Phase 11 all 5 Financial What-If questions, 8-scenario suite & monetary serialization contract
- Phase 13 2,000 reproducible synthetic entrepreneur profiles across all 25 provinces (V7.2 vs V7.3)
"""

from __future__ import annotations

import os
import random
import threading

import httpx
import pytest
from fastapi.testclient import TestClient

from api.main import app
from src.v6 import memory as v6_memory
from src.v6.engine import census
from src.v6_6.finance import ProfileV66
from src.v6_6.scoring import RecommendationRequestV66
from src.v7_1.recommendations import recommend_v71_with_alternatives
from src.v7_3.khmer_nlu import evaluate_bilingual_nlu_benchmark, extract_v73_intent
from src.v7_3.llm_service import generate_structured_answer, generate_with_local_llm, get_llm_health
from src.v7_3.recommendations import recommend_v73
from src.v7_3.self_check import check_response_grounding, validate_and_finalize_response


@pytest.fixture(autouse=True)
def isolated_v73_sessions(tmp_path, monkeypatch):
    monkeypatch.setattr(v6_memory, "store", v6_memory.SQLite(tmp_path / "v73_sessions.sqlite"))
    v6_memory.sessions.clear()
    yield
    v6_memory.sessions.clear()


# ==============================================================================
# PHASE 2: LOCAL LLM HEALTH, CANCELLATION & FALLBACK HONESTY
# ==============================================================================


def test_v73_llm_offline_and_cancellation_never_fakes_llm(monkeypatch):
    def fake_get(*a, **k):
        raise httpx.ConnectError("refused")

    monkeypatch.setattr(httpx, "get", fake_get)
    h = get_llm_health()
    assert h["status"] == "Unavailable"
    assert h["connection_status"] == "offline"
    assert h["model_available"] is False
    assert h["provider"] == "deterministic"
    assert h["generation_mode"] == "deterministic_fallback"
    assert h["fallback_reason"] is not None

    # Cancellation before start returns deterministic fallback immediately
    ev = threading.Event()
    ev.set()
    res = generate_with_local_llm(prompt="test", cancel_event=ev, fallback_text="SAFE_FALLBACK")
    assert res["generation_mode"] == "deterministic_fallback"
    assert res["provider"] == "deterministic"
    assert res["text"] == "SAFE_FALLBACK"
    assert res["fallback_reason"] == "request_cancelled_before_start"

    # FastAPI health separates fastapi_status from llm_status
    with TestClient(app) as c:
        rh = c.get("/api/v7_3/health").json()
        assert rh["fastapi_status"] == "Operational"
        assert rh["llm_status"] == "Unavailable"
        assert rh["profitability_prediction_enabled"] is False


@pytest.mark.skipif(os.getenv("V7_LIVE_OLLAMA", "0") != "1", reason="Live Ollama opt-in test")
def test_v73_live_ollama_qwen3_en_and_km_structured_generation():
    h = get_llm_health()
    assert h["status"] == "Operational"
    assert h["model_available"] is True

    en = generate_structured_answer(
        prompt="Explain in one sentence why emergency reserves should stay separate from business cash.",
        language="en",
        fallback_text="FALLBACK",
    )
    assert en["provider"] == "ollama"
    assert en["generation_mode"] == "llm"
    assert en["model"] == "qwen3:4b"
    assert "<think>" not in en["text"].lower()

    km = generate_structured_answer(
        prompt="ពន្យល់ក្នុងមួយប្រយោគខ្លីថា ហេតុអ្វីត្រូវទុកប្រាក់បម្រុងបន្ទាន់ដាច់ដោយឡែក។",
        language="km",
        fallback_text="FALLBACK",
    )
    assert km["provider"] == "ollama"
    assert km["generation_mode"] == "llm"
    assert km["model"] == "qwen3:4b"
    assert any("\u1780" <= ch <= "\u17ff" for ch in km["text"])


# ==============================================================================
# PHASE 3: ALL 16 KHMER UTTERANCES, 11-FIELD DISAMBIGUATION & 520-UTTERANCE BENCHMARK
# ==============================================================================


def test_v73_all_16_phase3_khmer_utterances_and_11_financial_fields():
    ctx = {"investment_budget": 5000, "currency": "USD", "province": "Battambang"}

    assert extract_v73_intent("ខ្ញុំមានដើមទុន ៥ពាន់ដុល្លារ")["financial_slots"]["investment_budget"] == 5000.0
    assert extract_v73_intent("ខ្ញុំមានលុយ ៥០០០$")["financial_slots"]["investment_budget"] == 5000.0
    r_khr = extract_v73_intent("ខ្ញុំមានទុន ៥លានរៀល")
    assert r_khr["financial_slots"]["investment_budget"] == 5000000.0 and r_khr["delta"]["currency"] == "KHR"
    assert extract_v73_intent("ខ្ញុំមានលុយ ២ម៉ឺនដុល្លារ")["financial_slots"]["investment_budget"] == 20000.0
    assert "discover_ideas" in extract_v73_intent("ខ្ញុំចង់រកស៊ីតែមិនដឹងថារកស៊ីអ្វី")["intents"]
    assert "cooking" in extract_v73_intent("ខ្ញុំមិនចេះធ្វើម្ហូបទេ")["lacked_skills"]
    assert extract_v73_intent("ខ្ញុំអត់មានទីតាំងទេ")["delta"]["premises"] == "rent"
    assert extract_v73_intent("ខ្ញុំមានផ្ទះស្រាប់")["delta"]["premises"] == "own"
    assert extract_v73_intent("ខ្ញុំអាចធ្វើបានតែពេលល្ងាច")["delta"]["schedule"] == "part-time evening"
    assert extract_v73_intent("ខ្ញុំចង់រកស៊ីតាមអនឡាញ")["delta"]["business_type"] == "ONLINE"

    r_prof = extract_v73_intent("ខ្ញុំចង់បានចំណេញ ៥០០ ដុល្លារក្នុងមួយខែ", current_profile=ctx)
    assert r_prof["financial_slots"]["monthly_profit"] == 500.0
    assert "investment_budget" not in r_prof["delta"]

    assert extract_v73_intent("បើប្ដូរទៅខេត្តកំពតវិញ?", current_profile=ctx)["delta"]["province"] == "Kampot"
    assert extract_v73_intent("មានមុខរបរផ្សេងទៀតទេ?", current_profile=ctx)["primary_intent"] == "alternatives"
    assert extract_v73_intent("មួយណាមានហានិភ័យតិចជាង?", current_profile=ctx)["primary_intent"] == "compare_risk"
    assert extract_v73_intent("ហេតុអ្វីបានជាអ្នកណែនាំមុខរបរនេះ?", current_profile=ctx)["primary_intent"] == "explain_recommendation"
    assert "cafe" in extract_v73_intent("ខ្ញុំមិនចង់បើកហាងកាហ្វេទេ", current_profile=ctx)["delta"]["excluded_categories"]

    # Non-budget financial fields MUST NEVER overwrite investment_budget!
    for msg, expected_slot, expected_val in [
        ("ខ្ញុំមានបំណុល ១០០០ ដុល្លារ", "existing_debt", 1000.0),
        ("ខ្ញុំចង់ខ្ចីធនាគារ ២០០០ ដុល្លារ", "loan_amount", 2000.0),
        ("ចំណាយប្រចាំខែ ៤០០ ដុល្លារ", "monthly_expenses", 400.0),
        ("ខ្ញុំមានឧបករណ៍តម្លៃ ៨០០ ដុល្លារ", "equipment_value", 800.0),
        ("ចំណូលលក់ប្រចាំខែ ១៥០០ ដុល្លារ", "monthly_revenue", 1500.0),
    ]:
        out = extract_v73_intent(msg, current_profile=ctx)
        assert out["financial_slots"][expected_slot] == expected_val
        assert "investment_budget" not in out["delta"], f"{msg} illegally overwrote investment_budget!"


def test_v73_520_utterance_bilingual_nlu_benchmark():
    metrics = evaluate_bilingual_nlu_benchmark()
    assert metrics["dataset_label"] == "SYNTHETIC_EVALUATION"
    assert metrics["total_utterances"] >= 500
    assert metrics["intent_accuracy"] >= 0.98
    assert metrics["entity_extraction_accuracy"] >= 0.98
    assert metrics["slot_f1"] >= 0.98


# ==============================================================================
# PHASE 4: FRESH HTTP /api/v7_3/chat & STREAMING CONVERSATION INTELLIGENCE
# ==============================================================================


def test_v73_fresh_http_conversation_memory_references_and_isolation():
    with TestClient(app) as c1, TestClient(app) as c2:
        # Fresh client 1 without calling any /api/v6/* route
        r1 = c1.post("/api/v7_3/chat", json={"message": "ខ្ញុំមានដើមទុន ៥ពាន់ដុល្លារ នៅបាត់ដំបង", "use_llm": False})
        assert r1.status_code == 200
        assert "sr6" in c1.cookies
        j1 = r1.json()
        assert j1["profile_summary"]["investment_budget"] == 5000.0
        assert j1["profile_summary"]["province"] == "Battambang"
        assert j1["profile_summary"]["monetary_contract"]["investment_budget"]["decimal"] == "5000.00"

        # Turn 2: reserve + debt must NOT overwrite $5000 budget
        r2 = c1.post("/api/v7_3/chat", json={"message": "ខ្ញុំចង់ទុកលុយ ១០០០ ដុល្លារសម្រាប់បន្ទាន់", "use_llm": False}).json()
        assert r2["profile_summary"]["investment_budget"] == 5000.0
        assert r2["profile_summary"]["emergency_reserve"] == 1000.0
        assert r2["profile_summary"]["available_capital"] == 4000.0

        r3 = c1.post("/api/v7_3/chat", json={"message": "ខ្ញុំមានបំណុល ៧០០ ដុល្លារ", "use_llm": False}).json()
        assert r3["profile_summary"]["investment_budget"] == 5000.0
        assert r3["profile_summary"]["existing_debt"] == 700.0

        # Turn 4: Explain recommendation ("ហេតុអ្វីបានជាអ្នកណែនាំមុខរបរនេះ?")
        r4 = c1.post("/api/v7_3/chat", json={"message": "ហេតុអ្វីបានជាអ្នកណែនាំមុខរបរនេះ?", "use_llm": False}).json()
        assert r4["primary_intent"] == "explain_recommendation"
        assert r4["returned_count"] == 1

        # Turn 5: Compare risk ("មួយណាមានហានិភ័យតិចជាង?")
        r5 = c1.post("/api/v7_3/chat", json={"message": "មួយណាមានហានិភ័យតិចជាង?", "use_llm": False}).json()
        assert r5["primary_intent"] == "compare_risk"
        assert "lowest_risk_option" in r5

        # Turn 6: Remove coffee shops + generate plan for the first business
        r6 = c1.post("/api/v7_3/chat", json={"message": "Remove coffee shops", "use_llm": False}).json()
        assert "cafe" in r6["profile_summary"]["excluded_categories"]
        assert all(x["business_id"] != "cafe" for x in r6["recommendations"])

        # Turn 7: Financial what-if directly inside chat
        r7 = c1.post("/api/v7_3/chat", json={"message": "What happens if sales decrease by 20%?", "use_llm": False}).json()
        assert r7["primary_intent"] == "financial_what_if"
        assert "what_if_calculation" in r7

        # Client 2 fresh stream endpoint stays completely isolated
        rs = c2.post("/api/v7_3/chat/stream", json={"message": "I have $8000 in Kampot.", "use_llm": False})
        assert rs.status_code == 200
        assert "sr6" in c2.cookies
        assert c2.cookies["sr6"] != c1.cookies["sr6"]
        assert "event: result" in rs.text
        c2_check = c2.post("/api/v7_3/chat", json={"message": "Hello", "use_llm": False}).json()
        assert c2_check["profile_summary"]["province"] == "Kampot"
        assert c2_check["profile_summary"]["existing_debt"] is None


# ==============================================================================
# PHASE 5, 6, 7, 8, 9, 10, 11 ENDPOINT & UNIT VERIFICATIONS
# ==============================================================================


def test_v73_15factor_personalization_and_diversity():
    p_barista = ProfileV66(investment_budget=15000, emergency_reserve=2000, currency="USD", province="Phnom Penh", skills=["barista"])
    p_mech = ProfileV66(investment_budget=15000, emergency_reserve=2000, currency="USD", province="Phnom Penh", skills=["mechanic"])
    r_b = recommend_v73(RecommendationRequestV66(profile=p_barista, top_n=3))
    r_m = recommend_v73(RecommendationRequestV66(profile=p_mech, top_n=3))

    assert r_b["returned_count"] == 3 and r_m["returned_count"] == 3
    assert len(r_b["recommendations"][0]["score_breakdown_15"]) == 15
    # Distinct profiles MUST receive meaningfully different Top-1 business recommendations
    assert r_b["recommendations"][0]["business_id"] != r_m["recommendations"][0]["business_id"]
    # Sector diversity: Top-3 should cover >=2 distinct sectors
    assert r_b["distinct_sectors_returned"] >= 2
    assert r_m["distinct_sectors_returned"] >= 2


def test_v73_115_catalog_10_models_and_fast_moc_fts_and_entity_matches():
    with TestClient(app) as c:
        cat = c.get("/api/v7_3/catalog", params={"size": 200}).json()
        assert cat["total"] == 115
        assert cat["summary"]["simulated_templates"] == 12
        assert cat["summary"]["verified_templates"] == 0
        assert cat["summary"]["unknown_startup_cost_categories"] == 103
        assert cat["summary"]["business_models_supported"] == 10

        models = c.get("/api/v7_3/catalog/models").json()
        assert models["total_models"] == 10

        calc = c.post(
            "/api/v7_3/catalog/calculate",
            json={
                "business_model": "Repair services",
                "currency": "USD",
                "equipment": 900,
                "inventory": 300,
                "setup": 200,
                "monthly_fixed": 280,
                "selling_price": 18,
                "variable_cost": 5,
                "daily_units": 4,
                "operating_days": 26,
                "working_capital_months": 3,
                "investment_budget": 3000,
                "emergency_reserve": 500,
            },
        )
        assert calc.status_code == 200
        cj = calc.json()
        assert cj["evidence_status"] == "USER_PROVIDED"
        assert cj["total_required_capital"] == 2240.0
        assert cj["available_capital"] == 2500.0
        assert cj["funding_gap"] == 0.0

        # Fast FTS5 MoC search (no GPS fabrication)
        moc = c.get("/api/v7_3/data/moc/search", params={"province": "Battambang", "category": "cafe", "size": 5}).json()
        assert moc["search_engine"] == "fts5_sidecar_index"
        assert moc["gps_fabricated"] is False
        assert moc["separate_from_osm"] is True
        assert moc["total"] > 0
        assert all(x["has_gps"] is False and x["latitude"] is None for x in moc["items"])

        # 166 entity matching candidates (zero auto approvals)
        em = c.get("/api/v7_3/data/entity-matches", params={"size": 10}).json()
        assert em["total_candidates"] == 166
        assert em["auto_approvals_performed"] == 0

        # Data lineage & ML inventory
        lin = c.get("/api/v7_3/data/lineage").json()
        assert lin["sources_count"] >= 5
        ml = c.get("/api/v7_3/ml/inventory").json()
        assert ml["profitability_prediction_enabled"] is False
        assert ml["total_models"] >= 1


def test_v73_rag_scrubbing_and_self_checker_rejection_retry_and_fallback():
    with TestClient(app) as c:
        rag = c.post("/api/v7_3/rag/search", json={"query": "Battambang economic census", "mode": "reranked", "k": 3}).json()
        assert rag["developer_paths_scrubbed"] is True
        for it in rag["items"]:
            assert "datasets/" not in it["source_name"]
            assert ".sqlite" not in it["source_name"]

    # Self-checker rejects profit guarantees, <think>, dev paths, and hallucinated numbers
    bad = check_response_grounding(
        text="<think>secret</think> We guarantee 100% profit of $999999 from datasets/v4/directory.sqlite in Siem Reap.",
        language="en",
        allowed_numbers={5000.0, 1000.0, 4000.0},
        expected_province="Battambang",
    )
    assert bad["passed"] is False
    assert "internal_think_tag_detected" in bad["failure_reasons"]
    assert "developer_file_path_leaked" in bad["failure_reasons"]
    assert "unsupported_profitability_guarantee" in bad["failure_reasons"]
    assert any(r.startswith("ungrounded_number:") for r in bad["failure_reasons"])
    assert any(r.startswith("province_mismatch:") for r in bad["failure_reasons"])

    # Retry once succeeds when retry returns grounded text; falls back deterministically when retry also fails
    fin_ok = validate_and_finalize_response(
        candidate_text="Guaranteed 100% profit of $999999!",
        deterministic_fallback="Grounded fallback with $4,000.00 available in Battambang.",
        language="en",
        allowed_numbers={4000.0},
        expected_province="Battambang",
        is_llm_output=True,
        retry_fn=lambda reasons: {"generation_mode": "llm", "text": "Grounded retry with $4,000.00 in Battambang."},
    )
    assert fin_ok["self_check_status"] == "passed_after_retry"
    assert fin_ok["retry_attempted"] is True

    fin_fb = validate_and_finalize_response(
        candidate_text="Guaranteed 100% profit!",
        deterministic_fallback="Safe deterministic fallback.",
        language="en",
        allowed_numbers={4000.0},
        is_llm_output=True,
        retry_fn=lambda reasons: {"generation_mode": "llm", "text": "Still guaranteed 100% profit!"},
    )
    assert fin_fb["self_check_status"] == "fallback_after_retry_rejection"
    assert fin_fb["fell_back_to_deterministic"] is True
    assert fin_fb["text"] == "Safe deterministic fallback."


def test_v73_all_5_financial_what_if_questions_and_8_scenarios():
    questions = [
        ("What happens if sales decrease by 20%?", "sales_decrease_pct"),
        ("What if my rent increases by $100?", "rent_increase_usd"),
        ("How many products must I sell per day?", "daily_break_even_units"),
        ("How much revenue is needed to earn $500 profit?", "revenue_for_target_profit"),
        ("Can I operate for three months without revenue?", "zero_revenue_runway"),
    ]
    with TestClient(app) as c:
        for q, expected_kind in questions:
            r = c.post(
                "/api/v7_3/financial/what-if",
                json={"question": q, "business_id": "cafe", "investment_budget": 5000, "emergency_reserve": 1000},
            )
            assert r.status_code == 200, f"Failed on {q}: {r.text}"
            j = r.json()
            assert j["provider"] == "deterministic"
            assert j["calculation"]["kind"] == expected_kind

        # Also verify the 8-scenario deterministic Decimal suite & 12-month reconciliation
        from src.v7_3.financial_qa import build_default_assumptions_for_category
        sc_resp = c.post("/api/v7_3/financial/scenarios", json=build_default_assumptions_for_category().model_dump(mode="json"))
        assert sc_resp.status_code == 200
        sj = sc_resp.json()
        assert len(sj["scenarios"]) == 8
        assert len(sj["projection_12m"]) == 12
        assert sj["cash_flow_reconciled"] is True


# ==============================================================================
# PHASE 13: 2,000 REPRODUCIBLE SYNTHETIC PROFILES ACROSS ALL 25 JURISDICTIONS
# ==============================================================================


def test_v73_2000_reproducible_synthetic_profiles_v72_vs_v73_invariants():
    """Evaluate 2,000 reproducible synthetic profiles covering all 25 Cambodian jurisdictions."""
    rng = random.Random(732026)
    provinces = sorted(census().keys())
    assert len(provinces) == 25
    skill_pool = [[], ["barista"], ["cooking"], ["sales"], ["it"], ["mechanic"], ["pharmacy"], ["hospitality"], ["fashion", "sales"]]
    ex_pool = [[], ["cafe"], ["food"], ["bar"], ["hotel"], ["clothes"]]
    premises_pool = ["rent", "own", None]
    btype_pool = ["PHYSICAL", "ONLINE", "HYBRID", None]

    v73_sectors_sum = 0
    v72_sectors_sum = 0
    eligible_profiles = 0
    top1_diff_count = 0

    for i in range(2000):
        prov = provinces[i % 25]
        budget = rng.choice([0, 500, 1500, 3000, 4500, 6000, 10000, 18000, 35000, 80000])
        reserve = rng.choice([0, 200, 500, 1000, 2000, 5000])
        if reserve > budget:
            reserve = budget  # valid non-negative available capital
        top_n = rng.choice([1, 2, 3, 5])
        prof = ProfileV66(
            investment_budget=budget,
            emergency_reserve=reserve,
            currency="USD",
            province=prov,
            skills=rng.choice(skill_pool),
            excluded_categories=rng.choice(ex_pool),
            premises=rng.choice(premises_pool),
            business_type=rng.choice(btype_pool),
            hours_per_week=rng.choice([None, 12.0, 20.0, 45.0, 60.0]),
            experience_years=rng.choice([None, 0.0, 2.0, 6.0]),
            expected_monthly_income=rng.choice([None, 300, 800, 2000]),
        )
        req = RecommendationRequestV66(profile=prof, top_n=top_n)
        res73 = recommend_v73(req)
        res72 = recommend_v71_with_alternatives(req)

        avail = budget - reserve
        assert avail >= 0
        assert res73["profitability_prediction_enabled"] is False
        assert res73["returned_count"] <= top_n

        recs = res73["recommendations"]
        ids = [r["business_id"] for r in recs]
        assert len(ids) == len(set(ids)), "Duplicate recommendation ID"

        for r in recs:
            assert r["financial"]["total_required"] <= avail + 0.01, "Over-budget recommendation!"
            assert r["financial"]["remaining_available_budget"] >= -0.01
            assert r["business_id"] not in prof.excluded_categories
            if "food" in prof.excluded_categories:
                assert r["category"] != "Food and beverage"
            assert len(r["score_breakdown_15"]) == 15

        if recs and res72["recommendations"]:
            eligible_profiles += 1
            v73_sectors_sum += len({r["category"] for r in recs})
            v72_sectors_sum += len({r["category"] for r in res72["recommendations"]})
            if recs[0]["business_id"] != res72["recommendations"][0]["business_id"]:
                top1_diff_count += 1

    assert eligible_profiles > 500
    assert v73_sectors_sum >= v72_sectors_sum, "V7.3 diversity should match or improve distinct sector coverage vs V7.2"


# ==============================================================================
# PHASE 9 REGRESSION: FINANCIAL & BUSINESS CONCEPT QUESTIONS WITH ACTIVE SESSION
# ==============================================================================


def test_v73_concept_questions_do_not_repeat_stale_budget_and_preserve_session():
    """Reproduces & locks down Phase 9 bug: asking 'តើចំណុចរួចដើមមានន័យដូចម្តេច?' after a $100 budget."""
    with TestClient(app) as c:
        # Turn 1: Low $100 budget in Battambang (previously repeated on Turn 2!)
        r1 = c.post("/api/v7_3/chat", json={"message": "ខ្ញុំមានលុយ ១០០ ដុល្លារ នៅបាត់ដំបង", "use_llm": False})
        assert r1.status_code == 200
        assert r1.json()["profile_summary"]["investment_budget"] == 100.0

        # Turn 2: Exact reported Khmer break-even definition question
        r2 = c.post("/api/v7_3/chat", json={"message": "តើចំណុចរួចដើមមានន័យដូចម្តេច?", "use_llm": False})
        assert r2.status_code == 200
        j2 = r2.json()
        assert j2["primary_intent"] == "concept_question"
        assert j2["returned_count"] == 0
        assert "$100.00" not in j2["answer"], "Must NOT repeat stale $100 budget message!"
        assert "រួច" in j2["answer"] or "ចំណូល" in j2["answer"]
        # Session profile MUST remain preserved
        assert j2["profile_summary"]["investment_budget"] == 100.0
        assert j2["profile_summary"]["province"] == "Battambang"

    # Multi-topic Khmer & English financial concept questions with an active $5,000 session
    with TestClient(app) as c2:
        c2.post("/api/v7_3/chat", json={"message": "I have $5000 with $1000 reserve in Battambang.", "use_llm": False})
        concept_cases = [
            ("តើចំណុចរួចថ្លៃដើមមានន័យដូចម្តេច?", "break_even", "km"),
            ("តើដើមទុនបង្វិលជាអ្វី?", "working_capital", "km"),
            ("តើប្រាក់បម្រុងបន្ទាន់មានន័យយ៉ាងណា?", "emergency_reserve", "km"),
            ("What does break-even point mean?", "break_even", "en"),
            ("What is working capital?", "working_capital", "en"),
            ("What is the difference between gross profit and operating profit?", "gross_vs_operating_profit", "en"),
            ("What is ROI?", "roi", "en"),
            ("What is Business Model Canvas?", "business_model_canvas", "en"),
        ]
        for question, expected_topic, expected_lang in concept_cases:
            resp = c2.post("/api/v7_3/chat", json={"message": question, "use_llm": False})
            assert resp.status_code == 200
            j = resp.json()
            assert j["primary_intent"] == "concept_question", f"Failed intent for {question!r}: {j['primary_intent']}"
            assert j["concept_topic"] == expected_topic, f"Wrong topic for {question!r}: {j.get('concept_topic')}"
            assert j["language"] == expected_lang
            assert j["returned_count"] == 0
            assert "$4,000.00" not in j["answer"] and "$5,000.00" not in j["answer"]
            assert j["profile_summary"]["investment_budget"] == 5000.0
            assert j["profile_summary"]["emergency_reserve"] == 1000.0
            assert j["profile_summary"]["province"] == "Battambang"

        # After concept questions, returning to recommendations still uses preserved $5,000 / $1,000 Battambang!
        r_back = c2.post("/api/v7_3/chat", json={"message": "Recommend top 3 businesses.", "use_llm": False}).json()
        assert r_back["returned_count"] == 3
        assert r_back["profile_summary"]["available_capital"] == 4000.0
        assert r_back["profile_summary"]["province"] == "Battambang"
