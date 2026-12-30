"""SmartRobor AI V7 FastAPI Router (/api/v7).

Production-ready microservice boundary for:
  Flutter Mobile Application -> Spring Boot Backend -> FastAPI AI Microservice (V7)
Preserves all V1–V6.6 endpoints untouched.
"""

from __future__ import annotations

import time
import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response

from src.v6_6.diagnostics import system_status as v66_system_status
from src.v7 import ENGINE_NAME, VERSION
from src.v7.exports.docx_export import export_business_plan_docx
from src.v7.exports.json_export import export_project_json
from src.v7.exports.pdf_export import export_business_plan_pdf, export_canvas_document
from src.v7.exports.xlsx_export import export_financial_xlsx
from src.v7.financial.engine import compute_financial_plan
from src.v7.market.intelligence import analyze_market_and_competitors
from src.v7.market.suppliers import build_supplier_plan
from src.v7.planning.editor import apply_ai_edit
from src.v7.planning.generator import generate_full_business_plan, regenerate_single_section
from src.v7.projects.repository import issue_signed_user_token, repo, resolve_authenticated_user
from src.v7.reports.evaluator import evaluate_business_plan
from src.v7.strategy.canvas import generate_canvas, regenerate_canvas_block
from src.v7.strategy.marketing import generate_marketing_strategy
from src.v7.strategy.roadmap import generate_roadmap, summarize_roadmap
from src.v7.strategy.swot import generate_swot
from src.v7.validation.schemas import (
    CANVAS_BLOCKS,
    CanvasUpdateV7,
    EditWithAIRequestV7,
    ExportRequestV7,
    FinancialAssumptionsV7,
    GeneratePlanRequestV7,
    GenerateSectionRequestV7,
    ProjectCompareRequestV7,
    ProjectCreateV7,
    ProjectPatchV7,
    RestoreVersionRequestV7,
    RoadmapTaskCreateV7,
    RoadmapTaskPatchV7,
    SwotUpdateV7,
)

router = APIRouter(prefix="/api/v7", tags=["SmartRobor V7 Business Planning"])
auth_user = Depends(resolve_authenticated_user)


def _ensure_generated(owner_id: str, project_id: str, lang: str | None = None) -> dict:
    proj = repo.get(owner_id, project_id)
    if proj.get("plan") is None:
        bundle = generate_full_business_plan(proj, language=lang, use_llm=False)
        proj = repo.save_artifacts(
            owner_id,
            project_id,
            **bundle,
            status="GENERATED",
            summary="Generated business plan prior to export/view",
            actor="system",
        )
    return proj


@router.get("/health")
def health_v7():
    return {
        "application": "SmartRobor AI",
        "version": VERSION,
        "engine": ENGINE_NAME,
        "status": "Operational",
        "capabilities": [
            "business_project_management",
            "17_section_business_plan_generator",
            "interactive_business_model_canvas",
            "personalized_swot",
            "deterministic_12m_financial_planning",
            "market_competitor_supplier_intelligence",
            "30_60_90_day_roadmap",
            "ai_assisted_plan_editor",
            "pdf_docx_xlsx_png_json_exports",
        ],
        "profitability_prediction_enabled": False,
    }


@router.get("/system/status")
def system_status_v7():
    base = v66_system_status(include_sensitive=False)
    return base | {
        "application_version": VERSION,
        "v7_planning_engine": "Operational",
        "exports": {
            "pdf_khmer_harfbuzz": "Operational",
            "docx_editable": "Operational",
            "xlsx_13_sheet_formulas": "Operational",
            "canvas_png_pdf": "Operational",
            "json_structured": "Operational",
        },
    }


@router.post("/auth/session")
def mint_session_token_v7():
    """Issue a fresh server-signed opaque user token (for API/Flutter/Spring Boot multi-user isolation)."""
    uid, token = issue_signed_user_token()
    return {
        "token": token,
        "user_ref": uid,
        "header": "X-V7-Token",
        "note": "Server-signed HMAC token. Never send raw unsigned user IDs.",
    }


# ==============================================================================
# PROJECT CRUD & LIFECYCLE
# ==============================================================================


@router.get("/projects")
def list_projects_v7(
    include_archived: bool = Query(False),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    owner_id: str = auth_user,
):
    return repo.list_projects(owner_id, include_archived=include_archived, page=page, size=size)


@router.post("/projects", status_code=201)
def create_project_v7(payload: ProjectCreateV7, owner_id: str = auth_user):
    proj = repo.create(owner_id, payload)
    # Pre-compute financial model immediately if inputs are present
    fin = compute_financial_plan(proj["data"])
    if fin.get("status") == "COMPUTED":
        proj = repo.save_artifacts(owner_id, proj["id"], financial=fin, summary="Initial deterministic financial computation")
    return proj


@router.post("/projects/compare")
def compare_projects_v7(req: ProjectCompareRequestV7, owner_id: str = auth_user):
    items = []
    for pid in req.project_ids:
        proj = repo.get(owner_id, pid)
        fin = proj.get("financial") or compute_financial_plan(proj["data"])
        items.append(
            {
                "id": proj["id"],
                "project_name": proj["project_name"],
                "business_name": proj["business_name"],
                "business_category": proj["business_category"],
                "province": proj["data"].get("province"),
                "status": proj["status"],
                "completeness_pct": proj["completeness"]["completeness_pct"],
                "capital_summary": fin.get("capital_summary") if fin.get("status") == "COMPUTED" else None,
                "base_annual_revenue": fin.get("scenarios", {}).get("base", {}).get("annual_revenue") if fin.get("status") == "COMPUTED" else None,
                "base_annual_operating_profit": fin.get("scenarios", {}).get("base", {}).get("annual_operating_profit") if fin.get("status") == "COMPUTED" else None,
                "break_even_revenue": fin.get("base_metrics", {}).get("break_even_revenue") if fin.get("status") == "COMPUTED" else None,
            }
        )
    return {"compared_count": len(items), "projects": items}


@router.get("/projects/{project_id}")
def get_project_v7(project_id: str, owner_id: str = auth_user):
    return repo.get(owner_id, project_id)


@router.patch("/projects/{project_id}")
def patch_project_v7(project_id: str, patch: ProjectPatchV7, owner_id: str = auth_user):
    proj = repo.update(owner_id, project_id, patch, actor="user")
    # Recompute financial snapshot if financial fields or budget changed
    fin = compute_financial_plan(proj["data"])
    if fin.get("status") == "COMPUTED" or proj.get("financial") is not None:
        proj = repo.save_artifacts(
            owner_id,
            project_id,
            financial=fin,
            summary="Recalculated financial model after project update",
            actor="system",
        )
    return proj


@router.delete("/projects/{project_id}")
def delete_project_v7(project_id: str, owner_id: str = auth_user):
    return repo.delete(owner_id, project_id)


@router.post("/projects/{project_id}/duplicate", status_code=201)
def duplicate_project_v7(project_id: str, owner_id: str = auth_user):
    return repo.duplicate(owner_id, project_id)


@router.post("/projects/{project_id}/archive")
def archive_project_v7(project_id: str, owner_id: str = auth_user):
    return repo.set_status(owner_id, project_id, "ARCHIVED", "Project archived")


@router.post("/projects/{project_id}/restore")
def restore_project_v7(project_id: str, owner_id: str = auth_user):
    proj = repo.get(owner_id, project_id)
    restored_status = "GENERATED" if proj.get("plan") else "DRAFT"
    return repo.set_status(owner_id, project_id, restored_status, "Project restored from archive")


# ==============================================================================
# PLAN GENERATION, AI EDITOR & VERSIONS
# ==============================================================================


@router.post("/projects/{project_id}/generate")
def generate_plan_v7(project_id: str, req: GeneratePlanRequestV7 | None = None, owner_id: str = auth_user):
    req = req or GeneratePlanRequestV7()
    proj = repo.get(owner_id, project_id)
    bundle = generate_full_business_plan(
        proj,
        language=req.language,
        use_llm=req.use_llm,
        preserve_manual_edits=req.preserve_manual_edits,
    )
    updated = repo.save_artifacts(
        owner_id,
        project_id,
        **bundle,
        status="GENERATED",
        summary=f"Generated 17-section business plan (lang={bundle['plan']['language']}, use_llm={req.use_llm})",
        actor="generator",
    )
    return updated


@router.post("/projects/{project_id}/generate-section")
def generate_section_v7(project_id: str, req: GenerateSectionRequestV7, owner_id: str = auth_user):
    proj = _ensure_generated(owner_id, project_id, req.language)
    try:
        out = regenerate_single_section(
            proj,
            req.section_key,
            language=req.language,
            use_llm=req.use_llm,
            instructions=req.instructions,
        )
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err)) from err
    updated = repo.save_artifacts(
        owner_id,
        project_id,
        plan=out["plan"],
        swot=out.get("swot"),
        canvas=out.get("canvas"),
        marketing=out.get("marketing"),
        roadmap=out.get("roadmap"),
        summary=f"Regenerated section '{req.section_key}'",
        actor="generator",
    )
    return {"regenerated_section": out["regenerated_section"], "project": updated}


@router.post("/projects/{project_id}/edit-with-ai")
def edit_with_ai_v7(project_id: str, req: EditWithAIRequestV7, owner_id: str = auth_user):
    try:
        return apply_ai_edit(owner_id, project_id, req)
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err)) from err


@router.get("/projects/{project_id}/versions")
def list_versions_v7(project_id: str, owner_id: str = auth_user):
    return {"project_id": project_id, "versions": repo.list_versions(owner_id, project_id)}


@router.post("/projects/{project_id}/restore-version")
def restore_version_v7(project_id: str, req: RestoreVersionRequestV7, owner_id: str = auth_user):
    return repo.restore_version(owner_id, project_id, req.version_number)


# ==============================================================================
# CANVAS, SWOT, MARKET, MARKETING, SUPPLIERS, FINANCIALS, ROADMAP
# ==============================================================================


@router.get("/projects/{project_id}/canvas")
def get_canvas_v7(project_id: str, owner_id: str = auth_user):
    proj = repo.get(owner_id, project_id)
    if proj.get("canvas"):
        return proj["canvas"]
    fin = proj.get("financial") or compute_financial_plan(proj["data"])
    canvas = generate_canvas(proj["data"], financial=fin, lang=proj["data"].get("preferred_language", "en"))
    repo.save_artifacts(owner_id, project_id, canvas=canvas, summary="Initialized Business Model Canvas")
    return canvas


@router.put("/projects/{project_id}/canvas")
def put_canvas_v7(project_id: str, req: CanvasUpdateV7, owner_id: str = auth_user):
    proj = repo.get(owner_id, project_id)
    if req.expected_version is not None and proj["version"] != req.expected_version:
        raise HTTPException(status_code=409, detail="Version conflict on canvas update")
    unknown = set(req.blocks) - set(CANVAS_BLOCKS)
    if unknown:
        raise HTTPException(status_code=422, detail=f"Unknown canvas blocks: {sorted(unknown)}")
    canvas = {
        "language": proj["data"].get("preferred_language", "en"),
        "block_order": list(CANVAS_BLOCKS),
        "blocks": {k: [it.model_dump() for it in req.blocks.get(k, [])] for k in CANVAS_BLOCKS},
        "confirmation_note": "User-edited Business Model Canvas.",
    }
    updated = repo.save_artifacts(owner_id, project_id, canvas=canvas, summary="Updated Business Model Canvas", actor="user")
    return updated["canvas"]


@router.post("/projects/{project_id}/canvas/regenerate/{block_key}")
def regenerate_canvas_block_v7(project_id: str, block_key: str, owner_id: str = auth_user):
    proj = repo.get(owner_id, project_id)
    fin = proj.get("financial") or compute_financial_plan(proj["data"])
    try:
        updated_canvas = regenerate_canvas_block(
            proj.get("canvas") or {},
            block_key,
            proj["data"],
            financial=fin,
            lang=proj["data"].get("preferred_language", "en"),
        )
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err)) from err
    repo.save_artifacts(owner_id, project_id, canvas=updated_canvas, summary=f"Regenerated BMC block '{block_key}'")
    return updated_canvas


@router.get("/projects/{project_id}/swot")
def get_swot_v7(project_id: str, owner_id: str = auth_user):
    proj = repo.get(owner_id, project_id)
    if proj.get("swot"):
        return proj["swot"]
    fin = proj.get("financial") or compute_financial_plan(proj["data"])
    mkt = proj.get("market") or analyze_market_and_competitors(proj["data"])
    sup = proj.get("suppliers") or build_supplier_plan(proj["data"])
    swot = generate_swot(proj["data"], financial=fin, market=mkt, suppliers=sup)
    repo.save_artifacts(owner_id, project_id, swot=swot, summary="Initialized personalized SWOT")
    return swot


@router.put("/projects/{project_id}/swot")
def put_swot_v7(project_id: str, req: SwotUpdateV7, owner_id: str = auth_user):
    proj = repo.get(owner_id, project_id)
    if req.expected_version is not None and proj["version"] != req.expected_version:
        raise HTTPException(status_code=409, detail="Version conflict on SWOT update")
    swot = {
        "strengths": [x.model_dump() for x in req.strengths],
        "weaknesses": [x.model_dump() for x in req.weaknesses],
        "opportunities": [x.model_dump() for x in req.opportunities],
        "threats": [x.model_dump() for x in req.threats],
        "methodology_note": "User-edited SWOT analysis preserving evidence vs hypothesis distinctions.",
    }
    updated = repo.save_artifacts(owner_id, project_id, swot=swot, summary="Updated SWOT analysis", actor="user")
    return updated["swot"]


@router.post("/projects/{project_id}/financial-projection")
@router.post("/projects/{project_id}/simulate")
def financial_projection_v7(
    project_id: str,
    assumptions: FinancialAssumptionsV7 | None = None,
    owner_id: str = auth_user,
):
    proj = repo.get(owner_id, project_id)
    if assumptions is not None:
        proj = repo.update(owner_id, project_id, ProjectPatchV7(financial_assumptions=assumptions), actor="user")
    try:
        fin = compute_financial_plan(proj["data"])
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err)) from err
    repo.save_artifacts(owner_id, project_id, financial=fin, summary="Computed 12-month financial projection")
    return fin


@router.post("/projects/{project_id}/stress-test")
def stress_test_v7(project_id: str, owner_id: str = auth_user):
    proj = repo.get(owner_id, project_id)
    fin = proj.get("financial") or compute_financial_plan(proj["data"])
    if fin.get("status") != "COMPUTED":
        return fin
    return {
        "project_id": project_id,
        "currency": fin["currency"],
        "evidence_status": fin["evidence_status"],
        "base": {
            "annual_revenue": fin["scenarios"]["base"]["annual_revenue"],
            "annual_operating_profit": fin["scenarios"]["base"]["annual_operating_profit"],
            "ending_cash_month_12": fin["scenarios"]["base"]["ending_cash_month_12"],
            "peak_cash_shortage": fin["scenarios"]["base"]["peak_cash_shortage"],
        },
        "stress_tests": fin["stress_tests"],
        "disclaimer": fin["disclaimer"],
    }


@router.get("/projects/{project_id}/market")
def get_market_v7(project_id: str, owner_id: str = auth_user):
    proj = repo.get(owner_id, project_id)
    mkt = analyze_market_and_competitors(proj["data"])
    repo.save_artifacts(owner_id, project_id, market=mkt, summary="Refreshed market & competitor intelligence")
    return mkt


@router.get("/projects/{project_id}/marketing")
def get_marketing_v7(project_id: str, owner_id: str = auth_user):
    proj = repo.get(owner_id, project_id)
    fin = proj.get("financial") or compute_financial_plan(proj["data"])
    mk = generate_marketing_strategy(proj["data"], financial=fin, lang=proj["data"].get("preferred_language", "en"))
    repo.save_artifacts(owner_id, project_id, marketing=mk, summary="Refreshed marketing strategy")
    return mk


@router.get("/projects/{project_id}/suppliers")
def get_suppliers_v7(project_id: str, owner_id: str = auth_user):
    proj = repo.get(owner_id, project_id)
    sup = build_supplier_plan(proj["data"])
    repo.save_artifacts(owner_id, project_id, suppliers=sup, summary="Refreshed supplier & procurement plan")
    return sup


@router.get("/projects/{project_id}/roadmap")
def get_roadmap_v7(project_id: str, owner_id: str = auth_user):
    proj = repo.get(owner_id, project_id)
    if proj.get("roadmap"):
        return proj["roadmap"]
    rm = generate_roadmap(proj["data"], financial=proj.get("financial"))
    repo.save_artifacts(owner_id, project_id, roadmap=rm, summary="Initialized 30/60/90-day roadmap")
    return rm


@router.post("/projects/{project_id}/roadmap", status_code=201)
def add_roadmap_task_v7(project_id: str, req: RoadmapTaskCreateV7, owner_id: str = auth_user):
    proj = repo.get(owner_id, project_id)
    rm = proj.get("roadmap") or generate_roadmap(proj["data"])
    tasks = list(rm.get("tasks", []))
    new_task = req.model_dump(mode="json") | {"id": "task_" + uuid.uuid4().hex[:8]}
    tasks.append(new_task)
    updated_rm = summarize_roadmap(tasks)
    repo.save_artifacts(owner_id, project_id, roadmap=updated_rm, summary=f"Added roadmap task '{req.title}'", actor="user")
    return {"task": new_task, "roadmap": updated_rm}


@router.patch("/projects/{project_id}/roadmap/{task_id}")
def patch_roadmap_task_v7(project_id: str, task_id: str, req: RoadmapTaskPatchV7, owner_id: str = auth_user):
    proj = repo.get(owner_id, project_id)
    rm = proj.get("roadmap") or generate_roadmap(proj["data"])
    tasks = list(rm.get("tasks", []))
    target = next((t for t in tasks if t["id"] == task_id), None)
    if not target:
        raise HTTPException(status_code=404, detail="Roadmap task not found")
    delta = req.model_dump(mode="json", exclude_unset=True)
    target.update(delta)
    updated_rm = summarize_roadmap(tasks)
    repo.save_artifacts(owner_id, project_id, roadmap=updated_rm, summary=f"Updated roadmap task '{task_id}'", actor="user")
    return {"task": target, "roadmap": updated_rm}


# ==============================================================================
# PROFESSIONAL DOCUMENT EXPORTS & QUALITY EVALUATION
# ==============================================================================


@router.post("/projects/{project_id}/export/pdf")
def export_pdf_v7(project_id: str, req: ExportRequestV7 | None = None, owner_id: str = auth_user):
    req = req or ExportRequestV7()
    proj = _ensure_generated(owner_id, project_id, req.language)
    try:
        data = export_business_plan_pdf(proj, lang=req.language)
    except RuntimeError as err:
        raise HTTPException(status_code=503, detail=str(err)) from err
    return Response(
        content=data,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="smartrobor-{project_id}-plan.pdf"'},
    )


@router.post("/projects/{project_id}/export/docx")
def export_docx_v7(project_id: str, req: ExportRequestV7 | None = None, owner_id: str = auth_user):
    req = req or ExportRequestV7()
    proj = _ensure_generated(owner_id, project_id, req.language)
    data = export_business_plan_docx(proj, lang=req.language)
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="smartrobor-{project_id}-plan.docx"'},
    )


@router.post("/projects/{project_id}/export/xlsx")
def export_xlsx_v7(project_id: str, owner_id: str = auth_user):
    proj = _ensure_generated(owner_id, project_id)
    data = export_financial_xlsx(proj)
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="smartrobor-{project_id}-financials.xlsx"'},
    )


@router.post("/projects/{project_id}/export/json")
def export_json_v7(project_id: str, owner_id: str = auth_user):
    proj = _ensure_generated(owner_id, project_id)
    data = export_project_json(proj)
    return Response(
        content=data,
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="smartrobor-{project_id}-plan.json"'},
    )


@router.post("/projects/{project_id}/export/canvas")
def export_canvas_v7(project_id: str, req: ExportRequestV7 | None = None, owner_id: str = auth_user):
    req = req or ExportRequestV7()
    proj = _ensure_generated(owner_id, project_id, req.language)
    try:
        data = export_canvas_document(proj, fmt=req.canvas_format, lang=req.language)
    except RuntimeError as err:
        raise HTTPException(status_code=503, detail=str(err)) from err
    media = "application/pdf" if req.canvas_format == "pdf" else "image/png"
    ext = "pdf" if req.canvas_format == "pdf" else "png"
    return Response(
        content=data,
        media_type=media,
        headers={"Content-Disposition": f'attachment; filename="smartrobor-{project_id}-canvas.{ext}"'},
    )


@router.get("/projects/{project_id}/evaluate")
def evaluate_project_v7(project_id: str, owner_id: str = auth_user):
    proj = _ensure_generated(owner_id, project_id)
    return evaluate_business_plan(proj)


async def middleware_v7(request: Request, call_next):
    if not request.url.path.startswith("/api/v7/"):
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
