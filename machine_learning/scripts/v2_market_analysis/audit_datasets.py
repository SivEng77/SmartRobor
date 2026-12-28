"""Run from repository root against the preserved source snapshot."""

import hashlib
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

R = Path("reports")
inventory = []
fields = []
codes = []


attributes = pd.read_csv("datasets/raw/economic-census-2022-attribute.csv")
census = dict(zip(attributes["Field Attribute"], attributes["English"]))
census["pro_code"] = census["pcode"]


def audit(f, d, table="", labels=None):
    name = f.name + table
    source = (
        "ISES 2024"
        if labels
        else "Census 2022"
        if "economic" in name
        else "Simulation"
        if "simulated" in name
        else "OSM POI"
        if "poi" in name.lower()
        else "ISES 2024 derivative"
        if "business_features" in name
        else "Company registry"
        if any(
            t in name
            for t in [
                "companies",
                "business_activities",
                "business_categories",
                "business_competition",
                "province_summary",
            ]
        )
        else "POI derivative"
    )
    loc = next((c for c in ["province", "city", "district"] if c in d), None)
    inventory.append(
        dict(
            dataset=name,
            source=source,
            year=2024
            if "ISES" in source
            else 2022
            if "Census" in source
            else "unknown or synthetic",
            coverage="four survey cities"
            if "ISES" in source
            else "province aggregates"
            if source == "Census 2022"
            else "see data_quality_report.md",
            path=f.as_posix(),
            sha256=hashlib.file_digest(f.open("rb"), "sha256").hexdigest(),
            rows=len(d),
            columns=len(d.columns),
            duplicates=d.duplicated().sum(),
            missing=d.isna().sum().sum(),
            locations=d[loc].nunique() if loc else None,
        )
    )
    for c, x in d.items():
        numeric = pd.api.types.is_numeric_dtype(x)
        out = bad = None
        if numeric and x.dtype != bool and x.count():
            q, h = x.quantile([0.25, 0.75])
            out = ((x < q - 1.5 * (h - q)) | (x > h + 1.5 * (h - q))).sum()
            if c in [
                "latitude",
                "longitude",
                "contribution_margin",
                "target",
                "monthly_rent",
                "startup_cost",
            ]:
                low, high = {
                    "latitude": (-90, 90),
                    "longitude": (-180, 180),
                    "target": (0, 1),
                    "contribution_margin": (0, 1),
                }.get(c, (0, np.inf))
                bad = (x.notna() & ~x.between(low, high)).sum()
        desc = (
            (labels or {}).get(c)
            or (census.get(c) if table == ".economic" else None)
            or c.replace("_", " ")
        )
        if not isinstance(desc, str):
            desc = c.replace("_", " ")
        fields.append(
            dict(
                dataset=name,
                source=source,
                column=c,
                description=desc,
                dtype=str(x.dtype),
                missing=x.isna().sum(),
                unique=x.nunique(),
                iqr_flags=out,
                invalid=bad,
                unit="degrees"
                if c in ["latitude", "longitude"]
                else "years"
                if c in ["b10", "business_age", "experience"]
                else "USD"
                if source == "Simulation"
                and not c.endswith("_eligible")
                and any(
                    t in c
                    for t in [
                        "cost",
                        "rent",
                        "inventory",
                        "salary",
                        "utilities",
                        "capital",
                        "required",
                        "gap",
                        "break_even",
                        "difference",
                    ]
                )
                else "unspecified or coded",
                usage="outcome"
                if labels and c == "n7"
                else "research predictor"
                if labels and c in "city a41a1 b10 b3 ir4 b1 d10 k11e l2".split()
                else "excluded from ML",
                prelaunch="planned proxy"
                if labels and c in ["city", "a41a1"]
                else "assumption"
                if source == "Simulation"
                and c
                in [
                    "equipment_cost",
                    "monthly_rent",
                    "minimum_space",
                    "setup_cost",
                    "initial_inventory",
                ]
                else "no or unknown",
                transformation="see feature_engineering.md" if labels else "as stored",
                missing_meaning="unobserved or skipped, see survey_codes.csv"
                if labels
                else "unknown",
            )
        )


for f in Path("datasets").glob("*/*"):
    if f.parent.name not in ("processed", "raw"):
        continue
    if f.suffix == ".csv":
        audit(f, pd.read_csv(f, low_memory=False))
    if f.suffix == ".sqlite":
        db = sqlite3.connect(f"file:{f}?mode=ro", uri=True)
        for t in (
            ["economic"]
            if "economic" in f.name
            else [
                "companies",
                "activities",
                "detail_errors",
                "planned_searches",
                "search_runs",
            ]
        ):
            audit(f, pd.read_sql(f'SELECT * FROM "{t}"', db), "." + t)
    if f.suffix == ".dta":
        with pd.read_stata(f, iterator=True) as r:
            d = r.read(convert_categoricals=False)
            audit(f, d, labels=r.variable_labels())
            for c, l in zip(d, r._lbllist):
                v = r.value_labels().get(l, {})
                for k in set(v) | set(
                    d.loc[d[c] < 0, c] if pd.api.types.is_numeric_dtype(d[c]) else []
                ):
                    codes.append([c, k, v.get(k, "unresolved"), (d[c] == k).sum()])
            print({k: r.variable_labels()[k] for k in ["l2", "d10", "k11e"]})
            print(d[["b10", "b3", "l2", "b1", "d10", "k11e", "ir4"]].describe())
            d.groupby(["city", "a41a1"]).agg(
                n=("n7", "size"),
                unknown=("n7", lambda x: (x == -9).sum()),
                rate=("n7", lambda x: (x[x > 0] == 1).mean()),
                experience=("b10", lambda x: x[x >= 0].median()),
                records=("ir4", lambda x: (x[x > 0] == 1).mean()),
            ).to_csv(R / "v2/strata.csv")
            print(pd.crosstab(d.city, d.ir4))
            print(d[["wweak", "wmedian", "wstrict"]].describe())
a = pd.DataFrame(inventory)
a.to_csv(R / "dataset_inventory.csv", index=False)
a.drop(columns=["sha256", "path"]).to_csv(R / "data_quality_summary.csv", index=False)
b = pd.DataFrame(fields)
b.to_csv(R / "missing_values.csv", index=False)
pd.DataFrame(codes, columns=["column", "code", "meaning", "count"]).to_csv(
    R / "survey_codes.csv", index=False
)
Path("docs/data_dictionary.md").write_text(
    "# Source dictionary\n\n"
    + "|".join(b.columns)
    + "\n"
    + "|".join(["---"] * len(b.columns))
    + "\n"
    + "\n".join(
        "|".join(" ".join(str(x).replace("|", "/").split()) for x in row)
        for row in b.astype(object).fillna("").values
    ),
    encoding="utf8",
)
print(a[["dataset", "rows", "duplicates", "missing"]].to_string(index=False))
