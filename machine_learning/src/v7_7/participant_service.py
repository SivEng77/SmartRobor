"""Pseudonymous Participant Session, Profile, Draft Auto-Save (with Expiry & Optimistic Locking),
and Withdrawal Service for SmartRobor AI V7.7.1.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.v7_7 import QUESTIONNAIRE_VERSION
from src.v7_7.consent_service import has_valid_consent
from src.v7_7.database import (
    get_active_study,
    get_connection,
    init_database,
    log_audit,
    parse_utc,
    utc_future,
    utc_now,
)
from src.v7_7.privacy import (
    generate_participant_id,
    generate_resume_token,
    generate_session_id,
    generate_withdrawal_code,
    hash_secret,
    verify_secret,
)
from src.v7_7.scenario_service import assign_balanced_scenarios, get_scenario


class SessionExpiredError(PermissionError):
    """Raised when a participant session's recovery credential has expired (HTTP 410)."""


class DraftConflictError(RuntimeError):
    """Raised when concurrent multi-tab edits send a stale draft_version (HTTP 409)."""


def check_not_expired(expires_at: str | None) -> None:
    dt = parse_utc(expires_at)
    if dt is not None and datetime.now(timezone.utc) > dt:
        raise SessionExpiredError(
            "This evaluation session has expired for security. Please start a new evaluation session."
        )


def start_evaluation_session(
    *,
    preferred_language: str = "km",
    role_hint: str = "university_student",
    device_class: str = "unknown",
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Create a fresh pseudonymous participant + evaluation session in the study's active mode."""
    study = get_active_study(db_path)
    now = utc_now()
    ttl_hours = int(study.get("session_ttl_hours") or 72)
    expires_at = utc_future(ttl_hours)

    participant_id = generate_participant_id()
    session_id = generate_session_id()
    withdrawal_code = generate_withdrawal_code()
    resume_token = generate_resume_token()

    w_hash, w_salt = hash_secret(withdrawal_code)
    r_hash, r_salt = hash_secret(resume_token)

    assigned = assign_balanced_scenarios(participant_id, role_hint=role_hint, count=3)
    assigned_codes = [s["scenario_code"] for s in assigned]

    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO evaluation_participants (
                participant_id, study_id, study_mode, participant_group,
                preferred_language, withdrawal_code_hash, withdrawal_code_salt,
                status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
            """,
            (
                participant_id,
                study["study_id"],
                study["active_mode"],
                role_hint,
                preferred_language,
                w_hash,
                w_salt,
                now,
                now,
            ),
        )
        conn.execute(
            """
            INSERT INTO evaluation_sessions (
                session_id, participant_id, study_id, study_mode,
                resume_token_hash, resume_token_salt, device_class,
                preferred_language, assigned_scenarios_json, current_step,
                draft_payload_json, draft_version, questionnaire_version,
                expires_at, status, started_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, '{}', 0, ?, ?, 'STARTED', ?, ?)
            """,
            (
                session_id,
                participant_id,
                study["study_id"],
                study["active_mode"],
                r_hash,
                r_salt,
                device_class,
                preferred_language,
                json.dumps(assigned_codes),
                QUESTIONNAIRE_VERSION,
                expires_at,
                now,
                now,
            ),
        )
        conn.execute(
            """
            INSERT INTO evaluation_events (session_id, participant_id, study_mode, event_type, payload_json, created_at)
            VALUES (?, ?, ?, 'SESSION_STARTED', ?, ?)
            """,
            (
                session_id,
                participant_id,
                study["active_mode"],
                json.dumps({"preferred_language": preferred_language, "device_class": device_class}),
                now,
            ),
        )

    return {
        "session_id": session_id,
        "participant_id": participant_id,
        "resume_token": resume_token,
        "withdrawal_code": withdrawal_code,
        "study_id": study["study_id"],
        "study_mode": study["active_mode"],
        "questionnaire_version": QUESTIONNAIRE_VERSION,
        "preferred_language": preferred_language,
        "assigned_scenarios": assigned,
        "draft_version": 0,
        "expires_at": expires_at,
        "status": "STARTED",
        "notice_en": (
            "Your participation is pseudonymous: no name, email, phone number, or national ID is collected. "
            "After informed consent, save your Participant ID, Resume Credential (for continuing later), "
            "and private Withdrawal Code (for deleting your responses)."
        ),
        "notice_km": (
            "ការចូលរួមរបស់អ្នកមានលក្ខណៈអនាមិកក្លែងកាយ៖ ប្រព័ន្ធមិនប្រមូលឈ្មោះ អ៊ីមែល លេខទូរស័ព្ទ ឬអត្តសញ្ញាណប័ណ្ណទេ។ "
            "ក្រោយការយល់ព្រម សូមរក្សាទុកលេខសម្គាល់អ្នកចូលរួម លេខកូដបន្តការវាយតម្លៃ និងលេខកូដដកខ្លួនផ្ទាល់ខ្លួនរបស់អ្នក។"
        ),
    }


def resume_evaluation_session(
    *,
    resume_token: str,
    session_id: str | None = None,
    participant_id: str | None = None,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Securely recover a participant session using session_id OR participant_id + private resume_token.

    Never authenticates with participant_id alone. Rejects invalid, expired, or withdrawn sessions.
    """
    init_database(db_path)
    if not session_id and not participant_id:
        raise ValueError("Provide either session_id or participant_id together with your private resume credential.")

    with get_connection(db_path) as conn:
        if session_id:
            row = conn.execute(
                """
                SELECT s.*, p.participant_group, p.age_group, p.province_group,
                       p.education_level, p.business_experience, p.ai_familiarity,
                       p.status AS participant_status
                FROM evaluation_sessions s
                JOIN evaluation_participants p ON p.participant_id = s.participant_id
                WHERE s.session_id = ?
                """,
                (session_id.strip(),),
            ).fetchone()
        else:
            row = conn.execute(
                """
                SELECT s.*, p.participant_group, p.age_group, p.province_group,
                       p.education_level, p.business_experience, p.ai_familiarity,
                       p.status AS participant_status
                FROM evaluation_sessions s
                JOIN evaluation_participants p ON p.participant_id = s.participant_id
                WHERE s.participant_id = ?
                ORDER BY s.started_at DESC
                LIMIT 1
                """,
                (participant_id.strip().upper(),),
            ).fetchone()

        if not row:
            raise PermissionError("Invalid recovery credentials.")
        if not verify_secret(resume_token, row["resume_token_hash"], row["resume_token_salt"]):
            raise PermissionError("Invalid recovery credentials.")
        if row["participant_status"] == "WITHDRAWN" or row["status"] == "WITHDRAWN":
            raise PermissionError("This participant has withdrawn from the study; session cannot be resumed.")
        if row["status"] != "SUBMITTED":
            check_not_expired(row["expires_at"])

        consented, conv_logging = has_valid_consent(conn, row["participant_id"])
        codes = json.loads(row["assigned_scenarios_json"] or "[]")
        scenarios = [s for c in codes if (s := get_scenario(c, include_expected_reference=False))]

        attempts = [
            dict(r)
            for r in conn.execute(
                """
                SELECT scenario_code, started_at, completed_at, completion_time_sec,
                       outcome, error_count, assistance_requested, system_understood_input, comments
                FROM evaluation_task_attempts
                WHERE session_id = ?
                """,
                (row["session_id"],),
            ).fetchall()
        ]

        conn.execute(
            """
            INSERT INTO evaluation_events (session_id, participant_id, study_mode, event_type, payload_json, created_at)
            VALUES (?, ?, ?, 'SESSION_RESUMED', ?, ?)
            """,
            (
                row["session_id"],
                row["participant_id"],
                row["study_mode"],
                json.dumps({"status": row["status"], "current_step": row["current_step"]}),
                utc_now(),
            ),
        )

    return {
        "session_id": row["session_id"],
        "participant_id": row["participant_id"],
        "study_id": row["study_id"],
        "study_mode": row["study_mode"],
        "questionnaire_version": row["questionnaire_version"] or QUESTIONNAIRE_VERSION,
        "status": row["status"],
        "participant_status": row["participant_status"],
        "is_submitted_readonly": row["status"] == "SUBMITTED",
        "consented": consented,
        "consent_conversation_logging": conv_logging,
        "preferred_language": row["preferred_language"],
        "current_step": row["current_step"],
        "draft_version": int(row["draft_version"] or 0),
        "expires_at": row["expires_at"],
        "draft_payload": json.loads(row["draft_payload_json"] or "{}"),
        "assigned_scenarios": scenarios,
        "task_attempts": attempts,
        "updated_at": row["updated_at"],
        "profile": {
            "participant_group": row["participant_group"],
            "age_group": row["age_group"],
            "province_group": row["province_group"],
            "education_level": row["education_level"],
            "business_experience": row["business_experience"],
            "ai_familiarity": row["ai_familiarity"],
            "preferred_language": row["preferred_language"],
        },
    }


def update_participant_profile(
    *,
    session_id: str,
    resume_token: str,
    participant_group: str,
    age_group: str,
    province_group: str,
    education_level: str,
    business_experience: str,
    ai_familiarity: str,
    preferred_language: str,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    init_database(db_path)
    now = utc_now()
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM evaluation_sessions WHERE session_id = ?", (session_id,)).fetchone()
        if not row:
            raise ValueError("Evaluation session not found.")
        if not verify_secret(resume_token, row["resume_token_hash"], row["resume_token_salt"]):
            raise PermissionError("Invalid session resume token.")
        check_not_expired(row["expires_at"])
        consented, _ = has_valid_consent(conn, row["participant_id"])
        if not consented:
            raise PermissionError("Informed consent is required before saving participant profile.")
        if row["status"] in ("SUBMITTED", "WITHDRAWN", "DECLINED"):
            raise ValueError(f"Cannot modify profile when session status is {row['status']}.")

        existing_att = conn.execute(
            "SELECT COUNT(*) AS c FROM evaluation_task_attempts WHERE session_id = ?",
            (session_id,),
        ).fetchone()["c"]
        assigned = assign_balanced_scenarios(row["participant_id"], role_hint=participant_group, count=3)
        assigned_codes = [s["scenario_code"] for s in assigned]

        conn.execute(
            """
            UPDATE evaluation_participants
            SET participant_group = ?, age_group = ?, province_group = ?,
                education_level = ?, business_experience = ?, ai_familiarity = ?,
                preferred_language = ?, updated_at = ?
            WHERE participant_id = ?
            """,
            (
                participant_group,
                age_group,
                province_group,
                education_level,
                business_experience,
                ai_familiarity,
                preferred_language,
                now,
                row["participant_id"],
            ),
        )
        if existing_att == 0:
            conn.execute(
                """
                UPDATE evaluation_sessions
                SET preferred_language = ?, assigned_scenarios_json = ?, current_step = MAX(current_step, 6), updated_at = ?
                WHERE session_id = ?
                """,
                (preferred_language, json.dumps(assigned_codes), now, session_id),
            )
        else:
            conn.execute(
                """
                UPDATE evaluation_sessions
                SET preferred_language = ?, updated_at = ?
                WHERE session_id = ?
                """,
                (preferred_language, now, session_id),
            )
            existing_codes = json.loads(row["assigned_scenarios_json"] or "[]")
            assigned = [s for c in existing_codes if (s := get_scenario(c, include_expected_reference=False))]

    return {
        "session_id": session_id,
        "participant_id": row["participant_id"],
        "study_mode": row["study_mode"],
        "profile_saved": True,
        "assigned_scenarios": assigned,
        "updated_at": now,
    }


def save_draft(
    *,
    session_id: str,
    resume_token: str,
    current_step: int,
    draft_payload: dict[str, Any],
    expected_draft_version: int | None = None,
    preferred_language: str | None = None,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Save participant progress after consent with optional optimistic concurrency check."""
    init_database(db_path)
    now = utc_now()
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM evaluation_sessions WHERE session_id = ?", (session_id,)).fetchone()
        if not row:
            raise ValueError("Evaluation session not found.")
        if not verify_secret(resume_token, row["resume_token_hash"], row["resume_token_salt"]):
            raise PermissionError("Invalid session resume token.")
        check_not_expired(row["expires_at"])
        consented, _ = has_valid_consent(conn, row["participant_id"])
        if not consented:
            raise PermissionError("Draft saving is disabled before informed consent is accepted.")
        if row["status"] in ("SUBMITTED", "WITHDRAWN", "DECLINED"):
            raise ValueError(f"Cannot save draft when session status is {row['status']}.")

        cur_ver = int(row["draft_version"] or 0)
        if expected_draft_version is not None and int(expected_draft_version) != cur_ver:
            raise DraftConflictError(
                f"Concurrent edit conflict: draft was updated in another tab (expected version {expected_draft_version}, current version {cur_ver}). Reload to sync."
            )

        new_ver = cur_ver + 1
        lang_val = preferred_language if preferred_language in ("km", "en") else row["preferred_language"]
        conn.execute(
            """
            UPDATE evaluation_sessions
            SET current_step = ?, preferred_language = ?, draft_payload_json = ?,
                draft_version = ?, updated_at = ?
            WHERE session_id = ?
            """,
            (
                int(current_step),
                lang_val,
                json.dumps(draft_payload, ensure_ascii=False),
                new_ver,
                now,
                session_id,
            ),
        )
        if preferred_language in ("km", "en"):
            conn.execute(
                "UPDATE evaluation_participants SET preferred_language = ?, updated_at = ? WHERE participant_id = ?",
                (lang_val, now, row["participant_id"]),
            )
    return {
        "session_id": session_id,
        "current_step": int(current_step),
        "draft_version": new_ver,
        "draft_saved": True,
        "updated_at": now,
    }


def withdraw_participant(
    *,
    participant_id: str,
    withdrawal_code: str,
    reason: str = "",
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Withdraw an incomplete OR completed evaluation and purge individual responses via private withdrawal code."""
    init_database(db_path)
    now = utc_now()
    pid = participant_id.strip().upper()
    with get_connection(db_path) as conn:
        part = conn.execute(
            "SELECT * FROM evaluation_participants WHERE participant_id = ?",
            (pid,),
        ).fetchone()
        if not part:
            raise ValueError("Participant ID not found.")
        if not verify_secret(withdrawal_code, part["withdrawal_code_hash"], part["withdrawal_code_salt"]):
            raise PermissionError("Invalid withdrawal code.")
        if part["status"] == "WITHDRAWN":
            return {
                "participant_id": pid,
                "status": "WITHDRAWN",
                "already_withdrawn": True,
                "withdrawn_at": part["withdrawn_at"],
            }

        prior_status = part["status"]
        # Purge all individual evaluation records across every analytical table
        conn.execute("DELETE FROM questionnaire_responses WHERE participant_id = ?", (pid,))
        conn.execute("DELETE FROM recommendation_judgments WHERE participant_id = ?", (pid,))
        conn.execute("DELETE FROM conversation_judgments WHERE participant_id = ?", (pid,))
        conn.execute("DELETE FROM financial_judgments WHERE participant_id = ?", (pid,))
        conn.execute("DELETE FROM participant_feedback WHERE participant_id = ?", (pid,))
        conn.execute("DELETE FROM evaluation_task_attempts WHERE participant_id = ?", (pid,))
        # Scrub any optional AI_INTERACTION chat payload in evaluation_events for this participant
        conn.execute("DELETE FROM evaluation_events WHERE participant_id = ? AND event_type = 'AI_INTERACTION'", (pid,))
        conn.execute(
            """
            UPDATE evaluation_sessions
            SET status = 'WITHDRAWN', draft_payload_json = '{}', updated_at = ?
            WHERE participant_id = ?
            """,
            (now, pid),
        )
        conn.execute(
            """
            UPDATE evaluation_participants
            SET status = 'WITHDRAWN', withdrawn_at = ?, withdrawal_reason = ?,
                participant_group = 'prefer_not_to_say', age_group = 'prefer_not_to_say',
                province_group = 'prefer_not_to_say', education_level = 'prefer_not_to_say',
                business_experience = 'prefer_not_to_say', ai_familiarity = 'prefer_not_to_say',
                updated_at = ?
            WHERE participant_id = ?
            """,
            (now, reason[:500], now, pid),
        )
        log_audit(
            conn,
            study_id=part["study_id"],
            action="PARTICIPANT_WITHDRAWN",
            actor_label=pid,
            details={
                "study_mode": part["study_mode"],
                "prior_status": prior_status,
                "responses_deleted": True,
            },
        )

    return {
        "participant_id": pid,
        "status": "WITHDRAWN",
        "prior_status": prior_status,
        "responses_deleted": True,
        "withdrawn_at": now,
        "limitation_note_en": (
            "All individual responses, task records, ratings, and feedback have been deleted from the active evaluation database "
            "and excluded from future statistics and exports. Previously published irreversible aggregate reports or offline backups cannot be retroactively altered."
        ),
        "limitation_note_km": (
            "ចម្លើយផ្ទាល់ខ្លួន កំណត់ត្រាភារកិច្ច ការវាយតម្លៃ និងមតិយោបល់ទាំងអស់ត្រូវបានលុបចេញពីមូលដ្ឋានទិន្នន័យសកម្ម "
            "និងមិនត្រូវបានរាប់បញ្ចូលក្នុងស្ថិតិ ឬការនាំចេញថ្មីទៀតទេ។ របាយការណ៍សង្ខេបដែលបានបោះពុម្ពរួច ឬឯកសារបម្រុងក្រៅបណ្តាញមិនអាចកែប្រែថយក្រោយបានទេ។"
        ),
        "message_en": "Your evaluation responses have been withdrawn and deleted from the active research dataset.",
        "message_km": "ចម្លើយវាយតម្លៃរបស់អ្នកត្រូវបានដកចេញ និងលុបចេញពីទិន្នន័យស្រាវជ្រាវសកម្មរួចរាល់ហើយ។",
    }


def list_participants_admin(
    *,
    study_mode: str = "REAL",
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    """Return pseudonymous participant status overview for researcher admin (zero withdrawal secrets)."""
    init_database(db_path)
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT p.participant_id, p.participant_group, p.study_mode, p.status,
                   p.preferred_language, p.withdrawn_at, p.created_at,
                   s.session_id, s.assigned_scenarios_json, s.current_step,
                   s.questionnaire_version, s.started_at, s.submitted_at, s.expires_at,
                   c.decision AS consent_decision, c.consent_conversation_logging
            FROM evaluation_participants p
            LEFT JOIN evaluation_sessions s ON s.participant_id = p.participant_id
            LEFT JOIN evaluation_consents c ON c.participant_id = p.participant_id
            WHERE p.study_mode = ?
            ORDER BY p.created_at DESC
            """,
            (study_mode,),
        ).fetchall()

    out = []
    for r in rows:
        dur_sec = None
        t0, t1 = parse_utc(r["started_at"]), parse_utc(r["submitted_at"])
        if t0 and t1:
            dur_sec = round(max(0.0, (t1 - t0).total_seconds()), 1)
        out.append(
            {
                "participant_id": r["participant_id"],
                "participant_group": r["participant_group"],
                "study_mode": r["study_mode"],
                "status": r["status"],
                "consent_decision": r["consent_decision"] or "NOT_RECORDED",
                "conversation_logging_consented": bool(r["consent_conversation_logging"]),
                "preferred_language": r["preferred_language"],
                "questionnaire_version": r["questionnaire_version"],
                "assigned_scenarios": json.loads(r["assigned_scenarios_json"] or "[]"),
                "current_step": r["current_step"],
                "started_at": r["started_at"],
                "submitted_at": r["submitted_at"],
                "duration_sec": dur_sec,
                "withdrawn": r["status"] == "WITHDRAWN",
                "withdrawn_at": r["withdrawn_at"],
            }
        )
    return out
