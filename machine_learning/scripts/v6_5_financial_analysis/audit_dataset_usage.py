import collections
import hashlib
import json
import sqlite3
import warnings

import pandas as pd

from src.directory import ROOT

out = ROOT / "reports/v6_5"


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def audit():
    warnings.filterwarnings("ignore", category=UnicodeWarning)
    files = [
        p
        for p in (ROOT / "datasets").rglob("*")
        if p.is_file()
        and "v6_5" not in p.parts
        and "v6_5" not in p.name
        and p.name != ".lock"
    ]
    paths = (
        [
            p
            for folder in ["scripts", "src", "api", "web", "models", "notebooks"]
            for p in (ROOT / folder).rglob("*")
            if p.is_file()
            and p.suffix in [".py", ".js", ".html", ".md", ".ipynb"]
            and "v6_5" not in p.parts
            and "v6_5_financial_analysis" not in p.parts
        ]
        + [ROOT / "README.md", ROOT / "docs/project/progress.md"]
        + [
            p
            for v in ["v4", "v5", "v5_1", "v6"]
            for p in (ROOT / "reports" / v).rglob("*")
            if p.is_file()
        ]
    )
    refs = collections.defaultdict(list)
    manifest = []
    for p in paths:
        manifest.append([str(p.relative_to(ROOT)), digest(p)])
        if p.suffix in [".md", ".py", ".js", ".html", ".ipynb"]:
            s = p.read_text(encoding="utf-8-sig", errors="replace")
            if p.suffix == ".ipynb":
                s = " ".join("".join(x["source"]) for x in json.loads(s)["cells"])
            for f in files:
                if f.name in s:
                    refs[f.name].append(str(p.relative_to(ROOT)))
    for p in (ROOT / "models").rglob("*"):
        if p.is_file():
            manifest.append([str(p.relative_to(ROOT)), digest(p)])
    pd.DataFrame(manifest, columns=["file", "sha256"]).to_csv(
        out / "project_manifest.csv", index=False
    )
    rows = []
    tables = []
    known = {}
    labels = {}
    for p in sorted(files):
        name = p.name
        rel = p.relative_to(ROOT).as_posix()
        sig = digest(p)
        ref = refs[name]
        print(rel, flush=True)
        direct = any(x.startswith(("src", "api")) for x in ref)
        use = (
            "integrated"
            if name
            in [
                "directory.sqlite",
                "business_market_analysis_simulated.csv",
                "economic_census_clean.csv",
                "poi_clean.csv",
                "analytic.csv",
                "records.json",
            ]
            or rel.startswith("datasets/raw/Cambodia-2024-ISBS")
            else "referenced"
            if direct
            else "research"
            if ref
            else "unresolved"
        )
        if (
            name
            == "Cities in Cambodia2024_Informal Sector Enterprise Surveys_Implementation Report.pdf"
        ):
            use = "unit documentation"
        if name in ["storage.sqlite", "meta.json"]:
            use = "legacy vector index"
        if name.endswith(".dta") and use == "unresolved":
            use = "dictionary audit only"
        if sig in known:
            use = "duplicate copy"
        source = (
            "World Bank"
            if p.suffix == ".dta"
            else "MoC"
            if "compan" in name.lower() or "MoC" in name
            else "Census 2022"
            if "census" in name
            else "OSM"
            if "osm" in name
            else "Merged directory"
            if name == "directory.sqlite"
            else "Simulation"
            if "simulated" in name
            else "Project or upstream documentation"
        )
        row = dict(
            dataset=name,
            path=rel,
            bytes=p.stat().st_size,
            source=source,
            sha256=sig,
            duplicate_of=known.get(sig),
            usage=use,
            references="|".join(ref),
            potential="Historical survey analysis"
            if p.suffix == ".dta"
            else "Directory context"
            if source in ["MoC", "OSM", "Merged directory"]
            else "Lineage review",
            limitations="Rights unconfirmed. Local analysis only.",
            rows=None,
            columns=None,
            missing_pct=None,
            duplicate_pct=None,
            geographic_coverage=None,
            category_coverage=None,
            features=None,
            dates=None,
        )
        known.setdefault(sig, rel)

        def inspect(df, part=""):
            n = len(df)
            cols = list(df.columns)
            if len(cols) == 0:
                return
            geo = next(
                (
                    k
                    for k in [
                        "province",
                        "city",
                        "province_name",
                        "province_kh",
                        "province_code",
                    ]
                    if k in cols
                ),
                None,
            )
            cat = next(
                (
                    k
                    for k in [
                        "subcategory",
                        "category",
                        "business_type",
                        "activity_code",
                        "a41a1",
                        "code",
                    ]
                    if k in cols
                ),
                None,
            )
            dates = {
                k: [
                    str(df[k].dropna().astype(str).min()),
                    str(df[k].dropna().astype(str).max()),
                ]
                for k in cols
                if k
                in [
                    "collected",
                    "registered_date",
                    "collection_date",
                    "updated",
                    "a14y",
                    "year",
                    "list_collected_at",
                ]
            }
            metrics = dict(
                rows=n,
                columns=len(cols),
                features="|".join(map(str, cols)),
                missing_pct=round(100 * df.isna().sum().sum() / df.size, 4)
                if n
                else None,
                duplicate_pct=round(
                    100
                    * pd.util.hash_pandas_object(df.astype(str), index=False)
                    .duplicated()
                    .mean(),
                    4,
                )
                if n
                else None,
                geographic_coverage=df[geo].nunique() if geo else None,
                category_coverage=df[cat].nunique() if cat else None,
                dates=json.dumps(dates),
            )
            if part:
                tables.append(dict(path=rel, table=part, **metrics))
            else:
                row.update(metrics)

        try:
            if name.endswith((".csv", ".csv.gz")):
                if name == "osm.csv.gz":
                    cnt = miss = 0
                    hashes = set()
                    geos = set()
                    for b in pd.read_csv(p, chunksize=10000):
                        cnt += len(b)
                        miss += int(b.isna().sum().sum())
                        hashes.update(
                            pd.util.hash_pandas_object(b.astype(str), index=False)
                        )
                        geos.update(b.province.dropna())
                    row.update(
                        rows=cnt,
                        columns=len(b.columns),
                        features="|".join(b.columns),
                        missing_pct=100 * miss / (cnt * len(b.columns)),
                        duplicate_pct=100 * (cnt - len(hashes)) / cnt,
                        geographic_coverage=len(geos),
                    )
                else:
                    inspect(pd.read_csv(p, low_memory=False))
            elif p.suffix == ".dta":
                with pd.read_stata(p, iterator=True) as reader:
                    labels[rel] = reader.variable_labels()
                inspect(pd.read_stata(p, convert_categoricals=False))
            elif p.suffix == ".json":
                data = json.loads(p.read_bytes())
                inspect(pd.json_normalize(data))
            elif p.suffix == ".xlsx":
                for k, b in pd.read_excel(
                    p, sheet_name=None, engine="calamine"
                ).items():
                    inspect(b, k)
            elif p.suffix == ".sqlite":
                with sqlite3.connect(
                    p.as_uri() + "?mode=ro&immutable=1", uri=True
                ) as c:
                    for (t,) in c.execute(
                        "select name from sqlite_master where type='table'"
                    ):
                        sql = '"' + t.replace('"', '""') + '"'
                        try:
                            if t.startswith(
                                ("sqlite_", "rtree", "idx_", "name_index")
                            ) or t in ["points", "spatial_ref_sys"]:
                                tables.append(
                                    dict(
                                        path=rel,
                                        table=t,
                                        rows=c.execute(
                                            "select count(*) from " + sql
                                        ).fetchone()[0],
                                        features="|".join(
                                            x[1]
                                            for x in c.execute(
                                                "pragma table_info(" + sql + ")"
                                            )
                                        ),
                                    )
                                )
                            elif t == "economic":
                                c.text_factory = lambda b: b.decode("utf8", "replace")
                                inspect(
                                    pd.read_sql_query("select * from " + sql, c).map(
                                        lambda x: x.hex() if isinstance(x, bytes) else x
                                    ),
                                    t,
                                )
                            else:
                                inspect(pd.read_sql_query("select * from " + sql, c), t)
                        except Exception as e:
                            tables.append(
                                dict(path=rel, table=t, error=type(e).__name__)
                            )
            else:
                row["limitations"] += " Non-tabular source. No record metrics."
            if p.suffix in [".sqlite", ".xlsx"]:
                parts = [a for a in tables if a["path"] == rel]
                row.update(
                    rows=sum(a.get("rows", 0) for a in parts),
                    features="|".join(a["table"] for a in parts),
                    limitations="Container totals include linked tables and indexes. See table_audit.csv for schemas. Local use only.",
                )
        except Exception as e:
            row["limitations"] += " Parse exception " + type(e).__name__
            print(str(e)[:160])
        rows.append(row)
    pd.DataFrame(tables).to_csv(out / "table_audit.csv", index=False)
    df = pd.DataFrame(rows)
    df.to_csv(out / "dataset_audit.csv", index=False)
    df[["path", "usage", "references", "duplicate_of", "potential"]].to_csv(
        out / "dataset_usage_matrix.csv", index=False
    )
    (out / "survey_dictionary.json").write_text(
        json.dumps(labels, ensure_ascii=False, indent=1), encoding="utf8"
    )


if __name__ == "__main__":
    audit()
