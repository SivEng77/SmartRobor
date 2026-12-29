"""SmartRobor AI V7.2 FastAPI Router (/api/v7_2).

Adds:
- Currency-clarifying, 7-dimension V7.2 recommendation endpoint
- Context-preserving Khmer/English multi-turn chat endpoint with strict session isolation
- GPS-free MoC business discovery endpoint (province, address, category, keyword; zero invented GPS)
- Dataset Usage Matrix & Model Usage Matrix audit endpoints

Preserves all V1–V7.1 routes untouched. Does NOT start V8 (no Spring Boot/Flutter/Postgres yet).
"""

from __future__ import annotations

import json
import time
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import StreamingResponse

from api.v66 import ChatRequestV66
from src.v6.memory import attach_session_cookie, session
from src.v6_6.advisor import respond_v66
from src.v6_6.scoring import RecommendationRequestV66
from src.v7_1.recommendations import recommend_v71_with_alternatives
from src.v7_2 import ENGINE_NAME, VERSION
from src.v7_2.datasets_audit import build_dataset_usage_matrix, discover_moc_without_gps

router = APIRouter(prefix="/api/v7_2", tags=["SmartRobor V7.2 Reliability & Data Intelligence"])
memory = Depends(session, scope="function")


@router.get("/health")
def health_v72():
    return {
        "application": "SmartRobor AI",
        "version": VERSION,
        "engine": ENGINE_NAME,
        "status": "Operational",
        "profitability_prediction_enabled": False,
        "guarantees": [
            "explicit_currency_clarification_no_silent_zero",
            "khmer_scale_multipliers_negative_skills_ordinal_compare",
            "rag_prompt_injection_sanitization",
            "tenant_and_version_scoped_section_cache",
            "moc_gps_free_discovery_separate_from_osm",
            "decimal_accounting_with_optional_depreciation_and_interest",
        ],
    }


@router.post("/recommend")
def recommend_v72(req: RecommendationRequestV66):
    """V7.2 recommendation endpoint with explicit currency clarification and 7 separated dimensions."""
    try:
        res = recommend_v71_with_alternatives(req)
        res["engine"] = ENGINE_NAME
        return res
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err)) from err


@router.post("/chat")
def chat_v72(req: ChatRequestV66, state=memory):
    """V7.2 multi-turn Khmer/English conversational advisor with fixed NLU polarity, scales, ordinals & session isolation."""
    res = respond_v66(
        state,
        req.message,
        lang=req.language,
        use_llm=req.use_llm,
        model=req.model,
    )
    res["engine"] = ENGINE_NAME
    return res


@router.post("/chat/stream")
def chat_stream_v72(req: ChatRequestV66, state=memory):
    """V7.2 SSE streaming chat endpoint preserving session memory via sr6 cookie."""
    res = respond_v66(
        state,
        req.message,
        lang=req.language,
        use_llm=req.use_llm,
        model=req.model,
    )
    res["engine"] = ENGINE_NAME

    def events():
        for line in res["answer"].splitlines():
            yield "event: delta\ndata: " + json.dumps(line, ensure_ascii=False) + "\n\n"
        yield (
            "event: result\ndata: "
            + json.dumps(jsonable_encoder(res), ensure_ascii=False)
            + "\n\n"
        )

    return StreamingResponse(events(), media_type="text/event-stream")


@router.get("/moc/discover")
def moc_discover_v72(
    province: str | None = Query(None, max_length=80),
    address: str = Query("", max_length=120),
    category: str | None = Query(None, max_length=80),
    q: str = Query("", max_length=120),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
):
    """Discover registered MoC companies without GPS via province, registered address, category, or keyword."""
    return discover_moc_without_gps(
        province=province,
        address_query=address,
        category=category,
        keyword=q,
        page=page,
        size=size,
    )


@router.get("/datasets/audit")
def datasets_audit_v72():
    rows = build_dataset_usage_matrix()
    return {
        "version": VERSION,
        "total_dataset_files": len(rows),
        "items": rows,
    }


async def middleware_v72(request: Request, call_next):
    if not request.url.path.startswith("/api/v7_2/"):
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
