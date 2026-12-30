"""Private service HTTP boundary."""

import json
import logging
import os
import secrets
import time
import uuid

import pandas as pd
from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, model_validator

from api.dashboard import FILES
from src.financial_engine import Finance, Strict, calculate, scenarios
from src.geographic_engine import (
    Location,
    areas,
    market,
    nearby,
    project,
    province,
)
from src.recommendation_engine_v2 import (
    Profile,
    catalog,
    km_names,
    prediction,
    recommend,
    settings,
)
from src.recommendation_engine import economic, root
from functools import lru_cache
from src.core.runtime_assets import is_valid_runtime_file, require_runtime_assets, resolve_dataset_path
from src.risk_engine import assess

_GRID_REL = "datasets/v2/grid.csv"


@lru_cache(1)
def _load_grid() -> pd.DataFrame:
    require_runtime_assets("Legacy V2 spatial grid", (_GRID_REL,))
    return pd.read_csv(resolve_dataset_path(_GRID_REL)).set_index(["east", "north"])


router = APIRouter(prefix="/api/v2")


class Result(BaseModel):
    model_config = ConfigDict(extra="allow", allow_inf_nan=False)
    status: str = "success"
    engine_version: str = settings["engine_version"]
    dataset_version: str = settings["dataset_version"]


class FinancialResult(BaseModel):
    model_config = ConfigDict(extra="allow")
    currency: str
    startup_cost: float
    monthly_fixed_cost: float
    working_capital: float
    total_required: float
    funding_gap: float
    break_even_revenue: float | None
    remaining_available_budget: float
    net_profit: float | None
    operating_profit: float | None
    closing_cash_12m: list[float] | None


class Market(BaseModel):
    model_config = ConfigDict(extra="allow")
    nearby_competitors: int
    radius_m: int
    counts_by_radius: dict[str, int]
    coverage: str


class Risk(BaseModel):
    level: str
    factors: list[dict[str, str]]
    uncertainty: list[str]


class Health(Result):
    provinces: int
    profiles: int
    cells: int


class ModelInfo(Result):
    prediction: dict
    mode: str


class Categories(Result):
    categories: list[dict[str, str]]


class Provinces(Result):
    provinces: list[str]


class RiskReport(Result):
    risk: Risk
    financial_source: str


class Competition(Result):
    market: Market
    province: str
    attribution: str


class LocationReport(Result):
    province: str
    validated_level: str
    nearby_pois: int
    category_counts: dict[str, int]
    coverage: str
    establishments: int
    people_engaged: int
    census_year: int


class Cluster(Result):
    cluster: int | None = None
    reason: str | None = None
    cell_counts: dict[str, int] | None = None


class PredictionReport(Result):
    prediction: dict


class Item(BaseModel):
    rank: int
    category: str
    business_name: str
    business_name_km: str
    suitability_score: float = Field(ge=0, le=100)
    evidence_coverage_pct: float
    effective_weights: dict[str, float]
    score_breakdown: dict[str, float | None]
    financial: FinancialResult
    risk: Risk
    prediction: dict
    market: Market
    data_quality: dict
    reasons: list[str]
    limitations: list[str]
    recommended_actions: list[str]


class Ranking(Result):
    excluded: dict[str, list[str]]
    province: str
    prediction: dict
    reason: str | None = None
    attribution: str = "? OpenStreetMap contributors"
    recommendations: list[Item]
    total_recommendations: int
    currency: str
    available_budget: float
    mode: str


class Analysis(Result):
    scenarios: dict[str, FinancialResult]
    financial_source: str


class Category(Location):
    category: str

    @model_validator(mode="after")
    def known(self):
        if self.category not in catalog:
            raise ValueError("Unknown category")
        return self


class Compare(Profile):
    categories_to_compare: list[str] = Field(min_length=2, max_length=12)

    @model_validator(mode="after")
    def known(self):
        names = set(self.categories_to_compare)
        if (
            len(names) != len(self.categories_to_compare)
            or names - catalog.keys()
            or names.intersection(self.excluded_categories)
        ):
            raise ValueError("Choose distinct included categories")
        return self


@router.get("/health")
def health() -> Health:
    cells = len(_load_grid()) if is_valid_runtime_file(_GRID_REL) else 0
    return Health(
        status="healthy" if areas and catalog else "degraded",
        provinces=len(areas),
        profiles=len(catalog),
        cells=cells,
    )


@router.get("/model-info")
def model_info() -> ModelInfo:
    return ModelInfo(prediction=prediction, mode="SIMULATION")


@router.get("/categories")
def categories() -> Categories:
    return Categories(
        categories=[
            dict(category=k, name=v["business"], name_km=km_names[k])
            for k, v in catalog.items()
        ]
    )


@router.get("/provinces")
def provinces() -> Provinces:
    return Provinces(provinces=sorted(areas))


@router.post("/recommend")
def ranking(q: Profile) -> Ranking:
    return Ranking(**recommend(q))


@router.post("/compare-businesses")
def compare(q: Compare) -> Ranking:
    return Ranking(**recommend(q, q.categories_to_compare))


@router.post("/financial-analysis")
def finance(q: Finance) -> Analysis:
    return Analysis(scenarios=scenarios(q), financial_source="USER_PROVIDED")


@router.post("/risk-assessment")
def risk(q: Finance) -> RiskReport:
    return RiskReport(
        risk=assess(calculate(q), float(q.monthly_rent)),
        financial_source="USER_PROVIDED",
    )


@router.post("/competition-analysis")
def competition(q: Category) -> Competition:
    return Competition(
        province=province(q),
        market=market(q, q.category),
        attribution="© OpenStreetMap contributors",
    )


@router.post("/location-analysis")
def location(q: Location) -> LocationReport:
    name = province(q)
    n, counts, duplicates = nearby(q.latitude, q.longitude, q.radius_m)
    row = economic[economic.province == name].iloc[0]
    return LocationReport(
        province=name,
        validated_level="province",
        nearby_pois=n,
        category_counts=counts,
        co_located_extra_records=duplicates,
        coverage="UNVERIFIED" if n else "NO_RECORDS",
        census_year=2022,
        establishments=int(row.total_establishments),
        people_engaged=int(row.total_persons_engaged),
    )


@router.post("/business-cluster")
def cluster(q: Location) -> Cluster:
    province(q)
    g = _load_grid()
    key = tuple(int(v // 1000) for v in project.transform(q.longitude, q.latitude))
    if key not in g.index:
        return Cluster(status="unavailable", reason="No qualifying grid cell")
    return Cluster(
        method="Exploratory KMeans 2",
        cluster=int(g.loc[key, "cluster"]),
        cell_counts=g.loc[key].drop("cluster").to_dict(),
    )


@router.post("/profitability-prediction")
def predict(q: Strict) -> PredictionReport:
    return PredictionReport(status="unavailable", prediction=prediction)


def install(app: FastAPI):
    app.include_router(router)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings["origins"],
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.exception_handler(RequestValidationError)
    async def invalid(req: Request, exc: RequestValidationError):
        return JSONResponse(
            {
                "detail": [
                    dict(loc=e["loc"], msg=e["msg"], type=e["type"])
                    for e in exc.errors()
                ]
            },
            422,
        )

    @app.exception_handler(ValueError)
    async def value_error(req: Request, exc: ValueError):
        return JSONResponse(
            {
                "detail": str(exc)
                if str(exc)
                in ["Unknown province", "Coordinates outside requested census province"]
                else "Invalid data"
            },
            422,
        )

    @app.middleware("http")
    async def trace(req: Request, call_next):
        start = time.perf_counter()
        rid = uuid.uuid4().hex
        token = os.getenv("SMARTROBOR_TOKEN")
        try:
            if (
                token
                and req.method != "OPTIONS"
                and not (req.method == "GET" and req.url.path in FILES)
                and not secrets.compare_digest(
                    req.headers.get("authorization", "").encode(),
                    ("Bearer " + token).encode(),
                )
            ):
                res = JSONResponse({"detail": "Unauthorized"}, 401)
            else:
                res = await call_next(req)
        except Exception:
            res = JSONResponse({"detail": "Internal service error"}, 500)
        res.headers["X-Request-ID"] = rid
        logging.getLogger("uvicorn.error").info(
            json.dumps(
                dict(
                    id=rid,
                    route=getattr(req.scope.get("route"), "path", None),
                    status=res.status_code,
                    ms=round((time.perf_counter() - start) * 1000, 2),
                )
            )
        )
        return res
