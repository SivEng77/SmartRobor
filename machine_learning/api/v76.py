"""SmartRobor AI V7.6.0 Additive FastAPI Router (/api/v7_6).

Adds 4 clean V7.6 endpoints while preserving ALL 217 existing API paths untouched (221 total):
  1. POST /api/v7_6/chat         — Multi-turn Khmer/English conversational business advisor
  2. POST /api/v7_6/nlu/analyze  — Bilingual Khmer normalization, 23-entity extraction & 36-intent routing
  3. POST /api/v7_6/rag/search   — Advanced RRF Hybrid RAG with 5-method selector & metadata filters
  4. GET  /api/v7_6/diagnostics  — Live V7.6 conversational AI, RAG, Ollama & dataset health diagnostics
"""

from __future__ import annotations

import logging
import time
import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import Field

from src.financial_engine import Strict
from src.v6.memory import attach_session_cookie, session
from src.v7_3.llm_service import BASELINE_MODEL, get_llm_health
from src.v7_5.catalog import catalog_v75_summary
from src.v7_5.location_market import recount_moc_and_osm_database
from src.v7_6 import (
    BASELINE_RUNTIME_VERSION,
    ENGINE_NAME,
    PROFITABILITY_PREDICTION_ENABLED,
    RESEARCH_BASELINE_VERSION,
    VERSION,
)
from src.v7_6.advisor_v76 import respond_v76
from src.v7_6.intent_router import ALL_36_INTENTS, classify_intents_v76
from src.v7_6.rag_v76 import kb_inventory_v76, search_rag_v76

logger = logging.getLogger("smartrobor.v7_6")
router = APIRouter(prefix="/api/v7_6", tags=["SmartRobor V7.6 Conversational AI & Bilingual RAG"])
memory = Depends(session, scope="function")


class ChatRequestV76(Strict):
    message: str = Field(min_length=1, max_length=2500)
    language: Literal["km", "en"] | None = None
    response_mode: Literal["concise", "detailed", "beginner", "research"] = "detailed"
    use_llm: bool = False
    model: str = Field(default=BASELINE_MODEL, max_length=60)
    top_n: Literal[1, 2, 3, 5, 10] = 5
    use_semantic_intent: bool = False


class NluAnalyzeRequestV76(Strict):
    message: str = Field(min_length=1, max_length=2500)
    has_prior_recs: bool = False
    use_semantic_fallback: bool = False


class RagSearchRequestV76(Strict):
    query: str = Field(min_length=1, max_length=600)
    method: Literal["bm25_only", "dense_only", "existing_hybrid", "rrf_hybrid", "rrf_filtered"] = "rrf_filtered"
    k: int = Field(default=5, ge=1, le=15)
    province: str | None = Field(default=None, max_length=80)
    sector: str | None = Field(default=None, max_length=80)
    source_type: str | None = Field(default=None, max_length=60)
    language: Literal["km", "en"] | None = None


@router.post("/chat")
def chat_v76(req: ChatRequestV76, state=memory):
    try:
        return respond_v76(
            state,
            req.message,
            language=req.language,
            response_mode=req.response_mode,
            use_llm=req.use_llm,
            model=req.model,
            top_n=req.top_n,
            use_semantic_intent=req.use_semantic_intent,
        )
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err)) from err


@router.post("/nlu/analyze")
def nlu_analyze_v76(req: NluAnalyzeRequestV76):
    res = classify_intents_v76(
        req.message,
        has_prior_recs=req.has_prior_recs,
        use_semantic_fallback=req.use_semantic_fallback,
    )
    return {
        "version": VERSION,
        "engine": ENGINE_NAME,
        "supported_intent_count": len(ALL_36_INTENTS),
        **res,
    }


@router.post("/rag/search")
def rag_search_v76(req: RagSearchRequestV76):
    return search_rag_v76(
        req.query,
        method=req.method,
        k=req.k,
        province=req.province,
        sector=req.sector,
        source_type=req.source_type,
        language=req.language,
    )


@router.get("/diagnostics")
def diagnostics_v76():
    llm = get_llm_health()
    kb = kb_inventory_v76()
    db_counts = recount_moc_and_osm_database()
    return {
        "version": VERSION,
        "engine": ENGINE_NAME,
        "baseline_runtime_version": BASELINE_RUNTIME_VERSION,
        "research_baseline_version": RESEARCH_BASELINE_VERSION,
        "fastapi": {"status": "Operational"},
        "llm": llm,
        "rag_v76": kb,
        "supported_intents": len(ALL_36_INTENTS),
        "catalog": catalog_v75_summary(),
        "datasets": {
            "moc_registered_companies": db_counts["moc_registered_companies"],
            "moc_business_activities": db_counts["moc_business_activities"],
            "osm_mapped_businesses": db_counts["osm_mapped_businesses"],
            "jurisdictions_supported": db_counts["jurisdictions_supported"],
        },
        "profitability_prediction_enabled": PROFITABILITY_PREDICTION_ENABLED,
    }


async def middleware_v76(request: Request, call_next):
    if not request.url.path.startswith("/api/v7_6/"):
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
    logger.info("v7_6 %s %s status=%s dur_ms=%.2f req_id=%s", request.method, request.url.path, response.status_code, dur_ms, req_id)
    return response
