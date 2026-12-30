"""Evidence-limited physical business screening."""

import math
from typing import Literal

import yaml
from pydantic import Field, model_validator

from src.core.runtime_assets import require_runtime_assets
from src.explanation_engine import explain
from src.financial_engine import Amount, Budget, Finance, calculate
from src.geographic_engine import Location, market, nearby, province
from src.recommendation_engine import business_data, root
from src.risk_engine import assess

settings = yaml.safe_load((root / "config/settings.yaml").read_text())
weights = yaml.safe_load((root / "config/scoring_weights.yaml").read_text())
km_names = dict(
    zip(
        "cafe restaurant hotel pharmacy convenience supermarket fast_food clothes car_repair guest_house clinic bar".split(),
        "ហាងកាហ្វេ ភោជនីយដ្ឋាន សណ្ឋាគារ ឱសថស្ថាន ហាងលក់ទំនិញ ផ្សារទំនើប ហាងអាហាររហ័ស ហាងសម្លៀកបំពាក់ ហាងជួសជុលរថយន្ត ផ្ទះសំណាក់ គ្លីនិក បារ".split(),
    )
)


def validate_weights(w):
    if (
        set(w)
        != set(
            "budget profitability demand competition income experience preference".split()
        )
        or any(not math.isfinite(v) or v < 0 for v in w.values())
        or sum(w.values()) != 100
        or not w["budget"]
    ):
        raise ValueError("Invalid weights")


validate_weights(weights)
prediction = dict(
    available=False,
    model_version=None,
    profitability_probability=None,
    reason="No validated pre-launch outcome model",
)
catalog = {r["category"]: r for r in business_data.to_dict("records")}


class Profile(Location, Budget):
    max_monthly_rent: Amount
    available_space: float = Field(gt=0, le=1e8)
    experience_years: float | None = Field(None, ge=0, le=100)
    experience_level: (
        Literal["BEGINNER", "INTERMEDIATE", "ADVANCED", "EXPERT"] | None
    ) = None
    business_type: Literal["PHYSICAL", "ONLINE", "HYBRID"] = "PHYSICAL"
    business_goal: str | None = None
    risk_tolerance: Literal["LOW", "MEDIUM", "HIGH"] = "MEDIUM"
    preferred_categories: list[str] = []
    excluded_categories: list[str] = []
    top_n: int = Field(5, ge=1, le=12)
    language: Literal["km", "en"] = "en"

    @model_validator(mode="after")
    def categories(self):
        for a in (self.preferred_categories, self.excluded_categories):
            a[:] = sorted(set(v.lower() for v in a))
            if set(a) - catalog.keys():
                raise ValueError("Unknown category")
        if set(self.preferred_categories) & set(self.excluded_categories):
            raise ValueError("Conflicting preferences")
        return self


def score(values: dict, w: dict) -> tuple:
    used = {k: w[k] for k, v in values.items() if v is not None}
    coverage = sum(used.values())
    return (
        round(sum(values[k] * v for k, v in used.items()) / coverage, 2),
        coverage,
        {k: v / coverage for k, v in used.items()},
    )


def recommend(
    q: Profile, compare: list[str] | None = None, *, require_poi: bool = True
) -> dict:
    require_runtime_assets(
        "V2 recommendation engine",
        (
            "datasets/processed/business_market_analysis_simulated.csv",
            "datasets/processed/poi_clean.csv",
            "datasets/raw/economic_census_2022.sqlite",
        ),
    )
    name = province(q)
    available = float(q.investment_budget - q.emergency_reserve)
    result = dict(
        mode="SIMULATION",
        currency=q.currency,
        available_budget=available,
        province=name,
        total_recommendations=0,
        recommendations=[],
        excluded={},
        prediction=prediction,
    )
    if (
        q.currency != "USD"
        or q.business_type != "PHYSICAL"
        or (require_poi and not nearby(q.latitude, q.longitude, q.radius_m)[0])
    ):
        return result | dict(
            status="unavailable",
            reason="Requires physical USD profiles and at least one local POI record",
        )
    rows = []
    for cat in compare or catalog:
        row = catalog[cat]
        if cat in q.excluded_categories:
            continue
        if (
            row.get("currency") != q.currency
            or row.get("data_source") != "SIMULATED"
            or any(
                row.get(k) is None or not math.isfinite(row[k])
                for k in [
                    "minimum_space",
                    "equipment_cost",
                    "setup_cost",
                    "initial_inventory",
                    "monthly_rent",
                    "monthly_salary",
                    "monthly_utilities",
                    "other_monthly_cost",
                    "contribution_margin",
                ]
            )
        ):
            result["excluded"][cat] = ["MISSING_PROFILE"]
            continue
        f = calculate(
            Finance(
                **q.model_dump(include=set(Budget.model_fields)),
                **{
                    k: row[k]
                    for k in Finance.model_fields
                    if k in row and k not in Budget.model_fields
                },
            )
        )
        fails = [
            k
            for k, v in [
                ("budget", f["funding_gap"] > 0),
                ("rent", row["monthly_rent"] > q.max_monthly_rent),
                ("space", row["minimum_space"] > q.available_space),
            ]
            if v
        ]
        if fails:
            result["excluded"][cat] = fails
            if compare:
                result.setdefault("ineligible", {})[cat] = f
            continue
        m = market(q, cat)
        values = dict.fromkeys(weights)
        values["budget"] = (
            100 * f["remaining_available_budget"] / available if available else 0
        )
        if q.preferred_categories:
            values["preference"] = 100 * int(cat in q.preferred_categories)
        s, coverage, active = score(values, weights)
        rows.append(
            dict(
                category=cat,
                business_name=row["business"],
                business_name_km=km_names[cat],
                financial=f,
                market=m,
                risk=assess(
                    f,
                    row["monthly_rent"],
                    m,
                    q.experience_years,
                    q.risk_tolerance,
                    q.language,
                ),
                prediction=prediction,
                data_quality=dict(
                    financial_source="SIMULATED", market_verification_required=True
                ),
                score_breakdown=values,
                effective_weights=active,
                evidence_coverage_pct=coverage,
                suitability_score=s,
                **explain(q.language == "km", f, m, values["preference"] == 100),
            )
        )
    rows.sort(
        key=lambda a: (
            -a["suitability_score"],
            a["financial"]["total_required"],
            a["category"],
        )
    )
    selected = [
        r | dict(rank=i) for i, r in enumerate(rows[: 12 if compare else q.top_n], 1)
    ]
    return result | dict(
        status="success", total_recommendations=len(selected), recommendations=selected
    )
