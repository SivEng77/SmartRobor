"""Indexed OSM evidence. Road counts represent way midpoints only."""

import math
from functools import lru_cache

import numpy as np
import pandas as pd
import yaml

from src.geographic_engine import R, province, tree
from src.recommendation_engine import root

cfg = yaml.safe_load((root / "config/v3.yaml").read_text())
report = root / "reports/v3"


@lru_cache(1)
def store():
    d = pd.read_csv(
        root / "datasets/v3/points.csv", usecols=["kind", "lat", "lon"]
    ).rename(columns={"lat": "latitude", "lon": "longitude"})
    census = pd.read_csv(report / "census.csv").set_index("province")
    registry = pd.read_csv(report / "registry_quality.csv").set_index("province")
    sector = pd.read_csv(report / "province_sectors.csv").set_index(
        ["province", "sector"]
    )
    return d, tree(d), census, registry, sector


@lru_cache(16)
def category_index(cat):
    d = store()[0]
    subset = d[d.kind == cat]
    return tree(subset) if len(subset) else None


@lru_cache(256)
def counts(lat, lon, radius):
    d, index, *_ = store()
    ids = index.query_radius(np.radians([[lat, lon]]), r=radius / R)[0]
    return d.kind.iloc[ids].value_counts().to_dict()


def metrics(q, cat, radius):
    c = counts(q.latitude, q.longitude, radius)
    area = math.pi * (radius / 1000) ** 2
    n = sum(c.values()) - c.get("road", 0)
    rivals = c.get(cat, 0)
    support = {k: c.get(k, 0) for k in cfg["rules"][cat]}
    transit = sum(
        c.get(k, 0)
        for k in [
            "bus_station",
            "station",
            "bus_stop",
            "taxi",
            "terminal",
            "transport",
            "ferry_terminal",
            "halt",
        ]
    )
    return {
        "radius_m": radius,
        "features": n,
        "competitors": rivals,
        "competitor_density": rivals / area,
        "complements": support,
        "complement_density": sum(support.values()) / area,
        "transport": transit,
        "road_midpoints": c.get("road", 0),
        "education": sum(c.get(k, 0) for k in ["school", "university", "college"]),
        "residential": c.get("residential", 0),
        "commercial": sum(
            c.get(k, 0) for k in ["commercial", "mall", "market", "supermarket"]
        ),
        "coverage": "NO_RECORDS"
        if not n
        else "LIMITED"
        if n < cfg["minimum_features"]
        else "UNVERIFIED",
    }


def opportunity(q, cat):
    name = province(q)
    _, _, census, registry, sector = store()
    idx = category_index(cat)
    nearest = (
        float(idx.query(np.radians([[q.latitude, q.longitude]]))[0][0, 0] * R)
        if idx
        else None
    )
    rings = {
        str(r): metrics(q, cat, r) for r in sorted({500, 1000, 3000, 5000, q.radius_m})
    }
    selected = rings[str(q.radius_m)]
    context = {
        "census": census.loc[[name]].to_dict("records")[0],
        "registry": registry.loc[[name]].to_dict("records")[0],
        "provisional_sector": sector.loc[[(name, cat)]].to_dict("records")[0]
        if (name, cat) in sector.index
        else None,
    }
    for k, v in context["census"].items():
        if pd.isna(v):
            context["census"][k] = None
    return {
        "province": name,
        "category": cat,
        "selected": selected,
        "radii": rings,
        "nearest_competitor_m": nearest,
        "counts": counts(q.latitude, q.longitude, q.radius_m),
        "context": context,
        "direct_demand": None,
        "limitations": [
            "Incomplete map coverage",
            "Proximity hypotheses only",
            "Registered addresses only",
            "Road midpoints are not travel times",
        ],
        "sources": {
            "OpenStreetMap contributors": 2026,
            "Economic Census": 2022,
            "MoC partial registry": 2026,
        },
    }


def factors(m):
    if m["coverage"] != "UNVERIFIED":
        return {}
    # Cap saturation. No positive reward for an unobserved competitor.
    out = {}
    if m["competitors"]:
        out["competition"] = 100 / (1 + 10 * m["competitors"] / m["features"])
    if m["complement_density"]:
        out["proximity"] = (
            100
            * m["complement_density"]
            / (m["complement_density"] + cfg["saturation_per_km2"])
        )
    if m["transport"]:
        out["access"] = 100 * m["transport"] / (m["transport"] + 3)
    return out
