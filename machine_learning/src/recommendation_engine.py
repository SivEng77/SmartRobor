from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import haversine_distances

from src.core.runtime_assets import is_valid_runtime_file, require_runtime_assets, resolve_dataset_path

root = Path(__file__).resolve().parents[1]

_PROCESSED_FILES = (
    "datasets/processed/business_market_analysis_simulated.csv",
    "datasets/processed/poi_clean.csv",
    "datasets/processed/economic_census_clean.csv",
)

# Load processed CSVs immediately when provisioned (preserving legacy module exports),
# or keep empty placeholders at import time so FastAPI boots cleanly and reports missing datasets
# accurately via /health, /ready, and HTTP 503 instead of crashing the process at import time.
business_data = (
    pd.read_csv(resolve_dataset_path(_PROCESSED_FILES[0]))
    if is_valid_runtime_file(_PROCESSED_FILES[0])
    else pd.DataFrame(columns=["category", "business"])
)

poi = (
    pd.read_csv(resolve_dataset_path(_PROCESSED_FILES[1]), low_memory=False)
    if is_valid_runtime_file(_PROCESSED_FILES[1])
    else pd.DataFrame(columns=["osm_key", "category", "latitude", "longitude"])
)

economic = (
    pd.read_csv(resolve_dataset_path(_PROCESSED_FILES[2]))
    if is_valid_runtime_file(_PROCESSED_FILES[2])
    else pd.DataFrame(columns=["province", "province_kh", "total_establishments", "total_persons_engaged"])
)


def validate_user(user):

    if user["investment_budget"] <= 0:
        raise ValueError("Invalid investment budget")

    if not (0 <= user["emergency_reserve"] < user["investment_budget"]):
        raise ValueError("Invalid emergency reserve")

    if not -90 <= user["latitude"] <= 90:
        raise ValueError("Invalid latitude")

    if not -180 <= user["longitude"] <= 180:
        raise ValueError("Invalid longitude")

    if user["radius_m"] <= 0:
        raise ValueError("Invalid radius")

    if user["available_space"] <= 0:
        raise ValueError("Invalid space")

    if user["max_rent"] < 0:
        raise ValueError("Invalid rent")

    if user["working_capital_months"] < 0:
        raise ValueError("Invalid working capital")

    if not isinstance(user["top_n"], int) or user["top_n"] < 1:
        raise ValueError("Invalid recommendation count")

    return True


def financial_analysis(data, user):

    result = data.copy()

    available_budget = user["investment_budget"] - user["emergency_reserve"]

    # Keep the legacy DataFrame contract while using the v2 formula authority.
    from src.financial_engine import Finance, calculate

    outputs = []
    for row in result.to_dict("records"):
        inputs = {k: row[k] for k in Finance.model_fields if k in row}
        inputs.update(
            {
                k: user[k]
                for k in (
                    "investment_budget",
                    "emergency_reserve",
                    "working_capital_months",
                )
            }
        )
        outputs.append(calculate(Finance(**inputs)))
    calculated = pd.DataFrame(outputs, index=result.index)
    for key in (
        "startup_cost",
        "monthly_fixed_cost",
        "working_capital",
        "total_required",
        "funding_gap",
    ):
        result[key] = calculated[key]
    result["budget_difference"] = calculated["remaining_available_budget"]
    result["budget_score"] = (
        (available_budget / result["total_required"] * 100).clip(0, 100).round(2)
    )
    result["break_even_monthly"] = calculated["break_even_revenue"]
    result["break_even_daily"] = (result["break_even_monthly"] / 30).round(2)
    result["budget_eligible"] = result["total_required"] <= available_budget

    result["rent_eligible"] = result["monthly_rent"] <= user["max_rent"]

    result["space_eligible"] = result["minimum_space"] <= user["available_space"]

    result["eligible"] = (
        result["budget_eligible"] & result["rent_eligible"] & result["space_eligible"]
    )

    result["budget_headroom_score"] = (
        result["budget_difference"] / available_budget * 100
    ).clip(0, 100)

    return result


def competitor_analysis(data, poi, user):

    result = data.copy()

    location = np.radians([[user["latitude"], user["longitude"]]])

    coordinates = np.radians(poi[["latitude", "longitude"]].to_numpy())

    distance = haversine_distances(location, coordinates)[0] * 6371000

    nearby = poi.loc[distance <= user["radius_m"]].copy()

    nearby["distance_m"] = distance[distance <= user["radius_m"]]

    counts = nearby["category"].value_counts()

    nearest = nearby.groupby("category")["distance_m"].min()

    result["competitors"] = result["category"].map(counts).fillna(0).astype(int)

    result["nearest_distance_m"] = result["category"].map(nearest)

    area = np.pi * (user["radius_m"] / 1000) ** 2

    result["density_per_km2"] = result["competitors"] / area

    result["competition_score"] = (
        result["density_per_km2"].rank(method="average", pct=True) * 100
    ).round(2)

    result["competition_level"] = pd.cut(
        result["competition_score"],
        bins=[0, 25, 50, 75, 100],
        labels=["Low", "Moderate", "High", "Very High"],
        include_lowest=True,
    )

    result["competition_opportunity"] = 100 - result["competition_score"]

    result["nearby_poi_count"] = len(nearby)

    return result


def preference_analysis(data, user):

    result = data.copy()

    preferences = user["preferred_categories"]

    if not preferences:
        result["preference_score"] = 0

    else:
        result["preference_score"] = np.where(
            result["category"].isin(preferences), 100, 0
        )

    return result


def calculate_score(data, user):

    result = data.copy()

    if user["preferred_categories"]:
        result["recommendation_score"] = (
            result["budget_headroom_score"] * 0.45
            + result["competition_opportunity"] * 0.35
            + result["preference_score"] * 0.20
        )

    else:
        result["recommendation_score"] = (
            result["budget_headroom_score"] * 0.60
            + result["competition_opportunity"] * 0.40
        )

    result["recommendation_score"] = result["recommendation_score"].round(2)

    return result


def generate_explanation(row):

    reasons = []

    reasons.append(f"Required capital: ${row['total_required']:,.2f}")

    reasons.append(f"Remaining budget: ${row['budget_difference']:,.2f}")

    reasons.append(f"Recorded nearby competitors: {row['competitors']}")

    reasons.append(f"Monthly break-even revenue: ${row['break_even_monthly']:,.2f}")

    if row["preference_score"] == 100:
        reasons.append("Matches your preferred category")

    if row["competitors"] == 0:
        reasons.append("No recorded competitors. Verify local data coverage.")

    reasons.append("Financial estimates are simulated.")

    return " | ".join(reasons)


def smartrobor_recommend(user):

    validate_user(user)

    result = financial_analysis(business_data, user)

    result = competitor_analysis(result, poi, user)

    if result["nearby_poi_count"].iloc[0] == 0:
        raise ValueError("Insufficient local POI data for ranking")

    result = preference_analysis(result, user)

    result = calculate_score(result, user)

    market = economic[
        economic["province"].str.lower() == user["province"].strip().lower()
    ]

    if market.empty:
        raise ValueError("Unknown province")

    result["province"] = user["province"]

    result["economic_activity_score"] = market.iloc[0]["economic_activity_score"]

    result["activity_level"] = market.iloc[0]["activity_level"]

    result = result[result["eligible"]].copy()

    if result.empty:
        return result

    result["explanation"] = result.apply(generate_explanation, axis=1)

    result = result.sort_values(
        ["recommendation_score", "total_required"], ascending=[False, True]
    ).reset_index(drop=True)

    result["rank"] = result.index + 1

    return result.head(user["top_n"])
