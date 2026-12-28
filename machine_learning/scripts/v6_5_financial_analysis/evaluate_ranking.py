import json
import random
import time

import pandas as pd

from src.recommendation_engine_v4 import Profile as Legacy
from src.recommendation_engine_v4 import recommend as v4
from src.v5.screening import preliminary
from src.v6.engine import skills
from src.v6_5.data import OUT, ROOT
from src.v6_5.planning import Choice, Profile, catalog, rank, recommend

seed = random.Random(650)
previous = [
    json.loads(line)["profile"]
    for line in (ROOT / "reports/v6/synthetic.jsonl").read_text().splitlines()
]
diagnosis = []
for i, x in enumerate(previous):
    p = Profile(**x)
    r = rank(p)
    k = p.preferred_categories[0]
    ids = [a["business_id"] for a in r["recommendations"]]
    diagnosis.append(
        dict(
            case=i,
            category=k,
            reason="matched"
            if k in ids
            else ",".join(r["excluded"].get(k, ["outside top five"])),
        )
    )
pd.DataFrame(diagnosis).to_csv(OUT / "v6_preference_audit.csv", index=False)
print(pd.Series([x["reason"] for x in diagnosis]).value_counts(), flush=True)
runs = []
profiles = []
for i in range(500):
    split = "development" if i < 350 else "held_out"
    x = previous[i % 25].copy()
    k = seed.choice(list(catalog))
    x.update(
        investment_budget=seed.choice(
            [1800, 3200, 4200, 6800, 9000, 12500, 24000, 50000]
        ),
        emergency_reserve=seed.randrange(0, 1400, 100),
        experience_years=seed.randrange(12),
        hours_per_week=seed.randrange(8, 65),
        premises=seed.choice(["own", "rent"]),
        preferred_categories=[k],
        skills=[seed.choice(list(skills.values()))] if i % 4 else [],
        max_monthly_rent=seed.choice([300, 750, 2500]),
        available_space=seed.choice([20, 60, 200, 600]),
        commitments=seed.randrange(500),
        risk_tolerance=seed.choice(["LOW", "MEDIUM", "HIGH"]),
    )
    p = Profile(**x)
    profiles.append(dict(case=i, split=split, synthetic=True, profile=x))
    legacy = Legacy(
        **{a: b for a, b in x.items() if a in Legacy.model_fields and b is not None},
        top_n=10,
    )
    engines = {}
    for engine, fn in [
        ("V4", lambda: v4(legacy)),
        (
            "V5.1",
            lambda: preliminary(legacy.model_dump() | {"intent": "recommend_business"}),
        ),
        ("V6", lambda: rank(p, 10)),
        ("V6.5", lambda: recommend(Choice(profile=p, top_n=10))),
    ]:
        t = time.perf_counter()
        a = fn()["recommendations"]
        elapsed = (time.perf_counter() - t) * 1000
        engines[engine] = ({r.get("business_id", r["category"]): r for r in a}, elapsed)
    common = set.intersection(*(set(x[0]) for x in engines.values()))
    for engine, (items, ms) in engines.items():
        for scope in ["full", "common"]:
            pool = [a for a in items if scope == "full" or a in common]
            ids = pool[:5]
            costs = [items[a]["financial"]["total_required"] for a in ids]
            runs.append(
                dict(
                    case=i,
                    split=split,
                    engine=engine,
                    scope=scope,
                    ms=ms,
                    top1=int(k in ids[:1]),
                    top3=int(k in ids[:3]),
                    top5=int(k in ids),
                    eligible=int(k in pool),
                    coverage=int(bool(ids)),
                    diversity=len(set(ids)),
                    budget_violations=sum(a > p.investment_budget for a in costs),
                    reserve_violations=sum(
                        a > p.investment_budget - p.emergency_reserve for a in costs
                    ),
                    missing_evidence=sum(
                        1 - items[a].get("evidence_coverage_pct", 0) / 100 for a in ids
                    )
                    / len(ids)
                    if ids
                    else None,
                    ids=" ".join(ids),
                )
            )
(OUT / "synthetic_profiles.jsonl").write_text(
    "".join(json.dumps(x) + "\n" for x in profiles)
)
df = pd.DataFrame(runs)
df.to_csv(OUT / "ranking_cases.csv", index=False)
df["same_as_v6"] = df.ids == df.groupby(["case", "scope"]).ids.transform(
    lambda s: s.iloc[2]
)
agg = df.groupby(["split", "scope", "engine"]).agg(
    {
        "case": "size",
        "top1": "mean",
        "top3": "mean",
        "top5": "mean",
        "eligible": "sum",
        "diversity": "mean",
        "budget_violations": "sum",
        "reserve_violations": "sum",
        "coverage": "mean",
        "same_as_v6": "mean",
        "missing_evidence": "mean",
        "ms": "median",
    }
)
agg["eligible_match"] = agg.top5 * agg["case"] / agg.eligible
agg.round(5).to_csv(OUT / "engine_comparison.csv")
print(agg.to_string())
