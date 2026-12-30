"""Centralized, validated environment configuration for SmartRobor AI (machine_learning/).

Features:
- Automatically loads machine_learning/.env independently of current working directory.
- OS / Docker environment variables ALWAYS take precedence over .env values (override=False).
- Validates booleans, integers, floats, timeouts, URLs, and log levels with safe defaults.
- Supports optional empty values cleanly (empty string -> None for optional secrets/paths).
- Never logs or prints secret values (all tokens/keys are redacted in repr and safe_summary).
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator

from src.core.paths import resolve_project_root

logger = logging.getLogger("smartrobor.settings")

ALLOWED_OLLAMA_HOSTS: frozenset[str] = frozenset(
    {"127.0.0.1", "localhost", "::1", "host.docker.internal"}
)
SECRET_FIELDS: frozenset[str] = frozenset(
    {
        "smartrobor_token",
        "smartrobor_review_token",
        "smartrobor_research_token",
        "v6_gateway_secret",
        "smartrobor_v7_session_secret",
        "gemini_api_key",
        "smartrobor_eval_admin_token",
    }
)

_ENV_LOADED: bool = False


def _parse_bool(raw: Any, *, default: bool, field_name: str) -> bool:
    if raw is None:
        return default
    if isinstance(raw, bool):
        return raw
    text = str(raw).strip().lower()
    if text == "":
        return default
    if text in {"1", "true", "yes", "on"}:
        return True
    if text in {"0", "false", "no", "off"}:
        return False
    raise ValueError(f"Invalid boolean value for {field_name}: expected true/false/1/0")


def _parse_int(raw: Any, *, default: int, field_name: str) -> int:
    if raw is None:
        return default
    if isinstance(raw, bool):
        raise ValueError(f"Invalid integer value for {field_name}: boolean not allowed")
    text = str(raw).strip()
    if text == "":
        return default
    try:
        return int(text)
    except ValueError as exc:
        raise ValueError(f"Invalid integer value for {field_name}") from exc


def _parse_float(raw: Any, *, default: float, field_name: str) -> float:
    if raw is None:
        return default
    if isinstance(raw, bool):
        raise ValueError(f"Invalid float value for {field_name}: boolean not allowed")
    text = str(raw).strip()
    if text == "":
        return default
    try:
        return float(text)
    except ValueError as exc:
        raise ValueError(f"Invalid float value for {field_name}") from exc


def _opt_str(raw: str | None) -> str | None:
    if raw is None:
        return None
    stripped = raw.strip()
    return stripped if stripped else None


def _parse_csv(raw: str | None, default: tuple[str, ...]) -> tuple[str, ...]:
    cleaned = _opt_str(raw)
    if not cleaned:
        return default
    items = tuple(part.strip() for part in cleaned.split(",") if part.strip())
    return items or default


def _fallback_load_dotenv(env_path: Path, *, override: bool = False) -> None:
    """Minimal .env parser used only if python-dotenv is not installed."""
    for raw_line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export ") :].strip()
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if not key:
            continue
        if len(val) >= 2 and val[0] == val[-1] and val[0] in {"'", '"'}:
            val = val[1:-1]
        if override or key not in os.environ:
            os.environ[key] = val


def load_ml_env(
    env_file: Path | None = None,
    *,
    research_env_file: Path | None = None,
    override: bool = False,
) -> Path | None:
    """Load machine_learning/.env and optionally .env.research when ENABLE_RESEARCH_MODE=true.

    OS / Docker environment variables ALWAYS take precedence over file values when override=False.
    """
    global _ENV_LOADED
    root = resolve_project_root()
    target = env_file if env_file is not None else (root / ".env")
    loaded_path: Path | None = None

    def _load_one(path: Path) -> bool:
        if not path.is_file():
            return False
        try:
            from dotenv import load_dotenv

            load_dotenv(dotenv_path=path, override=override)
        except ImportError:
            _fallback_load_dotenv(path, override=override)
        return True

    if _load_one(target):
        loaded_path = target

    # Load .env.research ONLY when explicitly opted in via ENABLE_RESEARCH_MODE=true.
    if _parse_bool(os.environ.get("ENABLE_RESEARCH_MODE"), default=False, field_name="ENABLE_RESEARCH_MODE"):
        research_target = research_env_file if research_env_file is not None else (root / ".env.research")
        _load_one(research_target)

    _ENV_LOADED = True
    return loaded_path


def validate_ollama_base_url(raw: str | None) -> str:
    """Validate OLLAMA_BASE_URL (allows local loopback and Docker host.docker.internal only)."""
    url = (_opt_str(raw) or "http://127.0.0.1:11434").rstrip("/")
    parts = urlsplit(url)
    if (
        parts.scheme != "http"
        or parts.hostname not in ALLOWED_OLLAMA_HOSTS
        or parts.username
        or parts.password
        or parts.path
        or parts.query
        or parts.fragment
    ):
        raise ValueError(
            "OLLAMA_BASE_URL must be an http:// URL pointing to loopback (127.0.0.1, localhost, ::1) "
            "or host.docker.internal without path/query/credentials."
        )
    return url


class MLSettings(BaseModel):
    """Typed, validated runtime configuration for SmartRobor AI."""

    model_config = ConfigDict(frozen=True)

    # 01. Application
    app_env: str = "development"
    enable_research_mode: bool = False

    # 02. FastAPI Server
    ai_service_host: str = "127.0.0.1"
    ai_service_port: int = Field(default=8172, ge=1, le=65535)

    # 03. Authentication and Security (redacted in logs/repr)
    smartrobor_token: str | None = None
    smartrobor_review_token: str | None = None
    smartrobor_research_token: str | None = None
    v6_gateway_secret: str | None = None
    smartrobor_v7_session_secret: str | None = None

    # 04. LLM Provider
    llm_provider: Literal["ollama", "gemini"] = "ollama"
    llm_temperature: float = Field(default=0.2, ge=0.0, le=1.0)

    # 05. Ollama
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen3:4b"
    v71_ollama_keep_alive: str = "15m"
    v6_models: tuple[str, ...] = ("qwen3:4b", "gemma3:4b")
    v65_models: tuple[str, ...] = ("qwen3:4b", "gemma3:4b", "qwen3:8b")

    # 06. Gemini (Optional)
    gemini_api_key: str | None = None

    # 07. RAG and Embeddings
    enable_rag: bool = True
    v5_rate_limit: int = Field(default=120, ge=1, le=100000)

    # 08. Dataset and Model Paths
    smartrobor_root: Path = Field(default_factory=resolve_project_root)
    smartrobor_datasets_dir: Path | None = None
    smartrobor_models_dir: Path | None = None

    # 09. Database and Session Storage
    v6_db: Path = Path(".workbook/smartrobor-v6.sqlite")
    v65_survey_db: Path = Path(".workbook/v65/private.sqlite")
    v7_projects_db: Path = Path(".workbook/v7/projects.sqlite")

    # 10. Performance and Timeouts
    llm_timeout_seconds: float = Field(default=60.0, ge=1.0, le=300.0)
    v71_llm_timeout_seconds: float = Field(default=30.0, ge=1.0, le=300.0)
    v71_job_max_workers: int = Field(default=2, ge=1, le=32)
    omp_num_threads: int = Field(default=2, ge=1, le=64)

    # 11. Research and Human Evaluation (Independent V7.7 Study)
    smartrobor_eval_db_path: Path = Path(".workbook/v7_7/evaluation.sqlite")
    smartrobor_eval_admin_token: str | None = None
    smartrobor_eval_session_ttl_hours: int = Field(default=72, ge=1, le=720)

    # 12. Logging and Debugging
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    v7_live_ollama: bool = False

    @field_validator("ollama_base_url")
    @classmethod
    def _validate_ollama_url(cls, value: str) -> str:
        return validate_ollama_base_url(value)

    @property
    def ollama_api_base(self) -> str:
        return f"{self.ollama_base_url}/api/"

    def resolve_relative(self, path: Path) -> Path:
        if path.is_absolute():
            return path
        return (self.smartrobor_root / path).resolve()

    def safe_summary(self) -> dict[str, Any]:
        """Return a log-safe configuration summary with all secrets strictly redacted."""
        return {
            "app_env": self.app_env,
            "enable_research_mode": self.enable_research_mode,
            "ai_service_host": self.ai_service_host,
            "ai_service_port": self.ai_service_port,
            "llm_provider": self.llm_provider,
            "llm_temperature": self.llm_temperature,
            "ollama_base_url": self.ollama_base_url,
            "ollama_model": self.ollama_model,
            "v71_ollama_keep_alive": self.v71_ollama_keep_alive,
            "enable_rag": self.enable_rag,
            "v5_rate_limit": self.v5_rate_limit,
            "datasets_dir_override": self.smartrobor_datasets_dir is not None,
            "models_dir_override": self.smartrobor_models_dir is not None,
            "llm_timeout_seconds": self.llm_timeout_seconds,
            "v71_llm_timeout_seconds": self.v71_llm_timeout_seconds,
            "v71_job_max_workers": self.v71_job_max_workers,
            "log_level": self.log_level,
            "v7_live_ollama": self.v7_live_ollama,
            "secrets_configured": {
                field: bool(getattr(self, field)) for field in sorted(SECRET_FIELDS)
            },
        }

    def __repr__(self) -> str:
        return f"MLSettings({self.safe_summary()})"


def _resolve_opt_dir(raw: str | None, root: Path) -> Path | None:
    cleaned = _opt_str(raw)
    if not cleaned:
        return None
    p = Path(cleaned).expanduser()
    return p if p.is_absolute() else (root / p).resolve()


def _resolve_db_path(raw: str | None, default_rel: str, root: Path) -> Path:
    cleaned = _opt_str(raw) or default_rel
    p = Path(cleaned).expanduser()
    return p if p.is_absolute() else (root / p).resolve()


def get_settings(*, reload_env: bool = False) -> MLSettings:
    """Build validated MLSettings from OS/Docker environment variables + machine_learning/.env.

    OS/Docker environment variables ALWAYS take precedence over .env values.
    """
    if reload_env or not _ENV_LOADED:
        load_ml_env(override=False)

    root = resolve_project_root()

    provider_raw = (_opt_str(os.environ.get("LLM_PROVIDER")) or "ollama").lower()
    if provider_raw not in {"ollama", "gemini"}:
        raise ValueError(f"Unsupported LLM_PROVIDER: '{provider_raw}' (expected 'ollama' or 'gemini')")

    log_level_raw = (_opt_str(os.environ.get("LOG_LEVEL")) or "INFO").upper()
    if log_level_raw not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
        raise ValueError(f"Unsupported LOG_LEVEL: '{log_level_raw}'")

    v7_secret = _opt_str(os.environ.get("SMARTROBOR_V7_SESSION_SECRET")) or _opt_str(
        os.environ.get("SMARTROBOR_SESSION_SECRET")
    )

    return MLSettings(
        app_env=(_opt_str(os.environ.get("APP_ENV")) or "development").lower(),
        enable_research_mode=_parse_bool(
            os.environ.get("ENABLE_RESEARCH_MODE"), default=False, field_name="ENABLE_RESEARCH_MODE"
        ),
        ai_service_host=_opt_str(os.environ.get("AI_SERVICE_HOST")) or "127.0.0.1",
        ai_service_port=_parse_int(os.environ.get("AI_SERVICE_PORT"), default=8172, field_name="AI_SERVICE_PORT"),
        smartrobor_token=_opt_str(os.environ.get("SMARTROBOR_TOKEN")),
        smartrobor_review_token=_opt_str(os.environ.get("SMARTROBOR_REVIEW_TOKEN")),
        smartrobor_research_token=_opt_str(os.environ.get("SMARTROBOR_RESEARCH_TOKEN")),
        v6_gateway_secret=_opt_str(os.environ.get("V6_GATEWAY_SECRET")),
        smartrobor_v7_session_secret=v7_secret,
        llm_provider=provider_raw,  # type: ignore[arg-type]
        llm_temperature=_parse_float(os.environ.get("LLM_TEMPERATURE"), default=0.2, field_name="LLM_TEMPERATURE"),
        ollama_base_url=validate_ollama_base_url(os.environ.get("OLLAMA_BASE_URL")),
        ollama_model=_opt_str(os.environ.get("OLLAMA_MODEL")) or "qwen3:4b",
        v71_ollama_keep_alive=_opt_str(os.environ.get("V71_OLLAMA_KEEP_ALIVE")) or "15m",
        v6_models=_parse_csv(os.environ.get("V6_MODELS"), ("qwen3:4b", "gemma3:4b")),
        v65_models=_parse_csv(os.environ.get("V65_MODELS"), ("qwen3:4b", "gemma3:4b", "qwen3:8b")),
        gemini_api_key=_opt_str(os.environ.get("GEMINI_API_KEY")),
        enable_rag=_parse_bool(os.environ.get("ENABLE_RAG"), default=True, field_name="ENABLE_RAG"),
        v5_rate_limit=_parse_int(os.environ.get("V5_RATE_LIMIT"), default=120, field_name="V5_RATE_LIMIT"),
        smartrobor_root=root,
        smartrobor_datasets_dir=_resolve_opt_dir(os.environ.get("SMARTROBOR_DATASETS_DIR"), root),
        smartrobor_models_dir=_resolve_opt_dir(os.environ.get("SMARTROBOR_MODELS_DIR"), root),
        v6_db=_resolve_db_path(os.environ.get("V6_DB"), ".workbook/smartrobor-v6.sqlite", root),
        v65_survey_db=_resolve_db_path(os.environ.get("V65_SURVEY_DB"), ".workbook/v65/private.sqlite", root),
        v7_projects_db=_resolve_db_path(os.environ.get("V7_PROJECTS_DB"), ".workbook/v7/projects.sqlite", root),
        llm_timeout_seconds=_parse_float(
            os.environ.get("LLM_TIMEOUT_SECONDS"), default=60.0, field_name="LLM_TIMEOUT_SECONDS"
        ),
        v71_llm_timeout_seconds=_parse_float(
            os.environ.get("V71_LLM_TIMEOUT_SECONDS"), default=30.0, field_name="V71_LLM_TIMEOUT_SECONDS"
        ),
        v71_job_max_workers=_parse_int(
            os.environ.get("V71_JOB_MAX_WORKERS"), default=2, field_name="V71_JOB_MAX_WORKERS"
        ),
        omp_num_threads=_parse_int(
            os.environ.get("OMP_NUM_THREADS"), default=2, field_name="OMP_NUM_THREADS"
        ),
        smartrobor_eval_db_path=_resolve_db_path(
            os.environ.get("SMARTROBOR_EVAL_DB_PATH"), ".workbook/v7_7/evaluation.sqlite", root
        ),
        smartrobor_eval_admin_token=_opt_str(os.environ.get("SMARTROBOR_EVAL_ADMIN_TOKEN")),
        smartrobor_eval_session_ttl_hours=_parse_int(
            os.environ.get("SMARTROBOR_EVAL_SESSION_TTL_HOURS"),
            default=72,
            field_name="SMARTROBOR_EVAL_SESSION_TTL_HOURS",
        ),
        log_level=log_level_raw,  # type: ignore[arg-type]
        v7_live_ollama=_parse_bool(os.environ.get("V7_LIVE_OLLAMA"), default=False, field_name="V7_LIVE_OLLAMA"),
    )


def configure_logging(settings: MLSettings | None = None) -> None:
    """Apply configured LOG_LEVEL cleanly without exposing secrets."""
    cfg = settings or get_settings()
    level = getattr(logging, cfg.log_level, logging.INFO)
    logging.getLogger("smartrobor").setLevel(level)


# Auto-load machine_learning/.env once on first import (OS/Docker env vars always take precedence).
load_ml_env(override=False)

__all__ = [
    "ALLOWED_OLLAMA_HOSTS",
    "SECRET_FIELDS",
    "MLSettings",
    "load_ml_env",
    "validate_ollama_base_url",
    "get_settings",
    "configure_logging",
]
