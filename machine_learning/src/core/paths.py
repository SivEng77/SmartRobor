"""Centralized portable project-root resolution for SmartRobor AI source code, scripts, and notebooks."""

from __future__ import annotations

import os
import sys
from pathlib import Path

PROJECT_MARKERS: tuple[tuple[str, ...], ...] = (
    ("api", "main.py"),
    ("src",),
)


def _has_markers(candidate: Path) -> bool:
    return all((candidate.joinpath(*parts)).exists() for parts in PROJECT_MARKERS)


def resolve_project_root(start: Path | str | None = None) -> Path:
    """Resolve the SmartRobor AI repository root portably across machines and nested notebook folders.

    Search order:
    1. ``SMARTROBOR_ROOT`` environment variable (if set and contains valid repository markers).
    2. ``start`` (or current working directory) and all ancestor directories.
    3. Module-relative fallback (``src/core/paths.py`` -> repository root).
    """
    env_root = os.environ.get("SMARTROBOR_ROOT")
    if env_root:
        candidate = Path(env_root).expanduser().resolve()
        if _has_markers(candidate):
            return candidate

    origin = Path(start).expanduser().resolve() if start is not None else Path.cwd().resolve()
    if origin.is_file():
        origin = origin.parent

    for candidate in (origin, *origin.parents):
        if _has_markers(candidate):
            return candidate

    fallback = Path(__file__).resolve().parents[2]
    if _has_markers(fallback):
        return fallback

    raise RuntimeError(f"Unable to resolve SmartRobor AI project root starting from {origin}")


def ensure_project_root_on_path(start: Path | str | None = None) -> Path:
    """Resolve the repository root and ensure it is on ``sys.path`` without duplicating entries."""
    root = resolve_project_root(start)
    root_str = str(root)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)
    return root


__all__ = ["PROJECT_MARKERS", "resolve_project_root", "ensure_project_root_on_path"]
