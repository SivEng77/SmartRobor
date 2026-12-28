"""Core configuration, portable project-root resolution, application version, and shared base schemas."""
from src.core.paths import PROJECT_MARKERS, ensure_project_root_on_path, resolve_project_root
from src.directory import ROOT
from src.financial_engine import Strict
from src.v7_3 import ENGINE_NAME, VERSION

__all__ = [
    "ROOT",
    "PROJECT_MARKERS",
    "resolve_project_root",
    "ensure_project_root_on_path",
    "Strict",
    "VERSION",
    "ENGINE_NAME",
]
