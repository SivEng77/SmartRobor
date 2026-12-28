"""Informed Consent Management Service for SmartRobor AI V7.7.0.

Enforces:
- Mandatory adult (>= 18) and explicit consent checks before ANY evaluation data is recorded.
- Respectful decline path (no data stored when declined; session marked DECLINED).
- Separate optional consent for conversation text logging (default OFF = 0).
- Immutable timestamped consent records with audit logging.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from src.v7_7 import VERSION
from src.v7_7.database import get_connection, init_database, log_audit, utc_now
from src.v7_7.privacy import verify_secret


def _verify_session_row(conn, session_id: str, resume_token: str):
    row = conn.execute(
        """
        SELECT s.*, p.status AS participant_status
        FROM evaluation_sessions s
        JOIN evaluation_participants p ON p.participant_id = s.participant_id
        WHERE s.session_id = ?
        """,
        (session_id,),
    ).fetchone()
    if not row:
        raise ValueError("Evaluation session not found.")
    if not verify_secret(resume_token, row["resume_token_hash"], row["resume_token_salt"]):
        raise PermissionError("Invalid session resume token.")
    if row["participant_status"] == "WITHDRAWN" or row["status"] == "WITHDRAWN":
        raise PermissionError("This participant has withdrawn from the study.")
    return row


def record_consent(
    *,
    session_id: str,
    resume_token: str,
    decision: str,
    is_adult_18_plus: bool,
    understands_research_purpose: bool,
    understands_voluntary_withdrawal: bool,
    understands_prototype_limitations: bool,
    consent_conversation_logging: bool = False,
    preferred_language: str = "km",
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    init_database(db_path)
    now = utc_now()

    if decision not in ("ACCEPT", "DECLINE"):
        raise ValueError("Consent decision must be ACCEPT or DECLINE.")

    if decision == "ACCEPT":
        if not is_adult_18_plus:
            raise ValueError("Participants must confirm they are 18 years or older to participate.")
        if not (
            understands_research_purpose
            and understands_voluntary_withdrawal
            and understands_prototype_limitations
        ):
            raise ValueError("All mandatory informed consent confirmations must be checked to proceed.")

    with get_connection(db_path) as conn:
        row = _verify_session_row(conn, session_id, resume_token)
        if row["status"] == "SUBMITTED":
            raise ValueError("Session has already been submitted.")

        participant_id = row["participant_id"]
        study_id = row["study_id"]
        study_mode = row["study_mode"]

        conn.execute(
            """
            INSERT INTO evaluation_consents (
                participant_id, study_id, study_mode, decision,
                is_adult_18_plus, understands_research_purpose,
                understands_voluntary_withdrawal, understands_prototype_limitations,
                consent_conversation_logging, consent_language, consent_version, recorded_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(participant_id) DO UPDATE SET
                decision = excluded.decision,
                is_adult_18_plus = excluded.is_adult_18_plus,
                understands_research_purpose = excluded.understands_research_purpose,
                understands_voluntary_withdrawal = excluded.understands_voluntary_withdrawal,
                understands_prototype_limitations = excluded.understands_prototype_limitations,
                consent_conversation_logging = excluded.consent_conversation_logging,
                consent_language = excluded.consent_language,
                recorded_at = excluded.recorded_at
            """,
            (
                participant_id,
                study_id,
                study_mode,
                decision,
                int(bool(is_adult_18_plus)),
                int(bool(understands_research_purpose)),
                int(bool(understands_voluntary_withdrawal)),
                int(bool(understands_prototype_limitations)),
                int(bool(consent_conversation_logging)) if decision == "ACCEPT" else 0,
                preferred_language,
                f"CONSENT-{VERSION}",
                now,
            ),
        )

        new_sess_status = "CONSENTED" if decision == "ACCEPT" else "DECLINED"
        new_part_status = "ACTIVE" if decision == "ACCEPT" else "DECLINED"
        conn.execute(
            """
            UPDATE evaluation_sessions
            SET status = ?, preferred_language = ?, current_step = ?, updated_at = ?
            WHERE session_id = ?
            """,
            (new_sess_status, preferred_language, 4 if decision == "ACCEPT" else 3, now, session_id),
        )
        conn.execute(
            """
            UPDATE evaluation_participants
            SET status = ?, preferred_language = ?, updated_at = ?
            WHERE participant_id = ?
            """,
            (new_part_status, preferred_language, now, participant_id),
        )

        conn.execute(
            """
            INSERT INTO evaluation_events (session_id, participant_id, study_mode, event_type, payload_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                session_id,
                participant_id,
                study_mode,
                "CONSENT_ACCEPTED" if decision == "ACCEPT" else "CONSENT_DECLINED",
                f'{{"conversation_logging":{str(bool(consent_conversation_logging and decision == "ACCEPT")).lower()}}}',
                now,
            ),
        )
        log_audit(
            conn,
            study_id=study_id,
            action="CONSENT_RECORDED",
            actor_label=participant_id,
            details={"study_mode": study_mode, "decision": decision},
        )

    return {
        "session_id": session_id,
        "participant_id": participant_id,
        "study_mode": study_mode,
        "decision": decision,
        "consent_conversation_logging": bool(consent_conversation_logging and decision == "ACCEPT"),
        "can_proceed": decision == "ACCEPT",
        "message_en": (
            "Informed consent recorded. You may now proceed with the anonymous evaluation."
            if decision == "ACCEPT"
            else "You have declined to participate. No evaluation responses have been recorded. Thank you for your time."
        ),
        "message_km": (
            "ការយល់ព្រមដោយមានព័ត៌មានពេញលេញត្រូវបានកត់ត្រា។ អ្នកអាចបន្តការវាយតម្លៃអនាមិកបានហើយ។"
            if decision == "ACCEPT"
            else "អ្នកបានបដិសេធមិនចូលរួម។ គ្មានចម្លើយវាយតម្លៃណាមួយត្រូវបានរក្សាទុកទេ។ សូមអរគុណសម្រាប់ពេលវេលារបស់អ្នក។"
        ),
        "recorded_at": now,
    }


def has_valid_consent(conn, participant_id: str) -> tuple[bool, bool]:
    """Return (has_accepted_consent, consent_conversation_logging)."""
    row = conn.execute(
        """
        SELECT decision, is_adult_18_plus, consent_conversation_logging
        FROM evaluation_consents
        WHERE participant_id = ?
        """,
        (participant_id,),
    ).fetchone()
    if not row:
        return False, False
    accepted = row["decision"] == "ACCEPT" and int(row["is_adult_18_plus"]) == 1
    return accepted, bool(accepted and int(row["consent_conversation_logging"]) == 1)
