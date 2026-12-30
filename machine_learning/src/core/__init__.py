"""Core configuration, portable project-root resolution, application version, and shared base schemas."""
from src.core.paths import PROJECT_MARKERS, ensure_project_root_on_path, resolve_project_root
from src.core.settings import MLSettings, configure_logging, get_settings, load_ml_env
from src.financial_engine import Strict
from src.v7_3 import ENGINE_NAME, VERSION

# Resolve ROOT directly from paths.py to avoid circular imports with src.directory.
ROOT = resolve_project_root()

__all__ = [
    "ROOT",
    "PROJECT_MARKERS",
    "resolve_project_root",
    "ensure_project_root_on_path",
    "MLSettings",
    "load_ml_env",
    "get_settings",
    "configure_logging",
    "Strict",
    "VERSION",
    "ENGINE_NAME",
]
