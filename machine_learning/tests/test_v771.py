"""Comprehensive 30-Case Automated Regression Suite for SmartRobor AI V7.7.1.

Covers every Phase-14 requirement using isolated tmp_path SQLite databases exclusively
so production .workbook/v7_7/evaluation.sqlite stays in TEST mode with REAL = 0.
"""

from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

import docx
import openpyxl
import pytest
from fastapi.testclient import TestClient

from api.main import app
from src.directory import ROOT
from src.v7_7 import (
    DEFAULT_DB_PATH,
    PROFITABILITY_PREDICTION_ENABLED,
    QUESTIONNAIRE_VERSION,
    VERSION,
)
from src.v7_7.database import (
    REQUIRED_TABLES,
    get_active_study,
    get_connection,
    init_database,
)
from src.v7_7.export_service import EXCEL_14_SHEETS
from src.v7_7.questionnaire import get_all_likert_items
from src.v7_7.statistics_service import (
    compute_study_statistics,
    get_mode_counts,
)

ADMIN_TOKEN = "V771_Researcher_Secret_Token_8844"
HDR = {"X-Researcher-Token": ADMIN_TOKEN}


@pytest.fixture()
def env_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "v771_test.sqlite"
    monkeypatch.setenv("SMARTROBOR_EVAL_DB_PATH", str(db_file))
    monkeypatch.setenv("SMARTROBOR_EVAL_ADMIN_TOKEN", ADMIN_TOKEN)
    # Clear any ambient researcher env overrides so default draft state is tested cleanly
    for k in (
        "SMARTROBOR_SUPERVISOR",
        "SMARTROBOR_CONTACT",
        "SMARTROBOR_CONTACT_EMAIL",
        "SMARTROBOR_FACULTY",
        "SMARTROBOR_DEPARTMENT",
        "SMARTROBOR_ACADEMIC_YEAR",
        "SMARTROBOR_APPROVAL_STATUS",
    ):
        monkeypatch.delenv(k, raising=False)
    init_database(db_file)
    with TestClient(app) as client:
        yield client, db_file


def _start_and_consent(client: TestClient, *, role: str = "university_student", conv_logging: bool = False) -> dict:
    sd = client.post("/api/v7_7/session/start", json={"preferred_language": "km", "role_hint": role}).json()
    rc = client.post(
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
            "preferred_language": "km",
        },
    )
    assert rc.status_code == 200 and rc.json()["can_proceed"] is True
    return sd


def _all_answers(val: int = 4, na_codes: tuple[str, ...] = ()) -> dict[str, int | str]:
    return {
        q["item_code"]: ("NA" if q["item_code"] in na_codes else val)
        for q in get_all_likert_items()
    }


def _complete_config_payload() -> dict:
    return {
        "study_title_en": "Controlled Usability Evaluation of SmartRobor AI",
        "study_title_km": "ការវាយតម្លៃភាពងាយស្រួលប្រើប្រាស់ SmartRobor AI",
        "researcher_name": "Namchheav (Confirmed Test)",
        "university_name": "ACLEDA University of Business",
        "faculty_name": "Faculty of Information Technology",
        "department_name": "Business Information Technology & Fintech",
        "academic_program": "Business Information Technology and Financial Technology",
        "supervisor_name": "Dr. Test Supervisor",
        "contact_info": "research-test@aub.edu.kh",
        "academic_year": "2025-2026",
        "research_purpose_en": "Evaluate usability and AI quality.",
        "research_purpose_km": "វាយតម្លៃភាពងាយស្រួល និងគុណភាព AI។",
        "data_retention_period": "12 months post thesis defense",
        "ethics_review_status": "APPROVED_BY_SUPERVISOR",
        "approval_reference": "TEST-APP-001",
        "session_ttl_hours": 48,
        "reason": "Complete config for isolated REAL gate unit test",
    }


def test_01_researcher_configuration_validation(env_client):
    client, _ = env_client
    r = client.put("/api/v7_7/admin/config", headers=HDR, json=_complete_config_payload())
    assert r.status_code == 200
    assert r.json()["validation"]["ready_for_real_mode"] is True
    assert r.json()["validation"]["completeness_pct"] == 100.0


def test_02_missing_researcher_info_blocks_real_mode_keeps_test(env_client):
    client, _ = env_client
    cfg = client.get("/api/v7_7/admin/config", headers=HDR).json()
    assert cfg["validation"]["ready_for_real_mode"] is False
    assert "supervisor_name" in cfg["validation"]["missing_mandatory_fields"]
    # REAL mode activation MUST be blocked with 422 while TEST/PILOT remain available
    r_real = client.post("/api/v7_7/admin/mode", headers=HDR, json={"target_mode": "REAL", "confirmation_phrase": "ACTIVATE REAL", "reason": "Attempt before ready"})
    assert r_real.status_code == 422
    assert "Missing:" in r_real.json()["detail"]


def test_03_default_test_mode(env_client):
    client, _ = env_client
    st = client.get("/api/v7_7/study").json()
    assert st["active_mode"] == "TEST"
    assert st["researcher_metadata"]["researcher_name"] == "Namchheav"
    assert st["researcher_metadata"]["university_name"] == "ACLEDA University of Business"


def test_04_controlled_mode_activation_and_no_record_migration(env_client):
    client, _ = env_client
    sd = _start_and_consent(client)
    assert client.post("/api/v7_7/submit", json={"session_id": sd["session_id"], "resume_token": sd["resume_token"], "questionnaire_answers": _all_answers(4)}).status_code == 200

    # Switch TEST -> PILOT
    assert client.post("/api/v7_7/admin/mode", headers=HDR, json={"target_mode": "PILOT", "confirmation_phrase": "ACTIVATE PILOT", "reason": "Begin pilot test"}).status_code == 200
    # Complete config -> allow REAL in isolated tmp DB
    assert client.put("/api/v7_7/admin/config", headers=HDR, json=_complete_config_payload()).status_code == 200
    assert client.post("/api/v7_7/admin/mode", headers=HDR, json={"target_mode": "REAL", "confirmation_phrase": "ACTIVATE REAL", "reason": "Verified gate"}).status_code == 200

    # Historical TEST submission stays in TEST, NEVER migrated to PILOT or REAL
    assert client.get("/api/v7_7/admin/statistics?mode=TEST", headers=HDR).json()["valid_submitted_participants"] == 1
    assert client.get("/api/v7_7/admin/statistics?mode=PILOT", headers=HDR).json()["valid_submitted_participants"] == 0
    assert client.get("/api/v7_7/admin/statistics?mode=REAL", headers=HDR).json()["valid_submitted_participants"] == 0
    audit = client.get("/api/v7_7/admin/audit", headers=HDR).json()["entries"]
    assert any(a["action"] == "STUDY_MODE_CHANGED" for a in audit)


def test_05_consent_acceptance(env_client):
    client, _ = env_client
    sd = _start_and_consent(client)
    res = client.post("/api/v7_7/session/resume", json={"session_id": sd["session_id"], "resume_token": sd["resume_token"]}).json()
    assert res["consented"] is True and res["current_step"] == 4


def test_06_consent_rejection_blocks_storage(env_client):
    client, _ = env_client
    sd = client.post("/api/v7_7/session/start", json={"preferred_language": "km"}).json()
    r = client.post("/api/v7_7/consent", json={"session_id": sd["session_id"], "resume_token": sd["resume_token"], "decision": "DECLINE"})
    assert r.status_code == 200 and r.json()["can_proceed"] is False
    assert client.post("/api/v7_7/draft", json={"session_id": sd["session_id"], "resume_token": sd["resume_token"], "current_step": 5, "draft_payload": {}}).status_code == 403


def test_07_adult_eligibility_enforced(env_client):
    client, _ = env_client
    sd = client.post("/api/v7_7/session/start", json={"preferred_language": "en"}).json()
    r = client.post(
        "/api/v7_7/consent",
        json={
            "session_id": sd["session_id"],
            "resume_token": sd["resume_token"],
            "decision": "ACCEPT",
            "is_adult_18_plus": False,
            "understands_research_purpose": True,
            "understands_voluntary_withdrawal": True,
            "understands_prototype_limitations": True,
        },
    )
    assert r.status_code == 422


def test_08_optional_transcript_consent_off_by_default(env_client):
    client, db_file = env_client
    sd_off = _start_and_consent(client, conv_logging=False)
    r1 = client.post("/api/v7_7/chat", json={"session_id": sd_off["session_id"], "resume_token": sd_off["resume_token"], "message": "Secret private phrase 99123 in Battambang", "use_llm": False})
    assert r1.status_code == 200 and r1.json()["conversation_text_logged"] is False

    sd_on = _start_and_consent(client, conv_logging=True)
    r2 = client.post("/api/v7_7/chat", json={"session_id": sd_on["session_id"], "resume_token": sd_on["resume_token"], "message": "Opted in message 55443 in Phnom Penh", "use_llm": False})
    assert r2.status_code == 200 and r2.json()["conversation_text_logged"] is True

    with get_connection(db_file) as conn:
        ev_off = conn.execute("SELECT payload_json FROM evaluation_events WHERE session_id = ? AND event_type = 'AI_INTERACTION'", (sd_off["session_id"],)).fetchone()["payload_json"]
        ev_on = conn.execute("SELECT payload_json FROM evaluation_events WHERE session_id = ? AND event_type = 'AI_INTERACTION'", (sd_on["session_id"],)).fetchone()["payload_json"]
    assert "Secret private phrase 99123" not in ev_off
    assert "Opted in message 55443" in ev_on


def test_09_private_participation_receipt_hashed_in_db(env_client):
    client, db_file = env_client
    sd = _start_and_consent(client)
    assert sd["participant_id"].startswith("P-")
    assert sd["resume_token"].startswith("RSM-")
    assert sd["withdrawal_code"].startswith("WDR-")
    with get_connection(db_file) as conn:
        row_p = conn.execute("SELECT withdrawal_code_hash FROM evaluation_participants WHERE participant_id = ?", (sd["participant_id"],)).fetchone()
        row_s = conn.execute("SELECT resume_token_hash FROM evaluation_sessions WHERE session_id = ?", (sd["session_id"],)).fetchone()
    assert sd["withdrawal_code"] not in row_p["withdrawal_code_hash"]
    assert sd["resume_token"] not in row_s["resume_token_hash"]


def test_10_secure_session_recovery_by_participant_id_and_token(env_client):
    client, _ = env_client
    sd = _start_and_consent(client)
    # Participant ID alone rejected by Pydantic (missing resume_token -> 422)
    assert client.post("/api/v7_7/session/resume", json={"participant_id": sd["participant_id"]}).status_code == 422
    # Valid Participant ID + Resume Credential recovers cleanly
    r = client.post("/api/v7_7/session/resume", json={"participant_id": sd["participant_id"], "resume_token": sd["resume_token"]})
    assert r.status_code == 200 and r.json()["session_id"] == sd["session_id"]


def test_11_autosave_optimistic_locking_and_full_resume(env_client):
    client, _ = env_client
    sd = _start_and_consent(client)
    r1 = client.post(
        "/api/v7_7/draft",
        json={"session_id": sd["session_id"], "resume_token": sd["resume_token"], "current_step": 11, "expected_draft_version": 0, "preferred_language": "en", "draft_payload": {"likertAnswers": {"PU1": 5, "PU2": 4}}},
    )
    assert r1.status_code == 200 and r1.json()["draft_version"] == 1
    # Stale tab sending expected_draft_version=0 gets HTTP 409 Conflict!
    r_conflict = client.post(
        "/api/v7_7/draft",
        json={"session_id": sd["session_id"], "resume_token": sd["resume_token"], "current_step": 11, "expected_draft_version": 0, "draft_payload": {"likertAnswers": {"PU1": 1}}},
    )
    assert r_conflict.status_code == 409
    # Resumed state preserves PU1=5, language='en', step=11
    res = client.post("/api/v7_7/session/resume", json={"session_id": sd["session_id"], "resume_token": sd["resume_token"]}).json()
    assert res["preferred_language"] == "en" and res["current_step"] == 11 and res["draft_payload"]["likertAnswers"]["PU1"] == 5


def test_12_invalid_recovery_credentials(env_client):
    client, _ = env_client
    sd = _start_and_consent(client)
    assert client.post("/api/v7_7/session/resume", json={"participant_id": sd["participant_id"], "resume_token": "RSM-000000000000000000000000"}).status_code == 403
    assert client.post("/api/v7_7/session/resume", json={"participant_id": "P-NONEXISTENT", "resume_token": sd["resume_token"]}).status_code == 403


def test_13_session_expiration_returns_410(env_client):
    client, db_file = env_client
    sd = _start_and_consent(client)
    with get_connection(db_file) as conn:
        conn.execute("UPDATE evaluation_sessions SET expires_at = '2020-01-01T00:00:00Z' WHERE session_id = ?", (sd["session_id"],))
    assert client.post("/api/v7_7/session/resume", json={"session_id": sd["session_id"], "resume_token": sd["resume_token"]}).status_code == 410
    assert client.post("/api/v7_7/draft", json={"session_id": sd["session_id"], "resume_token": sd["resume_token"], "current_step": 6, "draft_payload": {}}).status_code == 410


def test_14_concurrent_participant_isolation(env_client):
    client, _ = env_client
    s1 = _start_and_consent(client, role="university_student")
    s2 = _start_and_consent(client, role="existing_business_owner")
    client.post("/api/v7_7/draft", json={"session_id": s1["session_id"], "resume_token": s1["resume_token"], "current_step": 8, "draft_payload": {"likertAnswers": {"PU1": 5}}})
    client.post("/api/v7_7/draft", json={"session_id": s2["session_id"], "resume_token": s2["resume_token"], "current_step": 10, "draft_payload": {"likertAnswers": {"PU1": 2}}})
    # Cross-token attempt blocked
    assert client.post("/api/v7_7/session/resume", json={"session_id": s1["session_id"], "resume_token": s2["resume_token"]}).status_code == 403
    r1 = client.post("/api/v7_7/session/resume", json={"session_id": s1["session_id"], "resume_token": s1["resume_token"]}).json()
    r2 = client.post("/api/v7_7/session/resume", json={"session_id": s2["session_id"], "resume_token": s2["resume_token"]}).json()
    assert r1["draft_payload"]["likertAnswers"]["PU1"] == 5 and r2["draft_payload"]["likertAnswers"]["PU1"] == 2


def test_15_unauthorized_admin_access_and_fail_closed(env_client, monkeypatch: pytest.MonkeyPatch):
    client, _ = env_client
    for url in ("/api/v7_7/admin/overview", "/api/v7_7/admin/config", "/api/v7_7/admin/participants", "/api/v7_7/admin/statistics"):
        assert client.get(url).status_code == 401
        assert client.get(url, headers={"X-Researcher-Token": "wrong_secret"}).status_code == 401
    monkeypatch.delenv("SMARTROBOR_EVAL_ADMIN_TOKEN", raising=False)
    assert client.get("/api/v7_7/admin/overview", headers=HDR).status_code == 401


def test_16_questionnaire_validation_37_questions(env_client):
    client, _ = env_client
    q = client.get("/api/v7_7/questionnaire").json()
    assert q["instrument_version"] == QUESTIONNAIRE_VERSION == "V7.7.2-Q3"
    assert q["likert_item_count"] == 31 and q["open_feedback_count"] == 6 and q["total_questions"] == 37
    assert len(q["review_matrix"]) == 37

    sd = _start_and_consent(client)
    assert client.post("/api/v7_7/submit", json={"session_id": sd["session_id"], "resume_token": sd["resume_token"], "questionnaire_answers": {"PU1": 6}}).status_code == 422
    assert client.post("/api/v7_7/submit", json={"session_id": sd["session_id"], "resume_token": sd["resume_token"], "questionnaire_answers": {"INVALID_CODE": 4}}).status_code == 422


def test_17_optional_feedback_and_researcher_coding_tags(env_client):
    client, _ = env_client
    sd = _start_and_consent(client)
    assert client.post("/api/v7_7/submit", json={"session_id": sd["session_id"], "resume_token": sd["resume_token"], "questionnaire_answers": _all_answers(4), "open_feedback": {"FB1": "Clear reserve separation"}}).status_code == 200
    fb = client.get("/api/v7_7/admin/feedback?mode=TEST&question_code=FB1&search=reserve", headers=HDR).json()["entries"]
    assert len(fb) == 1
    r_tag = client.post(f"/api/v7_7/admin/feedback/{fb[0]['feedback_id']}/code", headers=HDR, json={"researcher_code_tag": "financial_clarity"})
    assert r_tag.status_code == 200 and r_tag.json()["researcher_code_tag"] == "financial_clarity"


def test_18_not_applicable_excluded_from_means(env_client):
    client, _ = env_client
    sd1 = _start_and_consent(client)
    sd2 = _start_and_consent(client)
    assert client.post("/api/v7_7/submit", json={"session_id": sd1["session_id"], "resume_token": sd1["resume_token"], "questionnaire_answers": _all_answers(5, na_codes=("KL1",))}).status_code == 200
    assert client.post("/api/v7_7/submit", json={"session_id": sd2["session_id"], "resume_token": sd2["resume_token"], "questionnaire_answers": _all_answers(3, na_codes=("KL1",))}).status_code == 200
    st = client.get("/api/v7_7/admin/statistics?mode=TEST", headers=HDR).json()
    assert st["item_statistics"]["KL1"]["na_count"] == 2 and st["item_statistics"]["KL1"]["mean"] is None
    assert st["item_statistics"]["PU1"]["mean"] == 4.0


def test_19_duplicate_submission_and_readonly_after_submit(env_client):
    client, _ = env_client
    sd = _start_and_consent(client)
    body = {"session_id": sd["session_id"], "resume_token": sd["resume_token"], "questionnaire_answers": _all_answers(4)}
    assert client.post("/api/v7_7/submit", json=body).status_code == 200
    assert client.post("/api/v7_7/submit", json=body).status_code == 422
    assert client.post("/api/v7_7/draft", json={"session_id": sd["session_id"], "resume_token": sd["resume_token"], "current_step": 10, "draft_payload": {}}).status_code == 422
    resumed = client.post("/api/v7_7/session/resume", json={"session_id": sd["session_id"], "resume_token": sd["resume_token"]}).json()
    assert resumed["is_submitted_readonly"] is True


def test_20_incomplete_evaluation_withdrawal(env_client):
    client, _ = env_client
    sd = _start_and_consent(client)
    client.post("/api/v7_7/draft", json={"session_id": sd["session_id"], "resume_token": sd["resume_token"], "current_step": 7, "draft_payload": {"likertAnswers": {"PU1": 4}}})
    rw = client.post("/api/v7_7/withdraw", json={"participant_id": sd["participant_id"], "withdrawal_code": sd["withdrawal_code"], "reason": "Incomplete withdrawal"})
    assert rw.status_code == 200 and rw.json()["prior_status"] == "ACTIVE" and rw.json()["responses_deleted"] is True
    assert client.post("/api/v7_7/session/resume", json={"session_id": sd["session_id"], "resume_token": sd["resume_token"]}).status_code == 403


def test_21_and_22_completed_withdrawal_excluded_from_stats_and_exports(env_client):
    client, _ = env_client
    sd = _start_and_consent(client, conv_logging=True)
    client.post("/api/v7_7/chat", json={"session_id": sd["session_id"], "resume_token": sd["resume_token"], "message": "Test withdrawal chat", "use_llm": False})
    client.post("/api/v7_7/submit", json={"session_id": sd["session_id"], "resume_token": sd["resume_token"], "questionnaire_answers": _all_answers(5), "open_feedback": {"FB1": "Will withdraw"}})
    assert client.get("/api/v7_7/admin/statistics?mode=TEST", headers=HDR).json()["valid_submitted_participants"] == 1

    rw = client.post("/api/v7_7/withdraw", json={"participant_id": sd["participant_id"], "withdrawal_code": sd["withdrawal_code"]})
    assert rw.status_code == 200 and rw.json()["prior_status"] == "SUBMITTED"
    st = client.get("/api/v7_7/admin/statistics?mode=TEST", headers=HDR).json()
    assert st["valid_submitted_participants"] == 0 and st["statistical_state"] == "NOT_STARTED"
    csv_txt = client.get("/api/v7_7/admin/export/csv?mode=TEST", headers=HDR).content.decode("utf-8-sig")
    assert sd["participant_id"] not in csv_txt
    assert "Will withdraw" not in csv_txt


def test_23_test_pilot_real_isolation(env_client):
    client, _ = env_client
    # Submit 1 in TEST
    s_t = _start_and_consent(client)
    client.post("/api/v7_7/submit", json={"session_id": s_t["session_id"], "resume_token": s_t["resume_token"], "questionnaire_answers": _all_answers(4)})
    # Switch to PILOT, submit 1 in PILOT
    client.post("/api/v7_7/admin/mode", headers=HDR, json={"target_mode": "PILOT", "confirmation_phrase": "ACTIVATE PILOT", "reason": "Test isolation"})
    s_p = _start_and_consent(client)
    client.post("/api/v7_7/submit", json={"session_id": s_p["session_id"], "resume_token": s_p["resume_token"], "questionnaire_answers": _all_answers(5)})

    assert client.get("/api/v7_7/admin/statistics?mode=TEST", headers=HDR).json()["valid_submitted_participants"] == 1
    assert client.get("/api/v7_7/admin/statistics?mode=PILOT", headers=HDR).json()["valid_submitted_participants"] == 1
    real_st = client.get("/api/v7_7/admin/statistics?mode=REAL", headers=HDR).json()
    assert real_st["valid_submitted_participants"] == 0 and real_st["statistical_state"] == "NOT_STARTED"
    assert s_p["participant_id"] not in client.get("/api/v7_7/admin/export/csv?mode=TEST", headers=HDR).content.decode("utf-8-sig")


def test_24_statistical_edge_cases_zero_one_identical_and_mixed_versions(env_client):
    client, db_file = env_client
    # 0 responses
    assert compute_study_statistics(study_mode="TEST", db_path=db_file)["statistical_state"] == "NOT_STARTED"
    # 1 response
    sd1 = _start_and_consent(client)
    client.post("/api/v7_7/submit", json={"session_id": sd1["session_id"], "resume_token": sd1["resume_token"], "questionnaire_answers": _all_answers(4)})
    st1 = compute_study_statistics(study_mode="TEST", db_path=db_file)
    assert st1["statistical_state"] == "INSUFFICIENT_DATA"
    assert st1["construct_statistics"]["PU"]["sd"] is None
    assert st1["reliability_cronbach_alpha"]["PU"]["state"] == "INSUFFICIENT_DATA"

    # Zero variance (5 identical respondents)
    for _ in range(4):
        sdi = _start_and_consent(client)
        client.post("/api/v7_7/submit", json={"session_id": sdi["session_id"], "resume_token": sdi["resume_token"], "questionnaire_answers": _all_answers(4)})
    st5 = compute_study_statistics(study_mode="TEST", db_path=db_file)
    assert st5["reliability_cronbach_alpha"]["PU"]["state"] == "INSUFFICIENT_DATA"
    assert "Zero total construct variance" in st5["reliability_cronbach_alpha"]["PU"]["reason"]

    # Mixed questionnaire versions flagged
    with get_connection(db_file) as conn:
        conn.execute("UPDATE evaluation_sessions SET questionnaire_version = 'V7.7.0-DRAFT-ADAPTED' WHERE session_id = ?", (sd1["session_id"],))
    st_mix = compute_study_statistics(study_mode="TEST", db_path=db_file)
    assert st_mix["mixed_questionnaire_versions"] is True


def test_25_26_27_exports_excel_14_sheets_pdf_title_page_csv_and_spss(env_client):
    client, _ = env_client
    sd = _start_and_consent(client)
    client.post(
        "/api/v7_7/submit",
        json={
            "session_id": sd["session_id"],
            "resume_token": sd["resume_token"],
            "questionnaire_answers": _all_answers(4, na_codes=("TT4",)),
            "open_feedback": {"FB1": "=SUM(A1:A5) ភាសាខ្មែរច្បាស់លាស់ email a@b.kh"},
        },
    )
    # 14-sheet Excel
    r_x = client.get("/api/v7_7/admin/export/xlsx?mode=TEST", headers=HDR)
    assert r_x.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(r_x.content))
    assert tuple(wb.sheetnames) == EXCEL_14_SHEETS
    assert wb["Data_Dictionary"].max_row >= 45
    assert wb["Overview"].auto_filter.ref is not None

    # PDF with title page & page numbers (both empty REAL and populated TEST)
    r_pdf_real = client.get("/api/v7_7/admin/export/pdf?mode=REAL", headers=HDR)
    assert r_pdf_real.status_code == 200 and r_pdf_real.content[:4] == b"%PDF"
    r_pdf_test = client.get("/api/v7_7/admin/export/pdf?mode=TEST", headers=HDR)
    assert r_pdf_test.status_code == 200 and r_pdf_test.content[:4] == b"%PDF" and len(r_pdf_test.content) > 10000

    # CSV & SPSS
    r_csv = client.get("/api/v7_7/admin/export/csv?mode=TEST", headers=HDR)
    assert r_csv.status_code == 200 and "'=SUM(A1:A5)" in r_csv.content.decode("utf-8-sig")
    r_spss = client.get("/api/v7_7/admin/export/spss?mode=TEST", headers=HDR)
    assert r_spss.status_code == 200
    with zipfile.ZipFile(io.BytesIO(r_spss.content)) as zf:
        sps = zf.read("smartrobor_v77_import.sps").decode("utf-8")
        assert "VARIABLE LEVEL" in sps and "MISSING VALUES" in sps


def test_28_khmer_docs_review_matrix_and_pilot_package():
    base = ROOT / "docs" / "thesis" / "human_evaluation"
    assert (base / "PILOT_RESEARCHER_CHECKLIST.md").exists()
    assert (base / "SESSION_RECOVERY_GUIDE.md").exists()
    assert (base / "RESEARCHER_CONFIGURATION_GUIDE.md").exists()
    wb = openpyxl.load_workbook(base / "QUESTIONNAIRE_REVIEW_MATRIX.xlsx")
    assert wb.active.max_row == 38  # 1 header + 37 questions
    d = docx.Document(base / "PILOT_OBSERVATION_FORM.docx")
    assert len(d.paragraphs) >= 6


def test_29_historical_api_backward_compatibility():
    bak = json.loads((ROOT / "backups/pre-v7_7_1/backup_manifest.json").read_text(encoding="utf-8"))
    orig_244 = set(bak["openapi_paths"])
    cur = set(app.openapi()["paths"].keys())
    assert len(orig_244) == 244
    assert orig_244.issubset(cur)
    assert len(cur) == 247  # 221 historical + 23 V7.7.0 + 3 new V7.7.1 path keys (4 ops: GET/PUT config, GET participants, POST feedback code)
    assert PROFITABILITY_PREDICTION_ENABLED is False
    assert VERSION == "7.7.2"


def test_30_default_database_integrity_and_zero_real_records():
    info = init_database(DEFAULT_DB_PATH)
    assert info["required_tables_present"] is True and info["table_count"] == len(REQUIRED_TABLES) == 17
    study = get_active_study(DEFAULT_DB_PATH)
    assert study["active_mode"] == "TEST"
    counts = get_mode_counts(DEFAULT_DB_PATH)
    assert counts["REAL"]["total_participants"] == 0
    assert counts["REAL"]["submitted"] == 0
