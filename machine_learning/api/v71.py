"""SmartRobor AI V7.1 FastAPI Router (/api/v7_1).

Adds:
- Async background business plan generation jobs with real 7-stage event-driven progress & cancellation
- Explainable 10-criterion Business Plan Quality Score
- V7.1 Recommendation Alternatives (FINANCIALLY_ELIGIBLE / DISCOVERY_ONLY / USER_ASSUMPTIONS_REQUIRED / INSUFFICIENT_BUDGET / INSUFFICIENT_EVIDENCE)
- Bilingual Khmer business terminology glossary
- SWOT PNG export
- Hardware & LLM residency telemetry

Preserves all V1–V7.0 routes untouched.
"""

from __future__ import annotations

import time
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from src.v6_6.scoring import RecommendationRequestV66
from src.v7.exports.pdf_export import export_swot_png
from src.v7.planning.generator import generate_full_business_plan
from src.v7.projects.repository import repo, resolve_authenticated_user
from src.v7.validation.schemas import ExportRequestV7, GeneratePlanRequestV7
from src.v7_1 import ENGINE_NAME, VERSION
from src.v7_1.jobs import PROGRESS_STAGES, collect_hardware_telemetry, job_manager
from src.v7_1.khmer_terminology import BILINGUAL_GLOSSARY
from src.v7_1.quality_score import compute_business_plan_quality_score
from src.v7_1.recommendations import recommend_v71_with_alternatives

router = APIRouter(prefix="/api/v7_1", tags=["SmartRobor V7.1 Optimization & Contracts"])
auth_user = Depends(resolve_authenticated_user)


class QualityScoreRequestV71(BaseModel):
    weights: dict[str, float] | None = Field(None, description="Optional custom weights summing to 100")


@router.get("/health")
def health_v71():
    return {
        "application": "SmartRobor AI",
        "version": VERSION,
        "engine": ENGINE_NAME,
        "status": "Operational",
        "profitability_prediction_enabled": False,
        "features": [
            "excel_100pct_live_formulas",
            "background_generation_jobs",
            "event_driven_progress_and_cancellation",
            "section_level_caching",
            "khmer_business_terminology_guardrails",
            "explainable_plan_quality_score",
            "structured_recommendation_alternatives",
            "swot_png_export",
        ],
    }


@router.get("/system/telemetry")
def system_telemetry_v71():
    """Return runtime hardware, GPU VRAM, Ollama residency, and section cache telemetry."""
    return {
        "version": VERSION,
        "engine": ENGINE_NAME,
        "telemetry": collect_hardware_telemetry(),
        "progress_stages": list(PROGRESS_STAGES),
    }


@router.get("/khmer/glossary")
def khmer_glossary_v71():
    return {
        "version": VERSION,
        "count": len(BILINGUAL_GLOSSARY),
        "terms": BILINGUAL_GLOSSARY,
    }


@router.post("/recommend")
def recommend_v71(req: RecommendationRequestV66):
    """V7.1 recommendation engine with strict hard gates + honest structured alternatives."""
    try:
        return recommend_v71_with_alternatives(req)
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err)) from err


@router.post("/projects/{project_id}/jobs/generate", status_code=202)
def start_generation_job_v71(
    project_id: str,
    req: GeneratePlanRequestV7 | None = None,
    owner_id: str = auth_user,
):
    """Launch an async background business plan generation job with real 7-stage progress reporting."""
    req = req or GeneratePlanRequestV7()
    proj = repo.get(owner_id, project_id)

    def _worker(on_stage, cancel_event):
        bundle = generate_full_business_plan(
            proj,
            language=req.language,
            use_llm=req.use_llm,
            preserve_manual_edits=req.preserve_manual_edits,
            on_stage=on_stage,
            cancel_event=cancel_event,
        )
        if cancel_event.is_set():
            return {"cancelled": True}
        updated = repo.save_artifacts(
            owner_id,
            project_id,
            **bundle,
            status="GENERATED",
            summary=f"Background generated 17-section plan (lang={bundle['plan']['language']}, use_llm={req.use_llm})",
            actor="background_job_v71",
        )
        return {
            "project_id": updated["id"],
            "version": updated["version"],
            "section_count": updated["plan"]["section_count"],
            "generation_attribution": updated["plan"]["generation_attribution"],
            "generation_time_ms": updated["plan"]["generation_time_ms"],
        }

    return job_manager.start_job(
        owner_id=owner_id,
        project_id=project_id,
        language=req.language,
        use_llm=req.use_llm,
        preserve_manual_edits=req.preserve_manual_edits,
        worker_fn=_worker,
    )


@router.get("/projects/{project_id}/jobs")
def list_project_jobs_v71(project_id: str, owner_id: str = auth_user):
    repo.get(owner_id, project_id)  # Ownership verification
    return {"project_id": project_id, "jobs": job_manager.list_jobs(owner_id, project_id=project_id)}


@router.get("/jobs/{job_id}")
def get_job_status_v71(job_id: str, owner_id: str = auth_user):
    job = job_manager.get_job(owner_id, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Generation job not found")
    return job


@router.post("/jobs/{job_id}/cancel")
def cancel_job_v71(job_id: str, owner_id: str = auth_user):
    job = job_manager.cancel_job(owner_id, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Generation job not found")
    return job


@router.get("/projects/{project_id}/quality-score")
def get_quality_score_v71(project_id: str, owner_id: str = auth_user):
    proj = repo.get(owner_id, project_id)
    return compute_business_plan_quality_score(proj)


@router.post("/projects/{project_id}/quality-score")
def post_quality_score_v71(
    project_id: str,
    req: QualityScoreRequestV71 | None = None,
    owner_id: str = auth_user,
):
    proj = repo.get(owner_id, project_id)
    try:
        return compute_business_plan_quality_score(proj, weights=req.weights if req else None)
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err)) from err


@router.post("/projects/{project_id}/export/swot")
def export_swot_v71(
    project_id: str,
    req: ExportRequestV7 | None = None,
    owner_id: str = auth_user,
):
    req = req or ExportRequestV7()
    proj = repo.get(owner_id, project_id)
    if not proj.get("swot"):
        bundle = generate_full_business_plan(proj, language=req.language, use_llm=False)
        proj = repo.save_artifacts(owner_id, project_id, **bundle, status="GENERATED", summary="Generated prior to SWOT export", actor="system")
    try:
        data = export_swot_png(proj, lang=req.language)
    except RuntimeError as err:
        raise HTTPException(status_code=503, detail=str(err)) from err
    return Response(
        content=data,
        media_type="image/png",
        headers={"Content-Disposition": f'attachment; filename="smartrobor-{project_id}-swot.png"'},
    )


async def middleware_v71(request: Request, call_next):
    if not request.url.path.startswith("/api/v7_1/"):
        return await call_next(request)
    start = time.perf_counter()
    req_id = uuid.uuid4().hex[:16]
    response = await call_next(request)
    response.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Engine": ENGINE_NAME,
            "X-Request-ID": req_id,
            "Server-Timing": f"app;dur={(time.perf_counter() - start) * 1000:.2f}",
        }
    )
    signed = getattr(request.state, "v7_set_cookie", None)
    if signed and "set-cookie" not in response.headers:
        response.set_cookie(
            "sr7_uid",
            signed,
            max_age=2592000,
            httponly=True,
            samesite="strict",
            secure=request.url.scheme == "https",
            path="/api",
        )
    return response
