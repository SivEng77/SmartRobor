"""Province profiles and conservative partial-registry sector context."""

import sqlite3
from pathlib import Path

import pandas as pd

r = Path("datasets/v3/source")
o = Path("reports/v3")
d = pd.read_sql(
    "select * from economic", sqlite3.connect(next(r.glob("economic*sqlite")))
)
guide = pd.read_csv(next(r.glob("*attribute*")))
assert len(guide) == 339
keys = guide["Field Attribute"].str.lower()
guide["ambiguous"] = keys.duplicated(False)
guide["column_exists"] = keys.isin(d.columns.str.lower())
cols = [
    "bos_est",
    "bos_eng",
    "cam",
    "foreign",
    "ren",
    "st_bu",
    "ho_me",
    "tra_ma",
    "mo_mall",
]
guide["profile"] = keys.isin(cols)
guide.to_csv(o / "dictionary_review.csv", index=False)
p = d[["province", "province_k"] + cols].copy()
for k in cols:
    p[k] = pd.to_numeric(
        p[k].astype(str).str.replace(",", "", regex=False).replace("-", None)
    )
p["engaged_per_establishment"] = p.bos_eng / p.bos_est
p["national_establishment_share"] = p.bos_est / p.bos_est.sum()
p["home_share"] = p.ho_me / p.bos_est
p.to_csv(o / "census.csv", index=False)
db = sqlite3.connect(r / "companies.sqlite")
c = pd.read_sql(
    "select registration_id,province,district,commune,registered_date from companies",
    db,
)
a = pd.read_sql(
    "select registration_id,activity_code,activity_label from activities", db
)
assert c.registration_id.is_unique
assert set(c.registration_id) - set(a.registration_id) == set(
    (r / "missing_activity_ids.txt").read_text().split()
)
lookup = dict(zip(p.province_k, p.province)) | {
    "កណ្ដាល": "Kandal",
    "ឧត្ដរមានជ័យ": "Oddar Meanchey",
}
c["province"] = c.province.map(lookup)
assert c.province.nunique() == 25
c["year"] = pd.to_datetime(c.registered_date, errors="coerce").dt.year
c["has_activity"] = c.registration_id.isin(a.registration_id)
c["has_commune"] = c.commune.notna()
c["has_district"] = c.district.notna()
c.groupby(["province", "year"], dropna=False).size().to_csv(o / "registry_trends.csv")
c.groupby("province", dropna=False).agg(
    companies=("registration_id", "size"),
    activity_fraction=("has_activity", "mean"),
    district_fraction=("has_district", "mean"),
    commune_fraction=("has_commune", "mean"),
).to_csv(o / "registry_quality.csv")
mapping = {
    "561": "restaurant",
    "551": "hotel",
    "452": "car_repair",
    "862": "clinic",
    "563": "cafe",
}
m = a[["activity_code", "activity_label"]].drop_duplicates().copy()
m["candidate"] = m.activity_code.str[:3].map(mapping)
m["confidence"] = m.candidate.map(
    {
        "restaurant": "medium",
        "hotel": "medium",
        "car_repair": "medium",
        "clinic": "medium",
        "cafe": "low",
    }
).fillna("unmapped")
m["review_required"] = True
m.to_csv(o / "activity_mapping.csv", index=False)
a["sector"] = a.activity_code.str[:3].map(mapping)
sector = (
    a.dropna(subset=["sector"])
    .drop_duplicates(["registration_id", "sector"])
    .merge(c, validate="many_to_one")
)
for n in [1, 2, 3]:
    keys = ["province", "district", "commune"][:n]
    counts = c.groupby(keys, dropna=False).size().rename("companies")
    counts.to_csv(o / (keys[-1] + "_distribution.csv"))
    shares = (
        sector.groupby(keys + ["sector"], dropna=False)
        .size()
        .rename("linked")
        .reset_index()
        .merge(counts.reset_index(), on=keys)
    )
    shares["share"] = shares.linked / shares.companies
    shares.to_csv(o / (keys[-1] + "_sectors.csv"), index=False)
trend = pd.read_csv(next(r.glob("New*csv"))).sort_values(
    ["new_business_registration", "year"]
)
trend["annual_change"] = trend.groupby(
    "new_business_registration"
).number_of_registration.diff()
trend.to_csv(o / "national_trends.csv", index=False)
print(p.bos_est.sum(), c.year.max(), c.province.isna().sum(), guide.column_exists.sum())
