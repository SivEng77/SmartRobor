import csv
import sqlite3
from collections import Counter
from time import perf_counter

import openpyxl
import pandas as pd

from src.directory import OUT, ROOT, connect, norm

source = ROOT / "datasets/v3/source"
w = openpyxl.load_workbook(next(source.glob("*.xlsx")), read_only=True)
data = []


def record(dataset, n, use):
    data.append((dataset, n, use))


with connect() as c:
    for sheet, q in [
        ("Companies", "select registration_id from businesses where source='MoC'"),
        (
            "Business Activities",
            "select substr(id,2),role,code,description from activities",
        ),
    ]:
        ref = Counter(tuple(row) for row in c.execute(q))
        values = w[sheet].values
        next(values)
        seen = Counter(
            tuple(str(v) if v is not None else "" for v in r[: len(next(iter(ref)))])
            for r in values
        )

        record(
            sheet,
            sum(seen.values()),
            "Excel multiset differences "
            + str(sum((ref - seen).values()) + sum((seen - ref).values())),
        )
    missing = set(
        (source / "missing_activity_ids.txt").read_text(encoding="utf-8-sig").split()
    )
    assert missing == {
        r[0]
        for r in c.execute(
            "select registration_id from businesses where source='MoC' and id not in (select id from activities)"
        )
    }
    record("missing_activity_ids", len(missing), "Confirmed against SQLite")
    for f in [
        next(source.glob("NewBusiness*.csv")),
        ROOT / "reports/v3/activity_mapping.csv",
        *(ROOT / "datasets/processed").glob("*.csv"),
    ]:
        with f.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream)
            next(reader)
            record(
                f.name,
                sum(1 for _ in reader),
                "Reference only" if "simulated" not in f.name else "Simulated only",
            )
    record(
        "companies.sqlite",
        c.execute("select count(*) from businesses where source='MoC'").fetchone()[0],
        "Primary registry",
    )
    record(
        "Cambodia PBF",
        c.execute("select count(*) from businesses where source='OSM'").fetchone()[0],
        "Business features in census boundaries",
    )
    record("Informal 2024", 1515, "Existing-firm labeled analytic subset")
    record("Panel", 197, "Disjoint temporal train and test observations")
    record("V2 grid", 163, "Exploratory clustering")
    pd.DataFrame(data, columns=["dataset", "records", "role"]).to_csv(
        OUT / "dataset_utilization.csv", index=False
    )
    print(data[:3])
    results = []
    for tokenizer in ["unicode61", "trigram"]:
        try:
            c.execute(
                f"create virtual table temp.ft using fts5(value,tokenize='{tokenizer}')"
            )
        except sqlite3.OperationalError:
            continue
        c.execute("insert into ft select normalized from names")
        for term in ["coffee", "offe", "អ៊ីន", "កា", "ខ្មែរ", "ពាណិជ្ជ"]:
            for method, sql in [("fts", "ft match ?"), ("substring", "instr(value,?)")]:
                start = perf_counter()
                count = c.execute(
                    "select count(*) from ft where " + sql, [norm(term)]
                ).fetchone()[0]
                results.append(
                    (
                        tokenizer,
                        method,
                        term,
                        count,
                        round((perf_counter() - start) * 1000, 3),
                    )
                )
        c.execute("drop table ft")
    pd.DataFrame(
        results, columns=["tokenizer", "method", "term", "name_rows", "ms"]
    ).to_csv(OUT / "fts_evaluation.csv", index=False)
