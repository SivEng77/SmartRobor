"""SmartRobor AI V7.7.2 — 30 Comprehensive Research Integrity, Neutral-Rating & 5-State Regression Tests.

Strictly uses isolated temporary SQLite databases (tmp_path) so the default evaluation database
(.workbook/v7_7/evaluation.sqlite) remains untouched in TEST mode with REAL=0.
"""

from __future__ import annotations

import io
import json
import re
import sqlite3
import zipfile
from pathlib import Path

import openpyxl
import pytest
from fastapi.testclient import TestClient

from api.main import app
from src.directory import ROOT
from src.v7_7 import (
    DEFAULT_DB_PATH,
    PROFITABILITY_PREDICTION_ENABLED,
    QUESTIONNAIRE_VERSION,
    RESPONSE_STATUSES,
    VERSION,
)
from src.v7_7.database import (
    REQUIRED_TABLES,
    get_active_study,
    get_connection,
    init_database,
)
from src.v7_7.questionnaire import QUESTIONNAIRE_SECTIONS
from src.v7_7.statistics_service import compute_study_statistics, get_mode_counts
from src.v7_7.validation import (
    ConversationJudgmentItem,
    ExpertRatingItem,
    FinancialJudgmentItem,
    RecommendationJudgmentItem,
    normalize_questionnaire_answer_entry,
)

ADMIN_TOKEN = "v772_test_admin_secret_token_987654"
HDR = {"X-Researcher-Token": ADMIN_TOKEN}

ALL_ITEM_CODES = [q["item_code"] for s in QUESTIONNAIRE_SECTIONS for q in s["questions"]]


@pytest.fixture()
def env_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "eval_v772.sqlite"
    monkeypatch.setenv("SMARTROBOR_EVAL_DB_PATH", str(db_file))
    monkeypatch.setenv("SMARTROBOR_EVAL_ADMIN_TOKEN", ADMIN_TOKEN)
    init_database(db_file)
    with TestClient(app) as client:
        yield client, db_file


def _start_and_consent(client: TestClient, *, lang: str = "km", role: str = "university_student", conv_logging: bool = False):
    s = client.post(
        "/api/v7_7/session/start",
        json={"preferred_language": lang, "role_hint": role, "device_class": "desktop"},
    )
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
    assert c.status_code == 200 and c.json()["can_proceed"] is True
    return sd


# ---------------- 1-6: Frontend Neutral Initial State & Zero Auto-NA Audit ----------------


def test_01_zero_preselected_participant_ratings_in_html():
    html = (ROOT / "web/evaluation.html").read_text(encoding="utf-8")
    # Every single previously preselected rating select must now default to value="" selected!
    rating_ids = [
        "task-outcome", "task-understood",
        "rec-rel", "rec-bud", "rec-real", "rec-exp",
        "fin-res", "fin-cost", "fin-risk", "fin-sim-choice",
        "conv-kh", "conv-clr", "conv-grm", "conv-voc", "conv-int", "conv-spd",
    ]
    for fid in rating_ids:
        m = re.search(rf'<select\s+id="{fid}"[^>]*>(.*?)</select>', html, re.S)
        assert m, f"Missing select #{fid}"
        block = m.group(1)
        assert 'value="4" selected' not in block, f"Preselected positive 4 found in #{fid}"
        assert 'value="5" selected' not in block, f"Preselected positive 5 found in #{fid}"
        assert 'value="" selected' in block, f"Select #{fid} must start unselected with value=\"\" selected"
    # Prechecked financial disclaimer checkbox must be gone!
    assert 'id="fin-sim-noticed" checked' not in html


def test_02_zero_preselected_expert_and_khmer_ratings_in_js():
    js = (ROOT / "web/js/eval_portal.js").read_text(encoding="utf-8")
    assert 'if (v === "4") o.selected = true' not in js
    assert 'if (v === "2") o.selected = true' not in js
    assert "parseOptionalInt" in js
    assert 'if (v === "") o.selected = true' in js


def test_03_frontend_never_converts_unanswered_to_na():
    js = (ROOT / "web/js/eval_portal.js").read_text(encoding="utf-8")
    assert 'state.likertAnswers[ic] !== undefined ? state.likertAnswers[ic] : "NA"' not in js
    assert 'response_status: "UNANSWERED"' in js
    assert 'response_status: "NOT_APPLICABLE"' in js
    assert 'response_status: "ANSWERED"' in js


def test_04_frontend_has_clear_button_counters_and_unanswered_modal():
    html = (ROOT / "web/evaluation.html").read_text(encoding="utf-8")
    js = (ROOT / "web/js/eval_portal.js").read_text(encoding="utf-8")
    assert 'id="unanswered-confirm-modal"' in html
    assert 'id="q-na-pill"' in html and 'id="q-unanswered-pill"' in html
    assert "btn-clear-q" in js
    assert "អ្នកនៅមានសំណួរចំនួន" in js
    assert "ត្រឡប់ទៅពិនិត្យ" in html and "បញ្ជូនចម្លើយបច្ចុប្បន្ន" in html


def test_05_frontend_strict_csp_no_inline_scripts_or_onclick():
    for fname in ("web/evaluation.html", "web/evaluation_admin.html"):
        html = (ROOT / fname).read_text(encoding="utf-8")
        assert "onclick=" not in html.lower()
        assert "onchange=" not in html.lower()
        scripts = re.findall(r"<script[^>]*>(.*?)</script>", html, re.S | re.I)
        for body in scripts:
            assert body.strip() == "", f"Inline script found in {fname}"


def test_06_financial_concepts_guide_box_present():
    html = (ROOT / "web/evaluation.html").read_text(encoding="utf-8")
    assert "fin-guide-grid" in html
    assert "ដើមទុនចាប់ផ្តើម" in html and "ចំណុចរួចដើម" in html and "ការប៉ាន់ស្មានសាកល្បង" in html


# ---------------- 7-13: Backend 5-State Normalization & Neutral Validation ----------------


def test_07_normalize_all_five_response_states():
    assert set(RESPONSE_STATUSES) == {"ANSWERED", "NOT_APPLICABLE", "UNANSWERED", "SKIPPED_BY_PARTICIPANT", "NOT_PRESENTED"}
    assert normalize_questionnaire_answer_entry("PU1", 4) == (4, "ANSWERED", 0, "4")
    assert normalize_questionnaire_answer_entry("PU1", {"response_value": 5, "response_status": "ANSWERED"}) == (5, "ANSWERED", 0, "5")
    assert normalize_questionnaire_answer_entry("PU1", "NA") == (None, "NOT_APPLICABLE", 1, "NA")
    assert normalize_questionnaire_answer_entry("PU1", {"response_value": None, "response_status": "NOT_APPLICABLE"}) == (None, "NOT_APPLICABLE", 1, "NA")
    assert normalize_questionnaire_answer_entry("PU1", None) == (None, "UNANSWERED", 0, "UNANSWERED")
    assert normalize_questionnaire_answer_entry("PU1", "") == (None, "UNANSWERED", 0, "UNANSWERED")
    assert normalize_questionnaire_answer_entry("PU1", {"response_value": None, "response_status": "SKIPPED_BY_PARTICIPANT"}) == (None, "SKIPPED_BY_PARTICIPANT", 0, "SKIPPED_BY_PARTICIPANT")
    assert normalize_questionnaire_answer_entry("PU1", {"response_value": None, "response_status": "NOT_PRESENTED"}) == (None, "NOT_PRESENTED", 0, "NOT_PRESENTED")


def test_08_empty_string_never_coerced_to_zero_in_schemas():
    rj = RecommendationJudgmentItem(scenario_code="SCENARIO_01", relevance_rating="", budget_fit_rating="NA", cambodia_realism_rating=None)
    assert rj.relevance_rating is None and rj.budget_fit_rating is None and rj.cambodia_realism_rating is None

    fj = FinancialJudgmentItem(scenario_code="SCENARIO_01", budget_reserve_clarity="", simulated_disclaimer_choice="")
    assert fj.budget_reserve_clarity is None
    assert fj.simulated_disclaimer_noticed is None
    assert fj.simulated_disclaimer_choice is None

    cj = ConversationJudgmentItem(scenario_code="SCENARIO_01", khmer_naturalness="", khmer_clarity="NA")
    assert cj.khmer_naturalness is None and cj.khmer_clarity is None

    # Expert: "" -> None (Unjudged), while explicit 0 -> 0 (Irrelevant)!
    ex_blank = ExpertRatingItem(business_id="b1", relevance_score="")
    ex_zero = ExpertRatingItem(business_id="b2", relevance_score=0)
    ex_zero_str = ExpertRatingItem(business_id="b3", relevance_score="0")
    assert ex_blank.relevance_score is None
    assert ex_zero.relevance_score == 0
    assert ex_zero_str.relevance_score == 0


def test_09_invalid_answered_without_numeric_rejected():
    with pytest.raises(ValueError):
        normalize_questionnaire_answer_entry("PU1", {"response_value": None, "response_status": "ANSWERED"})
    with pytest.raises(ValueError):
        normalize_questionnaire_answer_entry("PU1", 0)
    with pytest.raises(ValueError):
        normalize_questionnaire_answer_entry("PU1", 6)


def test_10_submit_preserves_all_five_states_in_sqlite(env_client):
    client, db_file = env_client
    sd = _start_and_consent(client)
    answers = {
        "PU1": {"response_value": 5, "response_status": "ANSWERED"},
        "PU2": {"response_value": None, "response_status": "NOT_APPLICABLE"},
        "PU3": {"response_value": None, "response_status": "UNANSWERED"},
        "PU4": {"response_value": None, "response_status": "SKIPPED_BY_PARTICIPANT"},
        "PEOU1": {"response_value": None, "response_status": "NOT_PRESENTED"},
    }
    r = client.post(
        "/api/v7_7/submit",
        json={"session_id": sd["session_id"], "resume_token": sd["resume_token"], "questionnaire_answers": answers},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["answered_numeric_items"] == 1
    assert body["answered_na_items"] == 1
    assert body["unanswered_items"] >= 1
    assert body["skipped_items"] == 1
    assert body["not_presented_items"] == 1

    with get_connection(db_file) as conn:
        rows = {
            row["item_code"]: (row["numeric_value"], row["response_status"], row["is_na"])
            for row in conn.execute(
                "SELECT item_code, numeric_value, response_status, is_na FROM questionnaire_responses WHERE participant_id = ?",
                (sd["participant_id"],),
            ).fetchall()
        }
    assert rows["PU1"] == (5, "ANSWERED", 0)
    assert rows["PU2"] == (None, "NOT_APPLICABLE", 1)
    assert rows["PU3"] == (None, "UNANSWERED", 0)
    assert rows["PU4"] == (None, "SKIPPED_BY_PARTICIPANT", 0)
    assert rows["PEOU1"] == (None, "NOT_PRESENTED", 0)
    # Omitted item RQ1 automatically stored as UNANSWERED, NEVER NA!
    assert rows["RQ1"] == (None, "UNANSWERED", 0)


def test_11_financial_disclaimer_three_way_choice_never_auto_true(env_client):
    client, db_file = env_client
    sd = _start_and_consent(client)
    r = client.post(
        "/api/v7_7/submit",
        json={
            "session_id": sd["session_id"],
            "resume_token": sd["resume_token"],
            "questionnaire_answers": {"PU1": 4},
            "financial_judgments": [
                {
                    "scenario_code": "SCENARIO_01",
                    "budget_reserve_clarity": 4,
                    "simulated_disclaimer_choice": "unsure",
                    "simulated_disclaimer_noticed": None,
                }
            ],
        },
    )
    assert r.status_code == 200
    with get_connection(db_file) as conn:
        row = conn.execute(
            "SELECT simulated_disclaimer_noticed, simulated_disclaimer_choice FROM financial_judgments WHERE participant_id = ?",
            (sd["participant_id"],),
        ).fetchone()
    assert row["simulated_disclaimer_noticed"] is None
    assert row["simulated_disclaimer_choice"] == "unsure"


def test_12_khmer_specialist_review_allows_unanswered_and_na(env_client):
    client, _ = env_client
    sd = _start_and_consent(client, role="khmer_language_reviewer")
    r = client.post(
        "/api/v7_7/khmer-review/submit",
        json={
            "session_id": sd["session_id"],
            "resume_token": sd["resume_token"],
            "scenario_code": "SCENARIO_01",
            "criteria_scores": {"KR1": 5, "KR2": "NA", "KR3": "", "KR4": None},
            "issue_flags": [],
            "notes": "Partial specialist check",
        },
    )
    assert r.status_code == 200


def test_13_historical_is_na_migration_preserved(tmp_path: Path):
    db_file = tmp_path / "legacy_v771.sqlite"
    init_database(db_file)
    # Simulate a legacy row where is_na=1 and response_status='UNANSWERED' before backfill
    with sqlite3.connect(str(db_file)) as conn:
        conn.execute(
            """INSERT INTO evaluation_participants
               (participant_id, study_id, study_mode, participant_group, withdrawal_code_hash, withdrawal_code_salt, status, created_at, updated_at)
               VALUES ('P-LEGACY0001', 'STUDY-SMARTROBOR-V77', 'TEST', 'university_student', 'h', 's', 'SUBMITTED', '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')"""
        )
        conn.execute(
            """INSERT INTO evaluation_sessions
               (session_id, participant_id, study_id, study_mode, resume_token_hash, resume_token_salt, started_at, updated_at)
               VALUES ('SES-LEGACY0001', 'P-LEGACY0001', 'STUDY-SMARTROBOR-V77', 'TEST', 'h', 's', '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')"""
        )
        conn.execute(
            """INSERT INTO questionnaire_responses
               (session_id, participant_id, study_mode, questionnaire_version, item_code, numeric_value, is_na, response_status, raw_code, recorded_at)
               VALUES ('SES-LEGACY0001', 'P-LEGACY0001', 'TEST', 'V7.7.1-Q2', 'PU1', NULL, 1, 'UNANSWERED', 'NA', '2026-01-01T00:00:00Z')"""
        )
        conn.commit()
    # Re-run idempotent migration
    init_database(db_file)
    with get_connection(db_file) as conn:
        row = conn.execute("SELECT response_status, is_na FROM questionnaire_responses WHERE participant_id = 'P-LEGACY0001'").fetchone()
    # Historical is_na=1 MUST stay NOT_APPLICABLE (never retroactively turned into UNANSWERED)
    assert row["response_status"] == "NOT_APPLICABLE" and row["is_na"] == 1


# ---------------- 14-20: Missing-Data Statistics & Expert Coverage ----------------


def test_14_statistics_exclude_unanswered_and_na_from_means(env_client):
    client, db_file = env_client
    for val_pu1, st_pu2 in [(5, "NOT_APPLICABLE"), (3, "UNANSWERED"), (None, "SKIPPED_BY_PARTICIPANT")]:
        sd = _start_and_consent(client)
        ans = {
            "PU1": {"response_value": val_pu1, "response_status": "ANSWERED" if val_pu1 else "UNANSWERED"},
            "PU2": {"response_value": None, "response_status": st_pu2},
        }
        assert client.post("/api/v7_7/submit", json={"session_id": sd["session_id"], "resume_token": sd["resume_token"], "questionnaire_answers": ans}).status_code == 200

    st = compute_study_statistics(study_mode="TEST", db_path=db_file)
    pu1 = st["item_statistics"]["PU1"]
    assert pu1["n_answered"] == 2
    assert pu1["n_unanswered"] == 1
    assert pu1["n_not_applicable"] == 0
    assert pu1["mean"] == 4.0  # (5 + 3) / 2 — UNANSWERED never treated as 0!

    pu2 = st["item_statistics"]["PU2"]
    assert pu2["n_answered"] == 0
    assert pu2["n_not_applicable"] == 1
    assert pu2["n_unanswered"] == 1
    assert pu2["n_skipped"] == 1
    assert pu2["mean"] is None


def test_15_construct_minimum_items_rule_enforced(env_client):
    client, db_file = env_client
    # PU has 4 items -> min_required = max(2, ceil(4/2)) = 2
    # Participant 1 answers only 1 PU item -> excluded from PU construct mean!
    sd1 = _start_and_consent(client)
    assert client.post(
        "/api/v7_7/submit",
        json={"session_id": sd1["session_id"], "resume_token": sd1["resume_token"], "questionnaire_answers": {"PU1": 1}},
    ).status_code == 200
    # Participant 2 answers 2 PU items (4 and 5 -> mean 4.5) -> included!
    sd2 = _start_and_consent(client)
    assert client.post(
        "/api/v7_7/submit",
        json={"session_id": sd2["session_id"], "resume_token": sd2["resume_token"], "questionnaire_answers": {"PU1": 4, "PU2": 5}},
    ).status_code == 200

    st = compute_study_statistics(study_mode="TEST", db_path=db_file)
    pu_c = st["construct_statistics"]["PU"]
    assert pu_c["min_answered_items_required"] == 2
    assert pu_c["n"] == 1
    assert pu_c["missing_or_all_na_participants"] == 1
    assert pu_c["mean"] == 4.5


def test_16_expert_zero_irrelevant_vs_null_unjudged_and_coverage(env_client):
    client, db_file = env_client
    sd = _start_and_consent(client, role="business_financial_expert")
    pool = client.get("/api/v7_7/expert/pool/SCENARIO_01?pool_seed=1234").json()
    cands = pool["candidates"]
    ratings = []
    for idx, c in enumerate(cands):
        if idx == 0:
            ratings.append({"business_id": c["business_id"], "relevance_score": 0})  # Explicit Irrelevant
        elif idx == 1:
            ratings.append({"business_id": c["business_id"], "relevance_score": 3})  # Highly Relevant
        else:
            ratings.append({"business_id": c["business_id"], "relevance_score": None})  # Unjudged

    r = client.post(
        "/api/v7_7/expert/submit",
        json={
            "session_id": sd["session_id"],
            "resume_token": sd["resume_token"],
            "scenario_code": "SCENARIO_01",
            "pool_seed": 1234,
            "ratings": ratings,
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["judged_candidates"] == 2
    assert body["unjudged_candidates"] == len(cands) - 2

    st = compute_study_statistics(study_mode="TEST", db_path=db_file)
    ex = st["expert_ir_evaluation"]
    assert ex["status"] == "COMPUTED"
    assert ex["n_judged"] == 2
    assert ex["n_unjudged"] == len(cands) - 2
    assert ex["explicit_irrelevant_zero_count"] == 1
    assert ex["evaluation_coverage_pct"] == round((2 / len(cands)) * 100.0, 2)


def test_17_bilingual_empty_state_when_zero_real_participants(env_client):
    client, _ = env_client
    r = client.get("/api/v7_7/admin/statistics?mode=REAL", headers=HDR)
    assert r.status_code == 200
    d = r.json()
    assert d["status"] == "NOT_STARTED"
    assert d["message"] == "Human evaluation has not started."
    assert d["message_km"] == "ការវាយតម្លៃដោយអ្នកចូលរួមជាក់ស្តែងមិនទាន់បានចាប់ផ្តើមនៅឡើយទេ។"


def test_18_admin_statistics_filters_by_group_version_scenario_and_date(env_client):
    client, _ = env_client
    s1 = _start_and_consent(client, role="university_student")
    client.post("/api/v7_7/profile", json={"session_id": s1["session_id"], "resume_token": s1["resume_token"], "participant_group": "university_student"})
    client.post("/api/v7_7/tasks/attempt", json={"session_id": s1["session_id"], "resume_token": s1["resume_token"], "scenario_code": "SCENARIO_01", "outcome": "completed"})
    client.post("/api/v7_7/submit", json={"session_id": s1["session_id"], "resume_token": s1["resume_token"], "questionnaire_answers": {"PU1": 5, "PU2": 5}})

    s2 = _start_and_consent(client, role="existing_business_owner")
    client.post("/api/v7_7/profile", json={"session_id": s2["session_id"], "resume_token": s2["resume_token"], "participant_group": "existing_business_owner"})
    client.post("/api/v7_7/submit", json={"session_id": s2["session_id"], "resume_token": s2["resume_token"], "questionnaire_answers": {"PU1": 2, "PU2": 2}})

    # Filter by participant_group
    st_u = client.get("/api/v7_7/admin/statistics?mode=TEST&participant_group=university_student", headers=HDR).json()
    assert st_u["valid_submitted_participants"] == 1
    assert st_u["item_statistics"]["PU1"]["mean"] == 5.0

    owners = client.get("/api/v7_7/admin/statistics?mode=TEST&participant_group=existing_business_owner", headers=HDR).json()
    assert st_u["task_usability"]["total_attempts"] == 1
    assert owners["task_usability"]["total_attempts"] == 0

    # Filter by questionnaire_version
    st_v = client.get(f"/api/v7_7/admin/statistics?mode=TEST&questionnaire_version={QUESTIONNAIRE_VERSION}", headers=HDR).json()
    assert st_v["valid_submitted_participants"] == 2

    # Filter by scenario_code
    st_sc = client.get("/api/v7_7/admin/statistics?mode=TEST&scenario_code=SCENARIO_01", headers=HDR).json()
    # Owners can also receive the student anchor through randomized rotation.
    expected = sum(
        any(s["scenario_code"] == "SCENARIO_01" for s in session["assigned_scenarios"])
        for session in (s1, s2)
    )
    assert st_sc["valid_submitted_participants"] == expected

    # Filter by future date -> 0 matched
    st_fut = client.get("/api/v7_7/admin/statistics?mode=TEST&date_from=2099-01-01", headers=HDR).json()
    assert st_fut["valid_submitted_participants"] == 0


def test_19_admin_participants_filter_by_group_and_completion_status(env_client):
    client, _ = env_client
    s1 = _start_and_consent(client, role="university_student")
    client.post("/api/v7_7/submit", json={"session_id": s1["session_id"], "resume_token": s1["resume_token"], "questionnaire_answers": {"PU1": 4}})
    _start_and_consent(client, role="existing_business_owner")

    p_sub = client.get("/api/v7_7/admin/participants?mode=TEST&completion_status=SUBMITTED", headers=HDR).json()
    assert p_sub["total"] == 1 and p_sub["participants"][0]["status"] == "SUBMITTED"
    p_act = client.get("/api/v7_7/admin/participants?mode=TEST&completion_status=ACTIVE", headers=HDR).json()
    assert p_act["total"] == 1 and p_act["participants"][0]["status"] == "ACTIVE"


def test_20_response_status_totals_reported_accurately(env_client):
    client, db_file = env_client
    sd = _start_and_consent(client)
    ans = {
        "PU1": {"response_value": 4, "response_status": "ANSWERED"},
        "PU2": {"response_value": 5, "response_status": "ANSWERED"},
        "PU3": {"response_value": None, "response_status": "NOT_APPLICABLE"},
        "PU4": {"response_value": None, "response_status": "SKIPPED_BY_PARTICIPANT"},
        "PEOU1": {"response_value": None, "response_status": "NOT_PRESENTED"},
    }
    assert client.post("/api/v7_7/submit", json={"session_id": sd["session_id"], "resume_token": sd["resume_token"], "questionnaire_answers": ans}).status_code == 200
    st = compute_study_statistics(study_mode="TEST", db_path=db_file)
    tot = st["response_status_totals"]
    assert tot["ANSWERED"] == 2
    assert tot["NOT_APPLICABLE"] == 1
    assert tot["SKIPPED_BY_PARTICIPANT"] == 1
    assert tot["NOT_PRESENTED"] == 1
    assert tot["UNANSWERED"] == len(ALL_ITEM_CODES) - 5


# ---------------- 21-25: Export Consistency (CSV, 14-Sheet Excel, SPSS, JSON, PDF) ----------------


def test_21_excel_export_preserves_response_status_and_disclaimer_choice(env_client):
    client, _ = env_client
    sd = _start_and_consent(client)
    ans = {
        "PU1": {"response_value": 5, "response_status": "ANSWERED"},
        "PU2": {"response_value": None, "response_status": "NOT_APPLICABLE"},
        "PU3": {"response_value": None, "response_status": "UNANSWERED"},
    }
    assert client.post(
        "/api/v7_7/submit",
        json={
            "session_id": sd["session_id"],
            "resume_token": sd["resume_token"],
            "questionnaire_answers": ans,
            "financial_judgments": [{"scenario_code": "SCENARIO_01", "budget_reserve_clarity": 4, "simulated_disclaimer_choice": "no", "simulated_disclaimer_noticed": False}],
        },
    ).status_code == 200

    r_xl = client.get("/api/v7_7/admin/export/xlsx?mode=TEST", headers=HDR)
    assert r_xl.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(r_xl.content))
    assert len(wb.sheetnames) == 14
    qr = wb["Questionnaire_Raw"]
    hdrs = [qr.cell(row=1, column=c).value for c in range(1, qr.max_column + 1)]
    assert "response_status" in hdrs
    st_idx = hdrs.index("response_status") + 1
    ic_idx = hdrs.index("item_code") + 1
    statuses = {qr.cell(row=r, column=ic_idx).value: qr.cell(row=r, column=st_idx).value for r in range(2, qr.max_row + 1)}
    assert statuses["PU1"] == "ANSWERED"
    assert statuses["PU2"] == "NOT_APPLICABLE"
    assert statuses["PU3"] == "UNANSWERED"

    fj = wb["Financial_Judgments"]
    fhdrs = [fj.cell(row=1, column=c).value for c in range(1, fj.max_column + 1)]
    assert "simulated_disclaimer_choice" in fhdrs


def test_22_spss_export_uses_distinct_missing_codes_and_long_status_csv(env_client):
    client, _ = env_client
    sd = _start_and_consent(client)
    ans = {
        "PU1": {"response_value": 5, "response_status": "ANSWERED"},
        "PU2": {"response_value": None, "response_status": "NOT_APPLICABLE"},
        "PU3": {"response_value": None, "response_status": "UNANSWERED"},
        "PU4": {"response_value": None, "response_status": "NOT_PRESENTED"},
    }
    assert client.post("/api/v7_7/submit", json={"session_id": sd["session_id"], "resume_token": sd["resume_token"], "questionnaire_answers": ans}).status_code == 200

    r_spss = client.get("/api/v7_7/admin/export/spss?mode=TEST", headers=HDR)
    assert r_spss.status_code == 200
    with zipfile.ZipFile(io.BytesIO(r_spss.content)) as zf:
        names = set(zf.namelist())
        assert "smartrobor_v77_responses_long_status.csv" in names
        sps = zf.read("smartrobor_v77_import.sps").decode("utf-8")
        assert "-99 THRU -97" in sps
        assert "-98 'Not Applicable'" in sps
        assert "-99 'Unanswered / Skipped'" in sps
        assert "-97 'Not Presented'" in sps
        wide_csv = zf.read("smartrobor_v77_spss_data.csv").decode("utf-8")
        assert ",5,-98,-99,-97," in wide_csv


def test_23_csv_and_json_exports_separate_na_from_unanswered(env_client):
    client, _ = env_client
    sd = _start_and_consent(client)
    ans = {
        "PU1": {"response_value": 4, "response_status": "ANSWERED"},
        "PU2": {"response_value": None, "response_status": "NOT_APPLICABLE"},
        "PU3": {"response_value": None, "response_status": "UNANSWERED"},
    }
    assert client.post("/api/v7_7/submit", json={"session_id": sd["session_id"], "resume_token": sd["resume_token"], "questionnaire_answers": ans}).status_code == 200

    r_csv = client.get("/api/v7_7/admin/export/csv?mode=TEST", headers=HDR)
    assert r_csv.status_code == 200
    lines = r_csv.content.decode("utf-8-sig").splitlines()
    hdrs = lines[0].split(",")
    vals = lines[1].split(",")
    row_map = dict(zip(hdrs, vals))
    assert row_map["PU1"] == "4"
    assert row_map["PU2"] == "NA"
    assert row_map["PU3"] == ""  # UNANSWERED stays blank in CSV, NEVER "NA" or "0"!

    r_json = client.get("/api/v7_7/admin/export/json?mode=TEST", headers=HDR)
    assert r_json.status_code == 200
    jdata = r_json.json()
    assert jdata["export_version"] == VERSION == "7.7.2"
    assert jdata["questionnaire_version"] == QUESTIONNAIRE_VERSION == "V7.7.2-Q3"


def test_24_pdf_export_contains_v772_and_empty_state(env_client):
    client, _ = env_client
    r_pdf = client.get("/api/v7_7/admin/export/pdf?mode=REAL", headers=HDR)
    assert r_pdf.status_code == 200
    assert r_pdf.content[:4] == b"%PDF"
    assert "smartrobor_v772_real_" in r_pdf.headers.get("Content-Disposition", "")


def test_25_exports_never_leak_secrets_or_tokens(env_client):
    client, _ = env_client
    sd = _start_and_consent(client)
    assert client.post("/api/v7_7/submit", json={"session_id": sd["session_id"], "resume_token": sd["resume_token"], "questionnaire_answers": {"PU1": 4}}).status_code == 200
    for fmt in ("csv", "json", "spss"):
        body = client.get(f"/api/v7_7/admin/export/{fmt}?mode=TEST", headers=HDR).content
        assert sd["withdrawal_code"].encode("utf-8") not in body
        assert sd["resume_token"].encode("utf-8") not in body
        assert ADMIN_TOKEN.encode("utf-8") not in body


# ---------------- 26-30: Session Recovery, Integration Reference, OpenAPI & Default DB ----------------


def test_26_draft_autosave_and_resume_preserves_cleared_unanswered_items(env_client):
    client, _ = env_client
    sd = _start_and_consent(client)
    # Save PU1=5, PU2="NA"
    r1 = client.post(
        "/api/v7_7/draft",
        json={"session_id": sd["session_id"], "resume_token": sd["resume_token"], "current_step": 11, "expected_draft_version": 0, "draft_payload": {"likertAnswers": {"PU1": 5, "PU2": "NA"}}},
    )
    assert r1.status_code == 200
    # Clear PU1 -> only PU2 remains in draft
    r2 = client.post(
        "/api/v7_7/draft",
        json={"session_id": sd["session_id"], "resume_token": sd["resume_token"], "current_step": 11, "expected_draft_version": 1, "draft_payload": {"likertAnswers": {"PU2": "NA"}}},
    )
    assert r2.status_code == 200
    res = client.post("/api/v7_7/session/resume", json={"session_id": sd["session_id"], "resume_token": sd["resume_token"]}).json()
    assert "PU1" not in res["draft_payload"]["likertAnswers"]
    assert res["draft_payload"]["likertAnswers"]["PU2"] == "NA"


def test_27_withdrawal_removes_5state_responses_from_statistics(env_client):
    client, _ = env_client
    sd = _start_and_consent(client)
    assert client.post("/api/v7_7/submit", json={"session_id": sd["session_id"], "resume_token": sd["resume_token"], "questionnaire_answers": {"PU1": 5, "PU2": 5}}).status_code == 200
    assert client.get("/api/v7_7/admin/statistics?mode=TEST", headers=HDR).json()["valid_submitted_participants"] == 1
    assert client.post("/api/v7_7/withdraw", json={"participant_id": sd["participant_id"], "withdrawal_code": sd["withdrawal_code"]}).status_code == 200
    st = client.get("/api/v7_7/admin/statistics?mode=TEST", headers=HDR).json()
    assert st["valid_submitted_participants"] == 0 and st["status"] == "NOT_STARTED"


def test_28_api_integration_reference_generated_and_accurate():
    ref_path = ROOT / "docs/integration/SMARTROBOR_AI_API_REFERENCE.md"
    assert ref_path.exists()
    txt = ref_path.read_text(encoding="utf-8")
    assert "Production-Candidate AI Microservice Endpoints" in txt
    assert "Researcher Evaluation Admin Endpoints" in txt
    assert "Historical Compatibility Endpoints" in txt
    assert "/api/v7_6/chat" in txt
    assert "Spring Boot" in txt
    assert "profitability_prediction_enabled" in txt


def test_29_openapi_247_paths_and_v772_invariants():
    bak = json.loads((ROOT / "backups/pre-v7_7_2/backup_manifest.json").read_text(encoding="utf-8"))
    orig_247 = set(bak["openapi_paths"])
    cur = set(app.openapi()["paths"].keys())
    assert len(orig_247) == 247
    assert orig_247 == cur
    assert VERSION == app.version == "7.7.2"
    assert QUESTIONNAIRE_VERSION == "V7.7.2-Q3"
    assert PROFITABILITY_PREDICTION_ENABLED is False


def test_30_default_database_remains_test_mode_with_zero_real_records():
    info = init_database(DEFAULT_DB_PATH)
    assert info["required_tables_present"] is True and info["table_count"] == len(REQUIRED_TABLES) == 17
    study = get_active_study(DEFAULT_DB_PATH)
    assert study["active_mode"] == "TEST"
    counts = get_mode_counts(DEFAULT_DB_PATH)
    assert counts["REAL"]["total_participants"] == 0
    assert counts["REAL"]["submitted"] == 0
