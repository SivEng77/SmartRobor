"""Phase 6 & Phase 7: Location & Market Intelligence + Ministry of Commerce (MoC) Business Intelligence.

Key guarantees:
- Supports all 25 Cambodian jurisdictions using existing OSM POIs (18,134), MoC registry (30,874 companies /
  120,009 activities), and Economic Census 2022 (753,670 establishments).
- Supports GPS radius analysis at 500m, 1km, 3km, 5km, and 10km using BallTree Haversine over observed OSM POIs.
- Strictly distinguishes: observed mapped businesses (OSM), registered companies (MoC, has_gps=False),
  estimated provincial census context, missing geographic evidence, and unverified operating status.
- Never invents population density, foot traffic, rent prices, purchasing power, contact details, or GPS coordinates.
- Handles bilingual Khmer/English business term synonyms transparently.
"""

from __future__ import annotations

import contextlib
import math
import sqlite3
import time
from functools import lru_cache
from typing import Any

from src.core.runtime_assets import open_sqlite_readonly, require_runtime_assets
from src.geographic_engine import nearby as osm_nearby, points as osm_points
from src.v5.screening import census as census_map
from src.v6.engine import evidence as province_osm_counts
from src.v7_2.datasets_audit import DIR_DB
from src.v7_3.data_intelligence import ensure_moc_fts_index, search_moc_fast
from src.v7_5.catalog import get_opportunity_by_id
from src.v7_5.profiling import SUPPORTED_PROVINCES, resolve_province

SUPPORTED_RADII_M = (500, 1000, 3000, 5000, 10000)

# Phase 7 Bilingual Business Synonym Groups
BILINGUAL_SYNONYM_GROUPS: list[tuple[str, ...]] = [
    ("coffee", "cafe", "café", "espresso", "កាហ្វេ", "ហាងកាហ្វេ"),
    ("restaurant", "food", "eatery", "khmer food", "dining", "ភោជនីយដ្ឋាន", "ម្ហូប", "អាហារ"),
    ("computer", "it", "technology", "software", "tech", "laptop", "កុំព្យូទ័រ", "បច្ចេកវិទ្យា", "អាយធី"),
    ("clothes", "clothing", "apparel", "fashion", "garment", "សម្លៀកបំពាក់", "ខោអាវ"),
    ("phone", "mobile", "smartphone", "telecom", "ទូរស័ព្ទ"),
    ("grocery", "convenience", "minimart", "mart", "supermarket", "លក់ចាប់ហួយ", "ផ្សារទំនើប"),
    ("agriculture", "agri", "farm", "vegetable", "organic", "rice", "កសិកម្ម", "បន្លែ", "កសិផល"),
    ("beauty", "salon", "cosmetics", "hair", "សម្រស់", "សាឡន"),
    ("printing", "print", "photocopy", "copy", "stationery", "បោះពុម្ព"),
    ("motorcycle", "motorbike", "auto", "car repair", "mechanic", "ម៉ូតូ", "ជួសជុល"),
    ("laundry", "cleaning", "wash", "បោកអ៊ុត"),
    ("delivery", "logistics", "express", "courier", "transport", "ដឹកជញ្ជូន"),
    ("pharmacy", "pharmaceutical", "medicine", "drugstore", "ឱសថស្ថាន", "ឱសថ"),
    ("design", "graphic", "advertising", "marketing", "media", "រចនា", "ទីផ្សារ"),
]

# Documented complementary OSM categories per sector/category
COMPLEMENTARY_CATEGORIES: dict[str, list[str]] = {
    "cafe": ["restaurant", "clothes", "convenience", "hotel", "guest_house"],
    "fast_food": ["cafe", "convenience", "clothes"],
    "clothes": ["cafe", "beauty", "convenience", "restaurant"],
    "convenience": ["cafe", "pharmacy", "fast_food", "laundry"],
    "computer": ["copyshop", "cafe", "mobile_phone"],
    "mobile_phone": ["computer", "convenience", "cafe"],
    "beauty": ["clothes", "cafe", "pharmacy"],
    "laundry": ["guest_house", "hotel", "convenience", "cafe"],
    "motorcycle_repair": ["convenience", "car_repair", "fast_food"],
    "car_repair": ["motorcycle_repair", "convenience"],
    "copyshop": ["computer", "cafe", "convenience"],
    "pharmacy": ["clinic", "convenience"],
    "clinic": ["pharmacy", "convenience"],
    "guest_house": ["restaurant", "cafe", "laundry"],
    "hotel": ["restaurant", "cafe", "bar"],
}

# Supplier/partner keyword hints per sector (used to query real MoC records — never inventing relationships)
SUPPLIER_QUERY_HINTS: dict[str, list[str]] = {
    "Food and beverage": ["coffee", "food", "beverage", "packaging", "trading"],
    "Retail": ["wholesale", "garment", "trading", "import", "distribution"],
    "Technology": ["computer", "technology", "electronics", "telecom", "software"],
    "Service": ["printing", "supply", "equipment", "logistics", "trading"],
    "Automotive": ["parts", "automotive", "lubricant", "motorcycle", "tire"],
    "Agriculture": ["agriculture", "fertilizer", "seed", "organic", "rice"],
    "Rental": ["hospitality", "furniture", "linen", "cleaning"],
}


@lru_cache(1)
def recount_moc_and_osm_database() -> dict[str, Any]:
    """Independently recount actual records in datasets/v4/directory.sqlite."""
    require_runtime_assets("MoC/OSM directory database", ("datasets/v4/directory.sqlite",))
    with contextlib.closing(open_sqlite_readonly("datasets/v4/directory.sqlite")) as con:
        moc_companies = int(con.execute("SELECT COUNT(*) FROM businesses WHERE source='MoC'").fetchone()[0])
        osm_mapped = int(con.execute("SELECT COUNT(*) FROM businesses WHERE source='OSM'").fetchone()[0])
        activities = int(con.execute("SELECT COUNT(*) FROM activities").fetchone()[0])
        moc_with_province = int(
            con.execute(
                "SELECT COUNT(*) FROM businesses b JOIN locations l ON b.id=l.id "
                "WHERE b.source='MoC' AND l.province IS NOT NULL AND l.province != ''"
            ).fetchone()[0]
        )
        provinces_moc = {
            r[0]: int(r[1])
            for r in con.execute(
                "SELECT l.province, COUNT(*) FROM businesses b JOIN locations l ON b.id=l.id "
                "WHERE b.source='MoC' AND l.province IS NOT NULL GROUP BY l.province"
            ).fetchall()
        }
        provinces_osm = {
            r[0]: int(r[1])
            for r in con.execute(
                "SELECT l.province, COUNT(*) FROM businesses b JOIN locations l ON b.id=l.id "
                "WHERE b.source='OSM' AND l.province IS NOT NULL GROUP BY l.province"
            ).fetchall()
        }
    return {
        "moc_registered_companies": moc_companies,
        "moc_business_activities": activities,
        "moc_companies_with_province": moc_with_province,
        "osm_mapped_businesses": osm_mapped,
        "jurisdictions_supported": len(SUPPORTED_PROVINCES),
        "moc_by_province": provinces_moc,
        "osm_by_province": provinces_osm,
        "source_database": "datasets/v4/directory.sqlite",
    }


def expand_bilingual_synonyms(query: str) -> list[str]:
    """Expand a Khmer or English business term into matching bilingual search synonyms."""
    q = query.strip()
    if not q:
        return []
    ql = q.casefold()
    terms: list[str] = [q]
    for grp in BILINGUAL_SYNONYM_GROUPS:
        if any(g in ql or ql in g for g in grp):
            for g in grp:
                if g not in terms:
                    terms.append(g)
    return terms[:8]


def _format_moc_record(row: dict[str, Any]) -> dict[str, Any]:
    loc_parts = [p for p in (row.get("commune"), row.get("district"), row.get("province")) if p]
    return {
        "registration_number": row.get("id"),
        "company_name": row.get("name_en") or row.get("name_km") or row.get("id"),
        "name_en": row.get("name_en"),
        "name_km": row.get("name_km"),
        "business_activity": row.get("sample_activities") or row.get("sectors") or "Not specified in extract",
        "sectors": row.get("sectors"),
        "subcategories": row.get("subcategories"),
        "registered_location": ", ".join(loc_parts) if loc_parts else "Cambodia (province unspecified)",
        "province": row.get("province"),
        "district": row.get("district"),
        "commune": row.get("commune"),
        "registration_status": row.get("registration_status") or "Recorded in MoC extract",
        "operating_status": "UNVERIFIED",
        "has_gps": False,
        "latitude": None,
        "longitude": None,
        "contact_details": None,
        "source": "Ministry of Commerce (MoC) Cambodia Company Registry (2024–2025 extract)",
        "data_limitations": (
            "Administrative registration record only: no GPS coordinates, no contact phone/email, "
            "and current commercial operating status is unverified."
        ),
    }


def search_moc_intelligence(
    *,
    query: str = "",
    registration_id: str = "",
    company_name: str = "",
    activity: str = "",
    province: str | None = None,
    industry: str | None = None,
    business_id: str | None = None,
    mode: str = "search",
    page: int = 1,
    size: int = 15,
) -> dict[str, Any]:
    """Enhanced Phase 7 MoC search with bilingual synonyms, registration ID lookup, and supplier/partner discovery."""
    t0 = time.perf_counter()
    prov = resolve_province(province) if province else None
    db_counts = recount_moc_and_osm_database()
    fts_path = ensure_moc_fts_index()

    # Exact or partial Registration ID lookup
    if registration_id.strip():
        rid = registration_id.strip()
        with contextlib.closing(sqlite3.connect(fts_path)) as con:
            con.row_factory = sqlite3.Row
            where = ["id LIKE ?"]
            args: list[Any] = [f"%{rid}%"]
            if prov:
                where.append("province = ?")
                args.append(prov)
            w_sql = " AND ".join(where)
            total = int(con.execute(f"SELECT COUNT(*) FROM moc_meta WHERE {w_sql}", args).fetchone()[0])
            offset = (max(1, page) - 1) * size
            rows = [
                dict(r)
                for r in con.execute(
                    f"SELECT id, registration_status, operating_status, province, district, commune, "
                    f"location_precision, name_en, name_km, sectors, subcategories, sample_activities "
                    f"FROM moc_meta WHERE {w_sql} ORDER BY id LIMIT ? OFFSET ?",
                    args + [size, offset],
                ).fetchall()
            ]
        return {
            "source": "MoC",
            "mode": "registration_id_lookup",
            "database_counts": {
                "moc_registered_companies": db_counts["moc_registered_companies"],
                "moc_business_activities": db_counts["moc_business_activities"],
            },
            "synonyms_expanded": [rid],
            "gps_fabricated": False,
            "contacts_fabricated": False,
            "total": total,
            "returned": len(rows),
            "page": page,
            "size": size,
            "latency_ms": round((time.perf_counter() - t0) * 1000, 2),
            "items": [_format_moc_record(r) for r in rows],
            "disclaimer": "Registered status does NOT confirm active operations, financial health, or supplier suitability.",
        }

    # Derive bilingual search terms
    opp = get_opportunity_by_id(business_id) if business_id else None
    raw_terms: list[str] = []
    if query.strip():
        raw_terms.extend(expand_bilingual_synonyms(query))
    elif opp is not None:
        if mode == "suppliers":
            raw_terms.extend(SUPPLIER_QUERY_HINTS.get(opp["category"], opp["moc_search_terms"]))
        else:
            raw_terms.extend(opp["moc_search_terms"])

    # If specific company_name or activity given, delegate directly to fast FTS5 first
    if company_name.strip() or activity.strip() or not raw_terms:
        base_res = search_moc_fast(
            province=prov,
            company_name=company_name,
            activity=activity,
            category=industry,
            keyword=query if (not company_name and not activity) else "",
            page=page,
            size=size,
        )
        items = [_format_moc_record(r) for r in base_res["items"]]
        return {
            "source": "MoC",
            "mode": mode,
            "database_counts": {
                "moc_registered_companies": db_counts["moc_registered_companies"],
                "moc_business_activities": db_counts["moc_business_activities"],
            },
            "synonyms_expanded": raw_terms,
            "gps_fabricated": False,
            "contacts_fabricated": False,
            "total": base_res["total"],
            "returned": len(items),
            "page": page,
            "size": size,
            "latency_ms": round((time.perf_counter() - t0) * 1000, 2),
            "items": items,
            "disclaimer": "Registered status does NOT confirm active operations, commercial success, or verified supplier relationships.",
        }

    # Multi-synonym OR query across moc_meta (safe for Khmer Unicode & accented Café)
    with contextlib.closing(sqlite3.connect(fts_path)) as con:
        con.row_factory = sqlite3.Row
        where_parts: list[str] = []
        args_all: list[Any] = []
        if prov:
            where_parts.append("province = ?")
            args_all.append(prov)
        if industry and industry.strip():
            where_parts.append("(lower(coalesce(sectors,'')) LIKE ? OR lower(coalesce(subcategories,'')) LIKE ?)")
            args_all.extend([f"%{industry.strip().lower()}%", f"%{industry.strip().lower()}%"])

        or_clauses = ["all_text LIKE ?" for _ in raw_terms]
        args_all.extend([f"%{t.casefold()}%" for t in raw_terms])
        where_parts.append("(" + " OR ".join(or_clauses) + ")")

        w_sql = " AND ".join(where_parts)
        total = int(con.execute(f"SELECT COUNT(*) FROM moc_meta WHERE {w_sql}", args_all).fetchone()[0])
        offset = (max(1, page) - 1) * size
        rows = [
            dict(r)
            for r in con.execute(
                f"SELECT id, registration_status, operating_status, province, district, commune, "
                f"location_precision, name_en, name_km, sectors, subcategories, sample_activities "
                f"FROM moc_meta WHERE {w_sql} ORDER BY id LIMIT ? OFFSET ?",
                args_all + [size, offset],
            ).fetchall()
        ]
        # Related categories found in matched set (bounded sample)
        cat_counts: dict[str, int] = {}
        for r in rows:
            for s in (r.get("sectors") or "").split(","):
                st = s.strip()
                if st:
                    cat_counts[st] = cat_counts.get(st, 0) + 1

    items = [_format_moc_record(r) for r in rows]
    return {
        "source": "MoC",
        "mode": mode,
        "province": prov,
        "database_counts": {
            "moc_registered_companies": db_counts["moc_registered_companies"],
            "moc_business_activities": db_counts["moc_business_activities"],
        },
        "synonyms_expanded": raw_terms,
        "related_categories": sorted(cat_counts.items(), key=lambda x: -x[1])[:8],
        "gps_fabricated": False,
        "contacts_fabricated": False,
        "total": total,
        "returned": len(items),
        "page": page,
        "size": size,
        "latency_ms": round((time.perf_counter() - t0) * 1000, 2),
        "items": items,
        "disclaimer": (
            "MoC company listings are administrative registrations only (no GPS, no phone/email, operating status UNVERIFIED). "
            "Potential suppliers or partners must be independently contacted and verified."
        ),
    }


@lru_cache(1024)
def _cached_moc_search(query: str, prov: str | None, business_id: str | None, mode: str, size: int) -> dict[str, Any]:
    return search_moc_intelligence(query=query, province=prov, business_id=business_id, mode=mode, size=size)


def analyze_location_market(
    *,
    province: str | None = None,
    district: str | None = None,
    commune: str | None = None,
    latitude: float | None = None,
    longitude: float | None = None,
    radius_m: int = 1000,
    business_id: str | None = None,
    category_query: str | None = None,
) -> dict[str, Any]:
    """Phase 6 Location & Market Intelligence across all 25 Cambodian jurisdictions and 500m–10km GPS radii."""
    prov = resolve_province(province) if province else None
    if radius_m not in SUPPORTED_RADII_M:
        radius_m = min(SUPPORTED_RADII_M, key=lambda r: abs(r - radius_m))

    opp = get_opportunity_by_id(business_id) if business_id else None
    osm_key = opp["osm_category_key"] if opp else (category_query or "cafe")
    sector_name = opp["category"] if opp else None
    db_counts = recount_moc_and_osm_database()

    # 1. Provincial Official Economic Census 2022 context
    census_data = census_map()
    prov_census = census_data.get(prov, {}) if prov else {}
    est_total = int(prov_census["total_establishments"]) if prov_census.get("total_establishments") else None

    # 2. Provincial OSM counts & MoC registered counts (kept strictly separate!)
    prov_osm_total = db_counts["osm_by_province"].get(prov, 0) if prov else db_counts["osm_mapped_businesses"]
    prov_moc_total = db_counts["moc_by_province"].get(prov, 0) if prov else db_counts["moc_registered_companies"]
    prov_osm_cats = province_osm_counts(prov, district) if prov else {}
    prov_same_cat_osm = int(prov_osm_cats.get(osm_key, 0)) if prov else None

    # 3. Optional GPS Multi-Radius Geospatial Analysis (500m, 1km, 3km, 5km, 10km)
    gps_provided = latitude is not None and longitude is not None
    gps_analysis: dict[str, Any] | None = None
    if gps_provided:
        n_rad, cat_dist, dup_coords = osm_nearby(float(latitude), float(longitude), int(radius_m))
        same_cat_rad = int(cat_dist.get(osm_key, 0))
        comp_keys = COMPLEMENTARY_CATEGORIES.get(osm_key, ["cafe", "convenience", "restaurant"])
        complementary = {ck: int(cat_dist.get(ck, 0)) for ck in comp_keys if cat_dist.get(ck, 0) > 0}

        radii_breakdown: dict[str, dict[str, int]] = {}
        for r_m in SUPPORTED_RADII_M:
            rn, rcounts, _ = osm_nearby(float(latitude), float(longitude), r_m)
            radii_breakdown[f"{r_m}m"] = {
                "total_mapped_pois": int(rn),
                "same_category_competitors": int(rcounts.get(osm_key, 0)),
            }

        area_km2 = math.pi * (radius_m / 1000.0) ** 2
        gps_analysis = {
            "latitude": float(latitude),
            "longitude": float(longitude),
            "selected_radius_m": int(radius_m),
            "nearby_competitors_osm": same_cat_rad,
            "nearby_total_mapped_pois_osm": int(n_rad),
            "co_located_records": int(dup_coords),
            "mapped_density_per_km2": round(same_cat_rad / area_km2, 3) if area_km2 > 0 else 0.0,
            "category_distribution_top10": dict(sorted(cat_dist.items(), key=lambda x: -x[1])[:10]),
            "complementary_businesses_nearby": complementary,
            "radii_comparison": radii_breakdown,
            "observed_commercial_activity": (
                "HIGH_MAPPED_DENSITY" if n_rad >= 120
                else ("MODERATE_MAPPED_DENSITY" if n_rad >= 25
                      else ("SPARSE_MAPPED_COVERAGE" if n_rad >= 1 else "NO_MAPPED_RECORDS"))
            ),
        }

    # 4. Relevant MoC registered businesses & potential supplier candidates (no GPS fabricated)
    moc_peers = _cached_moc_search(
        opp["moc_search_terms"][0] if opp else (category_query or ""),
        prov,
        business_id,
        "similar",
        6,
    )
    moc_suppliers = _cached_moc_search(
        SUPPLIER_QUERY_HINTS.get(sector_name or "", ["wholesale"])[0],
        prov,
        business_id,
        "suppliers",
        5,
    )

    # 5. Honest Evidence Coverage & Potential Market Gap Notes (never equating low count with high demand)
    missing_evidence = [
        "Real-time customer foot traffic and purchasing power (NOT measured in available datasets)",
        "Street-level commercial rental prices (NOT in OSM, MoC, or Economic Census)",
        "Verified active operating status of MoC-registered firms",
    ]
    if not gps_provided:
        missing_evidence.insert(0, "Exact GPS coordinates not supplied — analysis limited to province-level administrative scope")
    if prov and prov_osm_total < 150:
        missing_evidence.append(f"Sparse volunteer OpenStreetMap coverage in {prov} ({prov_osm_total} mapped POIs total)")

    evidence_coverage_tier = (
        "MODERATE" if (gps_provided and gps_analysis and gps_analysis["nearby_total_mapped_pois_osm"] >= 15)
        else ("LIMITED" if prov else "INSUFFICIENT")
    )

    gap_notes: list[str] = []
    if gps_provided and gps_analysis:
        c_rad = gps_analysis["nearby_competitors_osm"]
        tot_rad = gps_analysis["nearby_total_mapped_pois_osm"]
        if tot_rad == 0:
            gap_notes.append(
                f"Zero OSM records within {radius_m}m. This may indicate incomplete map coverage rather than absence of competitors — perform an on-site street walk."
            )
        elif c_rad == 0 and tot_rad >= 10:
            gap_notes.append(
                f"No mapped '{osm_key}' entries among {tot_rad} mapped POIs within {radius_m}m. Potential local gap worth field-checking, but does NOT prove customer demand."
            )
        elif c_rad >= 15:
            gap_notes.append(
                f"{c_rad} mapped '{osm_key}' peers within {radius_m}m suggest established local presence and strong direct competition; differentiation is essential."
            )
        else:
            gap_notes.append(
                f"{c_rad} mapped '{osm_key}' peer(s) among {tot_rad} mapped POIs within {radius_m}m."
            )
    elif prov:
        gap_notes.append(
            f"Province-level view for {prov}: {prov_osm_total:,} mapped OSM POIs and {prov_moc_total:,} MoC-registered companies "
            f"(separate registries; provide GPS coordinates for 500m–10km micro-location screening)."
        )
    else:
        gap_notes.append("Specify a Cambodian province (and optionally GPS coordinates) for localized market analysis.")

    return {
        "analysis_scope": "GPS_RADIUS_AND_PROVINCE" if gps_provided else ("PROVINCE_LEVEL" if prov else "NATIONAL_OVERVIEW"),
        "location": {
            "province": prov,
            "district": district,
            "commune": commune,
            "latitude": latitude,
            "longitude": longitude,
            "jurisdictions_supported": len(SUPPORTED_PROVINCES),
        },
        "target_business": {
            "business_id": business_id,
            "osm_category_key": osm_key,
            "sector": sector_name,
        },
        "observed_mapped_businesses_osm": {
            "source": "OpenStreetMap Cambodia 2025 PBF extract (crowdsourced)",
            "province_total_pois": prov_osm_total,
            "province_same_category_pois": prov_same_cat_osm,
            "gps_radius_analysis": gps_analysis,
        },
        "registered_companies_moc": {
            "source": "Ministry of Commerce (MoC) Cambodia Company Registry (administrative, has_gps=False)",
            "province_total_registered": prov_moc_total,
            "matching_similar_count": moc_peers["total"],
            "sample_similar_companies": moc_peers["items"],
            "supplier_candidates_count": moc_suppliers["total"],
            "sample_supplier_candidates": moc_suppliers["items"],
        },
        "estimated_geographic_context_census_2022": {
            "source": "NIS Cambodia Economic Census 2022",
            "province_establishments_2022": est_total,
            "interpretation": "Macro provincial establishment count only — NOT neighborhood demand or purchasing power.",
        },
        "location_evidence_coverage": evidence_coverage_tier,
        "potential_market_gap_notes": gap_notes,
        "missing_geographic_evidence": missing_evidence,
        "unverified_business_operations_notice": (
            "Neither OSM nor MoC verifies real-time store openings, closures, revenues, rent prices, or foot traffic."
        ),
        "strict_non_fabrication_guarantees": [
            "Low mapped competition is NEVER interpreted as high customer demand.",
            "High business count is NEVER interpreted as guaranteed profitability.",
            "Missing OSM records are NEVER interpreted as zero real-world competition.",
            "Population density, foot traffic, rent, and purchasing power are NEVER invented.",
        ],
    }
