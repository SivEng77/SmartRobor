"""SmartRobor AI V7 Comprehensive Automated Test Suite.

Verifies:
- Mandatory SCENARIO 1 through SCENARIO 12
- Full project CRUD, duplicate, archive, restore, compare, optimistic concurrency (409)
- 100 diverse synthetic business projects in isolated temporary SQLite storage
- Actual PDF (pypdf), DOCX (python-docx), 13-sheet formula XLSX (openpyxl + formula-injection check), PNG (PIL), JSON validation
- Strict server-signed user ownership isolation (403 across users)
- Separate real Ollama test vs deterministic/mocked tests
"""

from __future__ import annotations

import io
import os
import random

import docx
import openpyxl
import pytest
from fastapi.testclient import TestClient
from PIL import Image
from pypdf import PdfReader

from api.main import app
from src.v6.engine import census
from src.v7.projects.repository import issue_signed_user_token
from src.v7.validation.schemas import CANVAS_BLOCKS, SECTION_KEYS


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("V7_PROJECTS_DB", str(tmp_path / "v7_test_projects.sqlite"))
    uid, token = issue_signed_user_token("test_user_alpha")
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


# ==============================================================================
# MANDATORY SCENARIOS 1 – 12
# ==============================================================================


def test_scenario_01_coffee_shop_battambang_preliminary_plan(client):
    """SCENARIO 1: Coffee Shop, $5,000 budget, $1,000 reserve, Battambang -> preliminary 17-section plan."""
    r = client.post(
        "/api/v7/projects",
        json={
            "project_name": "Battambang Coffee Launch",
            "business_name": "Sangker Specialty Coffee",
            "business_category": "cafe",
            "creation_source": "recommendation",
            "province": "Battambang",
            "investment_budget": 5000,
            "emergency_reserve": 1000,
            "currency": "USD",
            "available_premises": "rent",
            "apply_simulated_template": True,
        },
    )
    assert r.status_code == 201
    pid = r.json()["id"]

    gen = client.post(f"/api/v7/projects/{pid}/generate", json={"language": "en", "use_llm": False})
    assert gen.status_code == 200
    proj = gen.json()
    assert proj["status"] == "GENERATED"
    assert proj["plan"]["section_count"] == 17
    assert set(proj["plan"]["sections"]) == set(SECTION_KEYS)
    assert proj["financial"]["capital_summary"]["available_investment_capital"] == 4000.0
    assert proj["financial"]["scenarios"]["base"]["cash_flow_reconciled"] is True


def test_scenario_02_it_support_part_time_student_no_template(client):
    """SCENARIO 2: IT Support Service, $3,000, $500 reserve, part-time student, Phnom Penh (no template)."""
    r = client.post(
        "/api/v7/projects",
        json={
            "project_name": "Student IT Repair",
            "business_name": "PP Campus IT Support",
            "business_category": "office_it",
            "creation_source": "category",
            "province": "Phnom Penh",
            "investment_budget": 3000,
            "emergency_reserve": 500,
            "currency": "USD",
            "available_premises": "home",
            "business_type": "HYBRID",
            "working_hours_per_week": 16,
            "schedule": "part-time evening",
            "skills": ["it", "computer repair"],
            "financial_assumptions": _sample_fin(rent=0, equip=700, inv=250, price=20, cost=4, daily=3)
            | {"salaries": 0, "renovation": 0, "setup_expenses": 100},
        },
    )
    assert r.status_code == 201
    pid = r.json()["id"]
    proj = client.post(f"/api/v7/projects/{pid}/generate", json={}).json()
    assert proj["financial"]["evidence_status"] == "USER_PROVIDED"
    assert proj["financial"]["capital_summary"]["affordable"] is True
    assert proj["financial"]["monthly_expense_breakdown"]["rent"] == 0.0
    assert any("16 hours/week" in w["description"] for w in proj["swot"]["weaknesses"])


def test_scenario_03_restaurant_siem_reap_12m_simulation(client):
    """SCENARIO 3: Restaurant, $10,000, Siem Reap, rented property -> 12-month financial simulation."""
    r = client.post(
        "/api/v7/projects",
        json={
            "project_name": "Siem Reap Kitchen",
            "business_name": "Angkor Family Kitchen",
            "business_category": "restaurant",
            "province": "Siem Reap",
            "investment_budget": 10000,
            "emergency_reserve": 1500,
            "currency": "USD",
            "available_premises": "rent",
            "financial_assumptions": _sample_fin(rent=400, equip=3000, inv=600, price=7.5, cost=3.2, daily=28),
        },
    )
    assert r.status_code == 201
    pid = r.json()["id"]
    fin = client.post(f"/api/v7/projects/{pid}/financial-projection").json()
    assert fin["status"] == "COMPUTED"
    assert len(fin["scenarios"]["base"]["months"]) == 12
    assert fin["scenarios"]["base"]["cash_flow_reconciled"] is True
    assert fin["scenarios"]["conservative"]["cash_flow_reconciled"] is True
    assert fin["scenarios"]["optimistic"]["cash_flow_reconciled"] is True
    stress = client.post(f"/api/v7/projects/{pid}/stress-test").json()
    assert "three_months_zero_sales" in stress["stress_tests"]
    assert "combined_adverse" in stress["stress_tests"]


def test_scenario_04_online_clothing_store_kampot(client):
    """SCENARIO 4: Online Clothing Store, $2,000, Kampot -> online assumptions (rent=0, no physical-only block)."""
    r = client.post(
        "/api/v7/projects",
        json={
            "project_name": "Kampot Online Boutique",
            "business_name": "Kampot Style Online",
            "business_category": "clothes",
            "province": "Kampot",
            "investment_budget": 2000,
            "emergency_reserve": 300,
            "currency": "USD",
            "business_type": "ONLINE",
            "available_premises": "online",
            "financial_assumptions": _sample_fin(rent=200, equip=200, inv=800, price=15, cost=8, daily=5),
        },
    )
    assert r.status_code == 201
    proj = client.post(f"/api/v7/projects/{r.json()['id']}/generate", json={}).json()
    # Online premises force effective monthly rent to $0 even if user left a rent placeholder
    assert proj["financial"]["monthly_expense_breakdown"]["rent"] == 0.0
    assert proj["data"]["business_type"] == "ONLINE"
    assert proj["plan"]["section_count"] == 17


def test_scenario_05_agricultural_business_mondul_kiri(client):
    """SCENARIO 5: Agricultural Business in Mondul Kiri -> rural jurisdiction handling without fabricated GPS."""
    r = client.post(
        "/api/v7/projects",
        json={
            "project_name": "Mondul Kiri Pepper",
            "business_name": "Highland Organic Farm",
            "business_category": "012",
            "province": "Mondul Kiri",
            "investment_budget": 6000,
            "emergency_reserve": 1000,
            "currency": "USD",
            "available_premises": "own",
        },
    )
    assert r.status_code == 201
    mkt = client.get(f"/api/v7/projects/{r.json()['id']}/market").json()
    assert mkt["province"] == "Mondul Kiri"
    assert mkt["economic_census_2022"]["total_establishments"] > 0
    assert mkt["radius_analysis"]["coordinates_provided"] is False
    assert mkt["moc_registered_layer"]["has_gps"] is False


def test_scenario_06_reserve_exceeds_budget_http_422(client):
    """SCENARIO 6: Emergency reserve greater than total budget -> HTTP 422."""
    r = client.post(
        "/api/v7/projects",
        json={
            "project_name": "Invalid Reserve",
            "business_name": "Over Reserved Shop",
            "province": "Battambang",
            "investment_budget": 5000,
            "emergency_reserve": 5001,
            "currency": "USD",
        },
    )
    assert r.status_code == 422
    assert "exceeds" in r.text.lower()


def test_scenario_07_incomplete_financial_information_warnings(client):
    """SCENARIO 7: Incomplete financial information -> preliminary plan with explicit missing warnings."""
    r = client.post(
        "/api/v7/projects",
        json={
            "project_name": "Early Idea Draft",
            "business_name": "Concept Bakery",
            "province": "Takeo",
        },
    )
    assert r.status_code == 201
    proj = client.post(f"/api/v7/projects/{r.json()['id']}/generate", json={}).json()
    assert proj["plan"]["is_preliminary"] is True
    assert proj["financial"]["status"] == "INCOMPLETE_FINANCIAL_INPUTS"
    assert "investment_budget" in proj["financial"]["missing_fields"]
    assert len(proj["plan"]["missing_information"]) > 0


def test_scenario_08_ollama_offline_safe_deterministic_fallback(client, monkeypatch):
    """SCENARIO 8: Ollama offline -> safe deterministic fallback with honest attribution."""
    import httpx

    def fail_post(*args, **kwargs):
        raise httpx.ConnectError("Simulated Ollama offline")

    monkeypatch.setattr(httpx, "post", fail_post)
    r = client.post(
        "/api/v7/projects",
        json={
            "project_name": "Offline Fallback Test",
            "business_name": "Resilient Cafe",
            "business_category": "cafe",
            "province": "Kampong Cham",
            "investment_budget": 5000,
            "emergency_reserve": 800,
            "apply_simulated_template": True,
        },
    )
    proj = client.post(f"/api/v7/projects/{r.json()['id']}/generate", json={"use_llm": True}).json()
    exec_sec = proj["plan"]["sections"]["executive_summary"]
    assert exec_sec["provider"] == "deterministic"
    assert exec_sec["generation_mode"] == "deterministic_fallback"
    assert "ollama_unavailable" in (exec_sec["fallback_reason"] or "")


def test_scenario_09_budget_change_cascades_dependent_calculations(client):
    """SCENARIO 9: Change startup budget after generating plan -> all dependent calculations update."""
    r = client.post(
        "/api/v7/projects",
        json={
            "project_name": "Cascade Budget Test",
            "business_name": "Cascade Coffee",
            "business_category": "cafe",
            "province": "Battambang",
            "investment_budget": 5000,
            "emergency_reserve": 1000,
            "financial_assumptions": _sample_fin(),
        },
    )
    pid = r.json()["id"]
    p1 = client.post(f"/api/v7/projects/{pid}/generate", json={}).json()
    assert p1["financial"]["capital_summary"]["investment_budget"] == 5000.0

    ed = client.post(
        f"/api/v7/projects/{pid}/edit-with-ai",
        json={"instruction": "Change my investment budget to $8,000"},
    )
    assert ed.status_code == 200
    body = ed.json()
    assert body["action"] == "budget_recalculation_cascade"
    assert body["new_budget"] == 8000.0
    assert "financial_plan" in body["updated_sections"]
    assert body["project"]["financial"]["capital_summary"]["investment_budget"] == 8000.0
    assert body["project"]["financial"]["capital_summary"]["available_investment_capital"] == 7000.0


def test_scenario_10_export_khmer_english_pdf_docx_xlsx_png_json(client):
    """SCENARIO 10: Generate & actually open/validate EN & KM PDF, DOCX, 13-sheet XLSX, Canvas PNG & JSON."""
    r = client.post(
        "/api/v7/projects",
        json={
            "project_name": "=MALICIOUS_FORMULA_TEST Coffee",
            "business_name": "ហាងកាហ្វេ សង្កែ · Sangker Coffee",
            "business_category": "cafe",
            "province": "Battambang",
            "investment_budget": 5000,
            "emergency_reserve": 1000,
            "financial_assumptions": _sample_fin(),
            "supplier_quotes": [
                {"item_name": "=SUM(1,1) Grinder", "supplier_name": "Local Vendor", "unit_price": 350, "quantity": 2, "verified_by_user": True}
            ],
        },
    )
    pid = r.json()["id"]
    client.post(f"/api/v7/projects/{pid}/generate", json={"language": "km"})

    # 1. PDF (Khmer)
    pdf_km = client.post(f"/api/v7/projects/{pid}/export/pdf", json={"language": "km"})
    assert pdf_km.status_code == 200
    assert pdf_km.content[:4] == b"%PDF"
    reader = PdfReader(io.BytesIO(pdf_km.content))
    assert len(reader.pages) >= 3

    # 2. PDF (English)
    pdf_en = client.post(f"/api/v7/projects/{pid}/export/pdf", json={"language": "en"})
    assert pdf_en.status_code == 200 and pdf_en.content[:4] == b"%PDF"

    # 3. DOCX (Khmer & English)
    for lng in ("en", "km"):
        res_doc = client.post(f"/api/v7/projects/{pid}/export/docx", json={"language": lng})
        assert res_doc.status_code == 200
        d_obj = docx.Document(io.BytesIO(res_doc.content))
        assert len(d_obj.paragraphs) >= 15

    # 4. 13-Sheet Excel Workbook + Formula Verification + Injection Neutralization
    res_xls = client.post(f"/api/v7/projects/{pid}/export/xlsx")
    assert res_xls.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(res_xls.content), data_only=False)
    expected_sheets = {
        "Instructions", "Business Profile", "Assumptions", "Startup Costs",
        "Monthly Expenses", "Products and Services", "Revenue", "Break-even",
        "Cash Flow", "Scenario Comparison", "Stress Testing", "Supplier Comparison",
        "Financial Dashboard",
    }
    assert set(wb.sheetnames) == expected_sheets
    # Verify real Excel formulas exist
    assert str(wb["Startup Costs"]["B9"].value).startswith("=SUM(")
    assert str(wb["Cash Flow"]["K2"].value) == "=B2+J2"
    assert str(wb["Cash Flow"]["B3"].value) == "=K2"
    # Verify formula injection neutralization on user text
    assert str(wb["Business Profile"]["B3"].value).startswith("'=MALICIOUS")
    assert str(wb["Supplier Comparison"]["A2"].value).startswith("'=SUM(")

    # 5. Business Model Canvas PNG & PDF
    res_png = client.post(f"/api/v7/projects/{pid}/export/canvas", json={"canvas_format": "png", "language": "km"})
    assert res_png.status_code == 200
    img = Image.open(io.BytesIO(res_png.content))
    assert img.size[0] >= 1000 and img.size[1] >= 500

    # 6. Structured JSON
    res_json = client.post(f"/api/v7/projects/{pid}/export/json")
    assert res_json.status_code == 200
    assert res_json.json()["export_format"] == "smartrobor-v7-business-plan"


def test_scenario_11_cross_user_access_denied(client):
    """SCENARIO 11: Another user attempting to access/modify User A's project receives HTTP 403."""
    r = client.post(
        "/api/v7/projects",
        json={"project_name": "Private Plan", "business_name": "Alpha Secret Shop", "province": "Phnom Penh"},
    )
    pid = r.json()["id"]

    _, token_b = issue_signed_user_token("test_user_beta")
    hdr_b = {"X-V7-Token": token_b}
    assert client.get(f"/api/v7/projects/{pid}", headers=hdr_b).status_code == 403
    assert client.patch(f"/api/v7/projects/{pid}", headers=hdr_b, json={"project_name": "Hijack"}).status_code == 403
    assert client.delete(f"/api/v7/projects/{pid}", headers=hdr_b).status_code == 403
    assert client.post(f"/api/v7/projects/{pid}/export/json", headers=hdr_b).status_code == 403
    # Tampered token rejected with 401
    assert client.get(f"/api/v7/projects/{pid}", headers={"X-V7-Token": "test_user_alpha.deadbeef"}).status_code == 401


def test_scenario_12_regenerate_swot_preserves_manual_edits(client):
    """SCENARIO 12: Regenerate SWOT only -> unrelated manually edited sections remain untouched."""
    r = client.post(
        "/api/v7/projects",
        json={
            "project_name": "SWOT Isolation Test",
            "business_name": "Manual Edit Cafe",
            "business_category": "cafe",
            "province": "Battambang",
            "investment_budget": 5000,
            "emergency_reserve": 1000,
            "financial_assumptions": _sample_fin(),
        },
    )
    pid = r.json()["id"]
    client.post(f"/api/v7/projects/{pid}/generate", json={})

    custom_text = "CUSTOM FOUNDER EXECUTIVE SUMMARY — MUST NEVER BE OVERWRITTEN."
    ed1 = client.post(
        f"/api/v7/projects/{pid}/edit-with-ai",
        json={
            "instruction": "Manual edit",
            "section_key": "executive_summary",
            "manual_content": {"narrative": custom_text},
        },
    )
    assert ed1.status_code == 200

    ed2 = client.post(
        f"/api/v7/projects/{pid}/edit-with-ai",
        json={"instruction": "Regenerate only the SWOT analysis"},
    )
    assert ed2.status_code == 200
    assert ed2.json()["updated_sections"] == ["swot_analysis"]
    after = client.get(f"/api/v7/projects/{pid}").json()
    assert after["plan"]["sections"]["executive_summary"]["narrative"] == custom_text
    assert after["plan"]["sections"]["executive_summary"]["edited_manually"] is True


# ==============================================================================
# LIFECYCLE, CONCURRENCY, ROADMAP, CANVAS & 100 SYNTHETIC PROJECTS
# ==============================================================================


def test_project_lifecycle_duplicate_archive_restore_versions_and_concurrency(client):
    r = client.post(
        "/api/v7/projects",
        json={"project_name": "Lifecycle Shop", "business_name": "Cycle Mart", "province": "Kandal", "investment_budget": 4000, "emergency_reserve": 500, "financial_assumptions": _sample_fin()},
    )
    pid = r.json()["id"]
    ver = r.json()["version"]

    # Optimistic concurrency conflict check
    assert client.patch(f"/api/v7/projects/{pid}", json={"project_name": "Stale", "expected_version": ver + 99}).status_code == 409

    # Duplicate, compare, archive, restore, versions, restore-version
    dup = client.post(f"/api/v7/projects/{pid}/duplicate")
    assert dup.status_code == 201
    cmp_res = client.post("/api/v7/projects/compare", json={"project_ids": [pid, dup.json()["id"]]})
    assert cmp_res.status_code == 200 and cmp_res.json()["compared_count"] == 2

    arch = client.post(f"/api/v7/projects/{pid}/archive")
    assert arch.status_code == 200 and arch.json()["status"] == "ARCHIVED"
    rest = client.post(f"/api/v7/projects/{pid}/restore")
    assert rest.status_code == 200 and rest.json()["status"] != "ARCHIVED"

    # Roadmap CRUD
    rm = client.get(f"/api/v7/projects/{pid}/roadmap").json()
    t0_id = rm["tasks"][0]["id"]
    upd_rm = client.patch(f"/api/v7/projects/{pid}/roadmap/{t0_id}", json={"completed": True}).json()
    assert upd_rm["roadmap"]["completed_tasks"] == 1
    added = client.post(f"/api/v7/projects/{pid}/roadmap", json={"phase": "PHASE_A_30D", "title": "Custom Task"}).json()
    assert added["roadmap"]["total_tasks"] == rm["total_tasks"] + 1

    # Canvas block regeneration
    c_reg = client.post(f"/api/v7/projects/{pid}/canvas/regenerate/channels")
    assert c_reg.status_code == 200 and set(c_reg.json()["blocks"]) == set(CANVAS_BLOCKS)

    # Restore version 1
    vers = client.get(f"/api/v7/projects/{pid}/versions").json()["versions"]
    assert len(vers) >= 2
    assert client.post(f"/api/v7/projects/{pid}/restore-version", json={"version_number": 1}).status_code == 200


def test_100_diverse_synthetic_business_projects_isolated(client):
    """Test 100 diverse synthetic business projects across all 25 provinces in isolated temp SQLite."""
    rng = random.Random(70)
    provinces = sorted(census().keys())
    cats = ["cafe", "restaurant", "clothes", "office_it", "012", "beauty", "custom", "car_repair"]
    for i in range(100):
        prov = provinces[i % 25]
        budget = rng.choice([1500, 3000, 5000, 10000, 25000])
        reserve = round(budget * rng.choice([0.0, 0.1, 0.2, 0.3]), 2)
        btype = rng.choice(["PHYSICAL", "ONLINE", "HYBRID"])
        prem = "online" if btype == "ONLINE" else rng.choice(["rent", "own", "home"])
        res = client.post(
            "/api/v7/projects",
            json={
                "project_name": f"SYN-V7-{i + 1:03d}",
                "business_name": f"Synthetic Venture {i + 1}",
                "business_category": cats[i % len(cats)],
                "province": prov,
                "investment_budget": budget,
                "emergency_reserve": reserve,
                "business_type": btype,
                "available_premises": prem,
                "preferred_language": "km" if i % 2 == 0 else "en",
                "financial_assumptions": _sample_fin(rent=0 if prem != "rent" else 200, equip=min(1000, budget // 3)),
            },
        )
        assert res.status_code == 201
        fin = res.json()["financial"]
        assert fin["scenarios"]["base"]["cash_flow_reconciled"] is True
        assert fin["capital_summary"]["emergency_reserve_protected"] == reserve


@pytest.mark.skipif(os.getenv("V7_LIVE_OLLAMA", "0") != "1", reason="Opt-in live Ollama V7 test (set V7_LIVE_OLLAMA=1)")
def test_real_ollama_live_business_plan_generation(client):
    """Separate real Ollama Qwen3 4B generation test (strictly requires >=1 actual LLM section)."""
    from src.v7_1.jobs import clear_section_cache

    clear_section_cache()
    r = client.post(
        "/api/v7/projects",
        json={
            "project_name": "Live Ollama Coffee",
            "business_name": "Mekong Craft Coffee",
            "business_category": "cafe",
            "province": "Phnom Penh",
            "investment_budget": 6000,
            "emergency_reserve": 1000,
            "financial_assumptions": _sample_fin(),
        },
    )
    gen = client.post(f"/api/v7/projects/{r.json()['id']}/generate", json={"language": "en", "use_llm": True})
    assert gen.status_code == 200
    plan = gen.json()["plan"]
    attr = plan["generation_attribution"]
    assert attr["total_sections"] == 17
    assert attr["llm_sections"] >= 1, f"Live Ollama test must generate >=1 real LLM section (got {attr})"
    assert attr["llm_sections"] + attr["deterministic_sections"] == 17
    llm_secs = [s for s in plan["sections"].values() if s["generation_mode"] == "llm"]
    assert len(llm_secs) == attr["llm_sections"]
    assert all(s["provider"] == "ollama" and s["model"] == "qwen3:4b" and len(s["narrative"]) >= 20 for s in llm_secs)
