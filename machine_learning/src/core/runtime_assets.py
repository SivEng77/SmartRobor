"""Runtime dataset resolution and readiness validation for SmartRobor AI.

Supports clean Git checkouts where large or team-managed ML datasets are provisioned externally
via read-only Docker volume mounts (SMARTROBOR_DATASETS_DIR) instead of being committed to Git.
Never creates fake/placeholder datasets and never reports the recommendation engine ready when
required runtime artifacts are missing or empty.
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any

from src.core.paths import resolve_project_root

# Official 25 Cambodian jurisdictions used only for static schema/prompt vocabulary before census CSV is mounted.
# Recommendation and census endpoints still enforce require_runtime_assets() and fail closed (HTTP 503) if data is absent.
CANONICAL_CAMBODIA_JURISDICTIONS: tuple[str, ...] = (
    "Banteay Meanchey",
    "Battambang",
    "Kampong Cham",
    "Kampong Chhnang",
    "Kampong Speu",
    "Kampong Thom",
    "Kampot",
    "Kandal",
    "Kep",
    "Koh Kong",
    "Kratie",
    "Mondul Kiri",
    "Oddar Meanchey",
    "Pailin",
    "Phnom Penh",
    "Preah Sihanouk",
    "Preah Vihear",
    "Prey Veng",
    "Pursat",
    "Ratanak Kiri",
    "Siem Reap",
    "Stung Treng",
    "Svay Rieng",
    "Takeo",
    "Tboung Khmum",
)

# Runtime datasets required by POST /api/v7_5/recommend and core location/catalog modules.
REQUIRED_V75_DATASETS: tuple[str, ...] = (
    "datasets/processed/business_market_analysis_simulated.csv",
    "datasets/processed/economic_census_clean.csv",
    "datasets/processed/poi_clean.csv",
    "datasets/raw/economic_census_2022.sqlite",
    "datasets/v4/directory.sqlite",
    "datasets/processed/v6_5/taxonomy.json",
)

# Optional, legacy, or RAG-only runtime artifacts (reported without blocking core startup).
OPTIONAL_RUNTIME_ASSETS: tuple[str, ...] = (
    "datasets/v2/grid.csv",
    "datasets/v3/points.csv",
    "datasets/v5/questions.json",
    "datasets/v5/index-v1/records.json",
    "datasets/processed/v6_5/vectors.npy",
    "models/v5/e5/model.safetensors",
)


class MissingRuntimeAssetsError(RuntimeError):
    """Raised when a feature requires externally provisioned ML datasets that are absent or empty."""

    def __init__(self, feature: str, missing_artifacts: tuple[str, ...] | list[str]) -> None:
        self.feature = feature
        self.missing_artifacts = tuple(missing_artifacts)
        listed = ", ".join(self.missing_artifacts)
        super().__init__(
            f"{feature} is unavailable because required runtime dataset(s) are not provisioned: {listed}. "
            "Mount the team ML dataset bundle via ML_DATASETS_DIR / SMARTROBOR_DATASETS_DIR."
        )


def _external_datasets_dir() -> Path | None:
    raw = os.environ.get("SMARTROBOR_DATASETS_DIR", "").strip()
    if not raw:
        return None
    p = Path(raw).expanduser()
    return p if p.is_absolute() else (resolve_project_root() / p).resolve()


def _external_models_dir() -> Path | None:
    raw = os.environ.get("SMARTROBOR_MODELS_DIR", "").strip()
    if not raw:
        return None
    p = Path(raw).expanduser()
    return p if p.is_absolute() else (resolve_project_root() / p).resolve()


# Git-tracked small fixtures that remain inside the repository/Docker image even when external datasets are mounted.
TRACKED_RUNTIME_DATASETS: frozenset[str] = frozenset(
    {
        "datasets/v3/points.csv",
        "datasets/v5/questions.json",
    }
)


def resolve_dataset_path(relative_path: str) -> Path:
    """Resolve a dataset or model path, preferring SMARTROBOR_DATASETS_DIR / SMARTROBOR_MODELS_DIR when configured.

    Accepts both repo-relative 'datasets/...' or 'models/...' paths and subpaths so external mounts
    work whether the override points directly at the folder or its parent directory.
    """
    normalized = relative_path.replace("\\", "/").lstrip("/")
    root = resolve_project_root()
    ext_dir = _external_datasets_dir()
    ext_models_dir = _external_models_dir()

    if ext_dir is not None and normalized.startswith("datasets/"):
        subpath = normalized[len("datasets/") :]
        candidates = (ext_dir / subpath, ext_dir / normalized)
        for candidate in candidates:
            if candidate.exists():
                return candidate
        # Allow fallback to repo directory ONLY for small Git-tracked fixtures so externalized
        # required datasets strictly fail closed when SMARTROBOR_DATASETS_DIR is empty/missing.
        if normalized in TRACKED_RUNTIME_DATASETS:
            default_candidate = root / normalized
            if default_candidate.exists():
                return default_candidate
        return candidates[0]

    if ext_models_dir is not None and normalized.startswith("models/"):
        subpath = normalized[len("models/") :]
        candidates = (ext_models_dir / subpath, ext_models_dir / normalized)
        for candidate in candidates:
            if candidate.exists():
                return candidate
        return candidates[0]

    return root / normalized


def is_valid_runtime_file(relative_path: str) -> bool:
    """Return True only when the target exists as a regular non-empty file (rejects empty dummies)."""
    path = resolve_dataset_path(relative_path)
    try:
        return path.is_file() and path.stat().st_size > 0
    except OSError:
        return False


def inspect_runtime_assets() -> dict[str, Any]:
    """Perform a lightweight (<1ms, zero-inference) readiness check over runtime ML artifacts."""
    present_required: list[str] = []
    missing_required: list[str] = []
    for rel in REQUIRED_V75_DATASETS:
        if is_valid_runtime_file(rel):
            present_required.append(rel)
        else:
            missing_required.append(rel)

    optional_status = {rel: is_valid_runtime_file(rel) for rel in OPTIONAL_RUNTIME_ASSETS}
    ready = len(missing_required) == 0

    return {
        "ready": ready,
        "recommendation_capable": ready,
        "datasets_source": "external_override" if _external_datasets_dir() is not None else "default_directory",
        "required_count": len(REQUIRED_V75_DATASETS),
        "present_required_count": len(present_required),
        "present_artifacts": present_required,
        "missing_artifacts": missing_required,
        "optional_assets": optional_status,
    }


def require_runtime_assets(feature: str, required_paths: tuple[str, ...] = REQUIRED_V75_DATASETS) -> None:
    """Fail fast with MissingRuntimeAssetsError before executing features that need external data."""
    missing = [rel for rel in required_paths if not is_valid_runtime_file(rel)]
    if missing:
        raise MissingRuntimeAssetsError(feature, missing)


def open_sqlite_readonly(relative_path: str) -> sqlite3.Connection:
    """Open a SQLite dataset read-only so Docker ':ro' volume mounts never fail creating lock files."""
    if not is_valid_runtime_file(relative_path):
        raise MissingRuntimeAssetsError("SQLite dataset reader", (relative_path,))
    resolved = resolve_dataset_path(relative_path).resolve()
    try:
        return sqlite3.connect(resolved.as_uri() + "?mode=ro&immutable=1", uri=True)
    except sqlite3.Error:
        return sqlite3.connect(resolved.as_uri() + "?mode=ro", uri=True)


__all__ = [
    "CANONICAL_CAMBODIA_JURISDICTIONS",
    "REQUIRED_V75_DATASETS",
    "OPTIONAL_RUNTIME_ASSETS",
    "MissingRuntimeAssetsError",
    "resolve_dataset_path",
    "is_valid_runtime_file",
    "inspect_runtime_assets",
    "require_runtime_assets",
    "open_sqlite_readonly",
]
