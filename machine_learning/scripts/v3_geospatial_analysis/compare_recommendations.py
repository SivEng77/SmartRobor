"""Matched descriptive comparisons. No relevance labels or pseudo-accuracy."""

import pandas as pd
from shapely import Point

from api.locations import references
from src.geographic_engine import areas, project
from src.opportunity import cfg, opportunity, report
from src.recommendation_engine_v2 import Profile, score
from src.recommendation_engine_v2 import recommend as original
from src.recommendation_engine_v3 import recommend


def order(keys, rows):
    def rank(row):
        vals = {k: row["score_breakdown"][k] for k in keys}
        return score(vals, cfg["weights"])[0]

    return [
        (r["category"], rank(r))
        for r in sorted(
            rows,
            key=lambda r: (
                -rank(r),
                r["financial"]["total_required"],
                r["category"],
            ),
        )
    ]


records = []
sites = []
variants = {
    "budget": ["budget"],
    "budget_preference": ["budget", "preference"],
    "geographic": ["budget", "preference", "competition", "access"],
    "market_context": ["budget", "preference", "proximity"],
    "v3": list(cfg["weights"]),
}
for ref in references().values():
    for site in ["reference", "offset"]:
        lat, lon = ref.reference_latitude, ref.reference_longitude
        if site == "offset":
            lat = next(
                lat + i
                for i in [0.015, -0.015, 0.005, -0.005]
                if areas[ref.name_en].contains(Point(*project.transform(lon, lat + i)))
            )
        for budget, pref in [(5000, []), (10000, []), (10000, ["cafe"]), (30000, [])]:
            q = Profile(
                province=ref.name_en,
                latitude=lat,
                longitude=lon,
                radius_m=1000,
                investment_budget=budget,
                emergency_reserve=500,
                max_monthly_rent=1500,
                available_space=200,
                preferred_categories=pref,
                top_n=12,
            )
            v2 = original(q)
            result = recommend(q)
            rows = result["recommendations"]

            ranks = {name: order(keys, rows) for name, keys in variants.items()}
            ranks["v2"] = [
                (r["category"], r["suitability_score"]) for r in v2["recommendations"]
            ]
            assert ranks["v3"] == [
                (r["category"], r["suitability_score"]) for r in rows
            ]
            if budget == 5000:
                assert result == recommend(q)
                geo = opportunity(q, "cafe")
                sites.append(
                    dict(
                        province=q.province,
                        site=site,
                        lat=lat,
                        lon=lon,
                        stable=True,
                        **{
                            f"features_{k}": v["features"]
                            for k, v in geo["radii"].items()
                        },
                        **{
                            k: v
                            for k, v in geo["selected"].items()
                            if k != "complements"
                        },
                    )
                )
            for name, rank in ranks.items():
                records.append(
                    {
                        "province": q.province,
                        "site": site,
                        "budget": budget,
                        "preference": ",".join(pref) or "none",
                        "variant": name,
                        "eligible": len(rank),
                        "winner": rank[0][0] if rank else None,
                        "score": rank[0][1] if rank else None,
                        "ranking": " ".join(k for k, s in rank),
                        "top_changed_vs_v2": rank[0][0] != ranks["v2"][0][0]
                        if rank and ranks["v2"]
                        else None,
                    }
                )
pd.DataFrame(sites).to_csv(report / "geographic_validation.csv", index=False)
df = pd.DataFrame(records)
df.to_csv(report / "recommendation_comparison.csv", index=False)
print(df.groupby("variant").top_changed_vs_v2.agg(["count", "sum"]))
print(
    df.query("variant=='v3' and site=='reference'")
    .groupby(["budget", "preference"])
    .winner.value_counts()
)
