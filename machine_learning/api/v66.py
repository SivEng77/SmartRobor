"""SmartRobor AI V6.6 FastAPI Router (/api/v6_6).

Designed for clean interoperability with:
  Flutter Mobile Application -> Spring Boot Backend -> FastAPI AI Microservice
while preserving full backward compatibility with V1–V6.5 routes.
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import time
from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import Field

from src.financial_engine import Strict
from src.v6.memory import attach_session_cookie, session
from src.v6_5.survey import researcher
from src.v6_6 import VERSION
from src.v6_6.advisor import respond_v66
from src.v6_6.classification import (
    STATUS_ORDER,
    coverage_summary,
    inspect_code_descriptions,
    merged_mappings,
    save_reviewer_decision,
)
from src.v6_6.diagnostics import audit_all_models, system_status
from src.v6_6.finance import (
    FinancialValidationRequest,
    ProfileV66,
    UniversalSimulationRequest,
    financial_evidence_audit,
    simulate_universal,
    validate_financial_inputs,
)
from src.v6_6.khmer_nlu import extract_v66_intent
from src.v6_6.llm import BASELINE_MODEL, ollama_status, probe_structured_v66
from src.v6_6.rag import EvidenceSearchRequestV66, rag_component_audit, search_evidence_v66
from src.v6_6.scoring import RecommendationRequestV66, recommend_v66

router = APIRouter(prefix="/api/v6_6", tags=["SmartRobor V6.6"])
admin = Depends(researcher)
memory = Depends(session, scope="function")


class ChatRequestV66(Strict):
    message: str = Field(
        min_length=1,
        max_length=2500,
        examples=["សូមណែនាំអាជីវកម្មចំនួន ៣ នៅបាត់ដំបង មានលុយ ៥០០០ ដុល្លារ ទុកបម្រុង ១០០០ ដុល្លារ"],
    )
    language: Literal["en", "km"] | None = None
    use_llm: bool = False
    model: str = Field(default=BASELINE_MODEL, max_length=60)


class IntentRequestV66(Strict):
    message: str = Field(
        min_length=1,
        max_length=2500,
        examples=["ខ្ញុំចេះជួសជុលកុំព្យូទ័រ ហើយទំនេរតែពេលល្ងាច មានលុយ ៣០០០ ដុល្លារ"],
    )
    language: Literal["en", "km"] | None = None


class CompareRequestV66(Strict):
    profile: ProfileV66
    business_ids: list[str] = Field(default_factory=list, max_length=5)
    top_n: Literal[2, 3, 5] = 2


class ClassificationReviewRequest(Strict):
    code: str = Field(min_length=2, max_length=12)
    decision: Literal["approve", "reject", "correct", "unclassified"]
    category: str | None = Field(None, max_length=80)


class LLMProbeRequest(Strict):
    query: str = Field(min_length=1, max_length=500)
    model: str = Field(default=BASELINE_MODEL, max_length=60)


def _has_valid_research_token(x_research_token: str = Header(default="")) -> bool:
    key = os.getenv("SMARTROBOR_RESEARCH_TOKEN", "")
    return len(key) >= 32 and secrets.compare_digest(key.encode(), x_research_token.encode())


@router.get("/health")
def health_v66():
    return {
        "application": "SmartRobor AI",
        "version": VERSION,
        "engine": "6.6",
        "status": "Operational",
        "scoring_paradigm": "deterministic_multifactor_rules",
        "profitability_prediction_enabled": False,
    }


@router.post("/intent/extract")
def extract_intent_v66(req: IntentRequestV66, state=memory):
    return extract_v66_intent(req.message, current_profile=state.get("profile", {}), lang_hint=req.language)


@router.post("/chat")
def chat_v66(req: ChatRequestV66, state=memory):
    return respond_v66(
        state,
        req.message,
        lang=req.language,
        use_llm=req.use_llm,
        model=req.model,
    )


@router.post("/chat/stream")
def chat_stream_v66(req: ChatRequestV66, state=memory):
    result = respond_v66(
        state,
        req.message,
        lang=req.language,
        use_llm=req.use_llm,
        model=req.model,
    )

    def events():
        for line in result["answer"].splitlines():
            yield "event: delta\ndata: " + json.dumps(line, ensure_ascii=False) + "\n\n"
        yield (
            "event: result\ndata: "
            + json.dumps(jsonable_encoder(result), ensure_ascii=False)
            + "\n\n"
        )

    return StreamingResponse(events(), media_type="text/event-stream")


@router.post("/recommend")
def recommend_endpoint_v66(req: RecommendationRequestV66, state=memory):
    try:
        result = recommend_v66(req)
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err)) from err
    state["last"] = result["recommendations"]
    return result


@router.post("/recommend/explain")
def explain_endpoint_v66(req: RecommendationRequestV66):
    try:
        result = recommend_v66(req)
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err)) from err
    explanations = []
    for r in result["recommendations"]:
        explanations.append(
            {
                "rank": r["rank"],
                "business_id": r["business_id"],
                "business_name": r["business_name"],
                "business_name_km": r["business_name_km"],
                "suitability_score": r["suitability_score"],
                "evidence_coverage": r["evidence_coverage"],
                "data_confidence": r["data_confidence"],
                "factor_contributions": r["factor_contributions"],
                "hard_eligibility": r["hard_eligibility"],
                "risk_summary": {
                    "high_risk_count": r["risk_assessment"]["high_risk_count"],
                    "high_risk_categories": r["risk_assessment"]["high_risk_categories"],
                },
                "financial": r["financial"],
            }
        )
    return result | {"explanations": explanations}


@router.post("/recommend/compare")
def compare_endpoint_v66(req: CompareRequestV66):
    try:
        full = recommend_v66(RecommendationRequestV66(profile=req.profile, top_n=10))
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err)) from err
    rows = full["recommendations"]
    if req.business_ids:
        selected = [r for r in rows if r["business_id"] in req.business_ids]
    else:
        selected = rows[: req.top_n]
    return {
        "engine": "6.6",
        "comparison_mode": "explicit_ids" if req.business_ids else f"top_{req.top_n}",
        "returned_count": len(selected),
        "items": selected,
        "excluded": full["excluded"],
        "basis": full["basis"],
    }


@router.post("/financial/validate")
def financial_validate_v66(req: FinancialValidationRequest):
    return validate_financial_inputs(req)


@router.post("/financial/simulate")
def financial_simulate_v66(req: UniversalSimulationRequest):
    return simulate_universal(req)


@router.get("/financial/coverage")
def financial_coverage_v66():
    return financial_evidence_audit()


@router.get("/categories/classification")
def list_classifications_v66(
    page: int = Query(1, ge=1),
    size: int = Query(25, ge=1, le=200),
    status: str | None = Query(None),
    sector: str | None = Query(None),
    q: str = Query("", max_length=120),
):
    rows = merged_mappings()
    if status:
        rows = [r for r in rows if r["status"] == status]
    if sector:
        rows = [r for r in rows if r["sector"].casefold() == sector.casefold()]
    if q:
        qf = q.casefold()
        rows = [
            r
            for r in rows
            if qf in r["code"].casefold()
            or qf in (r["example"] or "").casefold()
            or qf in (r["candidate"] or "").casefold()
            or qf in (r["sector"] or "").casefold()
        ]
    start = (page - 1) * size
    return {
        "total": len(rows),
        "page": page,
        "size": size,
        "statuses": list(STATUS_ORDER),
        "items": rows[start : start + size],
    }


@router.get("/categories/classification/coverage")
def classification_coverage_v66():
    return coverage_summary()


@router.get("/categories/classification/{code}")
def inspect_classification_code_v66(code: str):
    info = inspect_code_descriptions(code)
    if info["total_records"] == 0:
        raise HTTPException(status_code=404, detail=f"Activity code '{code}' not found")
    row = next((r for r in merged_mappings() if r["code"] == code), None)
    return info | {"mapping": row}


@router.post("/categories/classification/review")
def review_classification_v66(req: ClassificationReviewRequest, actor=admin):
    try:
        return save_reviewer_decision(actor, req.code, req.decision, req.category)
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err)) from err


@router.post("/evidence/search")
def evidence_search_v66(req: EvidenceSearchRequestV66):
    try:
        return search_evidence_v66(req)
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err)) from err


@router.get("/models")
def models_info_v66():
    matrix = audit_all_models()
    ollama = ollama_status(timeout=2.0)
    rag = rag_component_audit()
    return {
        "version": VERSION,
        "scoring_paradigm": "deterministic_multifactor_rules",
        "profitability_prediction_enabled": False,
        "summary": {
            "total_artifacts": len(matrix),
            "live_operational": sum(1 for m in matrix if m["used_in_live_requests"]),
            "research_only": sum(1 for m in matrix if m["status"] == "Research only"),
            "disabled": sum(1 for m in matrix if m["status"] == "Disabled"),
        },
        "ollama": ollama,
        "rag": rag,
        "models": matrix,
    }


@router.post("/models/probe")
def probe_llm_v66(req: LLMProbeRequest, actor=admin):
    try:
        return probe_structured_v66(req.query, model=req.model)
    except Exception as err:
        raise HTTPException(
            status_code=503,
            detail=f"Local LLM probe unavailable or invalid: {type(err).__name__}",
        ) from err


@router.get("/system/status")
def system_status_v66(authorized: bool = Depends(_has_valid_research_token)):
    return system_status(include_sensitive=authorized)


@router.get("/datasets/coverage")
def datasets_coverage_v66():
    return {
        "version": VERSION,
        "financial": financial_evidence_audit(),
        "classification": coverage_summary(),
        "rag": rag_component_audit(),
        "profitability_prediction_enabled": False,
    }


async def middleware_v66(request, call_next):
    if not request.url.path.startswith("/api/v6_6/"):
        return await call_next(request)
    start = time.perf_counter()
    res = await call_next(request)
    res.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Engine": "6.6",
            "Server-Timing": f"app;dur={(time.perf_counter() - start) * 1000:.2f}",
        }
    )
    attach_session_cookie(request, res)
    return res
