"""Audit source and pre-v3 datasets. No raw company records are published."""

import hashlib
import re
import sqlite3
from pathlib import Path

import pandas as pd
from pypdf import PdfReader

r = Path("datasets/v3/source")
o = Path("reports/v3")
rows = []
fields = []


def add(
    name,
    d,
    role,
    reason,
    year=None,
    area="Cambodia",
    prior="No live use",
    labels=None,
    duplicate="",
):
    rows.append(
        {
            "dataset": name,
            "records": len(d),
            "columns": len(d.columns),
            "features": ", ".join(map(str, d.columns[:8])),
            "current_usage": prior,
            "proposed_usage": reason,
            "status": role,
            "limitations": reason,
            "duplicate": duplicate,
            "year": year,
            "geography": area,
            "missing_cells": int(d.isna().sum().sum()),
        }
    )
    for k in d:
        fields.append(
            [
                name,
                k,
                (labels or {}).get(k, ""),
                str(d[k].dtype),
                d[k].isna().sum(),
                d[k].nunique(),
            ]
        )


for f in sorted(r.glob("*.dta")):
    with pd.read_stata(f, iterator=True, convert_categoricals=False) as reader:
        labels = reader.variable_labels()
        d = reader.read()
        year = max(map(int, re.findall("20[012][0-9]", f.name)))
        panel = "_" in f.name
        add(
            f.name,
            d,
            "TRAINING"
            if panel and year == 2023 or year == 2024
            else "VALIDATION"
            if panel
            else "MARKET_CONTEXT",
            "Matched employment research only"
            if panel
            else "Separate survey sample, no launch outcomes",
            year,
            "Sampled establishments / informal"
            if "Informal" in f.name or year == 2024
            else "Sampled establishments / formal",
            "v2 research" if year == 2024 else "Offline",
            labels,
            "Panel overlap"
            if year in [2013, 2016, 2023] and "Informal" not in f.name
            else "",
        )
docs = []
for f in r.glob("*.pdf"):
    pdf = PdfReader(f)
    docs.append(
        [f.name, len(pdf.pages), " ".join(pdf.pages[0].extract_text().split())[:300]]
    )
pd.DataFrame(docs, columns=["document", "pages", "opening"]).to_csv(
    o / "documentation.csv", index=False
)
db = sqlite3.connect(r / "companies.sqlite")
c = pd.read_sql("select * from companies", db)
a = pd.read_sql("select * from activities", db)
for t in ["planned_searches", "detail_errors", "search_runs"]:
    add(
        t,
        pd.read_sql("select * from " + t, db),
        "QUALITY_CONTROL",
        "Collection log only",
    )
for t, d in [("Companies", c), ("Business Activities", a)]:
    add(
        t + " SQLite",
        d,
        "MARKET_CONTEXT",
        "Partial registry, offices only",
        int(c.registered_date.str[:4].max()),
        "Province / district / commune",
        "Processed extract",
    )
    x = pd.read_excel(next(r.glob("*xlsx")), sheet_name=t, engine="calamine", dtype=str)
    same = (
        x.iloc[:, 0]
        .value_counts()
        .sort_index()
        .equals(d.registration_id.value_counts().sort_index())
    )
    if t == "Business Activities":
        same = (
            same
            and x.fillna("").astype(str).apply(tuple, axis=1).value_counts().to_dict()
            == d.fillna("").astype(str).apply(tuple, axis=1).value_counts().to_dict()
        )
    add(
        t + " Excel",
        x,
        "DUPLICATE" if same else "VALIDATION",
        "Matching ID multiplicities" if same else "Compare export, never stack",
        duplicate=t + " SQLite",
    )
add(
    "Missing activity IDs",
    pd.read_csv(r / "missing_activity_ids.txt", header=None),
    "QUALITY_CONTROL",
    "Missing link does not imply inactivity",
)
add(
    "Registration by legal form",
    pd.read_csv(next(r.glob("New*csv"))),
    "MARKET_CONTEXT",
    "National only, missing partnerships",
    2024,
)
add(
    "Economic census",
    pd.read_sql(
        "select * from economic", sqlite3.connect(next(r.glob("economic*sqlite")))
    ),
    "GEOGRAPHIC_ANALYSIS",
    "Establishments, no consumer demand",
    2022,
    "25 provinces",
    "v2 boundaries",
)
add(
    "Census dictionary",
    pd.read_csv(next(r.glob("*attribute*"))),
    "QUALITY_CONTROL",
    "Repeated field codes",
    2022,
)
add(
    "Cambodia POI CSV",
    pd.read_csv(r / "Cambodia_POI.csv"),
    "INFERENCE",
    "Selected tags only",
    2026,
    "Mapped Cambodia",
    "v2 local market",
    duplicate="PBF subset",
)
for f in Path("datasets").rglob("*"):
    if "v3" in f.parts or not f.is_file():
        continue
    if f.suffix == ".csv":
        d = pd.read_csv(f)
    elif f.suffix == ".xlsx":
        for sheet, data in pd.read_excel(f, sheet_name=None, engine="calamine").items():
            add(
                f.name + "/" + sheet,
                data,
                "QUALITY_CONTROL",
                "Survey template or guidance",
            )
        continue
    else:
        continue
    role = "VALIDATION"
    if "simulated" in f.name:
        role = "FINANCIAL_ANALYSIS" if "market" in f.name else "UNSUITABLE"
    if "template" in f.name:
        role = "QUALITY_CONTROL"
    add(
        str(f),
        d,
        role,
        "Scenario costs only"
        if role == "FINANCIAL_ANALYSIS"
        else "Derived or template, no independent outcomes",
        prior="v1/v2 artifacts",
    )
hashes = {}
for f in Path("datasets").rglob("*"):
    if f.is_file() and ("v3" not in f.parts or "source" in f.parts):
        hashes[str(f)] = hashlib.sha256(f.read_bytes()).hexdigest()
pd.Series(hashes, name="sha256").to_csv(o / "file_hashes.csv")
add(
    "Cambodia OSM PBF / indexed features",
    pd.read_csv("datasets/v3/points.csv"),
    "GEOGRAPHIC_ANALYSIS",
    "Representative points, incomplete mapping",
    2026,
    "Census polygons",
)
import io
import zipfile

for file in ["SmartRobor-Cambodia.zip", "SmartRobor-MoC-Excel.zip"]:
    archive = Path.home() / "Downloads" / file
    if not archive.exists():
        continue
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            if name.endswith("2022.csv"):
                data = pd.read_csv(io.BytesIO(z.read(name)), dtype=str)
                original = pd.read_sql(
                    "select province,bos_est from economic",
                    sqlite3.connect(next(r.glob("economic*sqlite"))),
                )
                same = dict(zip(data.province, data.bos_est)) == dict(
                    zip(original.province, original.bos_est)
                )
                add(
                    "Census CSV export",
                    data,
                    "VALIDATION",
                    f"Province establishment totals match SQLite = {same}",
                    2022,
                    duplicate="Economic census",
                )
            if name.endswith(".xlsx"):
                for sheet, data in pd.read_excel(
                    io.BytesIO(z.read(name)),
                    engine="calamine",
                    sheet_name=None,
                    dtype=str,
                ).items():
                    overlap = data.iloc[:, 0].isin(c.registration_id).sum()
                    add(
                        "MoC sample " + sheet,
                        data,
                        "QUALITY_CONTROL",
                        f"Scraper example only, {overlap} rows share registry IDs",
                    )
add(
    "MoC Excel collection progress",
    pd.read_excel(
        next(r.glob("*xlsx")), engine="calamine", sheet_name="Collection Progress"
    ),
    "QUALITY_CONTROL",
    "Collection log only",
)
for row in rows:
    name = row["dataset"]
    if name.endswith(("poi_clean.csv", "Cambodia_POI.csv")):
        row.update(
            year=2026,
            duplicate="Cambodia POI CSV",
            status="DUPLICATE",
            limitations="Same SHA-256 as archive POI"
            if hashes[name] == hashes[str(r / "Cambodia_POI.csv")]
            else "Overlapping extract",
        )
    if name.endswith(("attribute.csv", "economic_census_clean.csv")):
        row.update(year=2022, duplicate="Economic census family")
    if "Excel" in name and row["status"] == "DUPLICATE":
        row["year"] = int(c.registered_date.str[:4].max())
    if name.endswith(("analytic.csv", "launch_proxy.csv")):
        row.update(year=2024, geography="Informal survey sample")
    if name.endswith("grid.csv"):
        row.update(year=2026, geography="Mapped cells")
    if row["status"] == "TRAINING":
        row["proposed_usage"] = "Offline survey research only"
    elif row["status"] == "DUPLICATE":
        row["proposed_usage"] = "Cross-check only"
    elif row["status"] == "QUALITY_CONTROL":
        row["proposed_usage"] = "Audit and missingness checks"
    elif row["status"] == "VALIDATION":
        row["proposed_usage"] = "Historical comparison"
    elif row["status"] == "UNSUITABLE":
        row["proposed_usage"] = "Excluded from fitting"
    elif row["status"] == "MARKET_CONTEXT":
        row["proposed_usage"] = "Descriptive context"
    elif row["status"] == "INFERENCE":
        row["proposed_usage"] = "Reference picker and legacy counts"
    elif row["status"] == "GEOGRAPHIC_ANALYSIS":
        row["proposed_usage"] = "Spatial index and location evidence"
pd.DataFrame(rows).to_csv(o / "dataset_utilization.csv", index=False)
pd.DataFrame(
    fields, columns=["dataset", "field", "label", "dtype", "null_count", "distinct"]
).to_csv(o / "feature_inventory.csv", index=False)
