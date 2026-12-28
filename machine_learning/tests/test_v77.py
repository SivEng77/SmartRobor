"""Comprehensive Automated Test Suite for SmartRobor AI V7.7.0 Human Evaluation System.

Uses isolated pytest tmp_path SQLite databases exclusively so production .workbook/v7_7/evaluation.sqlite
always remains clean with REAL participants = 0 and REAL submissions = 0.
"""

from __future__ import annotations

import io
import math
import zipfile
from pathlib import Path

import docx
import numpy as np
import openpyxl
import pytest
from fastapi.testclient import TestClient

from api.main import app
from src.directory import ROOT
from src.v7_6.advisor_v76 import respond_v76
from src.v7_7 import PROFITABILITY_PREDICTION_ENABLED, VERSION
from src.v7_7.charts_service import generate_evaluation_charts
from src.v7_7.database import REQUIRED_TABLES, get_active_study, init_database
from src.v7_7.export_service import EXCEL_13_SHEETS
from src.v7_7.questionnaire import get_all_likert_items
from src.v7_7.statistics_service import (
    compute_cronbach_alpha,
    compute_descriptive_stats,
    compute_krippendorff_alpha_interval,
    compute_ndcg_at_k,
    compute_quadratic_weighted_kappa,
    compute_study_statistics,
)

ADMIN_TOKEN = "TestResearcherSecretToken_V77_9911"


@pytest.fixture()
def eval_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "eval_test.sqlite"
    monkeypatch.setenv("SMARTROBOR_EVAL_DB_PATH", str(db_file))
    monkeypatch.setenv("SMARTROBOR_EVAL_ADMIN_TOKEN", ADMIN_TOKEN)
    init_database(db_file)
    with TestClient(app) as client:
        yield client, db_file


def _full_likert_answers(base_val: int = 4, na_items: tuple[str, ...] = ("TT4",)) -> dict[str, int | str]:
    ans: dict[str, int | str] = {}
    for idx, item in enumerate(get_all_likert_items()):
        code = item["item_code"]
        if code in na_items:
            ans[code] = "NA"
        else:
            val = max(1, min(5, base_val + (idx % 2) - 1 if base_val >= 2 else base_val))
            ans[code] = val
    return ans


def _start_and_consent(
    client: TestClient,
    *,
    role: str = "university_student",
    lang: str = "km",
    conv_logging: bool = False,
) -> dict:
    s = client.post("/api/v7_7/session/start", json={"preferred_language": lang, "role_hint": role, "device_class": "desktop"})
    assert s.status_code == 200
    sd = s.json()
    c = client.post(
        "/api/v7_7/consent",
        json={
            "session_id": sd["session_id"],
            "resume_token": sd["resume_token"],
            "decision": "ACCEPT",
            "is_adult_18_plus": True,
            "understands_research_purpose": True,
            "understands_voluntary_withdrawal": True,
            "understands_prototype_limitations": True,
            "consent_conversation_logging": conv_logging,
            "preferred_language": lang,
        },
    )
    assert c.status_code == 200
    assert c.json()["can_proceed"] is True
    return sd


def test_01_fin10_regression_preserves_province_with_max_budget_quantifier():
    """Phase 1 regression: 'No more than $1,500 budget in Phnom Penh' must preserve province='Phnom Penh'."""
    state: dict = {}
    r1 = respond_v76(state, "No more than $1,500 budget in Phnom Penh", use_llm=False)
    prof1 = r1["memory_summary"]["layer_2_confirmed_profile"]
    assert prof1.get("province") == "Phnom Penh", f"Expected Phnom Penh, got {prof1}"
    r2 = respond_v76(state, "Reserve $300 for emergencies.", use_llm=False)
    prof2 = r2["memory_summary"]["layer_2_confirmed_profile"]
    assert prof2.get("province") == "Phnom Penh"
    assert prof2.get("investment_budget") == 1500
    assert prof2.get("emergency_reserve") == 300
    assert (prof2.get("available_capital") or prof2.get("available_capital_min")) == 1200
    assert r1["answer"] and r2["answer"]


def test_02_schema_17_tables_default_test_mode_and_openapi_preservation(eval_client):
    client, db_file = eval_client
    info = init_database(db_file)
    assert info["required_tables_present"] is True
    assert info["table_count"] == len(REQUIRED_TABLES) == 17

    study = get_active_study(db_file)
    assert study["active_mode"] == "TEST"
    assert PROFITABILITY_PREDICTION_ENABLED is False
    assert app.version == VERSION == "7.7.2"

    paths = set(app.openapi()["paths"].keys())
    v77_paths = {p for p in paths if p.startswith("/api/v7_7")}
    prior_paths = paths - v77_paths
    assert len(prior_paths) == 221
    assert len(v77_paths) >= 20

    r_study = client.get("/api/v7_7/study")
    assert r_study.status_code == 200
    assert r_study.json()["active_mode"] == "TEST"
    assert r_study.json()["profitability_prediction_enabled"] is False

    r_sc = client.get("/api/v7_7/scenarios")
    assert r_sc.status_code == 200
    assert r_sc.json()["total"] == 12
    for sc in r_sc.json()["scenarios"]:
        assert "expected_reference" not in sc

    r_q = client.get("/api/v7_7/questionnaire")
    assert r_q.status_code == 200
    assert r_q.json()["section_count"] == 8
    assert r_q.json()["likert_item_count"] == 31
    assert r_q.json()["open_feedback_count"] == 6


def test_03_consent_enforcement_decline_and_under18_block(eval_client):
    client, _ = eval_client
    s = client.post("/api/v7_7/session/start", json={"preferred_language": "km", "role_hint": "university_student"}).json()

    # Before consent: profile, draft, task, chat, submit MUST all fail with 403
    assert client.post("/api/v7_7/draft", json={"session_id": s["session_id"], "resume_token": s["resume_token"], "current_step": 5, "draft_payload": {}}).status_code == 403
    assert client.post("/api/v7_7/profile", json={"session_id": s["session_id"], "resume_token": s["resume_token"]}).status_code == 403
    assert client.post("/api/v7_7/submit", json={"session_id": s["session_id"], "resume_token": s["resume_token"], "questionnaire_answers": {"PU1": 4}}).status_code == 403

    # Under 18 cannot accept
    r_u18 = client.post(
        "/api/v7_7/consent",
        json={
            "session_id": s["session_id"],
            "resume_token": s["resume_token"],
            "decision": "ACCEPT",
            "is_adult_18_plus": False,
            "understands_research_purpose": True,
            "understands_voluntary_withdrawal": True,
            "understands_prototype_limitations": True,
        },
    )
    assert r_u18.status_code == 422

    # Respectful decline
    r_dec = client.post(
        "/api/v7_7/consent",
        json={"session_id": s["session_id"], "resume_token": s["resume_token"], "decision": "DECLINE"},
    )
    assert r_dec.status_code == 200
    assert r_dec.json()["can_proceed"] is False
    # After decline, submission stays blocked
    assert client.post("/api/v7_7/submit", json={"session_id": s["session_id"], "resume_token": s["resume_token"], "questionnaire_answers": {"PU1": 4}}).status_code == 403


def test_04_draft_resume_chat_privacy_duplicate_block_and_withdrawal(eval_client):
    client, db_file = eval_client
    sd = _start_and_consent(client, conv_logging=False)

    # Wrong resume token rejected
    assert client.post("/api/v7_7/session/resume", json={"session_id": sd["session_id"], "resume_token": "RSM-INVALIDTOKEN000"}).status_code == 403

    # Save draft & resume
    r_d = client.post(
        "/api/v7_7/draft",
        json={"session_id": sd["session_id"], "resume_token": sd["resume_token"], "current_step": 11, "draft_payload": {"likertAnswers": {"PU1": 5}}},
    )
    assert r_d.status_code == 200
    resumed = client.post("/api/v7_7/session/resume", json={"session_id": sd["session_id"], "resume_token": sd["resume_token"]}).json()
    assert resumed["current_step"] == 11
    assert resumed["draft_payload"]["likertAnswers"]["PU1"] == 5

    # Chat proxy with default conv_logging=False does NOT store raw user message
    r_chat = client.post(
        "/api/v7_7/chat",
        json={
            "session_id": sd["session_id"],
            "resume_token": sd["resume_token"],
            "scenario_code": "SCENARIO_01",
            "message": "I have $150 and a laptop in Phnom Penh",
            "use_llm": False,
        },
    )
    assert r_chat.status_code == 200
    assert r_chat.json()["conversation_text_logged"] is False

    # Task attempt + submission
    r_t = client.post(
        "/api/v7_7/tasks/attempt",
        json={
            "session_id": sd["session_id"],
            "resume_token": sd["resume_token"],
            "scenario_code": "SCENARIO_01",
            "action": "complete",
            "outcome": "completed",
            "completion_time_sec": 45.0,
            "error_count": 0,
            "comments": "=SUM(A1:A2) contact me at test@example.com or 012345678",
        },
    )
    assert r_t.status_code == 200

    payload = {
        "session_id": sd["session_id"],
        "resume_token": sd["resume_token"],
        "questionnaire_answers": _full_likert_answers(4, na_items=("TT4", "KL4")),
        "recommendation_judgments": [{"scenario_code": "SCENARIO_01", "business_id": "gen", "relevance_rating": 4, "budget_fit_rating": 5}],
        "financial_judgments": [{"scenario_code": "SCENARIO_01", "budget_reserve_clarity": 5, "startup_cost_realism": 4, "risk_warning_clarity": 4}],
        "conversation_judgments": [{"scenario_code": "SCENARIO_01", "khmer_naturalness": 4, "intent_understanding": 5}],
        "open_feedback": {"FB1": "=HYPERLINK('http://evil') Helpful budget clarity. Call 012-345-678 or a@b.com"},
    }
    r_sub = client.post("/api/v7_7/submit", json=payload)
    assert r_sub.status_code == 200
    assert r_sub.json()["answered_na_items"] == 2
    assert "FB1" in r_sub.json()["pii_warnings"]

    # Duplicate submission blocked
    assert client.post("/api/v7_7/submit", json=payload).status_code == 422

    # Wrong withdrawal code rejected
    assert client.post("/api/v7_7/withdraw", json={"participant_id": sd["participant_id"], "withdrawal_code": "WDR-XXXX-XXXX-XXXX"}).status_code == 403

    # Valid withdrawal deletes responses
    r_w = client.post("/api/v7_7/withdraw", json={"participant_id": sd["participant_id"], "withdrawal_code": sd["withdrawal_code"], "reason": "Testing withdrawal"})
    assert r_w.status_code == 200
    assert r_w.json()["responses_deleted"] is True

    stats = compute_study_statistics(study_mode="TEST", db_path=db_file)
    assert stats["valid_submitted_participants"] == 0


def test_05_expert_blind_review_khmer_review_and_mode_isolation(eval_client):
    client, db_file = eval_client
    headers = {"X-Researcher-Token": ADMIN_TOKEN}

    # Admin auth fail-closed checks
    assert client.get("/api/v7_7/admin/overview").status_code == 401
    assert client.get("/api/v7_7/admin/overview", headers={"X-Researcher-Token": "wrong_token"}).status_code == 401

    # Submit 6 TEST participants across 2 groups (to test Cronbach's alpha + small-cell suppression)
    roles = ["university_student"] * 5 + ["potential_entrepreneur"]
    for idx, role in enumerate(roles):
        sd = _start_and_consent(client, role=role)
        client.post(
            "/api/v7_7/profile",
            json={
                "session_id": sd["session_id"],
                "resume_token": sd["resume_token"],
                "participant_group": role,
                "age_group": "18-24",
                "province_group": "Phnom Penh",
                "education_level": "bachelor_student",
                "business_experience": "none",
                "ai_familiarity": "intermediate",
                "preferred_language": "km",
            },
        )
        ans = {item["item_code"]: max(1, min(5, 2 + ((idx + j) % 4))) for j, item in enumerate(get_all_likert_items())}
        ans["TT4"] = "NA"
        assert client.post(
            "/api/v7_7/submit",
            json={
                "session_id": sd["session_id"],
                "resume_token": sd["resume_token"],
                "questionnaire_answers": ans,
                "open_feedback": {"FB1": "+cmd|'/C calc' Great prototype; email user@test.kh"},
            },
        ).status_code == 200

    # Two experts rate the SAME blinded pool seed for inter-rater reliability
    pool = client.get("/api/v7_7/expert/pool/SCENARIO_02?pool_seed=12345").json()
    assert pool["blinded"] is True
    assert pool["candidate_count"] >= 6
    for cand in pool["candidates"]:
        assert "ai_rank" not in cand
        assert "is_in_ai_top5" not in cand

    for e_i in range(2):
        esd = _start_and_consent(client, role="business_financial_expert")
        ratings = [
            {"business_id": c["business_id"], "relevance_score": (3 if i < 4 else 1) if e_i == 0 else (3 if i < 3 else (2 if i == 3 else 1))}
            for i, c in enumerate(pool["candidates"])
        ]
        rexp = client.post(
            "/api/v7_7/expert/submit",
            json={
                "session_id": esd["session_id"],
                "resume_token": esd["resume_token"],
                "scenario_code": "SCENARIO_02",
                "pool_seed": 12345,
                "ratings": ratings,
            },
        )
        assert rexp.status_code == 200
        assert rexp.json()["blinded_ground_truth_linked"] is True

    # Khmer specialist review
    ksd = _start_and_consent(client, role="khmer_language_reviewer")
    rkh = client.post(
        "/api/v7_7/khmer-review/submit",
        json={
            "session_id": ksd["session_id"],
            "resume_token": ksd["resume_token"],
            "scenario_code": "SCENARIO_04",
            "sample_reference": "turn_1",
            "criteria_scores": {f"KR{i}": 4 for i in range(1, 10)},
            "issue_flags": ["wrong_financial_term"],
            "notes": "Clear numerals.",
        },
    )
    assert rkh.status_code == 200

    # REAL mode MUST remain strictly isolated at 0 (NOT_STARTED) despite 6 TEST submissions!
    real_stats = client.get("/api/v7_7/admin/statistics?mode=REAL", headers=headers).json()
    assert real_stats["status"] == "NOT_STARTED"
    assert real_stats["valid_submitted_participants"] == 0
    assert real_stats["message"] == "Human evaluation has not started."

    # TEST mode statistics: verify small-cell suppression (potential_entrepreneur=1 -> '<5', university_student=5 -> 5)
    test_stats = client.get("/api/v7_7/admin/statistics?mode=TEST", headers=headers).json()
    assert test_stats["valid_submitted_participants"] == 6
    pg_counts = test_stats["demographics"]["participant_group"]["counts"]
    assert pg_counts["university_student"] == 5
    assert pg_counts["potential_entrepreneur"] == "<5"
    assert test_stats["item_statistics"]["TT4"]["na_count"] == 6
    assert test_stats["item_statistics"]["TT4"]["valid_numeric_n"] == 0
    assert test_stats["expert_ir_evaluation"]["n_experts"] == 2
    assert test_stats["expert_ir_evaluation"]["inter_rater_reliability"]["status"] == "COMPUTED"
    assert test_stats["khmer_language_review"]["n_reviews"] == 1

    students = compute_study_statistics(
        study_mode="TEST", participant_group="university_student", db_path=db_file
    )
    assert students["valid_submitted_participants"] == 5
    assert students["participant_judgments"]["feedback_count"] == 5
    assert students["expert_ir_evaluation"]["n_experts"] == 0
    assert students["khmer_language_review"]["n_reviews"] == 0
    for filters in ({"date_to": "2000-01-01"}, {"date_from": "2099-01-01"}, {"questionnaire_version": "unknown"}):
        empty = compute_study_statistics(study_mode="TEST", db_path=db_file, **filters)
        assert empty["status"] == "NOT_STARTED"

    # Switch to PILOT requires exact phrase
    assert client.post("/api/v7_7/admin/mode", headers=headers, json={"target_mode": "PILOT", "confirmation_phrase": "WRONG", "reason": "test"}).status_code == 422
    sw = client.post("/api/v7_7/admin/mode", headers=headers, json={"target_mode": "PILOT", "confirmation_phrase": "ACTIVATE PILOT", "reason": "Pilot test"})
    assert sw.status_code == 200
    assert sw.json()["active_mode"] == "PILOT"


def test_06_exports_all_5_formats_formula_injection_and_secret_safety(eval_client, tmp_path: Path):
    client, db_file = eval_client
    headers = {"X-Researcher-Token": ADMIN_TOKEN}
    sd = _start_and_consent(client)
    client.post(
        "/api/v7_7/submit",
        json={
            "session_id": sd["session_id"],
            "resume_token": sd["resume_token"],
            "questionnaire_answers": _full_likert_answers(4),
            "open_feedback": {"FB1": "=1+1 dangerous formula; contact 012345678 or secret@mail.com"},
        },
    )

    # 1. CSV
    r_csv = client.get("/api/v7_7/admin/export/csv?mode=TEST", headers=headers)
    assert r_csv.status_code == 200
    csv_txt = r_csv.content.decode("utf-8-sig")
    assert "'=1+1 dangerous formula" in csv_txt
    assert "[REDACTED_EMAIL]" in csv_txt
    assert "[REDACTED_PHONE]" in csv_txt
    assert sd["withdrawal_code"] not in csv_txt
    assert sd["resume_token"] not in csv_txt

    # 2. 13-sheet Excel
    r_xlsx = client.get("/api/v7_7/admin/export/xlsx?mode=TEST", headers=headers)
    assert r_xlsx.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(r_xlsx.content))
    assert tuple(wb.sheetnames) == EXCEL_13_SHEETS
    fb_sheet = wb["Qualitative_Feedback"]
    fb_val = fb_sheet.cell(row=2, column=4).value
    assert str(fb_val).startswith("'=1+1")
    assert "[REDACTED_EMAIL]" in str(fb_val)

    # 3. JSON
    r_json = client.get("/api/v7_7/admin/export/json?mode=TEST", headers=headers)
    assert r_json.status_code == 200
    jtxt = r_json.content.decode("utf-8")
    assert sd["withdrawal_code"] not in jtxt
    assert sd["resume_token"] not in jtxt

    # 4. SPSS ZIP
    r_spss = client.get("/api/v7_7/admin/export/spss?mode=TEST", headers=headers)
    assert r_spss.status_code == 200
    with zipfile.ZipFile(io.BytesIO(r_spss.content)) as zf:
        names = set(zf.namelist())
        assert {"smartrobor_v77_spss_data.csv", "smartrobor_v77_variable_dictionary.csv", "smartrobor_v77_import.sps"}.issubset(names)
        assert "-99" in zf.read("smartrobor_v77_spss_data.csv").decode("utf-8-sig")

    # 5. A4 PDF Summary (Khmer + English)
    r_pdf = client.get("/api/v7_7/admin/export/pdf?mode=TEST", headers=headers)
    assert r_pdf.status_code == 200
    assert r_pdf.content[:4] == b"%PDF"
    assert len(r_pdf.content) > 5000

    # Charts: REAL empty-state vs TEST generated
    ch_real = generate_evaluation_charts(study_mode="REAL", output_dir=tmp_path / "charts_real", db_path=db_file)
    assert ch_real["status"] == "NOT_STARTED"
    assert Path(ch_real["charts"]["empty_state"]["png"]).exists()
    assert Path(ch_real["charts"]["empty_state"]["svg"]).exists()

    ch_test = generate_evaluation_charts(study_mode="TEST", output_dir=tmp_path / "charts_test", db_path=db_file)
    assert ch_test["status"] == "GENERATED"
    assert Path(ch_test["charts"]["construct_means_ci"]["png"]).exists()


def test_07_independent_mathematical_oracle_statistics():
    """Verify Cronbach's alpha, NDCG@5, weighted kappa, Krippendorff's alpha, and descriptives against independent math."""
    # Independent Cronbach's alpha oracle
    mat = np.array(
        [
            [5, 5, 4, 5],
            [4, 4, 4, 4],
            [3, 3, 2, 3],
            [2, 2, 2, 1],
            [5, 4, 5, 5],
            [1, 2, 1, 2],
        ],
        dtype=float,
    )
    k = mat.shape[1]
    ref_alpha = (k / (k - 1.0)) * (1.0 - float(np.var(mat, axis=0, ddof=1).sum()) / float(np.var(mat.sum(axis=1), ddof=1)))
    res = compute_cronbach_alpha(mat, ["I1", "I2", "I3", "I4"], min_n=5, seed=42)
    assert res["status"] == "COMPUTED"
    assert abs(res["alpha"] - ref_alpha) < 1e-4

    # Independent NDCG@5 oracle
    ranked = [3, 2, 0, 1, 0]
    pool = [3, 3, 2, 1, 0, 0]
    ref_dcg = (7 / math.log2(2)) + (3 / math.log2(3)) + (0 / math.log2(4)) + (1 / math.log2(5)) + (0 / math.log2(6))
    ref_idcg = (7 / math.log2(2)) + (7 / math.log2(3)) + (3 / math.log2(4)) + (1 / math.log2(5)) + (0 / math.log2(6))
    assert abs(compute_ndcg_at_k(ranked, pool, k=5) - (ref_dcg / ref_idcg)) < 1e-9

    # Perfect agreement checks for kappa & Krippendorff's alpha
    assert abs(compute_quadratic_weighted_kappa([0, 1, 2, 3, 2, 1], [0, 1, 2, 3, 2, 1]) - 1.0) < 1e-9
    assert abs(compute_krippendorff_alpha_interval([[0.0, 0.0], [1.0, 1.0], [3.0, 3.0], [2.0, 2.0]]) - 1.0) < 1e-9

    # Descriptive oracle
    d = compute_descriptive_stats([1.0, 2.0, 3.0, 4.0, 5.0])
    assert d["mean"] == 3.0 and d["median"] == 3.0 and d["iqr"] == 2.0


def test_08_thesis_docs_and_word_documents_exist_and_open():
    base = ROOT / "docs" / "thesis" / "human_evaluation"
    expected_md = [
        "HUMAN_EVALUATION_PROTOCOL.md",
        "RESEARCH_FRAMEWORK.md",
        "PARTICIPANT_INFORMATION.md",
        "INFORMED_CONSENT_KH_EN.md",
        "QUESTIONNAIRE_KH_EN.md",
        "EXPERT_EVALUATION_GUIDE.md",
        "KHMER_LANGUAGE_REVIEW_GUIDE.md",
        "PARTICIPANT_RECRUITMENT_PLAN.md",
        "PILOT_STUDY_GUIDE.md",
        "DATA_MANAGEMENT_PLAN.md",
        "STATISTICAL_ANALYSIS_PLAN.md",
        "VARIABLE_DICTIONARY.md",
    ]
    expected_docx = [
        "SmartRobor_Questionnaire_Khmer.docx",
        "SmartRobor_Questionnaire_English.docx",
        "SmartRobor_Informed_Consent_Khmer.docx",
        "SmartRobor_Informed_Consent_English.docx",
        "SmartRobor_Research_Methodology.docx",
    ]
    for name in expected_md:
        p = base / name
        assert p.exists() and p.stat().st_size > 400
    for name in expected_docx:
        p = base / name
        assert p.exists() and p.stat().st_size > 20000
        d = docx.Document(p)
        assert len(d.paragraphs) >= 4


def test_09_web_portal_routes_serve_strict_csp(eval_client):
    client, _ = eval_client
    for url in (
        "/evaluation",
        "/evaluation/admin",
        "/ui-static/css/eval_v77.css",
        "/ui-static/js/eval_portal.js",
        "/ui-static/js/eval_admin.js",
    ):
        r = client.get(url)
        assert r.status_code == 200
        assert "script-src 'self'" in r.headers.get("content-security-policy", "")
