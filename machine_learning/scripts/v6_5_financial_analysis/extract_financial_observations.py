import hashlib
import json
import re

import pandas as pd

from src.directory import connect
from src.v6.engine import discovery, km_names, skills
from src.v6_5.data import DATA, OUT, ROOT, province


def extract():
    f = next((ROOT / "datasets/raw").glob("*ISBS*.dta"))
    raw = pd.read_stata(f, convert_categoricals=False)
    labels = pd.read_stata(f, columns=["city", "a4m", "a4r", "a4s", "n7"])
    df = pd.DataFrame(index=raw.index)
    df["source_id"] = "WB-Cambodia-ISBS-2024"
    df["original_record_id"] = raw.idstd.map(
        lambda x: hashlib.sha256(("ISBS-2024/" + str(x)).encode()).hexdigest()
    )
    df["dataset_version"] = hashlib.sha256(f.read_bytes()).hexdigest()
    dt = pd.to_datetime(
        dict(year=raw.a14y, month=raw.a14m, day=raw.a14d), errors="coerce"
    )
    df["collection_date"] = dt.dt.strftime("%Y-%m-%d")
    df["observation_date"] = (dt.dt.to_period("M") - 1).astype(str)
    df["city"] = labels.city.astype(str)
    df["province"] = df.city.map(province)
    df["geographic_precision"] = "CITY"
    df["business_type"] = pd.Series(pd.NA, index=df.index, dtype="string")
    for code, col in [(1, "a4m"), (2, "a4r"), (3, "a4s")]:
        mask = raw.a41a1 == code
        df.loc[mask, "business_type"] = labels.loc[mask, col].astype("string")
    df["multiple_activity_answers"] = raw[["a4m", "a4r", "a4s"]].notna().sum(axis=1) > 1
    df["evidence_status"] = "OBSERVED"
    df["validation_status"] = "UNVERIFIED"
    df["currency"] = "KHR"
    df["unit"] = "reported per month"
    fields = {
        "monthly_revenue": "d4",
        "monthly_salary": "n2a",
        "monthly_electricity": "n2c",
        "raw_material": "CMBn2a",
        "inventory_purchases": "CMBn2b",
    }
    for k, v in fields.items():
        df[k] = raw[v].where(raw[v] >= 0)
    df["number_of_employees"] = raw.l1a.where(raw.l1a >= 0)
    df["start_year"] = raw.b3.where(raw.b3.between(1900, 2024))
    df["profit_status"] = labels.n7.astype("string").where(raw.n7.isin([1, 2, 3]))
    df["reported_net_amount"] = raw.n7a.where(raw.n7a >= 0)
    df["scale_review"] = "documented KHR, check magnitude"
    for k in "district business_size business_age_months startup_capital equipment_cost initial_inventory setup_cost monthly_rent monthly_utilities monthly_transport monthly_marketing monthly_other_expenses cost_of_goods_sold monthly_operating_profit operating_days average_daily_customers average_transaction_value".split():
        df[k] = None
    df["data_source"] = f.name
    df["verification_status"] = "UNVERIFIED"
    assert not df.original_record_id.duplicated().any()
    df.to_csv(DATA / "business_financial_observations.csv", index=False)
    monetary = list(fields) + ["reported_net_amount"]
    groups = ["city", "business_type", "observation_date", "currency"]
    stats = []
    for k in monetary:
        grouped = df.groupby(groups, dropna=False)[k]
        a = grouped.agg(["size", "count", "median", "mean", "min", "max", "std"])
        a["p25"] = grouped.quantile(0.25)
        a["p75"] = grouped.quantile(0.75)
        a["missing_rate"] = 1 - a["count"] / a["size"]
        a["field"] = k
        stats.append(a.reset_index())
    pd.concat(stats).to_csv(DATA / "financial_statistics.csv", index=False)
    obs = (
        df.groupby("business_type")
        .agg(
            rows=("source_id", "size"),
            cities=("city", "nunique"),
            revenue=("monthly_revenue", "count"),
            salary=("monthly_salary", "count"),
            electricity=("monthly_electricity", "count"),
            net_amount=("reported_net_amount", "count"),
        )
        .reset_index()
    )
    obs.to_csv(OUT / "observed_groups.csv", index=False)
    print(
        "ISBS",
        len(df),
        df[monetary].notna().any(axis=1).sum(),
        df[monetary].count().to_dict(),
        len(obs),
        df.business_type.isna().sum(),
    )
    print(df.groupby("city")[monetary].median().to_string())
    directory = discovery()
    aliases = {
        "cafe": ["coffee shop", "coffee", "កាហ្វេ", "ហាងកាហ្វេ", "ហាងកាហ្វែ"],
        "restaurant": ["restaurant", "ភោជនីយដ្ឋាន", "ហាងអាហារ"],
        "clothes": ["clothing shop", "clothing", "ហាងខោអាវ"],
        "car_repair": ["car repair", "auto repair", "ជួសជុលរថយន្ត"],
        "convenience": ["mini mart", "minimart"],
        "fast_food": ["fast food"],
        "guest_house": ["guesthouse", "guest house"],
    }
    for item in directory:
        k = item["id"]
        item.update(
            name_km=km_names.get(k, item["name"] if k.isdigit() else None),
            name_en=None if k.isdigit() else item["name"],
            synonyms=aliases.get(k, []),
            skills=[skills[k]] if k in skills else [],
            complexity=None,
            physical=True if k in skills else None,
            online=None,
            status="rule-based" if not k.isdigit() else "suggested",
        )
    (DATA / "taxonomy.json").write_text(
        json.dumps(directory, ensure_ascii=False, indent=1), encoding="utf8"
    )
    mapping = {
        "561": "restaurant",
        "563": "cafe",
        "551": "hotel",
        "452": "car_repair",
        "471": "convenience",
        "620": "office_it",
        "477": "clothes",
        "862": "clinic",
        "472": "market",
        "681": "office_estate_agent",
    }
    with connect() as c:
        acts = pd.read_sql_query(
            "select code,min(description) example,count(*) records,count(distinct description) variants from activities group by code order by code",
            c,
        )
        counts = dict(
            c.execute("select source,count(*) from businesses group by source")
        )
        counts["possible_duplicates"] = c.execute(
            "select count(*) from possible_duplicates"
        ).fetchone()[0]
        counts["mapped_by_province"] = dict(
            c.execute(
                "select province,count(*) from locations join businesses using(id) where source='OSM' and province is not null group by province"
            )
        )
        counts["distinct_codes"] = len(acts)
        counts["activities"] = int(acts.records.sum())
    acts["parent"] = acts.code.str[:3]
    acts["candidate"] = acts.parent.map(mapping)
    acts["status"] = acts.candidate.map(
        lambda x: "suggested" if pd.notna(x) else "unclassified"
    )
    acts.to_csv(DATA / "activity_mapping.csv", index=False)
    counts.update(
        interviews=len(df),
        monetary_rows=int(df[monetary].notna().any(axis=1).sum()),
        observed_groups=len(obs),
        unclassified=int(acts.loc[acts.candidate.isna(), "records"].sum()),
        unclassified_codes=int(acts.candidate.isna().sum()),
        verified_startup=0,
    )
    (OUT / "counts.json").write_text(
        json.dumps(counts, ensure_ascii=False, indent=1), encoding="utf8"
    )
    cover = pd.DataFrame(directory)[["id", "group", "name", "financial", "geographic"]]
    cover["startup_evidence"] = cover.id.map(
        lambda k: "SIMULATED" if k in skills else "UNAVAILABLE"
    )
    cover["verified_observations"] = 0
    cover["reason"] = (
        "ISBS groups and monthly operating fields cannot establish startup cost."
    )
    cover.to_csv(DATA / "financial_category_coverage.csv", index=False)
    cover.to_csv(OUT / "financial_coverage.csv", index=False)
    cover[cover.startup_evidence == "UNAVAILABLE"].to_csv(
        DATA / "financial_data_gaps.csv", index=False
    )
    labels = json.loads((OUT / "survey_dictionary.json").read_bytes())
    pd.DataFrame(
        [
            (p, k, v)
            for p, d in labels.items()
            for k, v in d.items()
            if re.search(
                "profit|sales|rent |salar|cost|revenue|wage|capital|invest|inventory|electricity|operating|closure|closed",
                v,
                re.I,
            )
        ],
        columns=["path", "field", "label"],
    ).to_csv(OUT / "financial_field_inventory.csv", index=False)


if __name__ == "__main__":
    extract()
