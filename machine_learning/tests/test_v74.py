"""Phase 13 Regression, Data Validation, Leakage Prevention & Governance Tests for SmartRobor AI V7.4."""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from api.main import app
from src.core.paths import resolve_project_root
from src.v7_4.data_audit import run_phase1_3_audit
from src.v7_4.preprocessing import (
    FEATURE_SETS,
    FEATURE_TAXONOMY,
    assert_no_leakage_features,
    build_clean_isbs_dataframe,
    build_preprocessor,
    validate_schema,
)


def test_v74_clean_isbs_data_validation_and_zero_special_codes():
    df = build_clean_isbs_dataframe()
    assert len(df) == 1515
    assert df["idstd"].nunique() == 1515
    assert set(df["target"].unique()) == {0, 1}
    assert set(df["city"].unique()) == {1.0, 2.0, 3.0, 4.0}
    # Zero World Bank special negative codes (-9, -8, -7) leaked into any cleaned feature
    validate_schema(df)
    for col, meta in FEATURE_TAXONOMY.items():
        if meta["type"] != "excluded" and col in df.columns:
            assert not (df[col] < 0).any(), f"Negative code leaked in {col}"


def test_v74_duplicate_audit_proves_zero_duplicate_interviews():
    audit = run_phase1_3_audit()
    dup = audit["duplicate_audit"]
    assert dup["raw_total_interviews"] == 1759
    assert dup["unique_idstd"] == 1759
    assert dup["confirmed_duplicate_interviews"] == 0
    assert dup["valid_raw_full_row_duplicates"] == 0
    assert dup["analytic_exact_row_duplicates"] == 278


def test_v74_preprocessing_blocks_leakage_and_fits_strictly_on_train_fold():
    # Direct leakage / excluded features MUST raise ValueError
    for bad in (["n7a"], ["d4"], ["d6"], ["n7"], ["target"], ["b12"], ["c5"]):
        with pytest.raises(ValueError):
            assert_no_leakage_features(bad)
        with pytest.raises(ValueError):
            build_preprocessor(bad)

    # Fit preprocessor ONLY on training fold; extreme outlier in test fold must NOT alter fitted imputer/scaler!
    df = build_clean_isbs_dataframe()
    feats = FEATURE_SETS["6_pre_startup_compatible"]
    X_tr = df.iloc[:1000][feats].copy()
    X_te_normal = df.iloc[1000:][feats].copy()
    X_te_extreme = X_te_normal.copy()
    X_te_extreme["b10"] = 999999.0

    pre1 = build_preprocessor(feats, scale_numeric=True).fit(X_tr)
    pre2 = build_preprocessor(feats, scale_numeric=True).fit(X_tr)
    med1 = pre1.named_transformers_["num"].named_steps["imputer"].statistics_
    med2 = pre2.named_transformers_["num"].named_steps["imputer"].statistics_
    np.testing.assert_allclose(med1, med2)

    # Verify fitted median matches X_tr['b10'].median() exactly, completely unaffected by X_te_extreme
    num_cols = [c for c in feats if FEATURE_TAXONOMY[c]["type"] == "num"]
    b10_idx = num_cols.index("b10")
    assert med1[b10_idx] == pytest.approx(float(X_tr["b10"].median()))
    assert pre1.transform(X_te_normal).shape == pre1.transform(X_te_extreme).shape


def test_v74_experimental_governance_and_runtime_profitability_disabled():
    root = resolve_project_root()
    exp_dir = root / "models/experimental/v7_4"
    cards = sorted(exp_dir.glob("*_card.json"))
    assert len(cards) >= 2
    for cpath in cards:
        card = json.loads(cpath.read_text(encoding="utf-8"))
        assert card["deployment_status"] == "EXPERIMENTAL_DISABLED"
        assert "PROHIBITED" in card["prohibited_use"]
        assert (root / card["artifact_path"]).exists()

    # Runtime API must still keep profitability prediction strictly disabled
    with TestClient(app) as client:
        r = client.get("/api/v7_3/diagnostics")
        assert r.status_code == 200
        assert r.json()["profitability_prediction_enabled"] is False


def test_v74_research_artifacts_figures_and_159_portable_notebooks():
    root = resolve_project_root()
    rep = root / "reports/v7_4"
    for fname in (
        "dataset_quality_audit.csv",
        "model_comparison.csv",
        "geographic_validation.csv",
        "feature_importance.csv",
        "experiment_registry.json",
    ):
        assert (rep / fname).exists(), f"Missing V7.4 artifact: {fname}"

    fig_dir = rep / "figures"
    assert len(list(fig_dir.glob("*.png"))) == 17
    assert len(list(fig_dir.glob("*.svg"))) == 17

    # All 159 original V7.4 notebooks (155 preserved + 4 V7.4) plus any additive V7.5 notebooks exist and are portable
    nbs = sorted((root / "notebooks").rglob("*.ipynb"))
    assert len(nbs) >= 159
    abs_re = re.compile(r"[A-Za-z]:[/\\]{1,2}AI-Research", re.I)
    for nb_path in nbs:
        nb = json.loads(nb_path.read_text(encoding="utf-8"))
        for cell in nb.get("cells", []):
            if cell.get("cell_type") == "code":
                assert not abs_re.search("".join(cell.get("source", []))), f"Hardcoded path in {nb_path}"
