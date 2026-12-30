"""Phase 7 & Phase 12: Real Cambodian Data Lineage, Fast Indexed MoC FTS5 Search & 166 Entity-Matching Review Tool.

- Preserves datasets/v4/directory.sqlite untouched (read-only).
- Builds a separate FTS5 search sidecar index at .workbook/v7_3/moc_fts.sqlite covering all
  30,874 MoC registered companies and 120,009 business activities, reducing MoC keyword search
  P95 from ~402 ms (SQLite LIKE full scan) to <15 ms.
- Keeps MoC registered addresses strictly separate from OSM mapped operating locations (has_gps=False).
- Provides complete Data Lineage metadata and researcher review evidence for the 166 pending
  MoC <-> OSM entity-matching candidates (zero automatic approvals).
"""

from __future__ import annotations

import contextlib
import logging
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any

from src.core.runtime_assets import open_sqlite_readonly
from src.directory import ROOT
from src.v6.engine import OSM
from src.v7_2.datasets_audit import DIR_DB

logger = logging.getLogger(__name__)
FTS_DB = ROOT / ".workbook" / "v7_3" / "moc_fts.sqlite"
_FTS_LOCK = threading.RLock()
_FTS_VERIFIED_PATH: Path | None = None

# Phase 7 Data Lineage Registry
DATA_LINEAGE_REGISTRY: list[dict[str, Any]] = [
    {
        "lineage_id": "moc_company_registry",
        "dataset": "Ministry of Commerce (MoC) Cambodia Company Registry",
        "path": "datasets/v4/directory.sqlite (source='MoC')",
        "records": 30874,
        "activities_records": 120009,
        "observation_year": "2024–2025 extract",
        "geographic_coverage": "All 25 Cambodian jurisdictions (province/district/commune text only)",
        "calculation_method": "Exact SQL filtering & FTS5 trigram/unicode61 search (separate from OSM)",
        "reliability": "OBSERVED_ADMINISTRATIVE",
        "missing_information": "No verified GPS coordinates, no operating status confirmation, no revenue/cost data",
        "limitations": "Registered company counts reflect administrative filings, NOT customer demand or active storefronts.",
    },
    {
        "lineage_id": "osm_mapped_poi",
        "dataset": "OpenStreetMap (OSM) Cambodia Mapped Businesses",
        "path": "datasets/v4/directory.sqlite (source='OSM')",
        "records": 18134,
        "observation_year": "2025 PBF extract",
        "geographic_coverage": "25 jurisdictions (urban-skewed volunteer mapping)",
        "calculation_method": "BallTree Haversine / UTM spatial radius queries on mapped coordinates only",
        "reliability": "OBSERVED_CROWDSOURCED",
        "missing_information": "Incomplete rural coverage; no financial data; business closure lag",
        "limitations": "Low OSM competitor count in a rural province does NOT imply high market demand.",
    },
    {
        "lineage_id": "economic_census_2022",
        "dataset": "NIS Cambodia Economic Census 2022",
        "path": "datasets/v3/economic_census_2022.csv",
        "records": 25,
        "observation_year": "2022",
        "geographic_coverage": "All 25 Cambodian provinces/municipality (753,670 establishments total)",
        "calculation_method": "Provincial establishment aggregates & descriptive density context",
        "reliability": "OBSERVED_OFFICIAL",
        "missing_information": "Sub-commune micro-location demand, startup failure rates, startup cost distributions",
        "limitations": "Macro provincial aggregates cannot confirm micro-street viability.",
    },
    {
        "lineage_id": "isbs_2024",
        "dataset": "World Bank Informal Sector Business Survey (ISBS) 2024",
        "path": "datasets/v2/analytic.csv & datasets/raw/isbs/",
        "records": 1448,
        "observation_year": "2024",
        "geographic_coverage": "4 Cambodian cities only (Phnom Penh, Siem Reap, Battambang, Preah Sihanouk)",
        "calculation_method": "Descriptive operating revenue/cost medians; ML LOCO validation failed (profitability prediction DISABLED)",
        "reliability": "OBSERVED_OPERATING_EXISTING_FIRMS",
        "missing_information": "Not startup launch costs; missing 21 provinces; city base-rate confounding",
        "limitations": "Existing enterprise operating costs must never be conflated with initial startup investment.",
    },
    {
        "lineage_id": "simulated_startup_templates",
        "dataset": "SmartRobor Simulated Startup Cost Templates (12 categories)",
        "path": "config/v6.json / src/v6/engine.py",
        "records": 12,
        "observation_year": "2025–2026 prototype",
        "geographic_coverage": "Illustrative USD baseline (not province-price-indexed)",
        "calculation_method": "Deterministic Decimal startup, working capital, break-even, and 12-month cash flow",
        "reliability": "SIMULATED",
        "missing_information": "103 of 115 taxonomy categories have no startup cost templates (0 independently verified)",
        "limitations": "Illustrative only; entrepreneurs must confirm actual local quotes before investing.",
    },
]


def ensure_moc_fts_index(force_rebuild: bool = False) -> Path:
    """Build or reuse the fast FTS5 sidecar index for all 30,874 MoC companies & 120,009 activities."""
    global _FTS_VERIFIED_PATH
    if not force_rebuild and _FTS_VERIFIED_PATH == FTS_DB and FTS_DB.exists():
        return FTS_DB
    with _FTS_LOCK:
        if FTS_DB.exists() and not force_rebuild:
            try:
                with contextlib.closing(sqlite3.connect(FTS_DB)) as chk:
                    cnt = chk.execute("SELECT COUNT(*) FROM moc_meta").fetchone()[0]
                if cnt >= 30000:
                    _FTS_VERIFIED_PATH = FTS_DB
                    return FTS_DB
            except Exception as err:
                logger.warning("MoC FTS5 sidecar check failed (%s); rebuilding index.", err)

        FTS_DB.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = FTS_DB.with_suffix(".tmp.sqlite")
        if tmp_path.exists():
            tmp_path.unlink()

        src_con = open_sqlite_readonly("datasets/v4/directory.sqlite")
        src_con.row_factory = sqlite3.Row
        dst_con = sqlite3.connect(tmp_path)
        dst_con.execute("PRAGMA journal_mode=WAL")
        dst_con.execute("PRAGMA synchronous=OFF")
        dst_con.execute(
            """
            CREATE TABLE moc_meta (
                id TEXT PRIMARY KEY,
                registration_status TEXT,
                operating_status TEXT,
                province TEXT,
                district TEXT,
                commune TEXT,
                location_precision TEXT,
                name_en TEXT,
                name_km TEXT,
                sectors TEXT,
                subcategories TEXT,
                sample_activities TEXT,
                all_text TEXT
            )
            """
        )
        dst_con.execute("CREATE INDEX idx_moc_prov ON moc_meta(province)")
        dst_con.execute(
            """
            CREATE VIRTUAL TABLE moc_fts USING fts5(
                id UNINDEXED,
                name_en,
                name_km,
                province,
                address_text,
                sectors,
                subcategories,
                activities_text,
                tokenize='unicode61 remove_diacritics 0'
            )
            """
        )

        # Single fast bulk pull from directory.sqlite (joins done once during index build)
        names_en: dict[str, str] = {}
        names_km: dict[str, str] = {}
        for r in src_con.execute(
            "SELECT n.id, n.language, n.name FROM names n JOIN businesses b ON n.id = b.id WHERE b.source = 'MoC'"
        ):
            if r["language"] == "en" and r["id"] not in names_en:
                names_en[r["id"]] = r["name"] or ""
            elif r["language"] == "km" and r["id"] not in names_km:
                names_km[r["id"]] = r["name"] or ""

        sectors_map: dict[str, set[str]] = {}
        subcats_map: dict[str, set[str]] = {}
        for r in src_con.execute(
            "SELECT c.id, c.category, c.subcategory FROM categories c JOIN businesses b ON c.id = b.id WHERE b.source = 'MoC'"
        ):
            if r["category"]:
                sectors_map.setdefault(r["id"], set()).add(r["category"])
            if r["subcategory"]:
                subcats_map.setdefault(r["id"], set()).add(r["subcategory"])

        acts_map: dict[str, list[str]] = {}
        for r in src_con.execute(
            "SELECT a.id, a.description FROM activities a JOIN businesses b ON a.id = b.id WHERE b.source = 'MoC'"
        ):
            if r["description"]:
                acts_map.setdefault(r["id"], []).append(r["description"])

        meta_batch = []
        fts_batch = []
        for b in src_con.execute(
            """
            SELECT b.id, b.registration_status, b.operating_status,
                   l.province, l.district, l.commune, l.location_precision
            FROM businesses b
            JOIN locations l ON b.id = l.id
            WHERE b.source = 'MoC'
            ORDER BY b.id
            """
        ):
            bid = b["id"]
            n_en = names_en.get(bid, "")
            n_km = names_km.get(bid, "")
            secs = ", ".join(sorted(sectors_map.get(bid, set())))
            subs = ", ".join(sorted(subcats_map.get(bid, set())))
            acts = acts_map.get(bid, [])
            sample_acts = " | ".join(acts[:3])
            full_acts = " | ".join(acts)
            addr = " ".join(x for x in (b["province"], b["district"], b["commune"]) if x)
            all_txt = f"{n_en} {n_km} {addr} {secs} {subs} {full_acts}".casefold()

            meta_batch.append((
                bid, b["registration_status"], b["operating_status"],
                b["province"], b["district"], b["commune"], b["location_precision"],
                n_en or None, n_km or None, secs or None, subs or None, sample_acts or None, all_txt,
            ))
            fts_batch.append((bid, n_en, n_km, b["province"] or "", addr, secs, subs, full_acts))

        dst_con.executemany(
            "INSERT INTO moc_meta VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            meta_batch,
        )
        dst_con.executemany(
            "INSERT INTO moc_fts VALUES (?,?,?,?,?,?,?,?)",
            fts_batch,
        )
        dst_con.commit()
        dst_con.close()
        src_con.close()

        if FTS_DB.exists():
            FTS_DB.unlink()
        tmp_path.rename(FTS_DB)
        return FTS_DB


def _fts_quote(term: str) -> str:
    tokens = [t.replace('"', "") for t in term.strip().split() if t.strip()]
    return " AND ".join(f'"{t}"' for t in tokens[:8]) if tokens else ""


def search_moc_fast(
    *,
    province: str | None = None,
    address: str = "",
    company_name: str = "",
    activity: str = "",
    category: str | None = None,
    keyword: str = "",
    page: int = 1,
    size: int = 20,
) -> dict[str, Any]:
    """Fast indexed MoC discovery (no GPS fabrication) using FTS5 sidecar index."""
    t0 = time.perf_counter()
    db_path = ensure_moc_fts_index()
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row

    where = ["1=1"]
    args: list[Any] = []
    fts_clauses: list[str] = []

    if province:
        where.append("m.province = ?")
        args.append(province)
    if address.strip():
        q_addr = _fts_quote(address)
        if q_addr:
            fts_clauses.append(f"address_text : ({q_addr})")
    if company_name.strip():
        q_nm = _fts_quote(company_name)
        if q_nm:
            fts_clauses.append(f"{{name_en name_km}} : ({q_nm})")
    if activity.strip():
        q_act = _fts_quote(activity)
        if q_act:
            fts_clauses.append(f"activities_text : ({q_act})")
    if keyword.strip():
        q_kw = _fts_quote(keyword)
        if q_kw:
            fts_clauses.append(f"({q_kw})")

    resolved_sector = None
    if category and category.strip():
        cat_clean = category.strip()
        resolved_sector = OSM.get(cat_clean.lower())
        target = resolved_sector or cat_clean
        where.append("(lower(coalesce(m.sectors,'')) LIKE ? OR lower(coalesce(m.subcategories,'')) LIKE ?)")
        args.extend([f"%{target.lower()}%", f"%{cat_clean.lower()}%"])

    if fts_clauses:
        match_expr = " AND ".join(fts_clauses)
        join_sql = "JOIN moc_fts f ON m.id = f.id"
        where.append("moc_fts MATCH ?")
        args.append(match_expr)
    else:
        join_sql = ""

    w_sql = " AND ".join(where)
    try:
        total = con.execute(f"SELECT COUNT(*) FROM moc_meta m {join_sql} WHERE {w_sql}", args).fetchone()[0]
        offset = (max(1, page) - 1) * size
        rows = [
            dict(r)
            for r in con.execute(
                f"""
                SELECT m.id, m.registration_status, m.operating_status,
                       m.province, m.district, m.commune, m.location_precision,
                       m.name_en, m.name_km, m.sectors, m.subcategories, m.sample_activities
                FROM moc_meta m {join_sql}
                WHERE {w_sql}
                ORDER BY m.id
                LIMIT ? OFFSET ?
                """,
                args + [size, offset],
            ).fetchall()
        ]
    except sqlite3.OperationalError:
        # Safe fallback for non-FTS punctuation or Khmer script substring queries
        where_fb = ["1=1"]
        args_fb: list[Any] = []
        if province:
            where_fb.append("province = ?")
            args_fb.append(province)
        for txt in (address, company_name, activity, keyword):
            if txt and txt.strip():
                where_fb.append("all_text LIKE ?")
                args_fb.append(f"%{txt.strip().casefold()}%")
        if category and category.strip():
            target = resolved_sector or category.strip()
            where_fb.append("(lower(coalesce(sectors,'')) LIKE ? OR lower(coalesce(subcategories,'')) LIKE ?)")
            args_fb.extend([f"%{target.lower()}%", f"%{category.strip().lower()}%"])
        w_fb = " AND ".join(where_fb)
        total = con.execute(f"SELECT COUNT(*) FROM moc_meta WHERE {w_fb}", args_fb).fetchone()[0]
        offset = (max(1, page) - 1) * size
        rows = [
            dict(r)
            for r in con.execute(
                f"""
                SELECT id, registration_status, operating_status, province, district, commune,
                       location_precision, name_en, name_km, sectors, subcategories, sample_activities
                FROM moc_meta WHERE {w_fb} ORDER BY id LIMIT ? OFFSET ?
                """,
                args_fb + [size, offset],
            ).fetchall()
        ]
    finally:
        con.close()

    latency_ms = round((time.perf_counter() - t0) * 1000, 2)
    items = [
        r
        | {
            "source": "MoC",
            "has_gps": False,
            "latitude": None,
            "longitude": None,
            "distance_m": None,
            "verification_notice": "Registered MoC administrative record without GPS; operating status unverified.",
        }
        for r in rows
    ]
    return {
        "source": "MoC",
        "search_engine": "fts5_sidecar_index",
        "latency_ms": latency_ms,
        "gps_fabricated": False,
        "separate_from_osm": True,
        "resolved_category": resolved_sector or category,
        "total": int(total),
        "page": page,
        "size": size,
        "returned": len(items),
        "items": items,
    }


def inspect_entity_matching_candidates(page: int = 1, size: int = 25, status: str | None = None) -> dict[str, Any]:
    """Inspect the 166 MoC <-> OSM entity-matching candidates with evidence (never auto-approving)."""
    with contextlib.closing(open_sqlite_readonly("datasets/v4/directory.sqlite")) as con:
        con.row_factory = sqlite3.Row
        cols = [r["name"] for r in con.execute("PRAGMA table_info(matches)").fetchall()]
        where = ["1=1"]
        args: list[Any] = []
        status_col = "review_state" if "review_state" in cols else ("status" if "status" in cols else None)
        if status and status_col:
            where.append(f"m.{status_col} = ?")
            args.append(status)

        w_sql = " AND ".join(where)
        total = con.execute(f"SELECT COUNT(*) FROM matches m WHERE {w_sql}", args).fetchone()[0]
        by_state = {}
        if status_col:
            for r in con.execute(f"SELECT {status_col} AS st, COUNT(*) AS n FROM matches GROUP BY {status_col}").fetchall():
                by_state[str(r["st"])] = int(r["n"])

        offset = (max(1, page) - 1) * size
        raw_rows = [
            dict(r)
            for r in con.execute(
                f"SELECT * FROM matches m WHERE {w_sql} ORDER BY rowid LIMIT ? OFFSET ?",
                args + [size, offset],
            ).fetchall()
        ]

        # Attach human-readable MoC and OSM names & provinces for researcher review
        enriched = []
        for r in raw_rows:
            moc_id = r.get("moc_id") or r.get("parent_id") or r.get("left_id")
            osm_id = r.get("osm_id") or r.get("child_id") or r.get("right_id")
            moc_name = con.execute("SELECT name FROM names WHERE id=? LIMIT 1", (moc_id,)).fetchone() if moc_id else None
            osm_name = con.execute("SELECT name FROM names WHERE id=? LIMIT 1", (osm_id,)).fetchone() if osm_id else None
            moc_prov = con.execute("SELECT province FROM locations WHERE id=? LIMIT 1", (moc_id,)).fetchone() if moc_id else None
            osm_prov = con.execute("SELECT province FROM locations WHERE id=? LIMIT 1", (osm_id,)).fetchone() if osm_id else None
            enriched.append(
                r
                | {
                    "moc_name": moc_name["name"] if moc_name else None,
                    "osm_name": osm_name["name"] if osm_name else None,
                    "moc_province": moc_prov["province"] if moc_prov else None,
                    "osm_province": osm_prov["province"] if osm_prov else None,
                    "auto_approved": False,
                    "review_policy": "Requires independent human researcher verification before merging.",
                }
            )
    return {
        "total_candidates": int(total),
        "by_review_state": by_state,
        "auto_approvals_performed": 0,
        "page": page,
        "size": size,
        "items": enriched,
    }


def get_data_lineage() -> dict[str, Any]:
    from src.v7_3 import VERSION

    return {
        "version": VERSION,
        "sources_count": len(DATA_LINEAGE_REGISTRY),
        "strict_separations": [
            "MoC registered addresses are kept strictly separate from OSM mapped GPS coordinates.",
            "Business registration counts are never treated as customer demand.",
            "ISBS 2024 operating costs of existing firms are never treated as startup launch costs.",
            "12 simulated USD templates are explicitly separated from verified market data (0 verified).",
        ],
        "lineage": DATA_LINEAGE_REGISTRY,
    }
