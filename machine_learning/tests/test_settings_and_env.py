"""Regression and security tests for centralized ML environment configuration (src/core/settings.py)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.main import app
from src.core.runtime_assets import resolve_dataset_path
from src.core.settings import MLSettings, get_settings, load_ml_env, validate_ollama_base_url
from src.v5 import knowledge
from src.v5.llm import providers
from src.v6_6 import llm as v66_llm
from src.v7_3 import llm_service

client = TestClient(app)


def test_dotenv_loading_and_os_env_precedence(tmp_path: Path, monkeypatch):
    fake_env = tmp_path / ".env"
    fake_env.write_text(
        "OLLAMA_BASE_URL=http://127.0.0.1:11434\n"
        "OLLAMA_MODEL=qwen3:4b\n"
        "LLM_TIMEOUT_SECONDS=45\n"
        "ENABLE_RAG=false\n"
        "SMARTROBOR_TOKEN=\n",
        encoding="utf-8",
    )

    monkeypatch.delenv("OLLAMA_MODEL", raising=False)
    monkeypatch.delenv("ENABLE_RAG", raising=False)
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://host.docker.internal:11434")
    monkeypatch.setenv("LLM_TIMEOUT_SECONDS", "90")

    loaded = load_ml_env(fake_env, override=False)
    assert loaded == fake_env

    cfg = get_settings()
    # Existing OS/Docker env vars MUST override .env values.
    assert cfg.ollama_base_url == "http://host.docker.internal:11434"
    assert cfg.llm_timeout_seconds == 90.0
    # Unset env vars MUST load from .env cleanly.
    assert cfg.ollama_model == "qwen3:4b"
    assert cfg.enable_rag is False
    # Empty string optional secret becomes None safely.
    assert cfg.smartrobor_token is None


def test_path_resolution_independent_of_working_directory(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("V6_DB", ".workbook/smartrobor-v6.sqlite")
    monkeypatch.setenv("SMARTROBOR_MODELS_DIR", str(tmp_path / "ext_models"))

    cfg = get_settings()
    assert cfg.v6_db.is_absolute()
    assert "machine_learning" in cfg.v6_db.as_posix()

    model_path = resolve_dataset_path("models/v5/e5/model.safetensors")
    assert model_path.as_posix().endswith("/ext_models/v5/e5/model.safetensors")


def test_validation_rejects_invalid_booleans_ports_timeouts_and_ssrf_urls(monkeypatch):
    monkeypatch.setenv("ENABLE_RAG", "not-a-bool")
    with pytest.raises(ValueError, match="ENABLE_RAG"):
        get_settings()

    monkeypatch.setenv("ENABLE_RAG", "true")
    monkeypatch.setenv("AI_SERVICE_PORT", "99999")
    with pytest.raises(ValueError):
        get_settings()

    monkeypatch.setenv("AI_SERVICE_PORT", "8172")
    monkeypatch.setenv("LLM_TIMEOUT_SECONDS", "not-a-number")
    with pytest.raises(ValueError, match="LLM_TIMEOUT_SECONDS"):
        get_settings()

    monkeypatch.setenv("LLM_TIMEOUT_SECONDS", "60")
    for bad_url in (
        "https://127.0.0.1:11434",
        "http://example.com:11434",
        "http://127.0.0.1:11434/api",
        "http://user:pass@127.0.0.1:11434",
    ):
        with pytest.raises(ValueError, match="OLLAMA_BASE_URL"):
            validate_ollama_base_url(bad_url)

    assert validate_ollama_base_url("http://127.0.0.1:11434/") == "http://127.0.0.1:11434"
    assert validate_ollama_base_url("http://host.docker.internal:11434") == "http://host.docker.internal:11434"


def test_secrets_are_never_exposed_in_repr_or_safe_summary(monkeypatch):
    sentinel = "top-secret-sentinel-value-do-not-leak"
    monkeypatch.setenv("SMARTROBOR_TOKEN", sentinel)
    monkeypatch.setenv("GEMINI_API_KEY", sentinel)
    monkeypatch.setenv("SMARTROBOR_EVAL_ADMIN_TOKEN", sentinel)

    cfg = get_settings()
    assert isinstance(cfg, MLSettings)
    assert sentinel not in repr(cfg)
    summary = cfg.safe_summary()
    assert sentinel not in str(summary)
    assert summary["secrets_configured"]["smartrobor_token"] is True
    assert summary["secrets_configured"]["gemini_api_key"] is True
    assert summary["secrets_configured"]["smartrobor_eval_admin_token"] is True


def test_ollama_and_rag_modules_honor_centralized_settings(monkeypatch):
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://host.docker.internal:11434")
    monkeypatch.setenv("ENABLE_RAG", "false")

    assert providers.local_url() == "http://host.docker.internal:11434"
    assert v66_llm._ollama_host() == "http://host.docker.internal:11434/api/"
    assert llm_service._ollama_host() == "http://host.docker.internal:11434/api/"
    assert knowledge.enabled() is False

    monkeypatch.setenv("ENABLE_RAG", "true")
    assert knowledge.enabled() is True


def test_privileged_endpoints_fail_closed_when_tokens_empty(monkeypatch):
    monkeypatch.setenv("SMARTROBOR_EVAL_ADMIN_TOKEN", "")
    monkeypatch.setenv("SMARTROBOR_RESEARCH_TOKEN", "")

    r_eval = client.get("/api/v7_7/admin/overview")
    assert r_eval.status_code in (401, 403, 503)

    r_res = client.get("/api/v6_5/admin/history")
    assert r_res.status_code in (401, 403, 503)


def test_research_env_loads_only_when_enable_research_mode_true(tmp_path: Path, monkeypatch):
    app_env = tmp_path / ".env"
    app_env.write_text("APP_ENV=development\nENABLE_RESEARCH_MODE=false\n", encoding="utf-8")
    res_env = tmp_path / ".env.research"
    res_env.write_text(
        "SMARTROBOR_EVAL_SESSION_TTL_HOURS=48\n"
        "SMARTROBOR_RESEARCHER_NAME=LocalOnlyResearcher\n",
        encoding="utf-8",
    )

    monkeypatch.delenv("ENABLE_RESEARCH_MODE", raising=False)
    monkeypatch.delenv("SMARTROBOR_EVAL_SESSION_TTL_HOURS", raising=False)
    monkeypatch.delenv("SMARTROBOR_RESEARCHER_NAME", raising=False)

    # Default ENABLE_RESEARCH_MODE=false -> .env.research MUST NOT be loaded.
    load_ml_env(app_env, research_env_file=res_env, override=False)
    assert get_settings().enable_research_mode is False
    assert os.environ.get("SMARTROBOR_RESEARCHER_NAME") is None
    assert get_settings().smartrobor_eval_session_ttl_hours == 72

    # Explicit ENABLE_RESEARCH_MODE=true -> .env.research loads cleanly, OS env still wins.
    monkeypatch.setenv("ENABLE_RESEARCH_MODE", "true")
    monkeypatch.setenv("SMARTROBOR_EVAL_SESSION_TTL_HOURS", "24")
    load_ml_env(app_env, research_env_file=res_env, override=False)
    assert get_settings().enable_research_mode is True
    assert os.environ.get("SMARTROBOR_RESEARCHER_NAME") == "LocalOnlyResearcher"
    assert get_settings().smartrobor_eval_session_ttl_hours == 24


def test_normal_ai_endpoints_work_without_research_configuration(monkeypatch):
    monkeypatch.setenv("ENABLE_RESEARCH_MODE", "false")
    for key in (
        "SMARTROBOR_RESEARCH_TOKEN",
        "SMARTROBOR_EVAL_ADMIN_TOKEN",
        "SMARTROBOR_RESEARCHER_NAME",
        "SMARTROBOR_UNIVERSITY",
    ):
        monkeypatch.delenv(key, raising=False)

    assert client.get("/live").status_code == 200
    assert client.get("/health").status_code == 200
    fin = client.post(
        "/api/v7_5/financial/scenarios",
        json={
            "business_id": "cafe",
            "investment_budget": 5000,
            "emergency_reserve": 1000,
            "premises": "rent",
            "currency": "USD",
        },
    )
    assert fin.status_code == 200
    chat = client.post(
        "/api/v7_6/chat",
        json={"message": "I have $3000 in Phnom Penh, keep $500 reserve", "language": "en", "use_llm": False, "top_n": 3},
    )
    assert chat.status_code == 200
    assert chat.json().get("profitability_prediction_enabled") is False
