"""SmartRobor AI V7.3 FastAPI Router (/api/v7_3).

Exposes:
- GET  /api/v7_3/health                    — FastAPI + real Ollama LLM health (never conflated)
- GET  /api/v7_3/llm/health                — Detailed local LLM health, latency, VRAM, fallback telemetry
- POST /api/v7_3/llm/warmup                — Explicit local qwen3:4b warmup (no downloads)
- POST /api/v7_3/chat                      — V7.3 intelligent memory + 15-factor + what-if + self-checked chat
- POST /api/v7_3/chat/stream               — V7.3 SSE streaming chat with sr6 session persistence
- POST /api/v7_3/nlu/extract               — V7.3 11-field Khmer/English NLU inspector
- GET  /api/v7_3/nlu/benchmark             — 520-utterance synthetic bilingual NLU evaluation metrics
- POST /api/v7_3/recommend                 — V7.3 15-factor personalized ranking with sector diversity
- GET  /api/v7_3/catalog                   — 115-category business knowledge catalog (paginated/filtered)
- GET  /api/v7_3/catalog/models            — 10 reusable business-model financial structures
- POST /api/v7_3/catalog/calculate         — Deterministic calculator for any of the 10 business models
- GET  /api/v7_3/catalog/{category_id}     — Detailed single category knowledge card
- GET  /api/v7_3/data/lineage              — Full Cambodian dataset lineage & limitations registry
- GET  /api/v7_3/data/moc/search           — Fast indexed FTS5 MoC discovery (no GPS fabrication)
- GET  /api/v7_3/data/entity-matches       — 166 pending MoC <-> OSM matching candidates review inspector
- POST /api/v7_3/rag/search                — V7.3 normalized Hybrid RAG with human-readable citations
- GET  /api/v7_3/rag/evaluate              — Traceable Hybrid RAG Recall@5 / Precision@5 / MRR / NDCG@5
- POST /api/v7_3/financial/scenarios       — 8-scenario deterministic Decimal suite + monetary contract
- POST /api/v7_3/financial/what-if         — Deterministic natural-language financial what-if calculator
- GET  /api/v7_3/ml/inventory              — Complete ML model inventory & annotation workflow
- GET  /api/v7_3/diagnostics               — Consolidated AI diagnostics payload for HTML dashboard
"""

from __future__ import annotations

import json
import time
import uuid
from decimal import Decimal as D
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import StreamingResponse
from pydantic import Field

from api.v66 import ChatRequestV66
from src.financial_engine import Strict
from src.v6.memory import attach_session_cookie, session
from src.v6_6.rag import EvidenceSearchRequestV66, rag_component_audit
from src.v6_6.scoring import RecommendationRequestV66
from src.v7.validation.schemas import FinancialAssumptionsV7
from src.v7_3 import ENGINE_NAME, VERSION
from src.v7_3.catalog import (
    BUSINESS_MODEL_STRUCTURES,
    build_115_category_catalog,
    calculate_model_structure_scenario,
    catalog_coverage_summary,
    get_category_detail,
)
from src.v7_3.data_intelligence import (
    get_data_lineage,
    inspect_entity_matching_candidates,
    search_moc_fast,
)
from src.v7_3.financial_qa import (
    answer_financial_what_if,
    build_default_assumptions_for_category,
    run_v73_scenario_suite,
)
from src.v7_3.khmer_nlu import evaluate_bilingual_nlu_benchmark, extract_v73_intent
from src.v7_3.llm_service import BASELINE_MODEL, get_llm_health, warmup_local_llm
from src.v7_3.memory_advisor import respond_v73
from src.v7_3.ml_research import build_v73_model_inventory, get_annotation_workflow_spec
from src.v7_3.rag_v73 import evaluate_rag_v73_benchmark, search_evidence_v73
from src.v7_3.recommendations import recommend_v73

router = APIRouter(prefix="/api/v7_3", tags=["SmartRobor V7.3 Advanced AI Intelligence"])
memory = Depends(session, scope="function")


class NLURequestV73(Strict):
    message: str = Field(min_length=1, max_length=2500)
    language: Literal["en", "km"] | None = None


class WhatIfRequestV73(Strict):
    question: str = Field(min_length=1, max_length=500)
    business_id: str = Field(default="cafe", max_length=60)
    investment_budget: float = Field(default=5000.0, ge=0)
    emergency_reserve: float = Field(default=1000.0, ge=0)
    premises: Literal["rent", "own"] = "rent"
    currency: Literal["USD", "KHR"] = "USD"
    language: Literal["en", "km"] | None = None
    assumptions: FinancialAssumptionsV7 | None = None


class ModelCalcRequestV73(Strict):
    business_model: str = Field(min_length=2, max_length=60)
    currency: Literal["USD", "KHR"] = "USD"
    equipment: float = Field(ge=0)
    inventory: float = Field(ge=0)
    setup: float = Field(ge=0)
    monthly_fixed: float = Field(ge=0)
    selling_price: float = Field(ge=0)
    variable_cost: float = Field(ge=0)
    daily_units: float = Field(ge=0)
    operating_days: int = Field(default=26, ge=1, le=31)
    working_capital_months: int = Field(default=3, ge=0, le=60)
    investment_budget: float = Field(ge=0)
    emergency_reserve: float = Field(default=0.0, ge=0)


@router.get("/health")
def health_v73():
    llm = get_llm_health()
    return {
        "application": "SmartRobor AI",
        "version": VERSION,
        "engine": ENGINE_NAME,
        "fastapi_status": "Operational",
        "llm_status": llm["status"],
        "llm_provider": llm["provider"],
        "llm_model": llm["model"],
        "llm_model_available": llm["model_available"],
        "llm_fallback_reason": llm["fallback_reason"],
        "profitability_prediction_enabled": False,
    }


@router.get("/llm/health")
def llm_health_v73(model: str = Query(default=BASELINE_MODEL, max_length=60)):
    return get_llm_health(model=model)


@router.post("/llm/warmup")
def llm_warmup_v73(model: str = Query(default=BASELINE_MODEL, max_length=60)):
    return warmup_local_llm(model=model)


@router.post("/nlu/extract")
def nlu_extract_v73(req: NLURequestV73, state=memory):
    old = {**state.get("v66_profile_extras", {}), **state.get("profile", {})}
    res = extract_v73_intent(req.message, current_profile=old, lang_hint=req.language)
    res.pop("financial_slots_decimal", None)
    return jsonable_encoder(res)


@router.get("/nlu/benchmark")
def nlu_benchmark_v73():
    return evaluate_bilingual_nlu_benchmark()


@router.post("/chat")
def chat_v73(req: ChatRequestV66, state=memory):
    return respond_v73(
        state,
        req.message,
        lang=req.language,
        use_llm=req.use_llm,
        model=req.model,
    )


@router.post("/chat/stream")
def chat_stream_v73(req: ChatRequestV66, state=memory):
    res = respond_v73(
        state,
        req.message,
        lang=req.language,
        use_llm=req.use_llm,
        model=req.model,
    )

    def events():
        for line in res["answer"].splitlines():
            yield "event: delta\ndata: " + json.dumps(line, ensure_ascii=False) + "\n\n"
        yield (
            "event: result\ndata: "
            + json.dumps(jsonable_encoder(res), ensure_ascii=False)
            + "\n\n"
        )

    return StreamingResponse(events(), media_type="text/event-stream")


@router.post("/recommend")
def recommend_endpoint_v73(req: RecommendationRequestV66):
    try:
        return recommend_v73(req)
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err)) from err


@router.get("/catalog")
def list_catalog_v73(
    sector: str | None = Query(None, max_length=60),
    business_model: str | None = Query(None, max_length=60),
    cost_status: str | None = Query(None, max_length=30),
    q: str = Query("", max_length=120),
    page: int = Query(1, ge=1),
    size: int = Query(25, ge=1, le=200),
):
    rows = build_115_category_catalog()
    if sector:
        rows = [r for r in rows if r["sector"].casefold() == sector.casefold()]
    if business_model:
        rows = [r for r in rows if r["business_model"].casefold() == business_model.casefold()]
    if cost_status:
        rows = [r for r in rows if r["startup_cost_evidence_status"].casefold() == cost_status.casefold()]
    if q.strip():
        qf = q.strip().casefold()
        rows = [
            r for r in rows
            if qf in r["name_en"].casefold() or qf in r["name_km"].casefold() or qf in r["sector"].casefold()
        ]
    start = (page - 1) * size
    return {
        "summary": catalog_coverage_summary(),
        "total": len(rows),
        "page": page,
        "size": size,
        "items": rows[start : start + size],
    }


@router.get("/catalog/models")
def list_business_models_v73():
    return {
        "total_models": len(BUSINESS_MODEL_STRUCTURES),
        "models": list(BUSINESS_MODEL_STRUCTURES.values()),
    }


@router.post("/catalog/calculate")
def calculate_model_v73(req: ModelCalcRequestV73):
    try:
        return calculate_model_structure_scenario(
            business_model=req.business_model,
            currency=req.currency,
            equipment=D(str(req.equipment)),
            inventory=D(str(req.inventory)),
            setup=D(str(req.setup)),
            monthly_fixed=D(str(req.monthly_fixed)),
            selling_price=D(str(req.selling_price)),
            variable_cost=D(str(req.variable_cost)),
            daily_units=D(str(req.daily_units)),
            operating_days=req.operating_days,
            working_capital_months=req.working_capital_months,
            investment_budget=D(str(req.investment_budget)),
            emergency_reserve=D(str(req.emergency_reserve)),
        )
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err)) from err


@router.get("/catalog/{category_id}")
def category_detail_v73(category_id: str):
    item = get_category_detail(category_id)
    if not item:
        raise HTTPException(status_code=404, detail=f"Category '{category_id}' not found")
    return item


@router.get("/data/lineage")
def data_lineage_v73():
    return get_data_lineage()


@router.get("/data/moc/search")
def moc_search_v73(
    province: str | None = Query(None, max_length=80),
    address: str = Query("", max_length=120),
    company_name: str = Query("", max_length=120),
    activity: str = Query("", max_length=120),
    category: str | None = Query(None, max_length=80),
    q: str = Query("", max_length=120),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
):
    return search_moc_fast(
        province=province,
        address=address,
        company_name=company_name,
        activity=activity,
        category=category,
        keyword=q,
        page=page,
        size=size,
    )


@router.get("/data/entity-matches")
def entity_matches_v73(
    page: int = Query(1, ge=1),
    size: int = Query(25, ge=1, le=100),
    status: str | None = Query(None, max_length=40),
):
    return inspect_entity_matching_candidates(page=page, size=size, status=status)


@router.post("/rag/search")
def rag_search_v73(req: EvidenceSearchRequestV66):
    try:
        return search_evidence_v73(req)
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err)) from err


@router.get("/rag/evaluate")
def rag_evaluate_v73():
    return evaluate_rag_v73_benchmark()


@router.post("/financial/scenarios")
def financial_scenarios_v73(assumptions: FinancialAssumptionsV7):
    try:
        return run_v73_scenario_suite(assumptions)
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err)) from err


@router.post("/financial/what-if")
def financial_what_if_v73(req: WhatIfRequestV73):
    if req.emergency_reserve > req.investment_budget:
        raise HTTPException(status_code=422, detail="Emergency reserve exceeds investment budget.")
    nlu = extract_v73_intent(req.question, lang_hint=req.language)
    if not nlu.get("what_if"):
        raise HTTPException(
            status_code=422,
            detail="Could not identify a supported what-if question (sales decrease %, rent increase, daily break-even units, target profit revenue, or zero-revenue runway).",
        )
    assump = req.assumptions or build_default_assumptions_for_category(
        business_id=req.business_id,
        premises=req.premises,
        currency=req.currency,
    )
    return answer_financial_what_if(
        what_if=nlu["what_if"],
        assumptions=assump,
        investment_budget=req.investment_budget,
        emergency_reserve=req.emergency_reserve,
        premises=req.premises,
        language=req.language or nlu["language"],
        business_label=req.business_id.replace("_", " ").title(),
    )


@router.get("/ml/inventory")
def ml_inventory_v73():
    inv = build_v73_model_inventory()
    return {
        "version": VERSION,
        "profitability_prediction_enabled": False,
        "total_models": len(inv),
        "live_count": sum(1 for m in inv if m["used_in_live_requests"]),
        "models": inv,
        "annotation_workflow": get_annotation_workflow_spec(),
    }


@router.get("/diagnostics")
def diagnostics_v73():
    llm = get_llm_health()
    rag = rag_component_audit()
    cat = catalog_coverage_summary()
    lineage = get_data_lineage()
    return {
        "version": VERSION,
        "engine": ENGINE_NAME,
        "fastapi": {"status": "Operational"},
        "llm": llm,
        "rag": rag,
        "catalog_coverage": {
            "total_categories": cat["total_categories"],
            "simulated_templates": cat["simulated_templates"],
            "verified_templates": cat["verified_templates"],
            "unknown_startup_cost_categories": cat["unknown_startup_cost_categories"],
            "business_models_supported": cat["business_models_supported"],
        },
        "datasets": {
            "lineage_sources": lineage["sources_count"],
            "moc_companies": 30874,
            "moc_activities": 120009,
            "osm_mapped": 18134,
            "pending_entity_matches": 166,
            "provinces": 25,
        },
        "profitability_prediction_enabled": False,
    }


async def middleware_v73(request: Request, call_next):
    if not request.url.path.startswith("/api/v7_3/"):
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
    attach_session_cookie(request, response)
    return response
