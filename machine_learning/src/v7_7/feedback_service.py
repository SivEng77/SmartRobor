"""Qualitative Open-Ended Feedback, PII Scrubbing & Optional Researcher Coding Service (V7.7.1)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.v7_7.database import (
    get_active_study,
    get_connection,
    init_database,
    log_audit,
    utc_now,
)
from src.v7_7.privacy import detect_pii_warnings, scrub_pii_for_export
from src.v7_7.questionnaire import OPEN_FEEDBACK_QUESTIONS

_VALID_FB_CODES = {q["code"] for q in OPEN_FEEDBACK_QUESTIONS}


def store_open_feedback(
    conn,
    *,
    session_id: str,
    participant_id: str,
    study_mode: str,
    open_feedback: dict[str, str],
) -> dict[str, Any]:
    now = utc_now()
    stored_count = 0
    pii_warnings_all: dict[str, list[str]] = {}
    for code, raw_text in (open_feedback or {}).items():
        if code not in _VALID_FB_CODES:
            continue
        text = str(raw_text or "").strip()
        if not text:
            continue
        warnings = detect_pii_warnings(text)
        if warnings:
            pii_warnings_all[code] = warnings
        conn.execute(
            """
            INSERT INTO participant_feedback (
                session_id, participant_id, study_mode, question_code,
                response_text, pii_warning_flags_json, recorded_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(session_id, question_code) DO UPDATE SET
                response_text = excluded.response_text,
                pii_warning_flags_json = excluded.pii_warning_flags_json,
                recorded_at = excluded.recorded_at
            """,
            (
                session_id,
                participant_id,
                study_mode,
                code,
                text[:2000],
                json.dumps(warnings),
                now,
            ),
        )
        stored_count += 1
    return {"stored_count": stored_count, "pii_warnings": pii_warnings_all}


def list_feedback_entries(
    *,
    study_mode: str = "REAL",
    scrub_pii: bool = True,
    question_code: str | None = None,
    search: str | None = None,
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    init_database(db_path)
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT f.feedback_id, f.participant_id, f.study_mode, f.question_code,
                   f.response_text, f.pii_warning_flags_json, f.researcher_code_tag,
                   f.recorded_at, p.participant_group, p.preferred_language
            FROM participant_feedback f
            JOIN evaluation_participants p ON p.participant_id = f.participant_id
            WHERE f.study_mode = ? AND p.status != 'WITHDRAWN'
            ORDER BY f.recorded_at DESC
            """,
            (study_mode,),
        ).fetchall()

    q_filter = (question_code or "").strip().upper()
    s_filter = (search or "").strip().casefold()
    out = []
    for r in rows:
        if q_filter and r["question_code"] != q_filter:
            continue
        txt = scrub_pii_for_export(r["response_text"]) if scrub_pii else r["response_text"]
        if s_filter and s_filter not in txt.casefold() and s_filter not in (r["researcher_code_tag"] or "").casefold():
            continue
        out.append(
            {
                "feedback_id": r["feedback_id"],
                "participant_id": r["participant_id"],
                "study_mode": r["study_mode"],
                "participant_group": r["participant_group"],
                "preferred_language": r["preferred_language"],
                "question_code": r["question_code"],
                "response_text": txt,
                "researcher_code_tag": r["researcher_code_tag"] or "",
                "pii_warnings": json.loads(r["pii_warning_flags_json"] or "[]"),
                "recorded_at": r["recorded_at"],
            }
        )
    return out


def set_feedback_code_tag(
    *,
    feedback_id: int,
    researcher_code_tag: str,
    actor_label: str = "researcher_admin",
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    study = get_active_study(db_path)
    tag = researcher_code_tag.strip()[:80]
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT feedback_id, study_mode FROM participant_feedback WHERE feedback_id = ?", (int(feedback_id),)).fetchone()
        if not row:
            raise ValueError(f"Feedback entry {feedback_id} not found.")
        conn.execute(
            "UPDATE participant_feedback SET researcher_code_tag = ? WHERE feedback_id = ?",
            (tag, int(feedback_id)),
        )
        log_audit(
            conn,
            study_id=study["study_id"],
            action="FEEDBACK_CODED",
            actor_label=actor_label,
            details={"feedback_id": int(feedback_id), "tag": tag},
        )
    return {"feedback_id": int(feedback_id), "researcher_code_tag": tag, "updated": True}
