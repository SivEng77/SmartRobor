"""Phase 14: Additive SmartRobor AI V7.5.0 FastAPI Router (/api/v7_5).

Exposes exact 11 additive V7.5 endpoints while keeping ALL 206 existing API paths untouched:
  1. POST /api/v7_5/recommend
  2. POST /api/v7_5/profile/validate
  3. POST /api/v7_5/business/compare
  4. POST /api/v7_5/financial/scenarios
  5. POST /api/v7_5/financial/what-if
  6. POST /api/v7_5/market/analyze
  7. POST /api/v7_5/risk/assess
  8. POST /api/v7_5/action-plan
  9. POST /api/v7_5/chat
 10. GET  /api/v7_5/businesses
 11. GET  /api/v7_5/diagnostics
"""

from __future__ import annotations

import logging
import time
import uuid
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import Field

from src.core.runtime_assets import inspect_runtime_assets, require_runtime_assets
from src.financial_engine import Strict
from src.v6.memory import attach_session_cookie, session
from src.v6_6.rag import rag_component_audit
from src.v7_3.llm_service import BASELINE_MODEL, get_llm_health
from src.v7_5 import (
    BASELINE_RUNTIME_VERSION,
    ENGINE_NAME,
    PROFITABILITY_PREDICTION_ENABLED,
    RESEARCH_BASELINE_VERSION,
    VERSION,
)
from src.v7_5.advisor import respond_v75
from src.v7_5.catalog import build_v75_opportunities, catalog_v75_summary
from src.v7_5.engine import DEFAULT_WEIGHTS_15, recommend_v75
from src.v7_5.financial_scenarios import compute_v75_financial_scenarios, run_v75_what_if
from src.v7_5.location_market import (
    analyze_location_market,
    recount_moc_and_osm_database,
    search_moc_intelligence,
)
from src.v7_5.profiling import ExchangeRateV75, UserProfileV75, validate_and_enrich_profile
from src.v7_5.risk_compare_plan import (
    assess_business_risks,
    compare_businesses_v75,
    generate_30_day_action_plan,
)

logger = logging.getLogger("smartrobor.v7_5")
router = APIRouter(prefix="/api/v7_5", tags=["SmartRobor V7.5 Personalized Decision Support"])
memory = Depends(session, scope="function")


class RecommendRequestV75(Strict):
    profile: UserProfileV75
    top_n: Literal[1, 2, 3, 5, 10] = 5
    weights: dict[str, float] | None = None
    include_rag_evidence: bool = True


class ProfileValidateRequestV75(Strict):
    profile: UserProfileV75
    existing_state: dict[str, Any] | None = None
    explicit_updates: dict[str, Any] | None = None


class CompareRequestV75(Strict):
    business_ids: list[str] = Field(min_length=2, max_length=5)
    profile: UserProfileV75 | None = None


class FinancialScenariosRequestV75(Strict):
    business_id: str = Field(default="cafe", max_length=60)
    investment_budget: float = Field(default=5000.0, ge=0, le=100_000_000_000)
    emergency_reserve: float = Field(default=1000.0, ge=0, le=100_000_000_000)
    premises: Literal["rent", "own", "home", "mobile", "online"] = "rent"
    currency: Literal["USD", "KHR"] = "USD"
    exchange_rate: ExchangeRateV75 | None = None
    overrides: dict[str, Any] | None = None


class WhatIfRequestV75(Strict):
    what_if_type: Literal[
        "rent_increase_pct",
        "sales_decrease_pct",
        "hire_employee",
        "reduce_starting_capital",
        "own_equipment",
        "start_from_home",
        "change_location",
    ]
    business_id: str = Field(default="cafe", max_length=60)
    investment_budget: float = Field(default=5000.0, ge=0, le=100_000_000_000)
    emergency_reserve: float = Field(default=1000.0, ge=0, le=100_000_000_000)
    premises: Literal["rent", "own", "home", "mobile", "online"] = "rent"
    currency: Literal["USD", "KHR"] = "USD"
    province: str | None = Field(default=None, max_length=80)
    exchange_rate: ExchangeRateV75 | None = None
    overrides: dict[str, Any] | None = None
    parameter: float | str | None = None
    language: Literal["km", "en"] = "km"


class MarketAnalyzeRequestV75(Strict):
    province: str | None = Field(default=None, max_length=80)
    district: str | None = Field(default=None, max_length=80)
    commune: str | None = Field(default=None, max_length=80)
    latitude: float | None = Field(default=None, ge=9.5, le=15.0)
    longitude: float | None = Field(default=None, ge=102.0, le=108.0)
    radius_m: Literal[500, 1000, 3000, 5000, 10000] = 1000
    business_id: str | None = Field(default=None, max_length=60)
    category_query: str | None = Field(default=None, max_length=80)
    moc_query: str | None = Field(default=None, max_length=120)
    moc_registration_id: str | None = Field(default=None, max_length=60)
    moc_mode: Literal["search", "similar", "suppliers", "partners"] = "search"


class RiskAssessRequestV75(Strict):
    business_id: str = Field(min_length=1, max_length=60)
    profile: UserProfileV75 | None = None


class ActionPlanRequestV75(Strict):
    business_id: str = Field(min_length=1, max_length=60)
    profile: UserProfileV75 | None = None
    language: Literal["km", "en"] | None = None


class ChatRequestV75(Strict):
    message: str = Field(min_length=1, max_length=2500)
    language: Literal["km", "en"] | None = None
    use_llm: bool = False
    model: str = Field(default=BASELINE_MODEL, max_length=60)


@router.post("/recommend")
def recommend_endpoint_v75(req: RecommendRequestV75):
    # Fail closed with HTTP 503 if required external ML datasets are missing (never fabricate recommendations).
    require_runtime_assets("SmartRobor AI V7.5 recommendation engine")
    try:
        return recommend_v75(
            profile=req.profile,
            top_n=req.top_n,
            weights=req.weights,
            include_rag_evidence=req.include_rag_evidence,
        )
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err)) from err


@router.post("/profile/validate")
def profile_validate_v75(req: ProfileValidateRequestV75):
    try:
        return validate_and_enrich_profile(
            req.profile,
            existing_state=req.existing_state,
            explicit_updates=req.explicit_updates,
        )
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err)) from err


@router.post("/business/compare")
def business_compare_v75(req: CompareRequestV75):
    require_runtime_assets("SmartRobor AI V7.5 business comparison")
    try:
        return compare_businesses_v75(
            business_ids=req.business_ids,
            profile=req.profile,
        )
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err)) from err


@router.post("/financial/scenarios")
def financial_scenarios_v75(req: FinancialScenariosRequestV75):
    try:
        return compute_v75_financial_scenarios(
            business_id=req.business_id,
            investment_budget=req.investment_budget,
            emergency_reserve=req.emergency_reserve,
            premises=req.premises,
            currency=req.currency,
            exchange_rate=req.exchange_rate.model_dump() if req.exchange_rate else None,
            overrides=req.overrides,
        )
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err)) from err


@router.post("/financial/what-if")
def financial_what_if_v75(req: WhatIfRequestV75):
    try:
        return run_v75_what_if(
            what_if_type=req.what_if_type,
            business_id=req.business_id,
            investment_budget=req.investment_budget,
            emergency_reserve=req.emergency_reserve,
            premises=req.premises,
            currency=req.currency,
            province=req.province,
            exchange_rate=req.exchange_rate.model_dump() if req.exchange_rate else None,
            overrides=req.overrides,
            parameter=req.parameter,
            language=req.language,
        )
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err)) from err


@router.post("/market/analyze")
def market_analyze_v75(req: MarketAnalyzeRequestV75):
    require_runtime_assets("SmartRobor AI V7.5 market analyzer")
    try:
        loc_res = analyze_location_market(
            province=req.province,
            district=req.district,
            commune=req.commune,
            latitude=req.latitude,
            longitude=req.longitude,
            radius_m=req.radius_m,
            business_id=req.business_id,
            category_query=req.category_query,
        )
        if req.moc_query or req.moc_registration_id:
            loc_res["moc_directory_search"] = search_moc_intelligence(
                query=req.moc_query or "",
                registration_id=req.moc_registration_id or "",
                province=req.province,
                business_id=req.business_id,
                mode=req.moc_mode,
                size=15,
            )
        return loc_res
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err)) from err


@router.post("/risk/assess")
def risk_assess_v75(req: RiskAssessRequestV75):
    try:
        return assess_business_risks(
            business_id=req.business_id,
            profile=req.profile,
        )
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err)) from err


@router.post("/action-plan")
def action_plan_v75(req: ActionPlanRequestV75):
    try:
        return generate_30_day_action_plan(
            business_id=req.business_id,
            profile=req.profile,
            language=req.language,
        )
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err)) from err


@router.post("/chat")
def chat_v75(req: ChatRequestV75, state=memory):
    return respond_v75(
        state,
        req.message,
        lang=req.language,
        use_llm=req.use_llm,
        model=req.model,
    )


@router.get("/businesses")
def list_businesses_v75(
    category: str | None = Query(None, max_length=60),
    mode: str | None = Query(None, max_length=30),
    evidence_quality: str | None = Query(None, max_length=40),
    q: str = Query("", max_length=120),
    moc_query: str = Query("", max_length=120),
    moc_registration_id: str = Query("", max_length=60),
    moc_province: str | None = Query(None, max_length=80),
):
    require_runtime_assets("SmartRobor AI V7.5 business catalog")
    if moc_query.strip() or moc_registration_id.strip():
        return search_moc_intelligence(
            query=moc_query,
            registration_id=moc_registration_id,
            province=moc_province,
            size=20,
        )
    rows = build_v75_opportunities()
    if category:
        rows = [r for r in rows if r["category"].casefold() == category.casefold()]
    if mode:
        rows = [r for r in rows if mode.casefold() in [m.casefold() for m in r["supported_modes"]]]
    if evidence_quality:
        rows = [r for r in rows if r["evidence_quality"].casefold() == evidence_quality.casefold()]
    if q.strip():
        qf = q.strip().casefold()
        rows = [
            r for r in rows
            if qf in r["name_en"].casefold()
            or qf in r["name_km"].casefold()
            or qf in r["category"].casefold()
            or qf in r["subcategory"].casefold()
        ]
    return {
        "version": VERSION,
        "summary": catalog_v75_summary(),
        "total": len(rows),
        "items": rows,
    }


@router.get("/diagnostics")
def diagnostics_v75():
    llm = get_llm_health()
    rag = rag_component_audit()
    assets = inspect_runtime_assets()
    if assets["ready"]:
        db_counts = recount_moc_and_osm_database()
        datasets_info = {
            "moc_registered_companies": db_counts["moc_registered_companies"],
            "moc_business_activities": db_counts["moc_business_activities"],
            "osm_mapped_businesses": db_counts["osm_mapped_businesses"],
            "jurisdictions_supported": db_counts["jurisdictions_supported"],
        }
        catalog_info = catalog_v75_summary()
    else:
        datasets_info = {
            "status": "datasets_missing",
            "missing_artifacts": assets["missing_artifacts"],
        }
        catalog_info = {"status": "unavailable", "reason": "Required external datasets are not provisioned"}
    return {
        "version": VERSION,
        "engine": ENGINE_NAME,
        "baseline_runtime_version": BASELINE_RUNTIME_VERSION,
        "research_baseline_version": RESEARCH_BASELINE_VERSION,
        "fastapi": {"status": "Operational" if assets["ready"] else "Degraded (datasets missing)"},
        "runtime_assets": assets,
        "llm": llm,
        "rag": rag,
        "catalog": catalog_info,
        "datasets": datasets_info,
        "weights_15": DEFAULT_WEIGHTS_15,
        "profitability_prediction_enabled": PROFITABILITY_PREDICTION_ENABLED,
    }


async def middleware_v75(request: Request, call_next):
    if not request.url.path.startswith("/api/v7_5/"):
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
    logger.info("v7_5 %s %s status=%s dur_ms=%.2f req_id=%s", request.method, request.url.path, response.status_code, dur_ms, req_id)
    return response
