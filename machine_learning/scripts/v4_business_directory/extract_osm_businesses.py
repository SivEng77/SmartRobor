"""Business-specific pass over the original snapshot, independent of V3."""

import json

import osmium as osm
import pandas as pd
import shapely as sh
from scipy.spatial import cKDTree

from src.directory import OSM, ROOT
from src.geographic_engine import areas, project

path = next((ROOT / "datasets/v3/source").glob("*.pbf"))
factory = osm.geom.WKBFactory()


def kind(t):
    for k in [
        "shop",
        "amenity",
        "tourism",
        "craft",
        "office",
        "industrial",
        "man_made",
    ]:
        v = t.get(k)
        if not v or v in (
            "no",
            "vacant",
            "closed",
            "disused",
            "abandoned",
            "empty",
            "private",
        ):
            continue
        if k == "shop":
            return v if v in OSM else "retail_other"
        if k == "amenity" and v in (
            "restaurant",
            "fast_food",
            "bar",
            "cafe",
            "bank",
            "pharmacy",
            "clinic",
            "hospital",
            "doctors",
            "marketplace",
            "dentist",
            "fuel",
            "car_wash",
            "car_rental",
            "veterinary",
            "pub",
            "ice_cream",
            "biergarten",
            "cinema",
            "money_transfer",
            "bureau_de_change",
        ):
            return {"marketplace": "market"}.get(v, v)
        if k == "tourism" and v in (
            "hotel",
            "guest_house",
            "hostel",
            "resort",
            "motel",
            "apartment",
        ):
            return v
        if k == "craft":
            return "craft"
        if k == "office" and v in (
            "company",
            "accountant",
            "insurance",
            "it",
            "lawyer",
            "estate_agent",
            "financial",
            "consulting",
            "architect",
            "travel_agent",
            "advertising_agency",
            "logistics",
            "telecommunication",
            "construction_company",
        ):
            return "office_" + v
        if (k == "industrial" and v == "factory") or (k == "man_made" and v == "works"):
            return "factory"
    return None


rows = {}
errors = 0
for obj in osm.FileProcessor(str(path)).with_locations().with_areas():
    typ = obj.type_str()
    if typ == "r" or not obj.tags:
        continue
    tags = dict(obj.tags)
    cat = kind(tags)
    if not cat or tags.get("access") == "private" or tags.get("disused") == "yes":
        continue
    try:
        if typ == "a":
            key = ("w" if obj.from_way() else "r") + str(obj.orig_id())
            point = sh.from_wkb(factory.create_multipolygon(obj)).representative_point()
        elif typ == "w":
            key = "w" + str(obj.id)
            point = sh.from_wkb(factory.create_linestring(obj)).interpolate(
                0.5, normalized=True
            )
        else:
            key = "n" + str(obj.id)
            point = sh.Point(obj.location.lon, obj.location.lat)
        allowed = {
            k: v
            for k, v in tags.items()
            if k
            in (
                "name",
                "name:km",
                "name:en",
                "alt_name",
                "short_name",
                "brand",
                "shop",
                "amenity",
                "craft",
                "office",
                "tourism",
                "addr:district",
                "addr:commune",
                "ref:company",
                "website",
            )
        }
        rows[key] = (
            cat,
            tags.get("name", ""),
            point.x,
            point.y,
            json.dumps(allowed, ensure_ascii=False),
        )
    except (RuntimeError, ValueError, sh.errors.GEOSException):
        errors += 1
df = pd.DataFrame.from_dict(
    rows, orient="index", columns=["kind", "name", "lon", "lat", "tags"]
)
df.index.name = "osm_id"
points = sh.points(*project.transform(df.lon, df.lat))
df["province"] = ""
for name, g in areas.items():
    df.loc[sh.covers(g, points), "province"] = name
df["duplicate_of"] = ""
names = df.name.str.strip().str.casefold()
for i, j in sorted(cKDTree(sh.get_coordinates(points)).query_pairs(20)):
    if df.iat[i, 0] == df.iat[j, 0] and names.iat[i] and names.iat[i] == names.iat[j]:
        df.iat[j, 6] = df.iat[i, 6] or df.index[i]
df.to_csv(ROOT / "datasets/v4/osm.csv.gz")
print(
    len(df),
    errors,
    (df.province == "").sum(),
    df.duplicate_of.ne("").sum(),
    df.kind.value_counts(),
)
