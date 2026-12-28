"""Core Evaluation Workflow Service for SmartRobor AI V7.7.1.

Adds:
- Mandatory researcher configuration validation gate before activating REAL mode.
- Session expiration checks on all authenticated participant operations.
- Questionnaire version tagging (V7.7.1-Q2) preserved on every response row.
- Extended 5-dimension Khmer language ratings (naturalness, clarity, grammar, vocabulary, context).
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.v7_6.advisor_v76 import respond_v76
from src.v7_7 import QUESTIONNAIRE_VERSION
from src.v7_7.consent_service import has_valid_consent
from src.v7_7.database import (
    get_active_study,
    get_connection,
    init_database,
    log_audit,
    utc_now,
)
from src.v7_7.feedback_service import store_open_feedback
from src.v7_7.participant_service import check_not_expired
from src.v7_7.privacy import verify_secret
from src.v7_7.questionnaire import (
    KHMER_ISSUE_FLAGS,
    KHMER_REVIEW_CRITERIA,
    get_all_likert_items,
)
from src.v7_7.scenario_service import build_blinded_expert_pool, get_scenario
from src.v7_7.validation import normalize_questionnaire_answer_entry

_VALID_LIKERT_CODES = {q["item_code"] for q in get_all_likert_items()}
_VALID_KHMER_CRITERIA = {c["code"] for c in KHMER_REVIEW_CRITERIA}
_VALID_KHMER_FLAGS = {f["code"] for f in KHMER_ISSUE_FLAGS}


def _require_consented_session(conn, session_id: str, resume_token: str, *, allow_submitted: bool = False):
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
    if row["status"] == "DECLINED":
        raise PermissionError("Consent was declined for this session.")
    if row["status"] != "SUBMITTED":
        check_not_expired(row["expires_at"])
    consented, conv_logging = has_valid_consent(conn, row["participant_id"])
    if not consented:
        raise PermissionError("Informed consent must be accepted before submitting evaluation data.")
    if not allow_submitted and row["status"] == "SUBMITTED":
        raise ValueError("Duplicate submission blocked: this evaluation session has already been submitted.")
    return row, conv_logging


def record_task_attempt(
    *,
    session_id: str,
    resume_token: str,
    scenario_code: str,
    action: str = "complete",
    outcome: str = "completed",
    completion_time_sec: float | None = None,
    error_count: int = 0,
    assistance_requested: bool = False,
    system_understood_input: str = "yes",
    comments: str = "",
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    init_database(db_path)
    if not get_scenario(scenario_code):
        raise ValueError(f"Unknown scenario_code: {scenario_code}")
    now = utc_now()

    with get_connection(db_path) as conn:
        row, _ = _require_consented_session(conn, session_id, resume_token)
        existing = conn.execute(
            "SELECT * FROM evaluation_task_attempts WHERE session_id = ? AND scenario_code = ?",
            (session_id, scenario_code),
        ).fetchone()

        if action == "start":
            if not existing:
                conn.execute(
                    """
                    INSERT INTO evaluation_task_attempts (
                        session_id, participant_id, study_mode, scenario_code,
                        started_at, outcome
                    ) VALUES (?, ?, ?, ?, ?, 'in_progress')
                    """,
                    (session_id, row["participant_id"], row["study_mode"], scenario_code, now),
                )
            return {
                "session_id": session_id,
                "scenario_code": scenario_code,
                "outcome": existing["outcome"] if existing else "in_progress",
                "started_at": existing["started_at"] if existing else now,
            }

        started_at = existing["started_at"] if existing else now
        computed_sec = completion_time_sec
        if computed_sec is None and existing:
            try:
                t0 = datetime.strptime(started_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
                t1 = datetime.strptime(now, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
                computed_sec = round(max(0.0, (t1 - t0).total_seconds()), 2)
            except Exception:
                computed_sec = 0.0

        conn.execute(
            """
            INSERT INTO evaluation_task_attempts (
                session_id, participant_id, study_mode, scenario_code,
                started_at, completed_at, completion_time_sec, outcome,
                error_count, assistance_requested, system_understood_input, comments
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(session_id, scenario_code) DO UPDATE SET
                completed_at = excluded.completed_at,
                completion_time_sec = excluded.completion_time_sec,
                outcome = excluded.outcome,
                error_count = excluded.error_count,
                assistance_requested = excluded.assistance_requested,
                system_understood_input = excluded.system_understood_input,
                comments = excluded.comments
            """,
            (
                session_id,
                row["participant_id"],
                row["study_mode"],
                scenario_code,
                started_at,
                now,
                computed_sec,
                outcome,
                int(error_count),
                int(bool(assistance_requested)),
                system_understood_input,
                comments[:1500],
            ),
        )
        conn.execute(
            """
            INSERT INTO evaluation_events (session_id, participant_id, study_mode, event_type, payload_json, created_at)
            VALUES (?, ?, ?, 'TASK_ATTEMPT_RECORDED', ?, ?)
            """,
            (
                session_id,
                row["participant_id"],
                row["study_mode"],
                json.dumps({"scenario_code": scenario_code, "outcome": outcome}),
                now,
            ),
        )

    return {
        "session_id": session_id,
        "scenario_code": scenario_code,
        "outcome": outcome,
        "completion_time_sec": computed_sec,
        "completed_at": now,
    }


def submit_final_evaluation(
    *,
    session_id: str,
    resume_token: str,
    questionnaire_answers: dict[str, int | str | None],
    recommendation_judgments: list[dict[str, Any]],
    financial_judgments: list[dict[str, Any]],
    conversation_judgments: list[dict[str, Any]],
    open_feedback: dict[str, str],
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Validate and atomically commit a participant's complete evaluation submission."""
    init_database(db_path)
    now = utc_now()

    unknown_items = [k for k in questionnaire_answers if k not in _VALID_LIKERT_CODES]
    if unknown_items:
        raise ValueError(f"Unknown questionnaire item codes: {unknown_items}")
    if len(questionnaire_answers) == 0:
        raise ValueError("Questionnaire submission cannot be empty.")

    with get_connection(db_path) as conn:
        row, _ = _require_consented_session(conn, session_id, resume_token, allow_submitted=False)
        participant_id = row["participant_id"]
        study_mode = row["study_mode"]
        study_id = row["study_id"]
        q_ver = row["questionnaire_version"] or QUESTIONNAIRE_VERSION

        answered_numeric = 0
        answered_na = 0
        answered_unanswered = 0
        answered_skipped = 0
        answered_not_presented = 0
        # Persist explicit 5-state status for ALL 31 questionnaire items (omitted items recorded as UNANSWERED, never NA)
        ordered_item_codes = [q["item_code"] for q in get_all_likert_items()]
        for item_code in ordered_item_codes:
            raw_val = questionnaire_answers.get(item_code, None)
            num_val, resp_status, is_na, raw_code = normalize_questionnaire_answer_entry(item_code, raw_val)
            if resp_status == "ANSWERED":
                answered_numeric += 1
            elif resp_status == "NOT_APPLICABLE":
                answered_na += 1
            elif resp_status == "SKIPPED_BY_PARTICIPANT":
                answered_skipped += 1
            elif resp_status == "NOT_PRESENTED":
                answered_not_presented += 1
            else:
                answered_unanswered += 1

            conn.execute(
                """
                INSERT INTO questionnaire_responses (
                    session_id, participant_id, study_mode, questionnaire_version,
                    item_code, numeric_value, is_na, response_status, raw_code, recorded_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (session_id, participant_id, study_mode, q_ver, item_code, num_val, is_na, resp_status, raw_code, now),
            )

        for rj in recommendation_judgments:
            has_any = any(
                rj.get(k) is not None
                for k in ("relevance_rating", "budget_fit_rating", "cambodia_realism_rating", "explanation_clarity_rating")
            ) or bool(rj.get("unrealistic_flag")) or bool(str(rj.get("notes", "")).strip())
            rj_status = "ANSWERED" if has_any else "UNANSWERED"
            conn.execute(
                """
                INSERT INTO recommendation_judgments (
                    session_id, participant_id, study_mode, judgment_kind,
                    scenario_code, business_id, business_name,
                    relevance_score, budget_fit_rating, cambodia_realism_rating,
                    explanation_clarity_rating, unrealistic_flag, response_status, notes, recorded_at
                ) VALUES (?, ?, ?, 'participant', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    participant_id,
                    study_mode,
                    rj["scenario_code"],
                    rj.get("business_id", "general"),
                    rj.get("business_name", ""),
                    rj.get("relevance_rating"),
                    rj.get("budget_fit_rating"),
                    rj.get("cambodia_realism_rating"),
                    rj.get("explanation_clarity_rating"),
                    int(bool(rj.get("unrealistic_flag", False))),
                    rj_status,
                    str(rj.get("notes", ""))[:1000],
                    now,
                ),
            )

        for fj in financial_judgments:
            choice = fj.get("simulated_disclaimer_choice")
            noticed_bool = fj.get("simulated_disclaimer_noticed")
            if choice is None and noticed_bool is not None:
                choice = "yes" if noticed_bool else "no"
            elif noticed_bool is None and choice in ("yes", "no"):
                noticed_bool = choice == "yes"
            noticed_int = None if noticed_bool is None else int(bool(noticed_bool))
            conn.execute(
                """
                INSERT INTO financial_judgments (
                    session_id, participant_id, study_mode, scenario_code,
                    budget_reserve_clarity, startup_cost_realism, risk_warning_clarity,
                    simulated_disclaimer_noticed, simulated_disclaimer_choice, notes, recorded_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    participant_id,
                    study_mode,
                    fj["scenario_code"],
                    fj.get("budget_reserve_clarity"),
                    fj.get("startup_cost_realism"),
                    fj.get("risk_warning_clarity"),
                    noticed_int,
                    choice,
                    str(fj.get("notes", ""))[:1000],
                    now,
                ),
            )

        for cj in conversation_judgments:
            conn.execute(
                """
                INSERT INTO conversation_judgments (
                    session_id, participant_id, study_mode, judgment_kind, scenario_code,
                    khmer_naturalness, khmer_clarity, khmer_grammar, khmer_vocabulary,
                    intent_understanding, memory_consistency, response_speed_satisfaction,
                    notes, recorded_at
                ) VALUES (?, ?, ?, 'participant', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    participant_id,
                    study_mode,
                    cj["scenario_code"],
                    cj.get("khmer_naturalness"),
                    cj.get("khmer_clarity"),
                    cj.get("khmer_grammar"),
                    cj.get("khmer_vocabulary"),
                    cj.get("intent_understanding"),
                    cj.get("memory_consistency"),
                    cj.get("response_speed_satisfaction"),
                    str(cj.get("notes", ""))[:1000],
                    now,
                ),
            )

        fb_res = store_open_feedback(
            conn,
            session_id=session_id,
            participant_id=participant_id,
            study_mode=study_mode,
            open_feedback=open_feedback,
        )

        conn.execute(
            """
            UPDATE evaluation_sessions
            SET status = 'SUBMITTED', current_step = 14, draft_payload_json = '{}',
                submitted_at = ?, updated_at = ?
            WHERE session_id = ?
            """,
            (now, now, session_id),
        )
        conn.execute(
            """
            UPDATE evaluation_participants
            SET status = 'SUBMITTED', updated_at = ?
            WHERE participant_id = ?
            """,
            (now, participant_id),
        )
        conn.execute(
            """
            INSERT INTO evaluation_events (session_id, participant_id, study_mode, event_type, payload_json, created_at)
            VALUES (?, ?, ?, 'EVALUATION_SUBMITTED', ?, ?)
            """,
            (
                session_id,
                participant_id,
                study_mode,
                json.dumps({"answered_numeric": answered_numeric, "answered_na": answered_na, "questionnaire_version": q_ver}),
                now,
            ),
        )
        log_audit(
            conn,
            study_id=study_id,
            action="EVALUATION_SUBMITTED",
            actor_label=participant_id,
            details={"study_mode": study_mode, "questionnaire_version": q_ver, "items_count": len(questionnaire_answers)},
        )

    return {
        "session_id": session_id,
        "participant_id": participant_id,
        "study_mode": study_mode,
        "questionnaire_version": q_ver,
        "status": "SUBMITTED",
        "submitted_at": now,
        "answered_numeric_items": answered_numeric,
        "answered_na_items": answered_na,
        "unanswered_items": answered_unanswered,
        "skipped_items": answered_skipped,
        "not_presented_items": answered_not_presented,
        "feedback_stored": fb_res["stored_count"],
        "pii_warnings": fb_res["pii_warnings"],
        "message_en": "Thank you! Your evaluation has been submitted successfully.",
        "message_km": "សូមអរគុណ! លទ្ធផលវាយតម្លៃរបស់អ្នកត្រូវបានបញ្ជូនដោយជោគជ័យ។",
    }


def submit_expert_blind_ratings(
    *,
    session_id: str,
    resume_token: str,
    scenario_code: str,
    pool_seed: int,
    ratings: list[dict[str, Any]],
    overall_comment: str = "",
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    init_database(db_path)
    truth_pool = build_blinded_expert_pool(scenario_code, pool_seed=pool_seed, include_ai_truth=True)
    truth_map = {c["business_id"]: c for c in truth_pool["candidates"]}
    now = utc_now()

    with get_connection(db_path) as conn:
        row, _ = _require_consented_session(conn, session_id, resume_token, allow_submitted=True)
        participant_id = row["participant_id"]
        study_mode = row["study_mode"]

        conn.execute(
            """
            DELETE FROM recommendation_judgments
            WHERE session_id = ? AND scenario_code = ? AND judgment_kind = 'expert_blind'
            """,
            (session_id, scenario_code),
        )
        stored = 0
        judged_count = 0
        for item in ratings:
            bid = item["business_id"]
            if bid not in truth_map:
                raise ValueError(f"Business ID '{bid}' is not part of blinded pool for {scenario_code} (seed {pool_seed}).")
            truth = truth_map[bid]
            rel_val = item.get("relevance_score")
            exp_status = "ANSWERED" if rel_val is not None else "UNANSWERED"
            if rel_val is not None:
                judged_count += 1
            conn.execute(
                """
                INSERT INTO recommendation_judgments (
                    session_id, participant_id, study_mode, judgment_kind,
                    scenario_code, business_id, business_name, pool_seed,
                    ai_rank, is_in_ai_top5, relevance_score,
                    cambodia_realism_rating, capital_feasibility_ok, response_status, notes, recorded_at
                ) VALUES (?, ?, ?, 'expert_blind', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    participant_id,
                    study_mode,
                    scenario_code,
                    bid,
                    truth["name_en"],
                    int(pool_seed),
                    truth["ai_rank"],
                    int(bool(truth["is_in_ai_top5"])),
                    None if rel_val is None else int(rel_val),
                    item.get("cambodia_realism_score"),
                    None if item.get("capital_feasibility_ok") is None else int(bool(item["capital_feasibility_ok"])),
                    exp_status,
                    str(item.get("comment", ""))[:800],
                    now,
                ),
            )
            stored += 1

        if overall_comment.strip():
            conn.execute(
                """
                INSERT INTO evaluation_events (session_id, participant_id, study_mode, event_type, payload_json, created_at)
                VALUES (?, ?, ?, 'EXPERT_BLIND_REVIEW_SUBMITTED', ?, ?)
                """,
                (
                    session_id,
                    participant_id,
                    study_mode,
                    json.dumps({"scenario_code": scenario_code, "pool_seed": pool_seed, "rated_count": stored, "comment": overall_comment[:1000]}),
                    now,
                ),
            )

    return {
        "session_id": session_id,
        "participant_id": participant_id,
        "study_mode": study_mode,
        "scenario_code": scenario_code,
        "pool_seed": pool_seed,
        "ratings_recorded": stored,
        "judged_candidates": judged_count,
        "unjudged_candidates": stored - judged_count,
        "blinded_ground_truth_linked": True,
        "recorded_at": now,
    }


def submit_khmer_language_review(
    *,
    session_id: str,
    resume_token: str,
    scenario_code: str,
    sample_reference: str,
    criteria_scores: dict[str, int | str | None],
    issue_flags: list[str],
    notes: str = "",
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    init_database(db_path)
    unknown_c = [k for k in criteria_scores if k not in _VALID_KHMER_CRITERIA]
    if unknown_c:
        raise ValueError(f"Unknown Khmer review criteria: {unknown_c}")
    unknown_f = [f for f in issue_flags if f not in _VALID_KHMER_FLAGS]
    if unknown_f:
        raise ValueError(f"Unknown Khmer issue flags: {unknown_f}")
    now = utc_now()

    with get_connection(db_path) as conn:
        row, _ = _require_consented_session(conn, session_id, resume_token, allow_submitted=True)
        participant_id = row["participant_id"]
        study_mode = row["study_mode"]

        conn.execute(
            """
            INSERT INTO conversation_judgments (
                session_id, participant_id, study_mode, judgment_kind,
                scenario_code, sample_reference, khmer_naturalness,
                criteria_scores_json, issue_flags_json, notes, recorded_at
            ) VALUES (?, ?, ?, 'khmer_review', ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session_id,
                participant_id,
                study_mode,
                scenario_code,
                sample_reference[:120],
                criteria_scores.get("KR1") if isinstance(criteria_scores.get("KR1"), int) else None,
                json.dumps(criteria_scores, ensure_ascii=False),
                json.dumps(sorted(set(issue_flags))),
                notes[:1500],
                now,
            ),
        )

    return {
        "session_id": session_id,
        "participant_id": participant_id,
        "study_mode": study_mode,
        "scenario_code": scenario_code,
        "criteria_count": len(criteria_scores),
        "issue_flags": sorted(set(issue_flags)),
        "recorded_at": now,
    }


def proxy_evaluation_chat(
    *,
    session_id: str,
    resume_token: str,
    message: str,
    chat_state: dict[str, Any],
    scenario_code: str | None = None,
    language: str | None = None,
    use_llm: bool = False,
    top_n: int = 5,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Run SmartRobor V7.6.2 advisor inside the evaluation portal.

    Strictly respects separate conversation-logging consent:
    - When consent_conversation_logging is False (default), ZERO raw user text or AI transcript
      is saved in the evaluation database.
    """
    init_database(db_path)
    with get_connection(db_path) as conn:
        row, conv_logging = _require_consented_session(conn, session_id, resume_token, allow_submitted=True)
        participant_id = row["participant_id"]
        study_mode = row["study_mode"]

    res = respond_v76(
        chat_state,
        message,
        language=language,
        use_llm=use_llm,
        top_n=top_n,
    )

    payload: dict[str, Any] = {
        "scenario_code": scenario_code,
        "intent": res.get("primary_intent") or res.get("intent"),
        "generation_mode": res.get("generation_mode"),
        "recommendation_count": len(res.get("recommendations") or []),
        "conversation_logged": conv_logging,
    }
    if conv_logging:
        payload["user_message"] = message[:1000]
        payload["assistant_summary"] = str(res.get("answer") or "")[:1500]

    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO evaluation_events (session_id, participant_id, study_mode, event_type, payload_json, created_at)
            VALUES (?, ?, ?, 'AI_INTERACTION', ?, ?)
            """,
            (session_id, participant_id, study_mode, json.dumps(payload, ensure_ascii=False), utc_now()),
        )

    return {
        "evaluation_session_id": session_id,
        "study_mode": study_mode,
        "conversation_text_logged": conv_logging,
        "response": res,
    }


def switch_study_mode(
    *,
    target_mode: str,
    confirmation_phrase: str,
    reason: str,
    actor_label: str = "researcher",
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Switch active study mode between TEST, PILOT, and REAL.

    REAL mode is BLOCKED unless all mandatory researcher configuration fields and explicit
    supervisor/institutional approval status are complete. Switching modes NEVER migrates
    or alters existing records.
    """
    study = get_active_study(db_path)
    if target_mode not in ("TEST", "PILOT", "REAL"):
        raise ValueError("target_mode must be TEST, PILOT, or REAL.")

    expected_phrase = f"ACTIVATE {target_mode}"
    if confirmation_phrase.strip().upper() != expected_phrase:
        raise ValueError(f"Confirmation phrase must exactly match '{expected_phrase}'.")

    if target_mode == "REAL":
        val = study["researcher_config_validation"]
        if not val["ready_for_real_mode"]:
            missing_str = ", ".join(val["missing_mandatory_fields"])
            raise ValueError(
                f"Cannot activate REAL evaluation mode until mandatory researcher configuration and approval are complete. Missing: {missing_str}"
            )

    now = utc_now()
    prev_mode = study["active_mode"]
    with get_connection(db_path) as conn:
        conn.execute(
            "UPDATE evaluation_studies SET active_mode = ?, updated_at = ? WHERE study_id = ?",
            (target_mode, now, study["study_id"]),
        )
        log_audit(
            conn,
            study_id=study["study_id"],
            action="STUDY_MODE_CHANGED",
            actor_label=actor_label,
            details={
                "previous_mode": prev_mode,
                "new_mode": target_mode,
                "reason": reason,
            },
        )

    return {
        "study_id": study["study_id"],
        "previous_mode": prev_mode,
        "active_mode": target_mode,
        "updated_at": now,
    }


def update_recruitment_targets(
    *,
    targets: dict[str, int],
    reason: str,
    actor_label: str = "researcher",
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    study = get_active_study(db_path)
    plan = dict(study["recruitment_plan"])
    clean_targets = {}
    for k, v in targets.items():
        iv = int(v)
        if iv < 0 or iv > 10000:
            raise ValueError(f"Invalid target count for {k}: {v}")
        clean_targets[str(k)] = iv
    plan["targets"] = clean_targets
    plan["total_target"] = sum(clean_targets.values())
    now = utc_now()

    with get_connection(db_path) as conn:
        conn.execute(
            "UPDATE evaluation_studies SET recruitment_targets_json = ?, updated_at = ? WHERE study_id = ?",
            (json.dumps(plan, ensure_ascii=False), now, study["study_id"]),
        )
        log_audit(
            conn,
            study_id=study["study_id"],
            action="RECRUITMENT_TARGETS_UPDATED",
            actor_label=actor_label,
            details={"targets": clean_targets, "total_target": plan["total_target"], "reason": reason},
        )

    return {"study_id": study["study_id"], "recruitment_plan": plan, "updated_at": now}
