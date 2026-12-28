"""SmartRobor AI V7.7.1 Additive FastAPI Router (/api/v7_7).

Preserves ALL 244 prior OpenAPI paths (221 historical + 23 V7.7.0) and adds 4 researcher
management endpoints:
  - GET  /api/v7_7/admin/config
  - PUT  /api/v7_7/admin/config
  - GET  /api/v7_7/admin/participants
  - POST /api/v7_7/admin/feedback/{feedback_id}/code
"""

from __future__ import annotations

import logging
import time
import uuid
from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from fastapi.responses import Response

from src.v6.memory import attach_session_cookie, session
from src.v7_7 import ENGINE_NAME, PROFITABILITY_PREDICTION_ENABLED, VERSION
from src.v7_7.charts_service import generate_evaluation_charts
from src.v7_7.consent_service import record_consent
from src.v7_7.database import (
    get_active_study,
    get_connection,
    init_database,
    update_researcher_configuration,
)
from src.v7_7.evaluation_service import (
    proxy_evaluation_chat,
    record_task_attempt,
    submit_expert_blind_ratings,
    submit_final_evaluation,
    submit_khmer_language_review,
    switch_study_mode,
    update_recruitment_targets,
)
from src.v7_7.export_service import (
    export_csv,
    export_excel_workbook,
    export_json_bundle,
    export_pdf_summary,
    export_spss_bundle,
)
from src.v7_7.feedback_service import list_feedback_entries, set_feedback_code_tag
from src.v7_7.participant_service import (
    DraftConflictError,
    SessionExpiredError,
    list_participants_admin,
    resume_evaluation_session,
    save_draft,
    start_evaluation_session,
    update_participant_profile,
    withdraw_participant,
)
from src.v7_7.privacy import verify_admin_token
from src.v7_7.questionnaire import get_questionnaire_registry
from src.v7_7.scenario_service import build_blinded_expert_pool, list_scenarios
from src.v7_7.statistics_service import compute_study_statistics, get_mode_counts
from src.v7_7.validation import (
    AdminModeSwitchRequest,
    AdminResearcherConfigUpdateRequest,
    AdminTargetUpdateRequest,
    ConsentSubmissionRequest,
    DraftSaveRequest,
    EvalChatProxyRequest,
    ExpertBlindSubmissionRequest,
    FeedbackCodeTagRequest,
    FinalSubmissionRequest,
    KhmerReviewSubmissionRequest,
    ParticipantProfileRequest,
    SessionResumeRequest,
    SessionStartRequest,
    TaskAttemptRequest,
    WithdrawRequest,
)

logger = logging.getLogger("smartrobor.v7_7")
router = APIRouter(prefix="/api/v7_7", tags=["SmartRobor V7.7 Human Evaluation & Thesis Validation"])
memory = Depends(session, scope="function")


def _require_researcher_admin(
    x_researcher_token: str | None = Header(default=None, alias="X-Researcher-Token"),
    authorization: str | None = Header(default=None, alias="Authorization"),
) -> str:
    token = x_researcher_token or authorization
    ok, msg = verify_admin_token(token)
    if not ok:
        raise HTTPException(status_code=401, detail=msg)
    return "researcher_admin"


def _handle_service_error(err: Exception):
    if isinstance(err, SessionExpiredError):
        raise HTTPException(status_code=410, detail=str(err)) from err
    if isinstance(err, DraftConflictError):
        raise HTTPException(status_code=409, detail=str(err)) from err
    if isinstance(err, PermissionError):
        raise HTTPException(status_code=403, detail=str(err)) from err
    if isinstance(err, ValueError):
        raise HTTPException(status_code=422, detail=str(err)) from err
    raise err


# ---------------------------------------------------------------------------
# Public / Participant Evaluation Endpoints (15 preserved contracts)
# ---------------------------------------------------------------------------


@router.get("/study")
def get_study_info():
    study = get_active_study()
    return {
        "version": VERSION,
        "engine": ENGINE_NAME,
        "profitability_prediction_enabled": PROFITABILITY_PREDICTION_ENABLED,
        **study,
    }


@router.get("/questionnaire")
def get_questionnaire():
    return get_questionnaire_registry()


@router.get("/scenarios")
def get_public_scenarios():
    return {
        "total": 12,
        "scenarios": list_scenarios(include_expected_reference=False),
    }


@router.post("/session/start")
def api_start_session(req: SessionStartRequest):
    try:
        return start_evaluation_session(
            preferred_language=req.preferred_language,
            role_hint=req.role_hint,
            device_class=req.device_class,
        )
    except Exception as err:
        _handle_service_error(err)


@router.post("/session/resume")
def api_resume_session(req: SessionResumeRequest):
    try:
        return resume_evaluation_session(
            session_id=req.session_id,
            participant_id=req.participant_id,
            resume_token=req.resume_token,
        )
    except Exception as err:
        _handle_service_error(err)


@router.post("/consent")
def api_record_consent(req: ConsentSubmissionRequest):
    try:
        return record_consent(
            session_id=req.session_id,
            resume_token=req.resume_token,
            decision=req.decision,
            is_adult_18_plus=req.is_adult_18_plus,
            understands_research_purpose=req.understands_research_purpose,
            understands_voluntary_withdrawal=req.understands_voluntary_withdrawal,
            understands_prototype_limitations=req.understands_prototype_limitations,
            consent_conversation_logging=req.consent_conversation_logging,
            preferred_language=req.preferred_language,
        )
    except Exception as err:
        _handle_service_error(err)


@router.post("/profile")
def api_update_profile(req: ParticipantProfileRequest):
    try:
        return update_participant_profile(
            session_id=req.session_id,
            resume_token=req.resume_token,
            participant_group=req.participant_group,
            age_group=req.age_group,
            province_group=req.province_group,
            education_level=req.education_level,
            business_experience=req.business_experience,
            ai_familiarity=req.ai_familiarity,
            preferred_language=req.preferred_language,
        )
    except Exception as err:
        _handle_service_error(err)


@router.post("/tasks/attempt")
def api_record_task_attempt(req: TaskAttemptRequest):
    try:
        return record_task_attempt(
            session_id=req.session_id,
            resume_token=req.resume_token,
            scenario_code=req.scenario_code,
            action=req.action,
            outcome=req.outcome,
            completion_time_sec=req.completion_time_sec,
            error_count=req.error_count,
            assistance_requested=req.assistance_requested,
            system_understood_input=req.system_understood_input,
            comments=req.comments,
        )
    except Exception as err:
        _handle_service_error(err)


@router.post("/draft")
def api_save_draft(req: DraftSaveRequest):
    try:
        return save_draft(
            session_id=req.session_id,
            resume_token=req.resume_token,
            current_step=req.current_step,
            draft_payload=req.draft_payload,
            expected_draft_version=req.expected_draft_version,
            preferred_language=req.preferred_language,
        )
    except Exception as err:
        _handle_service_error(err)


@router.post("/chat")
def api_eval_chat(req: EvalChatProxyRequest, state=memory):
    try:
        return proxy_evaluation_chat(
            session_id=req.session_id,
            resume_token=req.resume_token,
            message=req.message,
            chat_state=state,
            scenario_code=req.scenario_code,
            language=req.language,
            use_llm=req.use_llm,
            top_n=req.top_n,
        )
    except Exception as err:
        _handle_service_error(err)


@router.post("/submit")
def api_submit_evaluation(req: FinalSubmissionRequest):
    try:
        return submit_final_evaluation(
            session_id=req.session_id,
            resume_token=req.resume_token,
            questionnaire_answers=req.questionnaire_answers,
            recommendation_judgments=[x.model_dump() for x in req.recommendation_judgments],
            financial_judgments=[x.model_dump() for x in req.financial_judgments],
            conversation_judgments=[x.model_dump() for x in req.conversation_judgments],
            open_feedback=req.open_feedback,
        )
    except Exception as err:
        _handle_service_error(err)


@router.post("/withdraw")
def api_withdraw(req: WithdrawRequest):
    try:
        return withdraw_participant(
            participant_id=req.participant_id,
            withdrawal_code=req.withdrawal_code,
            reason=req.reason,
        )
    except Exception as err:
        _handle_service_error(err)


@router.get("/expert/pool/{scenario_code}")
def api_get_blinded_expert_pool(
    scenario_code: str,
    pool_seed: int | None = Query(default=None, ge=1),
    pool_size: int = Query(default=8, ge=5, le=15),
):
    try:
        return build_blinded_expert_pool(
            scenario_code,
            pool_seed=pool_seed,
            pool_size=pool_size,
            include_ai_truth=False,
        )
    except Exception as err:
        _handle_service_error(err)


@router.post("/expert/submit")
def api_submit_expert_ratings(req: ExpertBlindSubmissionRequest):
    try:
        return submit_expert_blind_ratings(
            session_id=req.session_id,
            resume_token=req.resume_token,
            scenario_code=req.scenario_code,
            pool_seed=req.pool_seed,
            ratings=[r.model_dump() for r in req.ratings],
            overall_comment=req.overall_comment,
        )
    except Exception as err:
        _handle_service_error(err)


@router.post("/khmer-review/submit")
def api_submit_khmer_review(req: KhmerReviewSubmissionRequest):
    try:
        return submit_khmer_language_review(
            session_id=req.session_id,
            resume_token=req.resume_token,
            scenario_code=req.scenario_code,
            sample_reference=req.sample_reference,
            criteria_scores=req.criteria_scores,
            issue_flags=req.issue_flags,
            notes=req.notes,
        )
    except Exception as err:
        _handle_service_error(err)


# ---------------------------------------------------------------------------
# Authenticated Researcher Admin Endpoints (/api/v7_7/admin/*)
# ---------------------------------------------------------------------------


@router.get("/admin/overview")
def api_admin_overview(
    mode: Literal["REAL", "PILOT", "TEST"] = Query(default="REAL"),
    questionnaire_version: str | None = Query(default=None, max_length=40),
    participant_group: str | None = Query(default=None, max_length=40),
    scenario_code: str | None = Query(default=None, max_length=32),
    date_from: str | None = Query(default=None, max_length=16),
    date_to: str | None = Query(default=None, max_length=16),
    _actor: str = Depends(_require_researcher_admin),
):
    study = get_active_study()
    stats = compute_study_statistics(
        study_mode=mode,
        suppress_small_demographics=True,
        questionnaire_version=questionnaire_version,
        participant_group=participant_group,
        scenario_code=scenario_code,
        date_from=date_from,
        date_to=date_to,
    )
    return {
        "version": VERSION,
        "study": study,
        "mode_counts": get_mode_counts(),
        "analyzed_mode": mode,
        "statistics_summary": stats,
    }


@router.get("/admin/config")
def api_admin_get_config(_actor: str = Depends(_require_researcher_admin)):
    study = get_active_study()
    return {
        "version": VERSION,
        "study_id": study["study_id"],
        "active_mode": study["active_mode"],
        "questionnaire_version": study["questionnaire_version"],
        "session_ttl_hours": study["session_ttl_hours"],
        "researcher_metadata": study["researcher_metadata"],
        "validation": study["researcher_config_validation"],
        "recruitment_plan": study["recruitment_plan"],
    }


@router.put("/admin/config")
def api_admin_update_config(
    req: AdminResearcherConfigUpdateRequest,
    actor: str = Depends(_require_researcher_admin),
):
    try:
        updated = update_researcher_configuration(
            req.model_dump(exclude_none=True),
            reason=req.reason,
            actor_label=actor,
        )
        return {
            "updated": True,
            "study_id": updated["study_id"],
            "active_mode": updated["active_mode"],
            "session_ttl_hours": updated["session_ttl_hours"],
            "researcher_metadata": updated["researcher_metadata"],
            "validation": updated["researcher_config_validation"],
        }
    except Exception as err:
        _handle_service_error(err)


@router.get("/admin/participants")
def api_admin_participants(
    mode: Literal["REAL", "PILOT", "TEST"] = Query(default="REAL"),
    participant_group: str | None = Query(default=None, max_length=40),
    completion_status: str | None = Query(default=None, max_length=24),
    _actor: str = Depends(_require_researcher_admin),
):
    rows = list_participants_admin(study_mode=mode)
    if participant_group:
        rows = [r for r in rows if r["participant_group"] == participant_group]
    if completion_status:
        rows = [r for r in rows if r["status"] == completion_status.upper()]
    return {"study_mode": mode, "total": len(rows), "participants": rows}


@router.post("/admin/mode")
def api_admin_switch_mode(
    req: AdminModeSwitchRequest,
    _actor: str = Depends(_require_researcher_admin),
):
    try:
        return switch_study_mode(
            target_mode=req.target_mode,
            confirmation_phrase=req.confirmation_phrase,
            reason=req.reason,
            actor_label=req.actor_label,
        )
    except Exception as err:
        _handle_service_error(err)


@router.post("/admin/targets")
def api_admin_update_targets(
    req: AdminTargetUpdateRequest,
    _actor: str = Depends(_require_researcher_admin),
):
    try:
        return update_recruitment_targets(targets=req.targets, reason=req.reason)
    except Exception as err:
        _handle_service_error(err)


@router.get("/admin/statistics")
def api_admin_statistics(
    mode: Literal["REAL", "PILOT", "TEST"] = Query(default="REAL"),
    suppress_small_cells: bool = Query(default=True),
    questionnaire_version: str | None = Query(default=None, max_length=40),
    participant_group: str | None = Query(default=None, max_length=40),
    scenario_code: str | None = Query(default=None, max_length=32),
    date_from: str | None = Query(default=None, max_length=16),
    date_to: str | None = Query(default=None, max_length=16),
    _actor: str = Depends(_require_researcher_admin),
):
    return compute_study_statistics(
        study_mode=mode,
        suppress_small_demographics=suppress_small_cells,
        questionnaire_version=questionnaire_version,
        participant_group=participant_group,
        scenario_code=scenario_code,
        date_from=date_from,
        date_to=date_to,
    )


@router.get("/admin/feedback")
def api_admin_feedback(
    mode: Literal["REAL", "PILOT", "TEST"] = Query(default="REAL"),
    question_code: str | None = Query(default=None, max_length=16),
    search: str | None = Query(default=None, max_length=120),
    _actor: str = Depends(_require_researcher_admin),
):
    entries = list_feedback_entries(
        study_mode=mode,
        scrub_pii=True,
        question_code=question_code,
        search=search,
    )
    return {"study_mode": mode, "total": len(entries), "entries": entries}


@router.post("/admin/feedback/{feedback_id}/code")
def api_admin_code_feedback(
    feedback_id: int,
    req: FeedbackCodeTagRequest,
    actor: str = Depends(_require_researcher_admin),
):
    try:
        return set_feedback_code_tag(
            feedback_id=feedback_id,
            researcher_code_tag=req.researcher_code_tag,
            actor_label=actor,
        )
    except Exception as err:
        _handle_service_error(err)


@router.get("/admin/audit")
def api_admin_audit(
    limit: int = Query(default=50, ge=1, le=500),
    _actor: str = Depends(_require_researcher_admin),
):
    init_database()
    with get_connection() as conn:
        rows = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM evaluation_audit_log ORDER BY audit_id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        ]
    return {"total": len(rows), "entries": rows}


@router.get("/admin/export/{fmt}")
def api_admin_export(
    fmt: Literal["csv", "xlsx", "json", "spss", "pdf"],
    mode: Literal["REAL", "PILOT", "TEST"] = Query(default="REAL"),
    _actor: str = Depends(_require_researcher_admin),
):
    if fmt == "csv":
        data, fname = export_csv(study_mode=mode)
        media = "text/csv; charset=utf-8"
    elif fmt == "xlsx":
        data, fname = export_excel_workbook(study_mode=mode)
        media = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    elif fmt == "json":
        data, fname = export_json_bundle(study_mode=mode)
        media = "application/json; charset=utf-8"
    elif fmt == "spss":
        data, fname = export_spss_bundle(study_mode=mode)
        media = "application/zip"
    else:
        data, fname = export_pdf_summary(study_mode=mode)
        media = "application/pdf"

    return Response(
        content=data,
        media_type=media,
        headers={
            "Content-Disposition": f'attachment; filename="{fname}"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
        },
    )


@router.post("/admin/charts")
def api_admin_charts(
    mode: Literal["REAL", "PILOT", "TEST"] = Query(default="REAL"),
    _actor: str = Depends(_require_researcher_admin),
):
    return generate_evaluation_charts(study_mode=mode)


async def middleware_v77(request: Request, call_next):
    if not request.url.path.startswith("/api/v7_7/"):
        return await call_next(request)
    start = time.perf_counter()
    req_id = uuid.uuid4().hex[:16]
    response = await call_next(request)
    dur_ms = round((time.perf_counter() - start) * 1000.0, 2)
    response.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Engine": ENGINE_NAME,
            "X-Version": VERSION,
            "X-Request-ID": req_id,
            "Server-Timing": f"app;dur={dur_ms}",
        }
    )
    attach_session_cookie(request, response)
    # Privacy-safe logging: never log query tokens, request bodies, or participant messages
    logger.info(
        "v7_7 %s %s status=%s dur_ms=%.2f req_id=%s",
        request.method,
        request.url.path,
        response.status_code,
        dur_ms,
        req_id,
    )
    return response
