"""Regression tests for SmartRobor AI runtime asset detection, readiness, and fail-closed behavior.

Verifies that:
- Clean Git checkouts (without team-provisioned external ML datasets) still import and start FastAPI cleanly.
- Empty placeholder files are rejected (never treated as valid runtime datasets).
- /live reports process liveness, /health reports degraded (never falsely ready), and /ready returns HTTP 503.
- POST /api/v7_5/recommend fails closed with HTTP 503 and relative artifact names (no raw OS paths, no fake data).
- Invalid Pydantic request payloads still fail cleanly with HTTP 422 before hitting dataset code.
- SMARTROBOR_DATASETS_DIR overrides dataset lookup paths cleanly.
"""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from api.main import app
from src.core.runtime_assets import (
    REQUIRED_V75_DATASETS,
    inspect_runtime_assets,
    is_valid_runtime_file,
    resolve_dataset_path,
)

client = TestClient(app)


def test_runtime_asset_detection_rejects_missing_and_empty_dummy_files(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("SMARTROBOR_DATASETS_DIR", str(tmp_path))

    # Empty directory -> not ready, all 6 required datasets listed as missing.
    status_empty = inspect_runtime_assets()
    assert status_empty["ready"] is False
    assert status_empty["recommendation_capable"] is False
    assert status_empty["datasets_source"] == "external_override"
    assert set(status_empty["missing_artifacts"]) == set(REQUIRED_V75_DATASETS)

    # Creating 0-byte dummy files must still be rejected so empty placeholders cannot fake readiness.
    for rel in REQUIRED_V75_DATASETS:
        sub = rel.removeprefix("datasets/")
        target = tmp_path / sub
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"")
        assert is_valid_runtime_file(rel) is False

    status_zero_byte = inspect_runtime_assets()
    assert status_zero_byte["ready"] is False
    assert len(status_zero_byte["missing_artifacts"]) == len(REQUIRED_V75_DATASETS)


def test_resolve_dataset_path_supports_external_override_and_nested_datasets_folder(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("SMARTROBOR_DATASETS_DIR", str(tmp_path))
    nested = tmp_path / "datasets" / "processed" / "economic_census_clean.csv"
    nested.parent.mkdir(parents=True, exist_ok=True)
    nested.write_text("province\nPhnom Penh\n", encoding="utf-8")

    resolved = resolve_dataset_path("datasets/processed/economic_census_clean.csv")
    assert resolved == nested
    assert is_valid_runtime_file("datasets/processed/economic_census_clean.csv") is True


def test_liveness_health_readiness_and_fail_closed_v75_recommend_when_datasets_absent(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("SMARTROBOR_DATASETS_DIR", str(tmp_path))

    live = client.get("/live")
    assert live.status_code == 200
    assert live.json() == {"status": "alive"}

    health = client.get("/health")
    assert health.status_code == 200
    hbody = health.json()
    assert hbody["status"] == "degraded"
    assert hbody["engine"] == "datasets_missing"
    assert hbody["ready"] is False
    assert hbody["recommendation_capable"] is False
    assert len(hbody["missing_artifacts"]) == len(REQUIRED_V75_DATASETS)
    # Never expose raw OS filesystem paths in API responses.
    assert str(tmp_path) not in health.text

    ready = client.get("/ready")
    assert ready.status_code == 503
    rbody = ready.json()
    assert rbody["ready"] is False
    assert rbody["status"] == "not_ready"
    assert set(rbody["missing_artifacts"]) == set(REQUIRED_V75_DATASETS)
    assert str(tmp_path) not in ready.text

    # Valid Spring Boot V7.5 payload must fail closed with HTTP 503 (never fabricate recommendations).
    rec = client.post(
        "/api/v7_5/recommend",
        json={
            "profile": {
                "province": "Phnom Penh",
                "latitude": 11.5564,
                "longitude": 104.9282,
                "preferred_language": "en",
                "investment_budget": 2500.0,
                "emergency_reserve": 500.0,
                "currency": "USD",
                "skills": ["barista", "sales"],
                "goals": ["stable income"],
            },
            "top_n": 3,
            "include_rag_evidence": False,
        },
    )
    assert rec.status_code == 503
    rec_body = rec.json()
    assert rec_body["status"] == "unavailable"
    assert set(rec_body["missing_artifacts"]) == set(REQUIRED_V75_DATASETS)
    assert str(tmp_path) not in rec.text


def test_v75_pydantic_validation_still_rejects_invalid_profiles_with_422(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("SMARTROBOR_DATASETS_DIR", str(tmp_path))

    # Invalid top_n (4 is not in Literal[1,2,3,5,10]) -> 422
    bad_top_n = client.post(
        "/api/v7_5/recommend",
        json={"profile": {"province": "Phnom Penh", "investment_budget": 2000.0}, "top_n": 4},
    )
    assert bad_top_n.status_code == 422

    # Negative investment_budget -> 422
    bad_budget = client.post(
        "/api/v7_5/recommend",
        json={"profile": {"province": "Phnom Penh", "investment_budget": -100.0}, "top_n": 3},
    )
    assert bad_budget.status_code == 422

    # Coordinates outside Cambodia bounds (9.5..15.0, 102.0..108.0) -> 422
    bad_coords = client.post(
        "/api/v7_5/recommend",
        json={
            "profile": {
                "province": "Phnom Penh",
                "latitude": 48.8566,
                "longitude": 2.3522,
                "investment_budget": 2000.0,
            },
            "top_n": 3,
        },
    )
    assert bad_coords.status_code == 422

    # Unexpected extra field (Pydantic Strict extra='forbid') -> 422
    extra_field = client.post(
        "/api/v7_5/recommend",
        json={"profile": {"province": "Phnom Penh", "unknown_field": 123}, "top_n": 3},
    )
    assert extra_field.status_code == 422


def test_v75_diagnostics_and_openapi_work_without_crashing_when_datasets_missing(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("SMARTROBOR_DATASETS_DIR", str(tmp_path))

    diag = client.get("/api/v7_5/diagnostics")
    assert diag.status_code == 200
    dbody = diag.json()
    assert dbody["profitability_prediction_enabled"] is False
    assert dbody["runtime_assets"]["ready"] is False
    assert dbody["datasets"]["status"] == "datasets_missing"

    openapi_paths = app.openapi()["paths"]
    for required_path in ("/live", "/health", "/ready", "/api/v7_5/recommend", "/api/v7_5/diagnostics"):
        assert required_path in openapi_paths


def test_spring_boot_v75_profile_contract_validates_across_representative_profiles(tmp_path: Path, monkeypatch):
    """Verify Spring Boot FastApiUserProfileV75 snake_case payloads validate cleanly across representative scenarios."""
    monkeypatch.setenv("SMARTROBOR_DATASETS_DIR", str(tmp_path))

    profiles = [
        # Phnom Penh small business startup
        {
            "province": "Phnom Penh",
            "latitude": 11.5564,
            "longitude": 104.9282,
            "preferred_language": "en",
            "investment_budget": 2500.0,
            "emergency_reserve": 500.0,
            "currency": "USD",
            "premises": "rent",
            "work_commitment": "full_time",
            "available_hours_per_week": 45.0,
            "risk_tolerance": "medium",
            "skills": ["barista", "customer service"],
            "goals": ["stable monthly income"],
            "business_modes": ["physical", "online"],
        },
        # Provincial low-budget home-based entrepreneur in Siem Reap
        {
            "province": "Siem Reap",
            "preferred_language": "km",
            "investment_budget": 600.0,
            "currency": "USD",
            "premises": "home",
            "risk_tolerance": "low",
            "skills": ["cooking"],
            "business_modes": ["home_based", "online"],
        },
        # High-risk KHR budget entrepreneur in Battambang
        {
            "province": "Battambang",
            "investment_budget": 12000000.0,
            "currency": "KHR",
            "risk_tolerance": "high",
            "business_modes": ["mobile"],
        },
    ]

    for profile in profiles:
        resp = client.post("/api/v7_5/profile/validate", json={"profile": profile})
        assert resp.status_code == 200, f"Profile validation failed for {profile}: {resp.text}"
        body = resp.json()
        assert body["profile"]["province"] == profile["province"]
        assert body["profile"]["currency"] == profile["currency"]


def test_docker_dataset_mount_path_and_unknown_province_rejection(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("SMARTROBOR_DATASETS_DIR", "/data/datasets")
    resolved = resolve_dataset_path("datasets/processed/economic_census_clean.csv")
    assert resolved.as_posix().endswith("/data/datasets/processed/economic_census_clean.csv")

    # Unknown province outside Cambodia's 25 official jurisdictions must fail with 422.
    monkeypatch.setenv("SMARTROBOR_DATASETS_DIR", str(tmp_path))
    bad_province = client.post(
        "/api/v7_5/recommend",
        json={"profile": {"province": "Atlantis", "investment_budget": 2000.0}, "top_n": 3},
    )
    assert bad_province.status_code == 422
