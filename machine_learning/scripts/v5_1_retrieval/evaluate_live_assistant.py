"""Run live V5.1 probes. Human quality judgments are deliberately absent."""

import json, time, statistics, math
from pathlib import Path
from fastapi.testclient import TestClient
from api.main import app
from api.v4 import provinces
from src.v5.llm.providers import Ollama, installed
from src.recommendation_engine_v2 import catalog
from src.directory import connect, OSM
from src.v5.screening import census

out = Path("reports/v5_1")
qs = json.loads((out / "questions.json").read_bytes())
rec = "recommend_business"
moc = "search_moc_companies"
cases = list(
    zip(
        qs,
        [
            rec,
            rec,
            rec,
            rec,
            moc,
            "compare_businesses",
            rec,
            moc,
            "assess_business_risk",
            rec,
            rec,
        ],
        [5000, 5000, None, None, None, None, 3000, None, None, 10000, 10000],
        [
            "Battambang",
            "Battambang",
            "Siem Reap",
            None,
            "Phnom Penh",
            None,
            "Kampot",
            None,
            None,
            "Battambang",
            "Battambang",
        ],
    )
)
for r in provinces():
    cases.append(
        (
            f"ខ្ញុំមានដើមទុន ៥០០០ ដុល្លារ សូមណែនាំអាជីវកម្មចំនួន ៣ នៅ{r['km']} និងវិភាគហានិភ័យ។",
            rec,
            5000,
            r["province"],
        )
    )


def verify(res, budget, province):
    rows = res.get("data", {}).get("recommendations", [])
    nums = []
    refs = []
    if rows:
        with connect() as db:
            for row in rows:
                cat = row["category"]
                c = catalog[cat]
                f = row["financial"]
                fixed = sum(
                    c[k]
                    for k in (
                        "monthly_rent",
                        "monthly_salary",
                        "monthly_utilities",
                        "other_monthly_cost",
                    )
                )
                required = (
                    sum(
                        c[k]
                        for k in ("equipment_cost", "initial_inventory", "setup_cost")
                    )
                    + 3 * fixed
                )
                for key, value in dict(
                    total_required=required,
                    remaining_available_budget=budget - required,
                    monthly_fixed_cost=fixed,
                    break_even_revenue=round(fixed / c["contribution_margin"], 2),
                ).items():
                    nums.append(
                        abs(float(f[key]) - value) < 0.005
                        and str(f[key]) in res["answer"]
                    )
                mapped = db.execute(
                    "select count(distinct id) from locations join categories using(id) where province=? and subcategory=? and location_precision in ('MAPPED_LOCATION','VERIFIED_GPS') and id not in (select id from possible_duplicates)",
                    (province, cat),
                ).fetchone()[0]
                registered = db.execute(
                    "select count(*) from registry_context where province=? and category=?",
                    (province, OSM[cat]),
                ).fetchone()[0]
                reg = row["registry"]
                refs.extend(
                    [
                        reg["mapped_in_province"] == mapped,
                        reg["registered"] == registered,
                        row["market_information"]["census_2022"]
                        == census()[province]["total_establishments"],
                        row["basis"] == "SIMULATED" and c["currency"] == "USD",
                    ]
                )
        refs.append(
            set(r["source"] for r in res["citations"]) == set(rows[0]["sources"])
        )
    elif res["intent"] == moc:
        refs.append(
            all(
                r["source"] == "MoC" and (not province or r["province"] == province)
                for r in res["data"]["items"]
            )
            and bool(res["data"]["items"])
            and any(
                c["source"] == "datasets/v4/directory.sqlite" for c in res["citations"]
            )
        )
    if "comparison" in res.get("data", {}):
        for r, k in zip(res["data"]["comparison"], ["cafe", "restaurant"]):
            nums.extend(
                [
                    r["required"] == catalog[k]["total_required"],
                    r["monthly"] == catalog[k]["monthly_fixed_cost"],
                    r["space"] == catalog[k]["minimum_space"],
                ]
            )
        refs.append(res["citations"][0]["source"] == "SmartRobor Financial Simulation")
    return nums, refs


if __name__ == "__main__":
    assert Ollama().model in installed()
    log = out / "live.jsonl"
    previous = (
        [json.loads(l) for l in log.read_text("utf8").splitlines()]
        if log.exists()
        else []
    )
    client = TestClient(app)
    for i, (msg, expected, budget, province) in enumerate(cases):
        if i < len(previous):
            continue
        ctx = (
            previous[0 if i == 9 else 9]["response"]["context"] if i in (9, 10) else {}
        )
        start = time.perf_counter()
        r = client.post(
            "/api/v5/chat", json=dict(message=msg, language="auto", context=ctx)
        )
        ms = round((time.perf_counter() - start) * 1000, 2)
        assert r.status_code == 200, (i, r.text[:150])
        res = r.json()
        c = res["context"]
        expected_tools = [] if i in (2, 3, 5, 8) else [expected]
        nums, refs = verify(res, budget, province)
        metrics = dict(
            intent=[res["intent"] == expected],
            budget=[
                c.get("investment_budget") == budget
                and (not budget or c.get("currency") == "USD")
            ],
            location=[
                c.get("province") == province
                and not c.get("district")
                and not c.get("commune")
            ],
            routing=[res["tools"] == expected_tools],
            numerical=nums,
            source_checks=refs,
            language=[c["language"] == ("km" if i <= 5 or i >= 10 else "en")],
            ollama=[res["provider"] == "ollama"],
        )
        if expected_tools == [rec]:
            metrics["count"] = [
                len(res["data"]["recommendations"]) <= c["recommendation_count"]
                and (i in [1, 6] or len(res["data"]["recommendations"]) == 3)
            ]
        item = dict(i=i, question=msg, response=res, ms=ms, checks=metrics)
        previous.append(item)
        with log.open("a", encoding="utf8") as f:
            print(json.dumps(item, ensure_ascii=False), file=f)
        print(i, ms, [k for k, v in metrics.items() if not all(v)], flush=True)
    summary = {}
    for k in previous[0]["checks"]:
        values = [v for r in previous for v in r["checks"].get(k, [])]
        summary[k] = [sum(values), len(values)]
    times = sorted(r["ms"] for r in previous)
    summary.update(
        median_ms=statistics.median(times),
        p95_ms=times[math.ceil(0.95 * len(times)) - 1],
        human_review=None,
    )
    (out / "metrics.json").write_text(json.dumps(summary, indent=2))
    raw = []
    for msg in qs[:6]:
        body, tokens = Ollama().complete(
            "Respond in natural Khmer in a JSON object with a single key answer. Do not invent data. Give one short sentence for this question. "
            + msg
        )
        try:
            answer = json.loads(body)["answer"]
        except (ValueError, KeyError, TypeError):
            answer = None
        raw.append(
            dict(
                question=msg,
                output=body,
                parsed=bool(answer),
                khmer=bool(answer and any("ក" <= c <= "៿" for c in str(answer))),
                tokens=tokens,
            )
        )
        (out / "qwen_khmer.json").write_text(
            json.dumps(raw, ensure_ascii=False, indent=2), "utf8"
        )
