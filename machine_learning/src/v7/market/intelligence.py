"""V7 Market & Competitor Intelligence (25 Cambodian Jurisdictions).

Strict scientific guardrails:
- MoC registered businesses (30,874; zero GPS) and OSM mapped features (18,134; with GPS)
  are ALWAYS reported in separate blocks and never merged into a single count.
- Radius analysis (500m, 1km, 3km, 5km, 10km) runs ONLY when valid GPS coordinates exist.
- Never assigns fictional GPS coordinates, never treats registration counts as active
  operations or customer demand, and never estimates market size without supporting data.
"""

from __future__ import annotations

import math
from typing import Any

from src.directory import connect
from src.v5.screening import census
from src.v6_6.rag import EvidenceSearchRequestV66, search_evidence_v66


def _haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


def analyze_market_and_competitors(project_data: dict) -> dict:
    province = project_data.get("province", "Phnom Penh")
    district = project_data.get("district")
    category = project_data.get("business_category", "custom")
    lat = project_data.get("latitude")
    lon = project_data.get("longitude")
    radius_m = int(project_data.get("radius_m") or 1000)

    prov_census = census().get(province, {})
    census_est = int(float(prov_census.get("total_establishments") or 0))

    with connect() as c:
        moc_total_prov = c.execute(
            "SELECT COUNT(*) FROM businesses b JOIN locations l ON b.id=l.id WHERE b.source='MoC' AND l.province=?",
            (province,),
        ).fetchone()[0]
        osm_total_prov = c.execute(
            "SELECT COUNT(*) FROM businesses b JOIN locations l ON b.id=l.id WHERE b.source='OSM' AND l.province=?",
            (province,),
        ).fetchone()[0]

        # Top OSM categories in province
        osm_cat_dist = [
            {"category": r[0], "mapped_records": r[1]}
            for r in c.execute(
                """
                SELECT cat.subcategory, COUNT(DISTINCT b.id) AS cnt
                FROM businesses b
                JOIN locations l ON b.id=l.id
                JOIN categories cat ON b.id=cat.id
                WHERE b.source='OSM' AND l.province=? AND cat.subcategory != ''
                GROUP BY cat.subcategory
                ORDER BY cnt DESC LIMIT 10
                """,
                (province,),
            ).fetchall()
        ]

        # Same-category OSM peers in province (and district if provided)
        osm_same_prov = c.execute(
            """
            SELECT COUNT(DISTINCT b.id)
            FROM businesses b
            JOIN locations l ON b.id=l.id
            JOIN categories cat ON b.id=cat.id
            WHERE b.source='OSM' AND l.province=? AND cat.subcategory=?
            """,
            (province, category),
        ).fetchone()[0]

        # Top registered MoC activities in province (filtered via indexed locations subquery)
        moc_top_activities = [
            {"code": r[0], "description": r[1], "records": r[2]}
            for r in c.execute(
                """
                SELECT a.code, MIN(a.description), COUNT(*) AS cnt
                FROM activities a
                WHERE a.id IN (SELECT id FROM locations WHERE province=?)
                GROUP BY a.code
                ORDER BY cnt DESC LIMIT 8
                """,
                (province,),
            ).fetchall()
        ]

        # Sample MoC companies matching category or province (strictly zero GPS; LIMIT before name lookups)
        if category == "custom":
            sample_base = c.execute(
                """
                SELECT b.id, b.registration_status, l.province, l.district
                FROM locations l
                JOIN businesses b ON b.id=l.id
                WHERE l.province=? AND b.source='MoC'
                LIMIT 8
                """,
                (province,),
            ).fetchall()
        else:
            sample_base = c.execute(
                """
                SELECT DISTINCT b.id, b.registration_status, l.province, l.district
                FROM categories cat
                JOIN businesses b ON b.id=cat.id
                JOIN locations l ON l.id=b.id
                WHERE cat.subcategory=? AND b.source='MoC' AND l.province=?
                LIMIT 8
                """,
                (category, province),
            ).fetchall()
        moc_sample = []
        for bid, reg_status, prov_val, dist_val in sample_base:
            en_row = c.execute("SELECT name FROM names WHERE id=? AND language='en' LIMIT 1", (bid,)).fetchone()
            km_row = c.execute("SELECT name FROM names WHERE id=? AND language='km' LIMIT 1", (bid,)).fetchone()
            moc_sample.append(
                {
                    "id": bid,
                    "name_en": en_row[0] if en_row else None,
                    "name_km": km_row[0] if km_row else None,
                    "registration_status": reg_status,
                    "province": prov_val,
                    "district": dist_val,
                    "has_coordinates": False,
                    "operating_status": "UNVERIFIED",
                }
            )

        # Radius analysis ONLY when genuine GPS coordinates exist
        radius_analysis = None
        nearby_osm_competitors: list[dict] = []
        if lat is not None and lon is not None:
            osm_points = c.execute(
                """
                SELECT b.id,
                       (SELECT name FROM names WHERE id=b.id AND language='en' LIMIT 1),
                       (SELECT name FROM names WHERE id=b.id AND language='km' LIMIT 1),
                       l.latitude, l.longitude, cat.subcategory
                FROM businesses b
                JOIN locations l ON b.id=l.id
                LEFT JOIN categories cat ON b.id=cat.id
                WHERE b.source='OSM' AND l.province=? AND l.latitude IS NOT NULL AND l.longitude IS NOT NULL
                """,
                (province,),
            ).fetchall()
            radii = [500, 1000, 3000, 5000, 10000]
            counts_by_radius = {str(rad): {"all_osm": 0, "same_category_osm": 0} for rad in radii}
            seen_per_rad = {rad: set() for rad in radii}
            for bid, nen, nkm, plat, plon, subcat in osm_points:
                dist = _haversine_m(float(lat), float(lon), float(plat), float(plon))
                if dist > 10000:
                    continue
                for rad in radii:
                    if dist <= rad and bid not in seen_per_rad[rad]:
                        seen_per_rad[rad].add(bid)
                        counts_by_radius[str(rad)]["all_osm"] += 1
                        if subcat == category:
                            counts_by_radius[str(rad)]["same_category_osm"] += 1
                if dist <= radius_m and (category == "custom" or subcat == category):
                    nearby_osm_competitors.append(
                        {
                            "id": bid,
                            "name": nen or nkm or bid,
                            "category": subcat,
                            "distance_m": round(dist, 1),
                            "latitude": plat,
                            "longitude": plon,
                            "source": "OSM",
                        }
                    )
            nearby_osm_competitors.sort(key=lambda x: x["distance_m"])
            nearby_osm_competitors = nearby_osm_competitors[:12]
            radius_analysis = {
                "coordinates_provided": True,
                "center": {"latitude": lat, "longitude": lon},
                "selected_radius_m": radius_m,
                "counts_by_radius_m": counts_by_radius,
                "note": "Distances computed strictly on OSM mapped features only; MoC records lack GPS and are excluded.",
            }
        else:
            radius_analysis = {
                "coordinates_provided": False,
                "selected_radius_m": radius_m,
                "counts_by_radius_m": None,
                "note": "No GPS coordinates supplied. Radius distance analysis is disabled to avoid fictional coordinates.",
            }

    # Retrieve relevant RAG knowledge context
    rag_hits = []
    try:
        rag_res = search_evidence_v66(
            EvidenceSearchRequestV66(
                query=f"{province} {category.replace('_', ' ')} business market census",
                mode="reranked",
                province=province,
                k=4,
            )
        )
        rag_hits = rag_res["items"]
    except Exception:
        rag_hits = []

    return {
        "province": province,
        "province_kh": prov_census.get("province_kh", province),
        "district": district,
        "business_category": category,
        "economic_census_2022": {
            "total_establishments": census_est,
            "collection_year": 2022,
            "evidence_status": "OBSERVED",
            "note": "2022 provincial establishment count — descriptive context only, NOT customer demand or market size.",
        },
        "moc_registered_layer": {
            "province_total_registered_records": moc_total_prov,
            "top_activities": moc_top_activities,
            "sample_records": moc_sample,
            "has_gps": False,
            "snapshot_note": "Partial MoC snapshot (30,874 total nationwide). Registration does not confirm active operation.",
        },
        "osm_mapped_layer": {
            "province_total_mapped_features": osm_total_prov,
            "same_category_mapped_in_province": osm_same_prov,
            "category_distribution": osm_cat_dist,
            "nearby_mapped_competitors": nearby_osm_competitors,
            "snapshot_date": "2026-12-18",
            "attribution": "© OpenStreetMap contributors (ODbL). Low mapped counts may indicate incomplete mapping, not guaranteed demand.",
        },
        "radius_analysis": radius_analysis,
        "rag_evidence": rag_hits,
        "strict_limitations": [
            "MoC registered businesses and OSM mapped features are separate sources and must NEVER be summed into a single competitor count.",
            "No market size (TAM/SAM/SOM) or customer demand is estimated because verified buyer surveys are unavailable.",
            "Low recorded competitor counts do NOT imply guaranteed customer demand.",
        ],
    }
