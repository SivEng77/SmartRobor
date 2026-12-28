"""Use the same physical cost filters as v2, then rerank the entire eligible pool."""

from src.opportunity import cfg, factors, opportunity
from src.recommendation_engine_v2 import Profile, catalog, score
from src.recommendation_engine_v2 import recommend as screen
from src.risk_engine import assess


def recommend(q: Profile, compare=None):
    result = screen(q.model_copy(update={"top_n": 12}), compare, require_poi=False)
    result.update(
        engine_version="3.0.0",
        dataset_version="2026-12-18",
        ranking_type="EXPLORATORY",
        missing_information=[
            "direct demand",
            "verified costs",
            "profitability",
            "owner-category fit",
            "income compatibility",
        ],
    )
    if result["status"] == "unavailable":
        result["reason"] = "Requires physical USD profiles"
    for cat in q.excluded_categories:
        result["excluded"][cat] = ["user exclusion"]
    rows = result["recommendations"]
    for row in rows:
        cat = row["category"]
        evidence = opportunity(q, cat)
        m = evidence["selected"]
        row["market"] = {
            "radius_m": q.radius_m,
            "nearby_competitors": m["competitors"],
            "nearby_pois": m["features"],
            "co_located_extra_records": None,
            "nearest_recorded_m": evidence["nearest_competitor_m"],
            "density_per_km2": m["competitor_density"],
            "local_share": m["competitors"] / m["features"] if m["features"] else None,
            "coverage": m["coverage"],
            "market_demand_score": None,
            "counts_by_radius": {
                k: v["competitors"] for k, v in evidence["radii"].items()
            },
        }
        row["risk"] = assess(
            row["financial"],
            catalog[cat]["monthly_rent"],
            row["market"],
            q.experience_years,
            q.risk_tolerance,
            q.language,
        )
        values = dict.fromkeys(cfg["weights"])
        for k in ["budget", "preference"]:
            values[k] = row["score_breakdown"][k]
        values.update(factors(m))
        s, coverage, weights = score(values, cfg["weights"])
        row.update(
            suitability_score=s,
            evidence_coverage_pct=coverage,
            effective_weights=weights,
            score_breakdown=values,
            location_evidence=evidence,
            data_sources={
                **evidence["sources"],
                "cost scenarios": None,
                "user profile": None,
            },
            missing_factors=[k for k, v in values.items() if v is None],
        )
        km = q.language == "km"
        row["reasons"].pop(1)
        count = sum(m["complements"].values())
        row["reasons"].append(
            f"OSM · គូប្រកួត {m['competitors']} ទីតាំងគាំទ្រ {count} ចំណត {m['transport']}"
            if km
            else f"OSM · {m['competitors']} category records, {count} potential complements and {m['transport']} transport features."
        )
        row["limitations"].append(
            "ទីតាំងជិតគ្នាមិនបញ្ជាក់តម្រូវការទេ។"
            if km
            else "Proximity is hypothetical. Coverage measures active weights. Census and registry are context only."
        )
        if not factors(m):
            row["limitations"].append(
                "មិនមានកត្តាទីតាំងក្នុងពិន្ទុទេ។"
                if km
                else "No geographic factor met the evidence rules."
            )
    rows.sort(
        key=lambda r: (
            -r["suitability_score"],
            r["financial"]["total_required"],
            r["category"],
        )
    )
    result["recommendations"] = rows if compare else rows[: q.top_n]
    for i, row in enumerate(result["recommendations"], 1):
        row["rank"] = i
    result["total_recommendations"] = len(result["recommendations"])
    return result
