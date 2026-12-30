"""Research Data Export Service for SmartRobor AI V7.7.1.

Exports pseudonymous evaluation datasets strictly separated by study_mode ('REAL', 'PILOT', 'TEST'):
  1. CSV (wide participant-level analysis table, formula-injection protected, PII scrubbed)
  2. Excel (.xlsx, 14 worksheets including Data_Dictionary, AutoFilters, frozen headers, Khmer Unicode)
  3. JSON (complete pseudonymous records + statistical summary + researcher metadata)
  4. SPSS bundle (.zip containing numeric CSV with -99 missing codes, variable dictionary CSV, and .sps syntax with measurement levels)
  5. A4 Bilingual PDF Summary Report (dedicated title page, methodology, data collection period, embedded charts ONLY when genuine data exists, interpretation notes, limitations, HarfBuzz Khmer rendering, and page numbers)

Zero withdrawal codes, zero resume tokens, and zero personal identifiers are ever exported.
"""

from __future__ import annotations

import base64
import csv
import hashlib
import html
import io
import json
import tempfile
import uuid
import zipfile
from functools import lru_cache
from pathlib import Path
from typing import Any

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from src.directory import ROOT
from src.v7_7 import QUESTIONNAIRE_VERSION, VERSION
from src.v7_7.charts_service import generate_evaluation_charts
from src.v7_7.database import (
    get_active_study,
    get_connection,
    init_database,
    log_audit,
    utc_now,
)
from src.v7_7.privacy import sanitize_spreadsheet_cell, scrub_pii_for_export
from src.v7_7.questionnaire import (
    OPEN_FEEDBACK_QUESTIONS,
    QUESTIONNAIRE_SECTIONS,
    build_variable_dictionary,
    get_all_likert_items,
)
from src.v7_7.statistics_service import compute_study_statistics

EXCEL_14_SHEETS: tuple[str, ...] = (
    "Overview",
    "Participants",
    "Consent_Log",
    "Scenarios_Tasks",
    "Questionnaire_Raw",
    "Questionnaire_Derived",
    "Construct_Summary",
    "Reliability_Alpha",
    "Recommendation_Judgments",
    "Expert_IR_Evaluation",
    "Financial_Judgments",
    "Khmer_Language_Review",
    "Qualitative_Feedback",
    "Data_Dictionary",
)
# Backward-compatible constant alias for existing test imports
EXCEL_13_SHEETS = EXCEL_14_SHEETS


def _record_export_audit(
    *,
    study_mode: str,
    export_format: str,
    row_count: int,
    payload_bytes: bytes,
    actor_label: str = "researcher",
    db_path: Path | str | None = None,
) -> str:
    study = get_active_study(db_path)
    export_id = f"EXP-{uuid.uuid4().hex[:10].upper()}"
    sha = hashlib.sha256(payload_bytes).hexdigest()
    now = utc_now()
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO evaluation_exports (
                export_id, study_id, study_mode, export_format, row_count,
                file_sha256, actor_label, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (export_id, study["study_id"], study_mode, export_format, int(row_count), sha, actor_label, now),
        )
        log_audit(
            conn,
            study_id=study["study_id"],
            action="EXPORT_GENERATED",
            actor_label=actor_label,
            details={"export_id": export_id, "study_mode": study_mode, "format": export_format, "rows": row_count},
        )
    return export_id


def _load_export_tables(study_mode: str, db_path: Path | str | None = None) -> dict[str, list[dict[str, Any]]]:
    init_database(db_path)
    with get_connection(db_path) as conn:
        participants = [
            dict(r)
            for r in conn.execute(
                """
                SELECT p.participant_id, p.study_id, p.study_mode, p.participant_group,
                       p.age_group, p.province_group, p.education_level,
                       p.business_experience, p.ai_familiarity, p.preferred_language,
                       p.status, p.created_at, s.session_id, s.device_class,
                       s.questionnaire_version, s.started_at, s.submitted_at
                FROM evaluation_participants p
                LEFT JOIN evaluation_sessions s ON s.participant_id = p.participant_id
                WHERE p.study_mode = ? AND p.status != 'WITHDRAWN'
                ORDER BY p.created_at ASC
                """,
                (study_mode,),
            ).fetchall()
        ]
        consents = [
            dict(r)
            for r in conn.execute(
                """
                SELECT c.participant_id, c.study_mode, c.decision, c.is_adult_18_plus,
                       c.understands_research_purpose, c.understands_voluntary_withdrawal,
                       c.understands_prototype_limitations, c.consent_conversation_logging,
                       c.consent_language, c.consent_version, c.recorded_at
                FROM evaluation_consents c
                JOIN evaluation_participants p ON p.participant_id = c.participant_id
                WHERE c.study_mode = ? AND p.status != 'WITHDRAWN'
                ORDER BY c.recorded_at ASC
                """,
                (study_mode,),
            ).fetchall()
        ]
        tasks = [
            dict(r)
            for r in conn.execute(
                """
                SELECT t.participant_id, t.session_id, t.study_mode, t.scenario_code,
                       t.started_at, t.completed_at, t.completion_time_sec, t.outcome,
                       t.error_count, t.assistance_requested, t.system_understood_input, t.comments
                FROM evaluation_task_attempts t
                JOIN evaluation_participants p ON p.participant_id = t.participant_id
                WHERE t.study_mode = ? AND p.status != 'WITHDRAWN'
                ORDER BY t.started_at ASC
                """,
                (study_mode,),
            ).fetchall()
        ]
        q_resps = [
            dict(r)
            for r in conn.execute(
                """
                SELECT q.participant_id, q.session_id, q.study_mode, q.questionnaire_version,
                       q.item_code, q.numeric_value AS response_value, q.is_na, q.response_status,
                       q.raw_code, q.recorded_at
                FROM questionnaire_responses q
                JOIN evaluation_participants p ON p.participant_id = q.participant_id
                WHERE q.study_mode = ? AND p.status = 'SUBMITTED'
                ORDER BY q.participant_id, q.item_code
                """,
                (study_mode,),
            ).fetchall()
        ]
        rec_judgments = [
            dict(r)
            for r in conn.execute(
                """
                SELECT r.participant_id, r.session_id, r.study_mode, r.judgment_kind,
                       r.scenario_code, r.business_id, r.business_name, r.pool_seed,
                       r.ai_rank, r.is_in_ai_top5, r.relevance_score, r.budget_fit_rating,
                       r.cambodia_realism_rating, r.explanation_clarity_rating,
                       r.capital_feasibility_ok, r.unrealistic_flag, r.response_status,
                       r.notes, r.recorded_at
                FROM recommendation_judgments r
                JOIN evaluation_participants p ON p.participant_id = r.participant_id
                WHERE r.study_mode = ? AND p.status != 'WITHDRAWN'
                ORDER BY r.recorded_at ASC
                """,
                (study_mode,),
            ).fetchall()
        ]
        fin_judgments = [
            dict(r)
            for r in conn.execute(
                """
                SELECT f.participant_id, f.session_id, f.study_mode, f.scenario_code,
                       f.budget_reserve_clarity, f.startup_cost_realism,
                       f.risk_warning_clarity, f.simulated_disclaimer_noticed,
                       f.simulated_disclaimer_choice, f.notes, f.recorded_at
                FROM financial_judgments f
                JOIN evaluation_participants p ON p.participant_id = f.participant_id
                WHERE f.study_mode = ? AND p.status != 'WITHDRAWN'
                ORDER BY f.recorded_at ASC
                """,
                (study_mode,),
            ).fetchall()
        ]
        conv_judgments = [
            dict(r)
            for r in conn.execute(
                """
                SELECT c.participant_id, c.session_id, c.study_mode, c.judgment_kind,
                       c.scenario_code, c.sample_reference, c.khmer_naturalness,
                       c.khmer_clarity, c.khmer_grammar, c.khmer_vocabulary,
                       c.intent_understanding, c.memory_consistency, c.response_speed_satisfaction,
                       c.criteria_scores_json, c.issue_flags_json, c.notes, c.recorded_at
                FROM conversation_judgments c
                JOIN evaluation_participants p ON p.participant_id = c.participant_id
                WHERE c.study_mode = ? AND p.status != 'WITHDRAWN'
                ORDER BY c.recorded_at ASC
                """,
                (study_mode,),
            ).fetchall()
        ]
        feedback = [
            dict(r)
            for r in conn.execute(
                """
                SELECT f.participant_id, f.session_id, f.study_mode, f.question_code,
                       f.response_text, f.researcher_code_tag, f.pii_warning_flags_json, f.recorded_at
                FROM participant_feedback f
                JOIN evaluation_participants p ON p.participant_id = f.participant_id
                WHERE f.study_mode = ? AND p.status != 'WITHDRAWN'
                ORDER BY f.recorded_at ASC
                """,
                (study_mode,),
            ).fetchall()
        ]

    for t in tasks:
        t["comments"] = scrub_pii_for_export(t.get("comments"))
    for r in rec_judgments:
        r["notes"] = scrub_pii_for_export(r.get("notes"))
    for f in fin_judgments:
        f["notes"] = scrub_pii_for_export(f.get("notes"))
    for c in conv_judgments:
        c["notes"] = scrub_pii_for_export(c.get("notes"))
    for fb in feedback:
        fb["response_text"] = scrub_pii_for_export(fb.get("response_text"))

    return {
        "participants": participants,
        "consents": consents,
        "tasks": tasks,
        "q_resps": q_resps,
        "rec_judgments": rec_judgments,
        "fin_judgments": fin_judgments,
        "conv_judgments": conv_judgments,
        "feedback": feedback,
    }


def _build_wide_participant_rows(
    tables: dict[str, list[dict[str, Any]]],
    *,
    numeric_missing_code: str | int = "",
) -> tuple[list[str], list[dict[str, Any]]]:
    likert_codes = [q["item_code"] for q in get_all_likert_items()]
    construct_codes = [s["construct_code"] for s in QUESTIONNAIRE_SECTIONS]
    fb_codes = [f["code"] for f in OPEN_FEEDBACK_QUESTIONS]

    headers = (
        [
            "participant_id",
            "study_mode",
            "questionnaire_version",
            "status",
            "participant_group",
            "age_group",
            "province_group",
            "education_level",
            "business_experience",
            "ai_familiarity",
            "preferred_language",
            "tasks_completed",
            "avg_task_time_sec",
        ]
        + likert_codes
        + [f"MEAN_{c}" for c in construct_codes]
        + fb_codes
    )

    q_by_p: dict[str, dict[str, tuple[int | None, str]]] = {}
    for qr in tables["q_resps"]:
        st = qr.get("response_status") or ("ANSWERED" if qr.get("response_value") is not None else ("NOT_APPLICABLE" if int(qr.get("is_na") or 0) == 1 else "UNANSWERED"))
        val = qr.get("response_value") if st == "ANSWERED" else None
        q_by_p.setdefault(qr["participant_id"], {})[qr["item_code"]] = (val, st)

    t_by_p: dict[str, list[dict[str, Any]]] = {}
    for t in tables["tasks"]:
        t_by_p.setdefault(t["participant_id"], []).append(t)

    fb_by_p: dict[str, dict[str, str]] = {}
    for fb in tables["feedback"]:
        fb_by_p.setdefault(fb["participant_id"], {})[fb["question_code"]] = fb["response_text"]

    rows: list[dict[str, Any]] = []
    for p in tables["participants"]:
        if p["status"] != "SUBMITTED":
            continue
        pid = p["participant_id"]
        ptasks = t_by_p.get(pid, [])
        done_t = [t for t in ptasks if t["outcome"] in ("completed", "completed_with_difficulty")]
        times = [float(t["completion_time_sec"]) for t in ptasks if t["completion_time_sec"] is not None]
        avg_t = round(sum(times) / len(times), 2) if times else numeric_missing_code

        row: dict[str, Any] = {
            "participant_id": pid,
            "study_mode": p["study_mode"],
            "questionnaire_version": p.get("questionnaire_version") or QUESTIONNAIRE_VERSION,
            "status": p["status"],
            "participant_group": p["participant_group"],
            "age_group": p["age_group"],
            "province_group": p["province_group"],
            "education_level": p["education_level"],
            "business_experience": p["business_experience"],
            "ai_familiarity": p["ai_familiarity"],
            "preferred_language": p["preferred_language"],
            "tasks_completed": len(done_t),
            "avg_task_time_sec": avg_t,
        }
        pmap = q_by_p.get(pid, {})
        for ic in likert_codes:
            val, st = pmap.get(ic, (None, "UNANSWERED"))
            if val is not None:
                row[ic] = val
            elif numeric_missing_code == -99:
                # Documented SPSS missing-value codes: -98=NOT_APPLICABLE, -97=NOT_PRESENTED, -99=UNANSWERED/SKIPPED
                row[ic] = -98 if st == "NOT_APPLICABLE" else (-97 if st == "NOT_PRESENTED" else -99)
            else:
                row[ic] = "NA" if st == "NOT_APPLICABLE" else ""
        for sec in QUESTIONNAIRE_SECTIONS:
            cc = sec["construct_code"]
            q_list = [q["item_code"] for q in sec["questions"]]
            min_req = max(2, (len(q_list) + 1) // 2)
            nums = [pmap.get(ic, (None, "UNANSWERED"))[0] for ic in q_list]
            valid_nums = [v for v in nums if v is not None]
            row[f"MEAN_{cc}"] = round(sum(valid_nums) / len(valid_nums), 4) if len(valid_nums) >= min_req else numeric_missing_code
        pfb = fb_by_p.get(pid, {})
        for fc in fb_codes:
            row[fc] = pfb.get(fc, "")
        rows.append(row)
    return headers, rows


def export_csv(
    *,
    study_mode: str = "REAL",
    actor_label: str = "researcher",
    db_path: Path | str | None = None,
) -> tuple[bytes, str]:
    tables = _load_export_tables(study_mode, db_path)
    headers, rows = _build_wide_participant_rows(tables, numeric_missing_code="")
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=headers)
    writer.writeheader()
    for r in rows:
        writer.writerow({k: sanitize_spreadsheet_cell(v) for k, v in r.items()})
    data = buf.getvalue().encode("utf-8-sig")
    export_id = _record_export_audit(
        study_mode=study_mode,
        export_format="csv",
        row_count=len(rows),
        payload_bytes=data,
        actor_label=actor_label,
        db_path=db_path,
    )
    return data, f"smartrobor_v772_{study_mode.lower()}_{export_id}.csv"


def export_json_bundle(
    *,
    study_mode: str = "REAL",
    actor_label: str = "researcher",
    db_path: Path | str | None = None,
) -> tuple[bytes, str]:
    study = get_active_study(db_path)
    tables = _load_export_tables(study_mode, db_path)
    stats = compute_study_statistics(study_mode=study_mode, suppress_small_demographics=False, db_path=db_path)
    payload = {
        "export_version": VERSION,
        "questionnaire_version": QUESTIONNAIRE_VERSION,
        "exported_at": utc_now(),
        "study_mode": study_mode,
        "study_metadata": study["researcher_metadata"],
        "privacy_notice": "Pseudonymous P-* IDs only. No names, emails, phone numbers, withdrawal codes, or resume tokens are included.",
        "statistics": stats,
        "tables": tables,
    }
    data = json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
    export_id = _record_export_audit(
        study_mode=study_mode,
        export_format="json",
        row_count=len(tables["participants"]),
        payload_bytes=data,
        actor_label=actor_label,
        db_path=db_path,
    )
    return data, f"smartrobor_v772_{study_mode.lower()}_{export_id}.json"


def export_excel_workbook(
    *,
    study_mode: str = "REAL",
    actor_label: str = "researcher",
    db_path: Path | str | None = None,
) -> tuple[bytes, str]:
    """Generate the thesis-ready 14-sheet Excel (.xlsx) workbook with AutoFilters, frozen panes, Khmer Unicode & Data Dictionary."""
    study = get_active_study(db_path)
    meta = study["researcher_metadata"]
    tables = _load_export_tables(study_mode, db_path)
    stats = compute_study_statistics(study_mode=study_mode, suppress_small_demographics=False, db_path=db_path)
    wide_headers, wide_rows = _build_wide_participant_rows(tables, numeric_missing_code="")

    wb = openpyxl.Workbook()
    wb.remove(wb.active)

    hdr_fill = PatternFill(start_color="0F766E", end_color="0F766E", fill_type="solid")
    hdr_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    body_font = Font(name="Calibri", size=10, color="111827")

    def _add_sheet(title: str, cols: list[str], data_rows: list[list[Any]]):
        ws = wb.create_sheet(title=title)
        ws.freeze_panes = "A2"
        ws.append([sanitize_spreadsheet_cell(c) for c in cols])
        for cell in ws[1]:
            cell.fill = hdr_fill
            cell.font = hdr_font
            cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        for row in data_rows:
            ws.append([sanitize_spreadsheet_cell(v) for v in row])
        for r_idx in range(2, ws.max_row + 1):
            for cell in ws[r_idx]:
                cell.font = body_font
                cell.alignment = Alignment(vertical="top", wrap_text=True)
        if cols:
            last_col = get_column_letter(len(cols))
            ws.auto_filter.ref = f"A1:{last_col}{max(1, ws.max_row)}"
        for c_idx, col_name in enumerate(cols, start=1):
            col_ltr = get_column_letter(c_idx)
            max_len = max([len(str(col_name))] + [len(str(r[c_idx - 1])) for r in data_rows[:200]]) if data_rows else len(str(col_name))
            ws.column_dimensions[col_ltr].width = min(48, max(12, max_len + 3))

    # 1. Overview
    _add_sheet(
        "Overview",
        ["Field", "Value"],
        [
            ["Engine Version", VERSION],
            ["Study Code", study["study_id"]],
            ["Research Title (EN)", meta.get("study_title_en", "")],
            ["Research Title (KM)", meta.get("study_title_km", "")],
            ["University", meta.get("university_name", "")],
            ["Researcher", meta.get("researcher_name", "")],
            ["Academic Program", meta.get("academic_program", "")],
            ["Supervisor", meta.get("supervisor_name", "") or "PENDING_CONFIRMATION"],
            ["Approval Status", meta.get("ethics_review_status", "PENDING_SUPERVISOR_REVIEW")],
            ["Questionnaire Version", QUESTIONNAIRE_VERSION],
            ["Analyzed Evaluation Mode", study_mode],
            ["Statistical State", stats["statistical_state"]],
            ["Status Message", stats["message"]],
            ["Valid Submitted Participants", stats["valid_submitted_participants"]],
            ["Average Completion Duration (sec)", stats.get("average_completion_duration_sec") or "N/A"],
            ["Preliminary Recruitment Target", stats["recruitment_progress"]["total_target"]],
            ["Recruitment Completion %", stats["recruitment_progress"]["completion_pct"]],
            ["Exported At (UTC)", utc_now()],
            ["Privacy Guarantee", "Pseudonymous P-* IDs only; withdrawal codes & resume tokens excluded; free-text PII scrubbed; formula-injection escaped."],
        ],
    )

    # 2. Participants
    p_cols = [
        "participant_id", "study_mode", "questionnaire_version", "status", "participant_group", "age_group",
        "province_group", "education_level", "business_experience", "ai_familiarity",
        "preferred_language", "device_class", "started_at", "submitted_at",
    ]
    _add_sheet("Participants", p_cols, [[r.get(c) for c in p_cols] for r in tables["participants"]])

    # 3. Consent_Log
    c_cols = [
        "participant_id", "study_mode", "decision", "is_adult_18_plus",
        "understands_research_purpose", "understands_voluntary_withdrawal",
        "understands_prototype_limitations", "consent_conversation_logging",
        "consent_language", "consent_version", "recorded_at",
    ]
    _add_sheet("Consent_Log", c_cols, [[r.get(c) for c in c_cols] for r in tables["consents"]])

    # 4. Scenarios_Tasks
    t_cols = [
        "participant_id", "study_mode", "scenario_code", "outcome", "completion_time_sec",
        "error_count", "assistance_requested", "system_understood_input", "comments",
        "started_at", "completed_at",
    ]
    _add_sheet("Scenarios_Tasks", t_cols, [[r.get(c) for c in t_cols] for r in tables["tasks"]])

    # 5. Questionnaire_Raw (preserves exact response_value + response_status!)
    qr_cols = ["participant_id", "study_mode", "questionnaire_version", "item_code", "response_value", "response_status", "is_na", "raw_code", "recorded_at"]
    _add_sheet("Questionnaire_Raw", qr_cols, [[r.get(c) for c in qr_cols] for r in tables["q_resps"]])

    # 6. Questionnaire_Derived
    _add_sheet("Questionnaire_Derived", wide_headers, [[r.get(c) for c in wide_headers] for r in wide_rows])

    # 7. Construct_Summary
    cs_cols = ["construct_code", "section_code", "title_en", "state", "n", "missing_or_all_na_participants", "mean", "median", "sd", "q1", "q3", "iqr", "ci_95_low", "ci_95_high", "ci_method"]
    cs_rows = [[cc] + [info.get(k) for k in cs_cols[1:]] for cc, info in (stats.get("construct_statistics") or {}).items()]
    _add_sheet("Construct_Summary", cs_cols, cs_rows)

    # 8. Reliability_Alpha
    ra_cols = ["construct_code", "state", "status", "n_complete", "k_items", "alpha", "ci_95_low", "ci_95_high", "reason"]
    ra_rows = [
        [cc, info.get("state"), info.get("status"), info.get("n_complete"), info.get("k_items"), info.get("alpha"), info.get("ci_95_low"), info.get("ci_95_high"), info.get("reason", "")]
        for cc, info in (stats.get("reliability_cronbach_alpha") or {}).items()
    ]
    _add_sheet("Reliability_Alpha", ra_cols, ra_rows)

    # 9. Recommendation_Judgments
    rj_p = [r for r in tables["rec_judgments"] if r["judgment_kind"] == "participant"]
    rj_cols = ["participant_id", "scenario_code", "business_id", "business_name", "relevance_score", "budget_fit_rating", "cambodia_realism_rating", "explanation_clarity_rating", "unrealistic_flag", "notes", "recorded_at"]
    _add_sheet("Recommendation_Judgments", rj_cols, [[r.get(c) for c in rj_cols] for r in rj_p])

    # 10. Expert_IR_Evaluation
    rj_e = [r for r in tables["rec_judgments"] if r["judgment_kind"] == "expert_blind"]
    ex_cols = ["participant_id", "scenario_code", "pool_seed", "business_id", "business_name", "ai_rank", "is_in_ai_top5", "relevance_score", "response_status", "cambodia_realism_rating", "capital_feasibility_ok", "notes", "recorded_at"]
    _add_sheet("Expert_IR_Evaluation", ex_cols, [[r.get(c) for c in ex_cols] for r in rj_e])

    # 11. Financial_Judgments
    fj_cols = ["participant_id", "scenario_code", "budget_reserve_clarity", "startup_cost_realism", "risk_warning_clarity", "simulated_disclaimer_choice", "simulated_disclaimer_noticed", "notes", "recorded_at"]
    _add_sheet("Financial_Judgments", fj_cols, [[r.get(c) for c in fj_cols] for r in tables["fin_judgments"]])

    # 12. Khmer_Language_Review
    kr_rows = [r for r in tables["conv_judgments"] if r["judgment_kind"] == "khmer_review"]
    kr_cols = ["participant_id", "scenario_code", "sample_reference", "khmer_naturalness", "criteria_scores_json", "issue_flags_json", "notes", "recorded_at"]
    _add_sheet("Khmer_Language_Review", kr_cols, [[r.get(c) for c in kr_cols] for r in kr_rows])

    # 13. Qualitative_Feedback
    fb_cols = ["participant_id", "study_mode", "question_code", "response_text", "researcher_code_tag", "pii_warning_flags_json", "recorded_at"]
    _add_sheet("Qualitative_Feedback", fb_cols, [[r.get(c) for c in fb_cols] for r in tables["feedback"]])

    # 14. Data_Dictionary
    vd_cols = ["variable", "type", "measure", "section", "label_en", "label_km", "values", "missing"]
    vd_rows = [[r.get(c) for c in vd_cols] for r in build_variable_dictionary()]
    _add_sheet("Data_Dictionary", vd_cols, vd_rows)

    out = io.BytesIO()
    wb.save(out)
    data = out.getvalue()
    export_id = _record_export_audit(
        study_mode=study_mode,
        export_format="xlsx",
        row_count=len(wide_rows),
        payload_bytes=data,
        actor_label=actor_label,
        db_path=db_path,
    )
    return data, f"smartrobor_v772_{study_mode.lower()}_{export_id}.xlsx"


def export_spss_bundle(
    *,
    study_mode: str = "REAL",
    actor_label: str = "researcher",
    db_path: Path | str | None = None,
) -> tuple[bytes, str]:
    """Export SPSS-compatible ZIP bundle (numeric CSV with -99 missing codes, variable dictionary CSV, .sps syntax with measurement levels)."""
    tables = _load_export_tables(study_mode, db_path)
    headers, rows = _build_wide_participant_rows(tables, numeric_missing_code=-99)

    data_buf = io.StringIO()
    w = csv.DictWriter(data_buf, fieldnames=headers)
    w.writeheader()
    for r in rows:
        w.writerow({k: sanitize_spreadsheet_cell(v) for k, v in r.items()})

    dict_rows = build_variable_dictionary()
    dict_buf = io.StringIO()
    dw = csv.DictWriter(
        dict_buf,
        fieldnames=["variable", "type", "measure", "section", "label_en", "label_km", "values", "missing"],
    )
    dw.writeheader()
    for dr in dict_rows:
        dw.writerow(dr)

    likert_codes = [q["item_code"] for q in get_all_likert_items()]
    mean_codes = [f"MEAN_{s['construct_code']}" for s in QUESTIONNAIRE_SECTIONS]
    sps_lines = [
        f"* SmartRobor AI {VERSION} SPSS Variable, Value Labels, Missing Values & Measurement Levels ({study_mode} mode).",
        f"* Questionnaire Version: {QUESTIONNAIRE_VERSION}",
        "* Import smartrobor_v77_spss_data.csv via GET DATA /TYPE=TXT, then execute:",
        "VARIABLE LABELS",
    ]
    for q in get_all_likert_items():
        lbl = q["text_en"].replace("'", "''")
        sps_lines.append(f"  {q['item_code']} '{lbl}'")
    sps_lines.append(".")
    sps_lines.append(f"VALUE LABELS {' '.join(likert_codes)}")
    sps_lines.append("  1 'Strongly Disagree' 2 'Disagree' 3 'Neutral' 4 'Agree' 5 'Strongly Agree' -98 'Not Applicable' -99 'Unanswered / Skipped' -97 'Not Presented'.")
    sps_lines.append(f"MISSING VALUES {' '.join(likert_codes)} (-99 THRU -97).")
    sps_lines.append(f"MISSING VALUES {' '.join(mean_codes)} (-99).")
    sps_lines.append(f"VARIABLE LEVEL {' '.join(likert_codes)} (ORDINAL).")
    sps_lines.append(f"VARIABLE LEVEL {' '.join(mean_codes)} tasks_completed avg_task_time_sec (SCALE).")
    for sec in QUESTIONNAIRE_SECTIONS:
        cc = sec["construct_code"]
        items_str = " ".join(q["item_code"] for q in sec["questions"])
        sps_lines.append(f"RELIABILITY /VARIABLES={items_str} /SCALE('{cc}') ALL /MODEL=ALPHA /SUMMARY=TOTAL.")

    zbuf = io.BytesIO()
    # Also include long-form status-preserving response CSV in SPSS ZIP for complete auditability
    long_buf = io.StringIO()
    lw = csv.DictWriter(long_buf, fieldnames=["participant_id", "questionnaire_version", "item_code", "response_value", "response_status"])
    lw.writeheader()
    for qr in tables["q_resps"]:
        lw.writerow({
            "participant_id": qr["participant_id"],
            "questionnaire_version": qr.get("questionnaire_version") or QUESTIONNAIRE_VERSION,
            "item_code": qr["item_code"],
            "response_value": "" if qr.get("response_value") is None else qr["response_value"],
            "response_status": qr.get("response_status") or "UNANSWERED",
        })
    with zipfile.ZipFile(zbuf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("smartrobor_v77_spss_data.csv", data_buf.getvalue().encode("utf-8-sig"))
        zf.writestr("smartrobor_v77_responses_long_status.csv", long_buf.getvalue().encode("utf-8-sig"))
        zf.writestr("smartrobor_v77_variable_dictionary.csv", dict_buf.getvalue().encode("utf-8-sig"))
        zf.writestr("smartrobor_v77_import.sps", "\n".join(sps_lines).encode("utf-8"))

    data = zbuf.getvalue()
    export_id = _record_export_audit(
        study_mode=study_mode,
        export_format="spss_zip",
        row_count=len(rows),
        payload_bytes=data,
        actor_label=actor_label,
        db_path=db_path,
    )
    return data, f"smartrobor_v772_{study_mode.lower()}_spss_{export_id}.zip"


@lru_cache(1)
def _pdf_font_css() -> str:
    parts = []
    for fam, fname in [("InterLocal", "inter.woff2"), ("KhmerLocal", "khmer.woff2")]:
        fp = ROOT / "web" / "assets" / fname
        if fp.exists():
            b64 = base64.b64encode(fp.read_bytes()).decode("ascii")
            parts.append(
                f"@font-face{{font-family:'{fam}';src:url(data:font/woff2;base64,{b64}) format('woff2');font-weight:100 900;font-display:block;}}"
            )
    return "\n".join(parts)


def export_pdf_summary(
    *,
    study_mode: str = "REAL",
    actor_label: str = "researcher",
    db_path: Path | str | None = None,
) -> tuple[bytes, str]:
    """Generate a publication-grade bilingual A4 PDF report with Title Page, Methodology, Charts (only when data exists), Limitations, and Page Numbers."""
    stats = compute_study_statistics(study_mode=study_mode, suppress_small_demographics=True, db_path=db_path)
    study = get_active_study(db_path)
    meta = study["researcher_metadata"]
    esc = lambda x: html.escape("" if x is None else str(x))

    # Embed construct chart ONLY when genuine submitted data exists in this mode (never fabricate!)
    chart_html = ""
    if stats["status"] == "DATA_AVAILABLE" and stats["valid_submitted_participants"] >= 1:
        with tempfile.TemporaryDirectory(prefix="sr_pdf_chart_") as tmpd:
            ch = generate_evaluation_charts(study_mode=study_mode, output_dir=tmpd, db_path=db_path)
            png_path = (ch.get("charts") or {}).get("construct_means_ci", {}).get("png")
            if png_path and Path(png_path).exists():
                b64 = base64.b64encode(Path(png_path).read_bytes()).decode("ascii")
                chart_html = (
                    f'<h2>Construct Summary Figure</h2>'
                    f'<div style="text-align:center;margin:10px 0;"><img src="data:image/png;base64,{b64}" style="max-width:96%;border:1px solid #cbd5e1;border-radius:6px;"/></div>'
                )

    construct_rows_html = ""
    if stats["status"] == "DATA_AVAILABLE":
        for cc, info in (stats.get("construct_statistics") or {}).items():
            rel = (stats.get("reliability_cronbach_alpha") or {}).get(cc, {})
            construct_rows_html += (
                f"<tr><td><strong>{esc(cc)}</strong></td>"
                f"<td>{esc(info.get('title_en'))}<br><span class='km'>{esc(info.get('title_km'))}</span></td>"
                f"<td class='num'>{esc(info.get('n'))}</td>"
                f"<td class='num'>{esc(info.get('mean'))}</td>"
                f"<td class='num'>{esc(info.get('median'))}</td>"
                f"<td class='num'>{esc(info.get('sd'))}</td>"
                f"<td class='num'>{esc(rel.get('alpha') if rel.get('alpha') is not None else rel.get('state'))}</td></tr>"
            )
    else:
        construct_rows_html = (
            "<tr><td colspan='7' style='text-align:center;padding:18px;color:#475569;'>"
            "<strong>Human evaluation has not started.</strong> / "
            "<span class='km'>ការវាយតម្លៃដោយអ្នកចូលរួមជាក់ស្តែងមិនទាន់បានចាប់ផ្តើមនៅឡើយទេ។</span></td></tr>"
        )

    period = stats.get("data_collection_period") or {}
    period_str = (
        f"{period.get('first_submission_utc')} to {period.get('last_submission_utc')}"
        if period.get("first_submission_utc")
        else "Not started (no submissions in this mode)"
    )

    html_doc = f"""<!doctype html>
<html lang="km">
<head>
<meta charset="utf-8">
<style>
{_pdf_font_css()}
@page {{ size: A4; margin: 18mm 14mm 20mm 14mm; }}
body {{ font-family: 'InterLocal', 'KhmerLocal', sans-serif; color: #0f172a; font-size: 10.2pt; line-height: 1.55; margin: 0; }}
.km {{ font-family: 'KhmerLocal', 'InterLocal', sans-serif; }}
.title-page {{ page-break-after: always; padding-top: 24mm; text-align: left; }}
.title-badge {{ display: inline-block; background: #0f766e; color: #fff; padding: 5px 12px; border-radius: 999px; font-size: 9pt; font-weight: 700; margin-bottom: 14px; }}
.title-page h1 {{ font-size: 20pt; color: #0f172a; margin: 0 0 8px 0; line-height: 1.25; }}
.title-page .km-title {{ font-size: 14pt; color: #0f766e; margin: 0 0 22px 0; }}
.meta-table {{ width: 100%; border-collapse: collapse; margin-top: 14px; font-size: 9.5pt; }}
.meta-table td {{ border: 1px solid #cbd5e1; padding: 7px 10px; }}
.meta-table td:first-child {{ width: 34%; background: #f1f5f9; font-weight: 700; color: #334155; }}
.kpi-grid {{ display: flex; gap: 10px; margin: 12px 0 16px 0; }}
.kpi {{ flex: 1; border: 1px solid #cbd5e1; border-radius: 6px; padding: 10px; background: #f8fafc; }}
.kpi .lbl {{ font-size: 8pt; color: #475569; text-transform: uppercase; }}
.kpi .val {{ font-size: 14pt; font-weight: 700; color: #0f766e; margin-top: 2px; }}
h2 {{ font-size: 12pt; color: #0f172a; border-bottom: 1.5px solid #0f766e; padding-bottom: 4px; margin-top: 16px; break-after: avoid; }}
table.results {{ width: 100%; border-collapse: collapse; margin-top: 8px; font-size: 8.8pt; }}
table.results th, table.results td {{ border: 1px solid #cbd5e1; padding: 6px 8px; text-align: left; vertical-align: top; }}
table.results th {{ background: #e2e8f0; font-weight: 700; }}
td.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
.notice {{ background: #fffbeb; border: 1px solid #f59e0b; border-radius: 6px; padding: 10px; font-size: 8.8pt; margin-top: 14px; }}
</style>
</head>
<body>
  <!-- TITLE PAGE -->
  <div class="title-page">
    <div class="title-badge">SmartRobor AI V{esc(VERSION)} · Mode: {esc(study_mode)}</div>
    <h1>{esc(meta.get('study_title_en') or study['title_en'])}</h1>
    <p class="km km-title">{esc(meta.get('study_title_km') or study['title_km'])}</p>
    <table class="meta-table">
      <tr><td>University</td><td>{esc(meta.get('university_name') or 'Pending confirmation')}</td></tr>
      <tr><td>Academic Program / Fields</td><td>{esc(meta.get('academic_program') or 'Pending confirmation')}</td></tr>
      <tr><td>Researcher</td><td>{esc(meta.get('researcher_name') or 'Pending confirmation')}</td></tr>
      <tr><td>Thesis Supervisor</td><td>{esc(meta.get('supervisor_name') or 'Pending supervisor confirmation')}</td></tr>
      <tr><td>Study Code &amp; Questionnaire Version</td><td>{esc(study['study_id'])} · {esc(QUESTIONNAIRE_VERSION)}</td></tr>
      <tr><td>Approval Status</td><td>{esc(meta.get('ethics_review_status') or 'PENDING_SUPERVISOR_REVIEW')}</td></tr>
      <tr><td>Evaluated Mode &amp; Valid N</td><td><strong>{esc(study_mode)}</strong> · N = {esc(stats['valid_submitted_participants'])}</td></tr>
      <tr><td>Data Collection Period (UTC)</td><td>{esc(period_str)}</td></tr>
      <tr><td>Report Generated (UTC)</td><td>{esc(utc_now())}</td></tr>
    </table>
    <div class="notice">
      <strong>Academic Integrity Notice:</strong> TEST and PILOT records are strictly isolated from REAL human evaluation data.
      Startup profitability prediction remains disabled. No fabricated charts or synthetic findings are included.
    </div>
  </div>

  <!-- PAGE 2+: METHODOLOGY & RESULTS -->
  <h2>1. Methodology Summary / <span class="km">សេចក្តីសង្ខេបវិធីសាស្ត្រស្រាវជ្រាវ</span></h2>
  <p>
    Consenting adult participants (18+) complete 3–4 standardized Cambodian business scenarios on the bilingual SmartRobor AI prototype
    and evaluate recommendation quality, financial clarity, Khmer language quality, trust, and usability on an adapted 8-construct, 31-item
    Likert (1–5 + Not Applicable) instrument plus 6 optional open-ended questions. Participation is pseudonymous (<code>P-*</code> IDs),
    raw chat recording is disabled by default unless separately consented, and participants may withdraw via a salted SHA-256 hashed withdrawal code.
  </p>

  <div class="kpi-grid">
    <div class="kpi"><div class="lbl">Analyzed Mode</div><div class="val">{esc(study_mode)}</div></div>
    <div class="kpi"><div class="lbl">Valid Submitted N</div><div class="val">{esc(stats['valid_submitted_participants'])}</div></div>
    <div class="kpi"><div class="lbl">Statistical State</div><div class="val" style="font-size:10.5pt">{esc(stats['statistical_state'])}</div></div>
    <div class="kpi"><div class="lbl">Preliminary Target</div><div class="val">{esc(stats['recruitment_progress']['total_target'])}</div></div>
  </div>

  <h2>2. Construct Descriptive &amp; Reliability Summary / <span class="km">លទ្ធផលតាមក្រុមសំណួរ</span></h2>
  <table class="results">
    <thead>
      <tr><th>Code</th><th>Construct</th><th>N</th><th>Mean</th><th>Median</th><th>SD</th><th>Cronbach's α</th></tr>
    </thead>
    <tbody>{construct_rows_html}</tbody>
  </table>

  {chart_html}

  <h2>3. Interpretation Notes &amp; Research Limitations</h2>
  <ul>
    <li><strong>5-State Missing-Response Policy:</strong> Only explicit 1–5 numerical answers (<code>ANSWERED</code>) enter means, medians, SDs, IQRs, 95% CIs, and Cronbach's alpha. <code>NOT_APPLICABLE</code>, <code>UNANSWERED</code>, <code>SKIPPED_BY_PARTICIPANT</code>, and <code>NOT_PRESENTED</code> are separated and never coerced to 0 or merged together.</li>
    <li><strong>Per-Construct Reliability:</strong> Cronbach's alpha is computed separately for each construct and marked <code>INSUFFICIENT_DATA</code> when complete N &lt; 5 or variance is zero.</li>
    <li><strong>Task Completion vs. Correctness:</strong> Task completion reflects participant progress on assigned scenarios, separate from deterministic financial/algorithmic accuracy.</li>
    <li><strong>Prototype Scope:</strong> Financial estimates use simulated Cambodian benchmarks; startup profitability ML prediction remains intentionally disabled.</li>
  </ul>
</body>
</html>"""

    footer_tpl = (
        "<div style='width:100%;font-size:8px;color:#64748b;padding:0 14mm;display:flex;justify-content:space-between;'>"
        f"<span>SmartRobor AI V{esc(VERSION)} — Mode: {esc(study_mode)}</span>"
        "<span>Page <span class='pageNumber'></span> of <span class='totalPages'></span></span>"
        "</div>"
    )

    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError(
            "Evaluation PDF export requires the optional 'playwright' package (install requirements.txt)."
        ) from exc

    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(channel="chrome", headless=True)
        except Exception:
            browser = p.chromium.launch(headless=True)
        try:
            page = browser.new_page()
            page.set_content(html_doc, wait_until="load")
            pdf_bytes = page.pdf(
                format="A4",
                print_background=True,
                display_header_footer=True,
                header_template="<div></div>",
                footer_template=footer_tpl,
                margin={"top": "18mm", "bottom": "20mm", "left": "14mm", "right": "14mm"},
            )
        finally:
            browser.close()

    export_id = _record_export_audit(
        study_mode=study_mode,
        export_format="pdf",
        row_count=stats["valid_submitted_participants"],
        payload_bytes=pdf_bytes,
        actor_label=actor_label,
        db_path=db_path,
    )
    return pdf_bytes, f"smartrobor_v772_{study_mode.lower()}_{export_id}.pdf"
