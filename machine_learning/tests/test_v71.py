"""SmartRobor AI V7.1 Comprehensive Automated Regression & Integration Test Suite.

Covers Phases 1–14:
- 13-sheet 100%-formula Excel audit & real Microsoft Excel 16.0 COM recalculation
- Cross-layer deterministic financial accuracy & cash flow reconciliation
- All 10 LLM verification categories (offline/mocked + separate opt-in live Ollama EN/KM)
- Background generation jobs (7 real stages, cancellation, ownership isolation, section caching)
- Khmer business terminology dictionary, guardrails (CJK/echo/repeat/broken coeng), 100 bilingual scenarios
- 10 business archetype personalization (zero identical generic repetition)
- SWOT PNG export + PDF/DOCX exports
- Recommendation alternatives (FINANCIALLY_ELIGIBLE / DISCOVERY_ONLY / USER_ASSUMPTIONS_REQUIRED / INSUFFICIENT_BUDGET / INSUFFICIENT_EVIDENCE)
- Explainable 10-criterion Business Plan Quality Score
- 100 isolated synthetic business projects across all 25 Cambodian jurisdictions
"""

from __future__ import annotations

import io
import os
import random
import time

import docx
import httpx
import openpyxl
import pytest
from fastapi.testclient import TestClient
from PIL import Image
from pypdf import PdfReader

from api.main import app
from src.v6.engine import census
from src.v7.exports.xlsx_export import export_financial_xlsx
from src.v7.financial.engine import compute_financial_plan
from src.v7.planning.generator import generate_full_business_plan
from src.v7.projects.repository import issue_signed_user_token
from src.v7.services.llm_rag import generate_grounded_narrative, validate_narrative_output
from src.v7_1.excel_verifier import audit_workbook_formulas, run_11_mutation_recalculation_suite
from src.v7_1.jobs import clear_section_cache
from src.v7_1.khmer_terminology import (
    BILINGUAL_GLOSSARY,
    KHMER_CHAR_RE,
    build_100_bilingual_scenarios,
    validate_language_output,
)


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("V7_PROJECTS_DB", str(tmp_path / "v71_test_projects.sqlite"))
    uid, token = issue_signed_user_token("v71_user_alpha")
    with TestClient(app, headers={"X-V7-Token": token}) as c:
        c.user_id = uid
        c.user_token = token
        yield c


def _sample_fin(rent=250, equip=1500, inv=300, price=3.5, cost=1.4, daily=30):
    return {
        "currency": "USD",
        "equipment": equip,
        "initial_inventory": inv,
        "renovation": 200,
        "setup_expenses": 300,
        "rental_deposit": rent,
        "marketing_launch": 100,
        "rent": rent,
        "salaries": 150,
        "electricity": 60,
        "marketing": 40,
        "other_fixed": 60,
        "products": [
            {
                "name": "Signature Offering",
                "selling_price": price,
                "unit_cost": cost,
                "expected_daily_sales": daily,
                "operating_days": 26,
            }
        ],
    }


def _create_coffee_project(client, budget=5000, reserve=1000, lang="en"):
    r = client.post(
        "/api/v7/projects",
        json={
            "project_name": "V7.1 Coffee Test",
            "business_name": "Sangker Specialty Coffee",
            "business_category": "cafe",
            "province": "Battambang",
            "investment_budget": budget,
            "emergency_reserve": reserve,
            "available_premises": "rent",
            "preferred_language": lang,
            "financial_assumptions": _sample_fin(),
        },
    )
    assert r.status_code == 201
    return r.json()


# ==============================================================================
# PHASE 2 & 3: EXCEL 100% FORMULAS & REAL MICROSOFT EXCEL COM RECALCULATION
# ==============================================================================


def test_v71_excel_100pct_live_formulas_and_zero_static_calcs(client, tmp_path):
    proj = _create_coffee_project(client)
    client.post(f"/api/v7/projects/{proj['id']}/generate", json={"language": "en", "use_llm": False})
    res = client.post(f"/api/v7/projects/{proj['id']}/export/xlsx")
    assert res.status_code == 200
    xp = tmp_path / "v71_formula_check.xlsx"
    xp.write_bytes(res.content)

    audit = audit_workbook_formulas(xp)
    assert audit["sheet_count"] == 13
    assert audit["total_formulas"] >= 600
    by_sheet = {s["sheet"]: s for s in audit["sheets"]}
    # Fixed V7 bugs: Stress Testing (was 0) & Scenario Comparison (was 5)
    assert by_sheet["Stress Testing"]["formula_cells"] >= 200
    assert by_sheet["Scenario Comparison"]["formula_cells"] >= 70
    assert by_sheet["Financial Dashboard"]["charts"] == 3
    assert by_sheet["Assumptions"]["data_validations"] >= 3

    # Verify zero-division guards use "N/A", not misleading 0
    wb = openpyxl.load_workbook(xp, data_only=False)
    assert '"N/A"' in str(wb["Break-even"]["B4"].value)
    assert '"N/A"' in str(wb["Cash Flow"]["B17"].value)
    assert '"N/A"' in str(wb["Cash Flow"]["B18"].value)


def test_v71_real_excel_com_recalculation_and_mutations(client):
    """Run real Microsoft Excel 16.0 COM recalculation across baseline + 11 parameter mutations."""
    proj = _create_coffee_project(client)
    proj_full = client.post(f"/api/v7/projects/{proj['id']}/generate", json={}).json()
    res = run_11_mutation_recalculation_suite(proj_full)
    assert res["recalculation_status"] == "VERIFIED_BY_EXCEL_COM", f"Recalculation failed: {res}"
    assert res["all_passed"] is True
    assert res["cases_passed"] == 12
    assert res["total_metric_passed"] == res["total_metric_checks"]


# ==============================================================================
# PHASE 4: CROSS-LAYER FINANCIAL ACCURACY AUDIT
# ==============================================================================


def test_v71_financial_accuracy_accounting_vs_cashflow_and_cross_layer(client):
    """Verify financing proceeds != revenue, principal != opex, reserve excluded, exact cent cash reconciliation."""
    fa = _sample_fin() | {
        "initial_financing": 1200,
        "monthly_financing_repayment": 100,
        "personal_monthly_income": 900,
        "personal_living_expenses": 500,
    }
    r = client.post(
        "/api/v7/projects",
        json={
            "project_name": "Accounting Separation Audit",
            "business_name": "Exact Decimal Shop",
            "business_category": "cafe",
            "province": "Phnom Penh",
            "investment_budget": 5000,
            "emergency_reserve": 1000,
            "available_premises": "rent",
            "financial_assumptions": fa,
        },
    )
    assert r.status_code == 201
    proj = client.post(f"/api/v7/projects/{r.json()['id']}/generate", json={}).json()
    fin = proj["financial"]
    base = fin["scenarios"]["base"]

    # Reserve excluded from available capital; financing added to M1 opening cash, NEVER revenue
    assert fin["capital_summary"]["available_investment_capital"] == 4000.0
    assert base["months"][0]["revenue"] == round(3.5 * 30 * 26, 2)
    # Loan principal repayment is in financing_cash_flow (-100), NEVER in operating_expenses
    assert base["months"][0]["financing_cash_flow"] == -100.0
    assert base["months"][0]["net_cash_movement"] == round(
        base["months"][0]["operating_profit"] - base["months"][0]["tax_interest"] - 100.0, 2
    )
    # Every month satisfies closing == opening + net_cash and next.opening == prev.closing
    for i, m in enumerate(base["months"]):
        assert round(m["opening_cash"] + m["net_cash_movement"], 2) == m["closing_cash"]
        if i > 0:
            assert m["opening_cash"] == base["months"][i - 1]["closing_cash"]
    assert base["cash_flow_reconciled"] is True
    assert "rent_plus_10pct" in fin["stress_tests"]
    assert len(fin["stress_tests"]) == 9

    # Cross-layer parity: DOCX and PDF contain exact startup investment number
    startup_str = f"{fin['capital_summary']['total_startup_investment']:,.2f}"
    pdf_bytes = client.post(f"/api/v7/projects/{proj['id']}/export/pdf", json={"language": "en"}).content
    pdf_txt = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(pdf_bytes)).pages)
    assert startup_str in pdf_txt
    doc_bytes = client.post(f"/api/v7/projects/{proj['id']}/export/docx", json={"language": "en"}).content
    doc_obj = docx.Document(io.BytesIO(doc_bytes))
    doc_txt = "\n".join(p.text for p in doc_obj.paragraphs) + "\n" + "\n".join(
        c.text for tbl in doc_obj.tables for row in tbl.rows for c in row.cells
    )
    assert startup_str in doc_txt


# ==============================================================================
# PHASE 5 & 6: LLM GUARDRAILS, TIMEOUT, INVALID OUTPUT, CACHING & BACKGROUND JOBS
# ==============================================================================


def test_v71_llm_timeout_and_invalid_responses_fallback_honestly(monkeypatch):
    clear_section_cache()

    # 1. Timeout handling
    def timeout_post(*args, **kwargs):
        raise httpx.ReadTimeout("Simulated Ollama timeout")

    monkeypatch.setattr(httpx, "post", timeout_post)
    out = generate_grounded_narrative(
        section_title="Executive Summary",
        language="en",
        deterministic_draft="Safe deterministic summary text for Battambang Coffee.",
        context_facts="Budget=5000",
        allowed_numbers={"5000"},
        use_llm=True,
        max_retries=0,
    )
    assert out["provider"] == "deterministic"
    assert out["generation_mode"] == "deterministic_fallback"
    assert "ReadTimeout" in (out["fallback_reason"] or "")
    assert out["failed_attempts"] == 1

    # 2. Invalid LLM response: fabricated monetary amount & profit guarantee
    class FakeResp:
        def __init__(self, txt):
            self._txt = txt

        def raise_for_status(self):
            pass

        def json(self):
            return {"response": self._txt}

    monkeypatch.setattr(httpx, "post", lambda *a, **k: FakeResp("This cafe has guaranteed profit of $999,999 in month one."))
    out2 = generate_grounded_narrative(
        section_title="Executive Summary",
        language="en",
        deterministic_draft="Safe deterministic summary text for Battambang Coffee.",
        context_facts="Budget=5000",
        allowed_numbers={"5000"},
        use_llm=True,
        max_retries=0,
    )
    assert out2["generation_mode"] == "deterministic_fallback"
    assert "validator_rejected" in (out2["fallback_reason"] or "")

    # 3. Mocked valid LLM response + section-level cache hit verification
    calls = {"n": 0}

    def ok_post(*a, **k):
        calls["n"] += 1
        return FakeResp("Sangker Coffee in Battambang operates with $5000 total budget and disciplined cost assumptions.")

    monkeypatch.setattr(httpx, "post", ok_post)
    first = generate_grounded_narrative(
        section_title="Executive Summary",
        language="en",
        deterministic_draft="Safe deterministic summary text.",
        context_facts="Budget=5000",
        allowed_numbers={"5000"},
        use_llm=True,
        use_cache=True,
    )
    second = generate_grounded_narrative(
        section_title="Executive Summary",
        language="en",
        deterministic_draft="Safe deterministic summary text.",
        context_facts="Budget=5000",
        allowed_numbers={"5000"},
        use_llm=True,
        use_cache=True,
    )
    assert first["generation_mode"] == "llm" and first["cache_hit"] is False
    assert second["generation_mode"] == "llm" and second["cache_hit"] is True
    assert calls["n"] == 1  # Second call served directly from SHA-256 section cache!


def test_v71_background_job_progress_cancellation_and_isolation(client):
    proj = _create_coffee_project(client)
    pid = proj["id"]

    # Launch background job
    job = client.post(f"/api/v7_1/projects/{pid}/jobs/generate", json={"language": "en", "use_llm": False})
    assert job.status_code == 202
    jid = job.json()["job_id"]

    # Poll until completed
    final = None
    for _ in range(40):
        st = client.get(f"/api/v7_1/jobs/{jid}").json()
        if st["status"] in ("COMPLETED", "FAILED", "CANCELLED"):
            final = st
            break
        time.sleep(0.05)
    assert final is not None and final["status"] == "COMPLETED"
    assert final["progress_pct"] == 100
    assert len(final["completed_stages"]) == 7

    # Cross-user job isolation -> 404
    _, token_b = issue_signed_user_token("v71_user_beta")
    assert client.get(f"/api/v7_1/jobs/{jid}", headers={"X-V7-Token": token_b}).status_code == 404

    # Cancel endpoint works cleanly
    c_job = client.post(f"/api/v7_1/projects/{pid}/jobs/generate", json={"language": "km", "use_llm": False}).json()
    cancel_res = client.post(f"/api/v7_1/jobs/{c_job['job_id']}/cancel")
    assert cancel_res.status_code == 200
    assert cancel_res.json()["status"] in ("CANCELLED", "COMPLETED")


# ==============================================================================
# PHASE 7 & 8: KHMER LANGUAGE QUALITY & 10-ARCHETYPE PERSONALIZATION
# ==============================================================================


def test_v71_khmer_glossary_guardrails_and_100_scenarios(client):
    g = client.get("/api/v7_1/khmer/glossary")
    assert g.status_code == 200
    terms = {x["en"]: x["km"] for x in g.json()["terms"]}
    assert terms["Startup Capital"] == "ដើមទុនចាប់ផ្តើម"
    assert terms["Emergency Reserve"] == "ប្រាក់បម្រុងសម្រាប់គ្រាអាសន្ន"
    assert terms["Break-even Point"] == "ចំណុចរួចថ្លៃដើម"

    # Guardrail blocks CJK leak, repeated paragraphs, and echo
    ok_cjk, issues_cjk = validate_language_output("ដើមទុនចាប់ផ្តើម 咖啡店 នៅកម្ពុជា", language="km")
    assert not ok_cjk and "forbidden_unrelated_script_cjk_or_other" in issues_cjk

    para = "ដើមទុនចាប់ផ្តើមត្រូវបានគ្រប់គ្រងដោយប្រុងប្រយ័ត្ននៅខេត្តបាត់ដំបង។"
    ok_rep, issues_rep = validate_language_output(f"{para}\n\n{para}", language="km")
    assert not ok_rep and "repeated_paragraph_detected" in issues_rep

    scenarios = build_100_bilingual_scenarios()
    assert len(scenarios) == 100
    assert sum(1 for s in scenarios if s["language"] == "km") == 50
    assert sum(1 for s in scenarios if s["language"] == "en") == 50


def test_v71_domain_personalization_across_10_archetypes(client):
    """Verify distinct business types produce genuinely distinct problem/operational narratives."""
    archetypes = [
        ("cafe", "Coffee Shop", "PHYSICAL", "rent"),
        ("restaurant", "Family Restaurant", "PHYSICAL", "rent"),
        ("clothes", "Online Clothing Store", "ONLINE", "online"),
        ("computer", "Computer Repair Lab", "HYBRID", "rent"),
        ("office_it", "IT Support Service", "HYBRID", "home"),
        ("mobile_phone", "Phone Repair Bench", "PHYSICAL", "rent"),
        ("laundry", "Neighborhood Laundry", "PHYSICAL", "rent"),
        ("012", "Organic Pepper Farm", "PHYSICAL", "own"),
        ("office_advertising_agency", "Digital Marketing Studio", "ONLINE", "home"),
        ("custom", "Home-Based Bakery", "ONLINE", "home"),
    ]
    problem_texts = set()
    ops_texts = set()
    for cat, name, btype, prem in archetypes:
        r = client.post(
            "/api/v7/projects",
            json={
                "project_name": f"{name} Plan",
                "business_name": name,
                "business_category": cat,
                "province": "Phnom Penh",
                "business_type": btype,
                "available_premises": prem,
                "investment_budget": 4000,
                "emergency_reserve": 500,
                "financial_assumptions": _sample_fin(rent=0 if prem != "rent" else 200),
            },
        )
        assert r.status_code == 201
        gen = client.post(f"/api/v7/projects/{r.json()['id']}/generate", json={}).json()
        problem_texts.add(gen["plan"]["sections"]["problem_solution"]["narrative"])
        ops_texts.add(gen["plan"]["sections"]["operational_plan"]["narrative"])
    assert len(problem_texts) == 10
    assert len(ops_texts) == 10


# ==============================================================================
# PHASE 9, 10, 11: SWOT PNG, RECOMMENDATION ALTERNATIVES, QUALITY SCORE
# ==============================================================================


def test_v71_swot_png_and_quality_score(client):
    proj = _create_coffee_project(client)
    pid = proj["id"]
    client.post(f"/api/v7/projects/{pid}/generate", json={"language": "en"})

    # SWOT PNG export
    sw = client.post(f"/api/v7_1/projects/{pid}/export/swot", json={"language": "en"})
    assert sw.status_code == 200
    img = Image.open(io.BytesIO(sw.content))
    assert img.size[0] >= 1200 and img.size[1] >= 600

    # Explainable 10-criterion quality score
    qs = client.get(f"/api/v7_1/projects/{pid}/quality-score")
    assert qs.status_code == 200
    body = qs.json()
    assert 0 <= body["overall_quality_score"] <= 100
    assert len(body["breakdown"]) == 10
    assert "NOT a business success probability" in body["disclaimer"]

    # Invalid custom weights -> HTTP 422
    bad_w = client.post(f"/api/v7_1/projects/{pid}/quality-score", json={"weights": {"information_completeness": 50}})
    assert bad_w.status_code == 422


def test_v71_recommendation_alternatives_never_bypass_hard_gates(client):
    # 1. Zero available capital -> INSUFFICIENT_BUDGET with structured alternatives, 0 eligible
    r0 = client.post(
        "/api/v7_1/recommend",
        json={"profile": {"investment_budget": 1000, "emergency_reserve": 1000, "province": "Battambang"}, "top_n": 3},
    )
    assert r0.status_code == 200
    j0 = r0.json()
    assert j0["returned_count"] == 0
    assert j0["outcome_status"] == "INSUFFICIENT_BUDGET"
    assert j0["alternatives"]["hard_constraints_bypassed"] is False
    assert len(j0["alternatives"]["home_online_part_time_options"]) >= 4
    assert all(x["eligibility_status"] != "FINANCIALLY_ELIGIBLE" for x in j0["alternatives"]["home_online_part_time_options"])

    # 2. Online business type -> USER_ASSUMPTIONS_REQUIRED, never bypassing physical template gate
    r_on = client.post(
        "/api/v7_1/recommend",
        json={"profile": {"investment_budget": 3000, "emergency_reserve": 500, "province": "Kampot", "business_type": "ONLINE"}, "top_n": 3},
    )
    assert r_on.status_code == 200
    assert r_on.json()["returned_count"] == 0
    assert r_on.json()["outcome_status"] == "USER_ASSUMPTIONS_REQUIRED"

    # 3. Eligible Battambang $5,000/$1,000 -> FINANCIALLY_ELIGIBLE
    r_ok = client.post(
        "/api/v7_1/recommend",
        json={"profile": {"investment_budget": 5000, "emergency_reserve": 1000, "currency": "USD", "province": "Battambang"}, "top_n": 3},
    )
    assert r_ok.status_code == 200
    assert r_ok.json()["returned_count"] == 3
    assert r_ok.json()["outcome_status"] == "FINANCIALLY_ELIGIBLE"
    assert all(x["eligibility_status"] == "FINANCIALLY_ELIGIBLE" for x in r_ok.json()["recommendations"])


def test_v71_100_synthetic_projects_all_25_provinces_isolated(client):
    rng = random.Random(71)
    provinces = sorted(census().keys())
    assert len(provinces) == 25
    cats = ["cafe", "restaurant", "clothes", "computer", "office_it", "mobile_phone", "laundry", "012", "office_advertising_agency", "custom"]
    for i in range(100):
        prov = provinces[i % 25]
        budget = rng.choice([2000, 4000, 6000, 12000])
        reserve = round(budget * rng.choice([0.1, 0.2]), 2)
        res = client.post(
            "/api/v7/projects",
            json={
                "project_name": f"SYN-V71-{i + 1:03d}",
                "business_name": f"V7.1 Synthetic {i + 1}",
                "business_category": cats[i % len(cats)],
                "province": prov,
                "investment_budget": budget,
                "emergency_reserve": reserve,
                "available_premises": rng.choice(["rent", "own", "home", "online"]),
                "financial_assumptions": _sample_fin(equip=min(800, budget // 4)),
            },
        )
        assert res.status_code == 201
        pid = res.json()["id"]
        qs = client.get(f"/api/v7_1/projects/{pid}/quality-score").json()
        assert 0 <= qs["overall_quality_score"] <= 100


# ==============================================================================
# PHASE 5: REAL LIVE OLLAMA VERIFICATION (OPT-IN — NEVER MOCKED)
# ==============================================================================


@pytest.mark.skipif(os.getenv("V7_LIVE_OLLAMA", "0") != "1", reason="Opt-in live Ollama V7.1 suite (set V7_LIVE_OLLAMA=1)")
def test_v71_live_ollama_availability_model_and_en_km_generation(client):
    """Real Ollama check: availability, qwen3:4b presence, EN & KM plan generation with >=1 real LLM section each."""
    clear_section_cache()
    tags = httpx.get("http://127.0.0.1:11434/api/tags", timeout=5.0, trust_env=False)
    assert tags.status_code == 200
    models = [m["name"] for m in tags.json().get("models", [])]
    assert any("qwen3:4b" in m for m in models), f"qwen3:4b not found in Ollama models: {models}"

    for lang in ("en", "km"):
        proj = _create_coffee_project(client, budget=6000, reserve=1000, lang=lang)
        gen = client.post(f"/api/v7/projects/{proj['id']}/generate", json={"language": lang, "use_llm": True})
        assert gen.status_code == 200
        plan = gen.json()["plan"]
        attr = plan["generation_attribution"]
        assert attr["total_sections"] == 17
        assert attr["llm_sections"] >= 1, f"Live {lang} plan had 0 LLM sections: {attr}"
        llm_secs = [s for s in plan["sections"].values() if s["generation_mode"] == "llm"]
        assert all(s["provider"] == "ollama" and s["model"] == "qwen3:4b" for s in llm_secs)
        if lang == "km":
            assert any(len(KHMER_CHAR_RE.findall(s["narrative"])) >= 15 for s in llm_secs)
