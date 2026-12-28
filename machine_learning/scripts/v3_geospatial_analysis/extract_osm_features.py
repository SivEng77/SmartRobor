"""Build local ODbL extracts. Run with python -m scripts.v3_geospatial_analysis.extract_osm_features."""

import json
from pathlib import Path

import osmium as osm
import pandas as pd
import shapely as sh
from scipy.spatial import cKDTree

from src.geographic_engine import areas, project

out = Path("datasets/v3")
path = next((out / "source").glob("*.pbf"))
factory = osm.geom.WKBFactory()

keys = {
    "amenity": [
        "school",
        "university",
        "college",
        "hospital",
        "clinic",
        "pharmacy",
        "marketplace",
        "bus_station",
        "bank",
        "restaurant",
        "cafe",
        "fast_food",
        "bar",
        "library",
        "townhall",
        "police",
        "post_office",
        "community_centre",
        "kindergarten",
        "doctors",
        "ferry_terminal",
        "taxi",
        "public_building",
        "fire_station",
        "courthouse",
    ],
    "shop": ["supermarket", "mall", "convenience", "clothes", "car_repair"],
    "tourism": ["hotel", "guest_house", "attraction", "museum"],
    "building": [
        "office",
        "factory",
        "industrial",
        "commercial",
        "retail",
        "residential",
        "school",
        "hospital",
        "university",
        "hotel",
        "apartments",
        "public",
    ],
    "landuse": ["industrial", "residential", "commercial", "retail"],
    "man_made": ["works"],
    "highway": ["bus_stop"],
    "railway": ["station", "halt"],
    "aeroway": ["terminal"],
}
roads = {
    "motorway",
    "trunk",
    "primary",
    "secondary",
    "tertiary",
    "residential",
    "unclassified",
    "service",
    "living_street",
    "motorway_link",
    "trunk_link",
    "primary_link",
    "secondary_link",
    "tertiary_link",
}


def kind(t):
    for k, choices in keys.items():
        if t.get(k) in choices:
            v = t[k]
            return {
                "works": "factory",
                "apartments": "residential",
                "retail": "commercial",
                "marketplace": "market",
            }.get(v, v)
    if t.get("public_transport"):
        return "transport"
    if t.get("office"):
        return "office"
    if t.get("industrial") == "factory":
        return "factory"
    if t.get("highway") in roads:
        return "road"


rows = {}
errors = 0
stats = {}
for obj in osm.FileProcessor(str(path)).with_locations().with_areas():
    typ = obj.type_str()
    stats[typ] = stats.get(typ, 0) + 1
    if not obj.tags:
        continue
    tags = dict(obj.tags)
    cat = kind(tags)
    if not cat or typ == "r":
        continue
    try:
        if typ == "a":
            key = ("w" if obj.from_way() else "r") + str(obj.orig_id())
            g = sh.from_wkb(factory.create_multipolygon(obj))
        elif typ == "w":
            key = "w" + str(obj.id)
            g = sh.from_wkb(factory.create_linestring(obj))
        else:
            key = "n" + str(obj.id)
            g = sh.Point(obj.location.lon, obj.location.lat)
        point = (
            g.representative_point()
            if typ != "w"
            else g.interpolate(0.5, normalized=True)
        )
        rows[key] = (
            cat,
            tags.get("name", ""),
            point.x,
            point.y,
            json.dumps(tags, ensure_ascii=False),
            g.wkb_hex,
        )
    except (RuntimeError, ValueError, sh.errors.GEOSException):
        errors += 1
df = pd.DataFrame.from_dict(
    rows, orient="index", columns=["kind", "name", "lon", "lat", "tags", "wkb"]
)
df.index.name = "osm_id"
points = sh.points(*project.transform(df.lon, df.lat))
df["province"] = ""
for name, g in areas.items():
    df.loc[sh.covers(g, points), "province"] = name
df["duplicate_of"] = ""
names = df.name.str.casefold().str.strip()
for i, j in sorted(cKDTree(sh.get_coordinates(points)).query_pairs(20)):
    if (
        df.iat[i, 0] == df.iat[j, 0]
        and names.iat[i]
        and names.iat[i] == names.iat[j]
        and df.iat[i, 0] != "road"
    ):
        df.iat[j, 7] = df.iat[i, 7] or df.index[i]
df.to_csv(out / "osm.csv.gz", compression={"method": "gzip", "compresslevel": 1})
df[(df.duplicate_of == "") & (df.province != "")].drop(columns=["tags", "wkb"]).to_csv(
    out / "points.csv", index=True
)
print(stats, errors, len(df), df.duplicate_of.ne("").sum())
Path("reports/v3/osm.json").write_text(
    json.dumps(
        {
            "objects": stats,
            "geometry_errors": errors,
            "features": len(df),
            "possible_duplicates": int(df.duplicate_of.ne("").sum()),
            "timestamp": osm.io.Reader(str(path))
            .header()
            .get("osmosis_replication_timestamp"),
        }
    )
)
