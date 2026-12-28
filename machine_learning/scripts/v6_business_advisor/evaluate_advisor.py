import csv
import json
import os
import time

import psutil
import requests

from api.locations import references
from src.recommendation_engine_v4 import Profile as Old
from src.recommendation_engine_v4 import recommend
from src.v5.intent import normalized
from src.v5.screening import preliminary
from src.v6.engine import ROOT, Profile, catalog, rank, skills, weights

out = ROOT / "reports/v6"


def models():
    results = []
    for model in os.getenv("V6_MODELS", "qwen3:4b,gemma3:4b").split(","):
        if model not in [
            m["name"]
            for m in requests.get("http://127.0.0.1:11434/api/tags", timeout=4).json()[
                "models"
            ]
        ]:
            continue
        for lang, q in [
            ("km", "ខ្ញុំមានដើមទុន ៥០០០ ដុល្លារ នៅបាត់ដំបង ចង់រកស៊ី"),
            ("en", "Recommend a business in Battambang for $5000"),
        ]:
            t = time.perf_counter()
            r = requests.post(
                "http://127.0.0.1:11434/api/generate",
                json=dict(
                    model=model,
                    think=False,
                    stream=False,
                    format="json",
                    options=dict(temperature=0, num_predict=180),
                    prompt="Return only JSON keys language (km/en), tool (recommend or suppliers), budget (integer), province (English), answer (one sentence in input language restating only the available budget using Arabic digits; no advice). "
                    + q,
                ),
                timeout=180,
            ).json()
            elapsed = time.perf_counter() - t
            try:
                a = json.loads(r["response"])
            except Exception:
                a = {}
            import re

            s = str(a.get("answer", ""))
            results.append(
                dict(
                    model=model,
                    lang=lang,
                    query=q,
                    response=a,
                    seconds=elapsed,
                    tool=a.get("tool") == "recommend",
                    entities=a.get("budget") == 5000
                    and a.get("province") == "Battambang",
                    language=bool(s) and bool(re.search("[ក-៿]", s)) == (lang == "km"),
                    numbers=re.findall(r"\d+", normalized(s).replace(",", ""))
                    == ["5000"],
                    repeated=q in s,
                    loaded_bytes=sum(
                        m["size"]
                        for m in requests.get("http://127.0.0.1:11434/api/ps").json()[
                            "models"
                        ]
                        if m["name"] == model
                    ),
                )
            )
            (out / "local_models.json").write_text(
                json.dumps(results, ensure_ascii=False, indent=2), encoding="utf8"
            )


def benchmark():
    process = psutil.Process()
    with (
        (out / "performance_results.csv").open("w", newline="") as stream,
        (out / "synthetic.jsonl").open("w") as profiles,
    ):
        writer = csv.writer(stream)
        writer.writerow(
            "case engine province ms rss_mb returned violations reserve_violations preference_hits location_match ids".split()
        )
        for i in range(200):
            ref = references()[i % 25 + 1]
            p = Profile(
                province=ref.name_en,
                investment_budget=[2000, 4000, 5000, 8000, 12000, 18000, 25000, 50000][
                    i // 25
                ],
                currency="USD",
                emergency_reserve=i % 4 * 300,
                experience_years=i % 6,
                skills=[list(skills.values())[i % 12]],
                preferred_categories=[list(catalog)[i % 12]],
                premises=["own", "rent"][i % 2],
                hours_per_week=10 + i % 36,
                risk_tolerance=["LOW", "HIGH"][i % 2],
                monthly_income=800,
                living_expenses=400,
                debt=50,
                commitments=i % 7 * 40,
                available_space=500,
                max_monthly_rent=5000,
                latitude=ref.reference_latitude,
                longitude=ref.reference_longitude,
            )
            profiles.write(
                json.dumps(
                    dict(synthetic=True, case=i, profile=p.model_dump(mode="json"))
                )
                + "\n"
            )
            raw = p.model_dump(exclude_none=True)
            old = Old(**{k: v for k, v in raw.items() if k in Old.model_fields})
            for name, fn in [
                ("V6", lambda: rank(p)),
                (
                    "V6_pref",
                    lambda: rank(p, w=weights | dict(budget=10, preferences=25)),
                ),
                (
                    "V5.1_province",
                    lambda: preliminary(
                        old.model_dump() | dict(intent="recommend_business")
                    ),
                ),
                ("V4_site", lambda: recommend(old)),
            ]:
                t = time.perf_counter()
                result = fn()
                ms = (time.perf_counter() - t) * 1000
                rows = result["recommendations"]
                ids = [r.get("business_id", r["category"]) for r in rows]
                costs = [r["financial"]["total_required"] for r in rows]
                writer.writerow(
                    [
                        i,
                        name,
                        p.province,
                        round(ms, 3),
                        round(process.memory_info().rss / 1e6, 2),
                        len(ids),
                        sum(x > p.investment_budget for x in costs),
                        sum(
                            x > p.investment_budget - p.emergency_reserve for x in costs
                        ),
                        int(p.preferred_categories[0] in ids),
                        int(result.get("province") == p.province),
                        " ".join(ids),
                    ]
                )
            stream.flush()


if __name__ == "__main__":
    import sys

    if "models" in sys.argv:
        models()
    else:
        benchmark()
