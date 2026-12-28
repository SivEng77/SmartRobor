"""Export V5 contract, sample requests and source usage."""

from pathlib import Path
import csv, json
from api.main import app

docs = Path("docs/v5")


def save(name, data):
    (docs / name).write_text(json.dumps(data, ensure_ascii=False, indent=2), "utf8")


spec = app.openapi().copy()
spec["paths"] = {k: v for k, v in spec["paths"].items() if k.startswith("/api/v5/")}
questions = json.loads(Path("datasets/v5/questions.json").read_bytes())
profile = next(q["context"] for q in questions if "context" in q)
chat = {"message": questions[0]["message"]}
examples = {
    "chat": chat,
    "chat/stream": chat,
    "intent/extract": chat,
    "recommend": profile,
    "explain": profile,
    "business-report": profile | dict(format="json"),
    "business/compare": profile | dict(categories_to_compare=["cafe", "restaurant"]),
    "knowledge/search": dict(q="working capital"),
    "business/search": dict(source="MoC", province="Phnom Penh"),
    "suppliers/search": dict(province="Phnom Penh"),
}
items = []
for path, actions in spec["paths"].items():
    name = path.removeprefix("/api/v5/")
    method = next(iter(actions))
    req = dict(method=method.upper(), header=[], url="{{baseUrl}}" + path)
    if method == "post":
        req["header"].append(dict(key="Content-Type", value="application/json"))
        if name.startswith("admin/"):
            req["header"].append(dict(key="X-Review-Token", value="{{reviewToken}}"))
        else:
            req["body"] = dict(
                mode="raw", raw=json.dumps(examples[name], ensure_ascii=False, indent=2)
            )
    items.append(dict(name=name, request=req))
save(
    "postman_collection.json",
    dict(
        info=dict(
            name="SmartRobor V5 · local",
            schema="https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
        ),
        variable=[
            dict(key="baseUrl", value="http://127.0.0.1:8000"),
            dict(key="token", value=""),
            dict(key="reviewToken", value=""),
        ],
        auth=dict(
            type="bearer", bearer=[dict(key="token", value="{{token}}", type="string")]
        ),
        item=items,
    ),
)
save("openapi.json", spec)
print(len(items))
direct = {
    "analytic.csv": "retrospective ML using survey extract",
    "points.csv": "OSM competition via V4",
    "directory.sqlite": "V4 company, area and supplier queries",
    "economic_census_clean.csv": "census passages and prior context",
    "business_market_analysis_simulated.csv": "simulated eligibility and retrieval",
    "companies.sqlite": "activity dictionary only",
    "questions.json": "generated evaluation",
    "economic_census_2022.sqlite": "geographic validation",
    "grid.csv": "inherited grid context",
}
with Path("reports/v5/dataset_usage_inventory.csv").open(
    "w", encoding="utf-8-sig", newline=""
) as f:
    w = csv.writer(f)
    w.writerow(["file", "bytes", "use or exclusion"])
    for p in sorted(Path("datasets").rglob("*")):
        if not p.is_file() or "index-v1" in p.parts:
            continue
        note = direct.get(
            p.name,
            "Excluded · previous intermediate output duplicates existing pipeline or has no validated target",
        )
        if (
            "source" in p.parts
            or p.suffix in (".gz", ".dta")
            or p.name == "Cambodia_POI.csv"
            or p.name == "economic-census-2022-attribute.csv"
        ):
            note = "Upstream only · derived extracts available, no raw reprocessing"
        if "templates" in p.parts:
            note = "Excluded · blank collection template"
        w.writerow([p.as_posix(), p.stat().st_size, note])
