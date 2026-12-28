"""Static dashboard and authenticated, read-only reference data."""

import csv
from functools import lru_cache
from math import isfinite

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pyproj import Transformer
from shapely import transform

from src.geographic_engine import areas
from src.recommendation_engine import economic, root

router = APIRouter(include_in_schema=False)
WEB = root / "web"
FILES = {
    "/ui": "index73.html",
    "/ui-v71": "index71.html",
    "/ui-v7": "index7.html",
    "/ui-v66": "index66.html",
    "/ui-v65": "index65.html",
    "/evaluation": "evaluation.html",
    "/evaluation/admin": "evaluation_admin.html",
    **{
        "/ui-static/" + name: name
        for name in (
            "css/style.css","css/v6.css","css/v65.css","css/v66.css","css/v7.css","css/v75.css","css/eval_v77.css","js/v75.js","js/v7.js","js/v66.js","js/v65.js","js/v6.js","js/eval_portal.js","js/eval_admin.js",
            "js/api.js",
            "js/location.js",
            "assets/leaflet.css",
            "assets/leaflet.js",
            "js/app.js","js/directory.js","js/v5.js",
            "js/charts.js",
            "js/locale.js",
            "assets/inter.woff2",
            "assets/khmer.woff2",
            "assets/chart.min.js",
            "assets/logo.svg",
        )
    },
}


def static_file(name: str):
    def serve():
        return FileResponse(
            WEB / name,
            headers={
                "Content-Security-Policy": "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
                "Cache-Control": "no-cache",
            },
        )

    return serve


for url, filename in FILES.items():
    router.add_api_route(url, static_file(filename), methods=["GET"])


@router.get("/ui-data/map")
@lru_cache(maxsize=1)
def province_map() -> list[dict]:
    """Simplified boundaries for display only. API validation uses full geometry."""
    inverse = Transformer.from_crs(32648, 4326, always_xy=True)
    rows = []
    for row in economic.itertuples():
        shape = transform(
            areas[row.province].simplify(1300), inverse.transform, interleaved=False
        )
        polygons = shape.geoms if shape.geom_type == "MultiPolygon" else [shape]
        rows.append(
            dict(
                name=row.province,
                km=row.province_kh,
                count=int(row.total_establishments),
                rings=[
                    [[round(x, 4), round(y, 4)] for x, y in p.exterior.coords]
                    for p in polygons
                    if p.area > 0.0005
                ],
            )
        )
    return rows


@router.get("/ui-data/research")
def research() -> list[dict]:
    """Release only four aggregate discrimination results for experiment D."""
    names = {
        "LogisticRegression": "Logistic Regression",
        "RandomForestClassifier": "Random Forest",
        "DecisionTreeClassifier": "Decision Tree",
        "XGBClassifier": "XGBoost",
    }
    results = {k: {"name": v} for k, v in names.items()}
    try:
        with (root / "reports/v2/comparison.csv").open(encoding="utf-8-sig") as stream:
            for row in csv.DictReader(stream):
                key, split = row["model"], row["scheme"]
                if (
                    row["experiment"] == "D"
                    and key in names
                    and split in ("random", "city")
                ):
                    value = float(row["auc"])
                    if isfinite(value) and 0 <= value <= 1:
                        results[key][split] = value
    except (OSError, KeyError, ValueError, csv.Error):
        raise HTTPException(503, "Research summary unavailable") from None
    return [item for item in results.values() if len(item) == 3]
