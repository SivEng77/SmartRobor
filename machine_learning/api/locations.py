"""Province defaults and reverse lookup using the same census geometry as screening."""

from functools import lru_cache

import numpy as np
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from pyproj.enums import TransformDirection
from shapely import Point

from src.financial_engine import Strict
from src.geographic_engine import (
    Location,
    R,
    areas,
    index,
    nearby,
    points,
    project,
    province,
)
from src.recommendation_engine import economic

router = APIRouter(prefix="/api/v2/locations", tags=["Locations"])
# Reviewed named marketplace features from the local POI snapshot, keyed by census code.
MARKETS = {
    1: "way/509402477",
    2: "way/48681402",
    3: "way/488465429",
    4: "way/508485801",
    5: "way/490568428",
    6: "way/514067030",
    7: "way/480011391",
    8: "way/377437402",
    9: "way/514838356",
    10: "way/479837064",
    13: "way/1213921613",
    14: "way/571743424",
    15: "way/224715907",
    16: "way/378905988",
    17: "way/42672882",
    18: "way/932635568",
    19: "way/53356309",
    20: "way/304058307",
    21: "way/523938894",
    22: "way/515865785",
    23: "way/938019176",
    24: "node/5415136156",
    25: "way/968145428",
}
PROJECT_POINTS = {11: (12.4558, 107.1881), 12: (11.5564, 104.9282)}
MARKER_LIMIT = 150


class Coordinates(Strict):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    radius_m: int = Field(1000, ge=1, le=50000)


class Coverage(BaseModel):
    radius_m: int
    nearby_pois: int
    coverage: str
    completeness_verified: bool = False


class Reference(BaseModel):
    province_code: int
    name_en: str
    name_km: str
    reference_latitude: float
    reference_longitude: float
    coordinate_source: str
    reference_name: str | None = None
    osm_key: str | None = None
    boundary_available: bool = True
    boundary_source: str = "Economic Census 2022"
    districts_available: bool = False
    communes_available: bool = False
    reference_coverage: Coverage


class Marker(BaseModel):
    latitude: float
    longitude: float
    category: str
    name: str | None


class Resolved(Reference):
    latitude: float
    longitude: float
    selected_coverage: Coverage
    businesses: list[Marker]
    markers_truncated: bool
    attribution: str = "© OpenStreetMap contributors"


def coverage(lat: float, lon: float, radius: int) -> Coverage:
    n = nearby(lat, lon, radius)[0]
    return Coverage(
        radius_m=radius,
        nearby_pois=n,
        coverage="NO_RECORDS" if not n else "LIMITED" if n < 20 else "UNVERIFIED",
    )


@lru_cache(maxsize=1)
def references() -> dict[int, Reference]:
    markets = points[points.category == "marketplace"].set_index("osm_key")
    result = {}
    for row in economic.itertuples():
        code = int(row.province_code)
        name = row.province
        key = MARKETS.get(code)
        title = None
        if code in PROJECT_POINTS:
            lat, lon = PROJECT_POINTS[code]
            source = "PROJECT_REFERENCE"
        elif key in markets.index:
            market = markets.loc[key]
            lat, lon = float(market.latitude), float(market.longitude)
            title = str(market["name"])
            source = "OSM_MARKETPLACE"
        else:
            lat = lon = 0
        if not areas[name].contains(Point(*project.transform(lon, lat))):
            interior = areas[name].representative_point()
            lon, lat = project.transform(
                interior.x, interior.y, direction=TransformDirection.INVERSE
            )
            source = "CENSUS_INTERIOR"
            title = key = None
        province(Location(province=name, latitude=lat, longitude=lon))
        result[code] = Reference(
            province_code=code,
            name_en=name,
            name_km=row.province_kh,
            reference_latitude=lat,
            reference_longitude=lon,
            coordinate_source=source,
            reference_name=title,
            osm_key=key,
            reference_coverage=coverage(lat, lon, 1000),
        )
    return result


@router.get("/provinces")
def list_provinces() -> dict[str, list[Reference]]:
    return {"provinces": sorted(references().values(), key=lambda r: r.name_en)}


@router.get("/provinces/{province_code}")
def get_province(province_code: int) -> Reference:
    ref = references().get(province_code)
    if ref is None:
        raise HTTPException(404, "Unknown census province code")
    return ref


@router.post("/resolve")
def resolve(q: Coordinates) -> Resolved:
    """Return a province only if the selected point has one unambiguous match."""
    point = Point(*project.transform(q.longitude, q.latitude))
    matches = [ref for ref in references().values() if areas[ref.name_en].covers(point)]
    if len(matches) != 1:
        raise HTTPException(422, "Choose a point inside one census province")
    selected = coverage(q.latitude, q.longitude, q.radius_m)
    indices, _ = index.query_radius(
        np.radians([[q.latitude, q.longitude]]),
        r=q.radius_m / R,
        return_distance=True,
        sort_results=True,
    )
    sample = points.iloc[indices[0][:MARKER_LIMIT]][
        ["latitude", "longitude", "category", "name"]
    ]
    return Resolved(
        **matches[0].model_dump(),
        latitude=q.latitude,
        longitude=q.longitude,
        selected_coverage=selected,
        businesses=sample.astype(object).where(sample.notna(), None).to_dict("records"),
        markers_truncated=selected.nearby_pois > MARKER_LIMIT,
    )
