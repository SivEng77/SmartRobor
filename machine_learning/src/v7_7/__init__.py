"""SmartRobor AI V7.7.2 — Research Integrity, Neutral Rating & Missing-Data Precision Release.

Preserves V7.7.1, V7.7.0, V7.6.2 runtime intelligence, V7.4.1 research evidence, all 247 existing
API paths, all 85 original datasets, all 44 original models, and all 169 research notebooks.
"""

from __future__ import annotations

import json
import os
from copy import deepcopy
from pathlib import Path
from typing import Any

from src.directory import ROOT

VERSION = "7.7.2"
PREVIOUS_VERSION = "7.7.1"
BASELINE_RUNTIME_VERSION = "7.3.1"
RESEARCH_BASELINE_VERSION = "7.4.1"
QUESTIONNAIRE_VERSION = "V7.7.2-Q3"
ENGINE_NAME = "SmartRobor AI V7.7.2"
PROFITABILITY_PREDICTION_ENABLED = False

RESPONSE_STATUSES: tuple[str, ...] = (
    "ANSWERED",
    "NOT_APPLICABLE",
    "UNANSWERED",
    "SKIPPED_BY_PARTICIPANT",
    "NOT_PRESENTED",
)

CONFIG_PATH = ROOT / "config" / "v77.json"
DEFAULT_DB_PATH = ROOT / ".workbook" / "v7_7" / "evaluation.sqlite"
DEFAULT_REPORTS_DIR = ROOT / "reports" / "v7_7_2"
DEFAULT_V771_REPORTS_DIR = ROOT / "reports" / "v7_7_1"
DEFAULT_V770_REPORTS_DIR = ROOT / "reports" / "v7_7"
DEFAULT_EXPORTS_DIR = ROOT / ".workbook" / "v7_7" / "exports"
DEFAULT_CHARTS_DIR = ROOT / "reports" / "v7_7_2" / "charts"

MANDATORY_REAL_CONFIG_FIELDS: tuple[str, ...] = (
    "study_title_km",
    "study_title_en",
    "researcher_name",
    "university_name",
    "faculty_name",
    "department_name",
    "academic_program",
    "supervisor_name",
    "contact_info",
    "academic_year",
    "research_purpose_en",
    "research_purpose_km",
    "data_retention_period",
)

APPROVED_STUDY_STATUSES: tuple[str, ...] = (
    "APPROVED_BY_SUPERVISOR",
    "APPROVED_BY_ETHICS_AND_SUPERVISOR",
    "APPROVED",
)


def get_db_path() -> Path:
    env_path = os.environ.get("SMARTROBOR_EVAL_DB_PATH", "").strip()
    if env_path:
        return Path(env_path)
    return DEFAULT_DB_PATH


def get_session_ttl_hours() -> int:
    raw = os.environ.get("SMARTROBOR_EVAL_SESSION_TTL_HOURS", "").strip()
    if raw:
        try:
            v = int(raw)
            if 1 <= v <= 720:
                return v
        except ValueError:
            pass
    return 72


def load_v77_config() -> dict[str, Any]:
    with CONFIG_PATH.open("r", encoding="utf-8") as fh:
        cfg = json.load(fh)
    cfg = deepcopy(cfg)
    cfg["session_ttl_hours"] = get_session_ttl_hours()
    meta = cfg.setdefault("researcher_metadata", {})
    env_map = {
        "SMARTROBOR_RESEARCHER_NAME": "researcher_name",
        "SMARTROBOR_RESEARCH_TEAM": "research_team_members",
        "SMARTROBOR_UNIVERSITY": "university_name",
        "SMARTROBOR_FACULTY": "faculty_name",
        "SMARTROBOR_DEPARTMENT": "department_name",
        "SMARTROBOR_PROGRAM": "academic_program",
        "SMARTROBOR_SUPERVISOR": "supervisor_name",
        "SMARTROBOR_CONTACT": "contact_info",
        "SMARTROBOR_CONTACT_EMAIL": "contact_info",
        "SMARTROBOR_ACADEMIC_YEAR": "academic_year",
        "SMARTROBOR_APPROVAL_STATUS": "ethics_review_status",
        "SMARTROBOR_APPROVAL_REF": "approval_reference",
    }
    for env_key, field in env_map.items():
        val = os.environ.get(env_key, "").strip()
        if val:
            meta[field] = val
    return cfg


def _is_placeholder_or_empty(val: Any) -> bool:
    s = str(val or "").strip()
    if not s:
        return True
    upper = s.upper()
    return (
        s.startswith("[CONFIGURE")
        or "PENDING" in upper
        or "TBD" == upper
        or "TODO" == upper
    )


def validate_researcher_config_for_real(meta: dict[str, Any]) -> dict[str, Any]:
    missing_fields: list[str] = []
    for field in MANDATORY_REAL_CONFIG_FIELDS:
        if _is_placeholder_or_empty(meta.get(field)):
            missing_fields.append(field)

    approval_status = str(meta.get("ethics_review_status") or "").strip().upper()
    approval_ok = approval_status in APPROVED_STUDY_STATUSES
    if not approval_ok:
        missing_fields.append("ethics_review_status (must be APPROVED_BY_SUPERVISOR or APPROVED)")

    total_checks = len(MANDATORY_REAL_CONFIG_FIELDS) + 1
    completed_checks = total_checks - len(missing_fields)
    return {
        "ready_for_real_mode": len(missing_fields) == 0,
        "missing_mandatory_fields": missing_fields,
        "completed_checks": completed_checks,
        "total_checks": total_checks,
        "completeness_pct": round(100.0 * completed_checks / max(1, total_checks), 1),
        "approval_status": approval_status or "PENDING_SUPERVISOR_REVIEW",
        "approval_verified": approval_ok,
    }


__all__ = [
    "VERSION",
    "PREVIOUS_VERSION",
    "BASELINE_RUNTIME_VERSION",
    "RESEARCH_BASELINE_VERSION",
    "QUESTIONNAIRE_VERSION",
    "ENGINE_NAME",
    "PROFITABILITY_PREDICTION_ENABLED",
    "RESPONSE_STATUSES",
    "MANDATORY_REAL_CONFIG_FIELDS",
    "APPROVED_STUDY_STATUSES",
    "CONFIG_PATH",
    "DEFAULT_DB_PATH",
    "DEFAULT_REPORTS_DIR",
    "DEFAULT_V771_REPORTS_DIR",
    "DEFAULT_V770_REPORTS_DIR",
    "DEFAULT_EXPORTS_DIR",
    "DEFAULT_CHARTS_DIR",
    "get_db_path",
    "get_session_ttl_hours",
    "load_v77_config",
    "validate_researcher_config_for_real",
]
