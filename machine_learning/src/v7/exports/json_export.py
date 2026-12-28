"""V7 Structured JSON Business Plan Export with Provenance & Calculation Metadata."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from src.v7 import ENGINE_NAME, VERSION


def export_project_json(project: dict, out_path: Path | None = None) -> bytes:
    payload = {
        "export_format": "smartrobor-v7-business-plan",
        "export_version": VERSION,
        "engine_version": ENGINE_NAME,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "profitability_prediction_enabled": False,
        "disclaimer": (
            "Structured research & planning export. Financial calculations are deterministic Decimal "
            "results from user-provided or simulated inputs — NOT verified investment advice."
        ),
        "project": project,
    }
    raw = json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(raw)
    return raw
