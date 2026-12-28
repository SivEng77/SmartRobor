"""V7 Business Project Repository (SQLite local research store + PostgreSQL Protocol).

Security & Ownership Guarantees:
- Never trust client-supplied user_id headers or body fields.
- Derives verified owner_id exclusively from a server-signed HMAC HttpOnly session cookie
  (`sr7_uid`) or a server-signed HMAC bearer token (`X-V7-Auth` / `Authorization: Bearer v7...`).
- Every read, patch, generate, export, archive, restore, and delete enforces `owner_id == verified_user`.
- Optimistic concurrency control via monotonic `version` column.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from decimal import Decimal as D
from pathlib import Path
from typing import Any, Protocol

from fastapi import HTTPException, Request

from src.directory import ROOT
from src.v5.screening import catalog
from src.v7 import ENGINE_NAME
from src.v7.validation.schemas import (
    FinancialAssumptionsV7,
    ProductItemV7,
    ProjectCreateV7,
    ProjectPatchV7,
)


class ProjectRepositoryProtocol(Protocol):
    """Repository interface enabling clean Spring Boot / PostgreSQL migration in V8."""

    def create(self, owner_id: str, payload: ProjectCreateV7) -> dict: ...
    def get(self, owner_id: str, project_id: str) -> dict: ...
    def list_projects(self, owner_id: str, include_archived: bool, page: int, size: int) -> dict: ...
    def update(self, owner_id: str, project_id: str, patch: ProjectPatchV7) -> dict: ...
    def delete(self, owner_id: str, project_id: str) -> dict: ...


_RUNTIME_SECRET = secrets.token_hex(32)


def _signing_key() -> bytes:
    key = os.getenv("SMARTROBOR_V7_SESSION_SECRET") or os.getenv("SMARTROBOR_SESSION_SECRET") or _RUNTIME_SECRET
    return key.encode("utf-8")


def issue_signed_user_token(user_id: str | None = None) -> tuple[str, str]:
    """Create a cryptographically signed opaque token bound to an opaque user_id."""
    uid = user_id or ("u_" + secrets.token_hex(12))
    sig = hmac.new(_signing_key(), uid.encode("utf-8"), hashlib.sha256).hexdigest()[:32]
    return uid, f"{uid}.{sig}"


def verify_signed_user_token(token: str) -> str | None:
    if not token or "." not in token:
        return None
    uid, _, sig = token.partition(".")
    if not uid or not sig:
        return None
    expected = hmac.new(_signing_key(), uid.encode("utf-8"), hashlib.sha256).hexdigest()[:32]
    if hmac.compare_digest(sig, expected):
        return uid
    return None


def resolve_authenticated_user(request: Request) -> str:
    """Resolve authenticated owner_id from signed token or cookie; never trust raw client user IDs."""
    # 1. Signed V7 auth header (for Spring Boot / API clients / automated multi-user tests)
    hdr = request.headers.get("X-V7-Token", "").strip()
    if hdr:
        uid = verify_signed_user_token(hdr)
        if not uid:
            raise HTTPException(status_code=401, detail="Invalid or tampered X-V7-Token")
        request.state.v7_owner_id = uid
        return uid

    # 2. Signed HttpOnly session cookie for local dashboard browser users
    cookie = request.cookies.get("sr7_uid", "").strip()
    if cookie:
        uid = verify_signed_user_token(cookie)
        if uid:
            request.state.v7_owner_id = uid
            return uid

    # 3. Mint fresh server-signed anonymous session identity (stored in HttpOnly cookie on response)
    uid, signed = issue_signed_user_token()
    request.state.v7_owner_id = uid
    request.state.v7_set_cookie = signed
    return uid


def _db_path() -> Path:
    custom = os.getenv("V7_PROJECTS_DB")
    if custom:
        return Path(custom)
    return ROOT / ".workbook/v7/projects.sqlite"


_INITIALIZED_V7_DB_PATHS: set[str] = set()


@contextmanager
def connect_v7():
    path = _db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    resolved = str(path.resolve())
    db = sqlite3.connect(str(path), timeout=15)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys = ON;")
        if resolved not in _INITIALIZED_V7_DB_PATHS or not path.exists():
            db.executescript(
                """
                PRAGMA foreign_keys = ON;
                CREATE TABLE IF NOT EXISTS projects (
                    id TEXT PRIMARY KEY,
                    owner_id TEXT NOT NULL,
                    project_name TEXT NOT NULL,
                    business_name TEXT NOT NULL,
                    business_category TEXT NOT NULL,
                    status TEXT NOT NULL,
                    version INTEGER NOT NULL DEFAULT 1,
                    engine_version TEXT NOT NULL,
                    data_json TEXT NOT NULL,
                    plan_json TEXT,
                    canvas_json TEXT,
                    swot_json TEXT,
                    marketing_json TEXT,
                    roadmap_json TEXT,
                    financial_json TEXT,
                    market_json TEXT,
                    suppliers_json TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_projects_owner ON projects(owner_id, status);
                CREATE TABLE IF NOT EXISTS project_versions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id TEXT NOT NULL,
                    owner_id TEXT NOT NULL,
                    version_number INTEGER NOT NULL,
                    change_summary TEXT NOT NULL,
                    change_actor TEXT NOT NULL,
                    snapshot_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
                );
                CREATE INDEX IF NOT EXISTS idx_versions_proj ON project_versions(project_id, version_number);
                """
            )
            _INITIALIZED_V7_DB_PATHS.add(resolved)
        with db:
            yield db
    finally:
        db.close()


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _compute_completeness(data: dict) -> dict:
    """Assess profile & assumption completeness and determine initial status."""
    checks = {
        "business_name": bool(data.get("business_name")),
        "business_description": bool(data.get("business_description")),
        "province": bool(data.get("province")),
        "investment_budget": data.get("investment_budget") is not None,
        "available_premises": bool(data.get("available_premises")),
        "experience_years": data.get("experience_years") is not None,
        "working_hours_per_week": data.get("working_hours_per_week") is not None,
        "target_customers": bool(data.get("target_customers")),
        "unique_selling_proposition": bool(data.get("unique_selling_proposition")),
        "financial_products": bool((data.get("financial_assumptions") or {}).get("products")),
    }
    completed = [k for k, v in checks.items() if v]
    missing = [k for k, v in checks.items() if not v]
    pct = round(100.0 * len(completed) / len(checks), 1)
    return {"completed": completed, "missing": missing, "completeness_pct": pct}


def _seed_simulated_assumptions(category: str, premises: str | None) -> dict | None:
    """Optionally pre-fill startup/monthly costs from V2 simulated template when user requests it."""
    if category not in catalog:
        return None
    r = catalog[category]
    rent = D(0) if premises == "own" else D(str(r["monthly_rent"]))
    margin = D(str(r["contribution_margin"]))
    # Build one clearly labeled illustrative product using template contribution margin
    price = D("5.00") if category in ("cafe", "fast_food") else D("15.00")
    unit_cost = (price * (D(1) - margin)).quantize(D("0.01"))
    assumptions = FinancialAssumptionsV7(
        currency="USD",
        equipment=D(str(r["equipment_cost"])),
        initial_inventory=D(str(r["initial_inventory"])),
        setup_expenses=D(str(r["setup_cost"])),
        rent=rent,
        salaries=D(str(r["monthly_salary"])),
        electricity=D(str(r["monthly_utilities"])),
        other_fixed=D(str(r["other_monthly_cost"])),
        working_capital_months=3,
        products=[
            ProductItemV7(
                name=f"{r['business']} Primary Offering (Simulated Placeholder)",
                selling_price=price,
                unit_cost=unit_cost,
                expected_daily_sales=25,
                operating_days=26,
            )
        ],
    )
    return assumptions.model_dump(mode="json")


def _hydrate_row(row: sqlite3.Row) -> dict:
    data = json.loads(row["data_json"])
    comp = _compute_completeness(data)
    return {
        "id": row["id"],
        "project_name": row["project_name"],
        "business_name": row["business_name"],
        "business_category": row["business_category"],
        "status": row["status"],
        "version": row["version"],
        "engine_version": row["engine_version"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "completeness": comp,
        "data": data,
        "plan": json.loads(row["plan_json"]) if row["plan_json"] else None,
        "canvas": json.loads(row["canvas_json"]) if row["canvas_json"] else None,
        "swot": json.loads(row["swot_json"]) if row["swot_json"] else None,
        "marketing": json.loads(row["marketing_json"]) if row["marketing_json"] else None,
        "roadmap": json.loads(row["roadmap_json"]) if row["roadmap_json"] else None,
        "financial": json.loads(row["financial_json"]) if row["financial_json"] else None,
        "market": json.loads(row["market_json"]) if row["market_json"] else None,
        "suppliers": json.loads(row["suppliers_json"]) if row["suppliers_json"] else None,
    }


def _record_version(db: sqlite3.Connection, project_id: str, owner_id: str, version_num: int, summary: str, actor: str, row_dict: dict):
    db.execute(
        """
        INSERT INTO project_versions(project_id, owner_id, version_number, change_summary, change_actor, snapshot_json, created_at)
        VALUES(?, ?, ?, ?, ?, ?, ?)
        """,
        (
            project_id,
            owner_id,
            version_num,
            summary,
            actor,
            json.dumps(row_dict, ensure_ascii=False),
            _now_iso(),
        ),
    )


class SQLiteProjectRepository:
    """Isolated local SQLite repository for V7 business projects."""

    def create(self, owner_id: str, payload: ProjectCreateV7) -> dict:
        pid = "proj_" + uuid.uuid4().hex[:12]
        now = _now_iso()
        data = payload.model_dump(mode="json")
        if data.get("financial_assumptions") is None and payload.apply_simulated_template:
            seeded = _seed_simulated_assumptions(payload.business_category, payload.available_premises)
            if seeded:
                data["financial_assumptions"] = seeded
                data["financial_template_origin"] = "SIMULATED_V2_TEMPLATE"
        elif data.get("financial_assumptions") is not None:
            data["financial_template_origin"] = "USER_PROVIDED"
        else:
            data["financial_template_origin"] = "MISSING"

        comp = _compute_completeness(data)
        status = "READY_FOR_ANALYSIS" if comp["completeness_pct"] >= 60 else ("INCOMPLETE" if data.get("investment_budget") is None else "DRAFT")

        with connect_v7() as db:
            db.execute(
                """
                INSERT INTO projects(id, owner_id, project_name, business_name, business_category, status, version, engine_version, data_json, created_at, updated_at)
                VALUES(?, ?, ?, ?, ?, ?, 1, ?, ?, ?, ?)
                """,
                (
                    pid,
                    owner_id,
                    payload.project_name,
                    payload.business_name,
                    payload.business_category,
                    status,
                    ENGINE_NAME,
                    json.dumps(data, ensure_ascii=False),
                    now,
                    now,
                ),
            )
            row = db.execute("SELECT * FROM projects WHERE id=?", (pid,)).fetchone()
            hydrated = _hydrate_row(row)
            _record_version(db, pid, owner_id, 1, "Initial project created", "user", hydrated)
            return hydrated

    def _fetch_owned(self, db: sqlite3.Connection, owner_id: str, project_id: str) -> sqlite3.Row:
        row = db.execute("SELECT * FROM projects WHERE id=?", (project_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Business project not found")
        if row["owner_id"] != owner_id:
            raise HTTPException(status_code=403, detail="Access denied: project belongs to another user")
        return row

    def get(self, owner_id: str, project_id: str) -> dict:
        with connect_v7() as db:
            return _hydrate_row(self._fetch_owned(db, owner_id, project_id))

    def list_projects(self, owner_id: str, include_archived: bool = False, page: int = 1, size: int = 20) -> dict:
        offset = (page - 1) * size
        where = "owner_id=?" if include_archived else "owner_id=? AND status!='ARCHIVED'"
        with connect_v7() as db:
            total = db.execute(f"SELECT COUNT(*) FROM projects WHERE {where}", (owner_id,)).fetchone()[0]
            rows = db.execute(
                f"SELECT * FROM projects WHERE {where} ORDER BY updated_at DESC LIMIT ? OFFSET ?",
                (owner_id, size, offset),
            ).fetchall()
            return {
                "total": total,
                "page": page,
                "size": size,
                "items": [_hydrate_row(r) for r in rows],
            }

    def update(self, owner_id: str, project_id: str, patch: ProjectPatchV7, actor: str = "user") -> dict:
        with connect_v7() as db:
            row = self._fetch_owned(db, owner_id, project_id)
            if patch.expected_version is not None and row["version"] != patch.expected_version:
                raise HTTPException(
                    status_code=409,
                    detail=f"Version conflict: expected {patch.expected_version}, current is {row['version']}.",
                )
            data = json.loads(row["data_json"])
            delta = patch.model_dump(mode="json", exclude_unset=True, exclude={"expected_version", "status"})
            # Clear stale geo fields when province changes
            if "province" in delta and delta["province"] != data.get("province"):
                for geo_k in ("district", "commune", "latitude", "longitude"):
                    if geo_k not in delta:
                        data[geo_k] = None
            data.update(delta)
            # Re-validate merged project with strict Pydantic model (catches reserve > budget -> 422!)
            valid_keys = set(ProjectCreateV7.model_fields)
            try:
                ProjectCreateV7(**{k: v for k, v in data.items() if k in valid_keys})
            except Exception as err:
                raise HTTPException(status_code=422, detail=str(err)) from err

            if delta.get("financial_assumptions") is not None:
                data["financial_template_origin"] = "USER_PROVIDED"

            new_ver = row["version"] + 1
            new_status = patch.status or row["status"]
            now = _now_iso()
            db.execute(
                """
                UPDATE projects
                SET project_name=?, business_name=?, business_category=?, status=?, version=?, data_json=?, updated_at=?
                WHERE id=? AND owner_id=?
                """,
                (
                    data["project_name"],
                    data["business_name"],
                    data["business_category"],
                    new_status,
                    new_ver,
                    json.dumps(data, ensure_ascii=False),
                    now,
                    project_id,
                    owner_id,
                ),
            )
            updated = _hydrate_row(self._fetch_owned(db, owner_id, project_id))
            _record_version(db, project_id, owner_id, new_ver, f"Updated fields: {', '.join(sorted(delta)) or new_status}", actor, updated)
            return updated

    def save_artifacts(
        self,
        owner_id: str,
        project_id: str,
        *,
        plan: dict | None = None,
        canvas: dict | None = None,
        swot: dict | None = None,
        marketing: dict | None = None,
        roadmap: dict | None = None,
        financial: dict | None = None,
        market: dict | None = None,
        suppliers: dict | None = None,
        status: str | None = None,
        summary: str = "Artifacts updated",
        actor: str = "system",
    ) -> dict:
        with connect_v7() as db:
            row = self._fetch_owned(db, owner_id, project_id)
            updates = {}
            for col, val in [
                ("plan_json", plan),
                ("canvas_json", canvas),
                ("swot_json", swot),
                ("marketing_json", marketing),
                ("roadmap_json", roadmap),
                ("financial_json", financial),
                ("market_json", market),
                ("suppliers_json", suppliers),
            ]:
                if val is not None:
                    updates[col] = json.dumps(val, ensure_ascii=False)
            new_ver = row["version"] + 1
            now = _now_iso()
            sets = ", ".join(f"{k}=?" for k in updates)
            if sets:
                sets += ", "
            sql = f"UPDATE projects SET {sets}status=?, version=?, updated_at=? WHERE id=? AND owner_id=?"
            params = list(updates.values()) + [status or row["status"], new_ver, now, project_id, owner_id]
            db.execute(sql, params)
            hydrated = _hydrate_row(self._fetch_owned(db, owner_id, project_id))
            _record_version(db, project_id, owner_id, new_ver, summary, actor, hydrated)
            return hydrated

    def duplicate(self, owner_id: str, project_id: str) -> dict:
        with connect_v7() as db:
            orig = self._fetch_owned(db, owner_id, project_id)
            new_id = "proj_" + uuid.uuid4().hex[:12]
            now = _now_iso()
            data = json.loads(orig["data_json"])
            data["project_name"] = orig["project_name"] + " (Copy)"
            db.execute(
                """
                INSERT INTO projects(
                    id, owner_id, project_name, business_name, business_category, status, version, engine_version,
                    data_json, plan_json, canvas_json, swot_json, marketing_json, roadmap_json,
                    financial_json, market_json, suppliers_json, created_at, updated_at
                ) VALUES(?, ?, ?, ?, ?, 'DRAFT', 1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    new_id,
                    owner_id,
                    data["project_name"],
                    orig["business_name"],
                    orig["business_category"],
                    ENGINE_NAME,
                    json.dumps(data, ensure_ascii=False),
                    orig["plan_json"],
                    orig["canvas_json"],
                    orig["swot_json"],
                    orig["marketing_json"],
                    orig["roadmap_json"],
                    orig["financial_json"],
                    orig["market_json"],
                    orig["suppliers_json"],
                    now,
                    now,
                ),
            )
            hydrated = _hydrate_row(self._fetch_owned(db, owner_id, new_id))
            _record_version(db, new_id, owner_id, 1, f"Duplicated from {project_id}", "user", hydrated)
            return hydrated

    def set_status(self, owner_id: str, project_id: str, status: str, summary: str) -> dict:
        return self.save_artifacts(owner_id, project_id, status=status, summary=summary, actor="user")

    def delete(self, owner_id: str, project_id: str) -> dict:
        with connect_v7() as db:
            self._fetch_owned(db, owner_id, project_id)
            db.execute("DELETE FROM projects WHERE id=? AND owner_id=?", (project_id, owner_id))
            return {"deleted": True, "project_id": project_id}

    def list_versions(self, owner_id: str, project_id: str) -> list[dict]:
        with connect_v7() as db:
            self._fetch_owned(db, owner_id, project_id)
            rows = db.execute(
                "SELECT version_number, change_summary, change_actor, created_at FROM project_versions WHERE project_id=? AND owner_id=? ORDER BY version_number DESC",
                (project_id, owner_id),
            ).fetchall()
            return [dict(r) for r in rows]

    def restore_version(self, owner_id: str, project_id: str, target_version: int) -> dict:
        with connect_v7() as db:
            cur = self._fetch_owned(db, owner_id, project_id)
            ver = db.execute(
                "SELECT snapshot_json FROM project_versions WHERE project_id=? AND owner_id=? AND version_number=?",
                (project_id, owner_id, target_version),
            ).fetchone()
            if not ver:
                raise HTTPException(status_code=404, detail=f"Version {target_version} not found")
            snap = json.loads(ver["snapshot_json"])
            new_ver = cur["version"] + 1
            now = _now_iso()
            db.execute(
                """
                UPDATE projects
                SET project_name=?, business_name=?, business_category=?, status=?, version=?,
                    data_json=?, plan_json=?, canvas_json=?, swot_json=?, marketing_json=?,
                    roadmap_json=?, financial_json=?, market_json=?, suppliers_json=?, updated_at=?
                WHERE id=? AND owner_id=?
                """,
                (
                    snap["project_name"],
                    snap["business_name"],
                    snap["business_category"],
                    snap["status"],
                    new_ver,
                    json.dumps(snap["data"], ensure_ascii=False),
                    json.dumps(snap["plan"], ensure_ascii=False) if snap.get("plan") else None,
                    json.dumps(snap["canvas"], ensure_ascii=False) if snap.get("canvas") else None,
                    json.dumps(snap["swot"], ensure_ascii=False) if snap.get("swot") else None,
                    json.dumps(snap["marketing"], ensure_ascii=False) if snap.get("marketing") else None,
                    json.dumps(snap["roadmap"], ensure_ascii=False) if snap.get("roadmap") else None,
                    json.dumps(snap["financial"], ensure_ascii=False) if snap.get("financial") else None,
                    json.dumps(snap["market"], ensure_ascii=False) if snap.get("market") else None,
                    json.dumps(snap["suppliers"], ensure_ascii=False) if snap.get("suppliers") else None,
                    now,
                    project_id,
                    owner_id,
                ),
            )
            hydrated = _hydrate_row(self._fetch_owned(db, owner_id, project_id))
            _record_version(db, project_id, owner_id, new_ver, f"Restored from version {target_version}", "user", hydrated)
            return hydrated


repo = SQLiteProjectRepository()
