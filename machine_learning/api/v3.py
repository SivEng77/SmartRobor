"""SmartRobor exploratory endpoints."""

import json

import pandas as pd
from fastapi import APIRouter

from api.v2 import Category, Compare
from src.opportunity import cfg, opportunity, report
from src.recommendation_engine_v3 import Profile, recommend

router = APIRouter(prefix="/api/v3", tags=["SmartRobor v3"])


@router.get("/datasets")
def datasets():
    return {
        "engine_version": "3.0.0",
        "snapshot": "2026-12-18",
        "datasets": json.loads(
            pd.read_csv(report / "dataset_utilization.csv").to_json(orient="records")
        ),
        "weights": cfg["weights"],
        "hypotheses": cfg["rules"],
        "active_features": [
            "budget",
            "preference",
            "competition",
            "proximity",
            "access",
        ],
        "profitability_enabled": False,
    }


@router.post("/location-intelligence")
def location(q: Category):
    return opportunity(q, q.category)


@router.post("/recommend")
def rank(q: Profile):
    return recommend(q)


@router.post("/compare-businesses")
def compare(q: Compare):
    return recommend(q, q.categories_to_compare)
