"""Local census geometry and indexed OSM observations."""

import math
import sqlite3
from functools import lru_cache

from pyproj import Transformer
from shapely import Point, from_wkb, prepare
from sklearn.neighbors import BallTree

from src.core.runtime_assets import (
    is_valid_runtime_file,
    open_sqlite_readonly,
    require_runtime_assets,
)
from src.financial_engine import Field, Strict
from src.recommendation_engine import np, poi, root


class Location(Strict):
    province: str = Field(min_length=1)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    district: str | None = None
    commune: str | None = None
    radius_m: int = Field(1000, ge=1, le=50000)


project = Transformer.from_crs(4326, 32648, always_xy=True)


def boundaries():
    require_runtime_assets("Geographic census boundaries", ("datasets/raw/economic_census_2022.sqlite",))
    db = open_sqlite_readonly("datasets/raw/economic_census_2022.sqlite")
    result = {}
    for name, b in db.execute("SELECT province,geometry FROM economic"):
        # Uncompressed little-endian SpatiaLite XY MultiPolygon, EPSG 32648.
        if b[:6] != bytes.fromhex("0001887f0000") or b[38] != 124 or b[-1] != 254:
            raise ValueError("Boundary format")
        g = from_wkb(bytes([1]) + b[39:-1])
        if not g.is_valid:
            raise ValueError("Invalid province geometry")
        prepare(g)
        result[name] = g
    db.close()
    return result


# Avoid import-time crash when external raw census SQLite is not mounted yet;
# functions below fail fast with MissingRuntimeAssetsError (HTTP 503) if queried without data.
areas = boundaries() if is_valid_runtime_file("datasets/raw/economic_census_2022.sqlite") else {}


def province(q: Location) -> str:
    if not areas:
        areas.update(boundaries())
    name = next((n for n in areas if n.casefold() == q.province.casefold()), None)
    if not name:
        raise ValueError("Unknown province")
    if not areas[name].covers(Point(*project.transform(q.longitude, q.latitude))):
        raise ValueError("Coordinates outside requested census province")
    return name


coords = ["latitude", "longitude"]
points = (
    poi[poi.latitude.between(-90, 90) & poi.longitude.between(-180, 180)]
    .drop_duplicates("osm_key")
    .reset_index(drop=True)
    if len(poi)
    else poi.copy()
)
R = 6371000


def tree(data):
    return BallTree(np.radians(data[coords].to_numpy()), metric="haversine")


index = tree(points) if len(points) else None


@lru_cache(32)
def category_tree(category: str):
    require_runtime_assets("OSM spatial index", ("datasets/processed/poi_clean.csv",))
    subset = points[points.category == category]
    return tree(subset) if len(subset) else None


@lru_cache(512)
def nearby(lat: float, lon: float, radius: int):
    require_runtime_assets("OSM spatial index", ("datasets/processed/poi_clean.csv",))
    if index is None:
        raise ValueError("Spatial index not initialized")
    ids = index.query_radius(np.radians([[lat, lon]]), r=radius / R)[0]
    p = points.iloc[ids]
    return len(p), p.category.value_counts().to_dict(), int(p.duplicated(coords).sum())


def market(q: Location, category: str) -> dict:
    n, counts, duplicates = nearby(q.latitude, q.longitude, q.radius_m)
    c = int(counts.get(category, 0))
    t = category_tree(category)
    distance = (
        float(t.query(np.radians([[q.latitude, q.longitude]]))[0][0, 0] * R)
        if t
        else None
    )
    return dict(
        radius_m=q.radius_m,
        nearby_competitors=c,
        nearby_pois=n,
        co_located_extra_records=duplicates,
        nearest_recorded_m=distance,
        density_per_km2=round(c / math.pi / (q.radius_m / 1000) ** 2, 3),
        local_share=c / n if n else None,
        coverage="UNVERIFIED" if n else "NO_RECORDS",
        market_demand_score=None,
        counts_by_radius={
            str(r): int(nearby(q.latitude, q.longitude, r)[1].get(category, 0))
            for r in [500, 1000, 3000, 5000]
        },
    )
