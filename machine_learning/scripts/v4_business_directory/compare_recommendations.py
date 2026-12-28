from time import perf_counter

import pandas as pd
from fastapi.testclient import TestClient

from api.locations import references
from api.main import app
from src.directory import CONFIG, OUT
from src.recommendation_engine_v4 import Profile, previous, recommend

rows = []
for ref in references().values():
    for budget in [5000, 15000]:
        q = Profile(
            province=ref.name_en,
            latitude=ref.reference_latitude,
            longitude=ref.reference_longitude,
            investment_budget=budget,
            emergency_reserve=1000,
            max_monthly_rent=500,
            available_space=80,
            preferred_categories=["cafe"],
            top_n=12,
        )
        result = dict(province=q.province, budget=budget)
        for k, data in [
            ("v3", previous(q)),
            ("v4", recommend(q)),
            (
                "financial_tilt",
                recommend(
                    q,
                    weights=CONFIG["weights"]
                    | dict(budget=30, proximity=5, competition=5),
                ),
            ),
        ]:
            pool = data["recommendations"]
            result[k] = " ".join(r["category"] for r in pool)
            result[k + "_top"] = pool[0]["category"] if pool else None
            result[k + "_score"] = pool[0]["suitability_score"] if pool else None
        rows.append(result)
d = pd.DataFrame(rows)
d.to_csv(OUT / "recommendation_comparison.csv", index=False)
print(len(d), sum(d.v3_top != d.v4_top), sum(d.financial_tilt_top != d.v4_top))
client = TestClient(app)
results = []
for path in [
    "businesses",
    "businesses/search?q=coffee",
    "businesses/search?q=ក្រុម",
    "businesses/nearby?latitude=11.5564&longitude=104.9282",
    "businesses/statistics",
    "businesses/M1000000083",
    "businesses/M1000000083/similar",
    "locations/provinces",
    "recommend",
]:
    times = []
    for _ in range(5):
        start = perf_counter()
        res = (
            client.post("/api/v4/recommend", json=q.model_dump(mode="json"))
            if path == "recommend"
            else client.get("/api/v4/" + path)
        )
        times.append((perf_counter() - start) * 1000)
        assert res.status_code == 200, res.text
    results.append(
        dict(path=path, median_ms=sorted(times)[2], max_ms=max(times), runs=len(times))
    )
pd.DataFrame(results).round(2).to_csv(OUT / "performance_results.csv", index=False)
