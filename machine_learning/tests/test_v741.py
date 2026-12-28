"""Section 9 Scientific Regression Tests for SmartRobor AI V7.4.1 (15 Mandatory Verification Checks)."""

from __future__ import annotations

import ast
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import LeaveOneGroupOut, RepeatedStratifiedKFold, StratifiedKFold
from xgboost import XGBClassifier

from api.main import app
from src.core.paths import resolve_project_root
from src.v7_3 import VERSION as RUNTIME_VERSION
from src.v7_4 import RANDOM_SEED
from src.v7_4.experiments import (
    REPEATED_CV_N_REPEATS,
    REPEATED_CV_N_SPLITS,
    REPEATED_CV_TOTAL_FOLDS,
    compute_full_metrics,
    evaluate_cv,
    evaluate_loco,
    verify_metrics_from_confusion_matrix,
)
from src.v7_4.preprocessing import FEATURE_SETS, FEATURE_TAXONOMY, build_clean_isbs_dataframe, build_preprocessor

ROOT = resolve_project_root()
REP741 = ROOT / "reports/v7_4_1"


def test_01_actual_repeated_cv_fold_count():
    assert REPEATED_CV_N_SPLITS == 5
    assert REPEATED_CV_N_REPEATS == 2
    assert REPEATED_CV_TOTAL_FOLDS == 10
    df_mc = pd.read_csv(REP741 / "corrected_model_comparison.csv")
    df_folds = pd.read_csv(REP741 / "repeated_cv_fold_results.csv")
    assert (df_mc["rskf_5x2_n_folds"] == 10).all()
    assert len(df_folds) == len(df_mc) * 10
    for (fs, m), g in df_folds.groupby(["feature_set", "model_name"]):
        assert len(g) == 10, f"Expected 10 repeated folds for {fs}/{m}"
        assert set(g["repeat"].unique()) == {1, 2}
        assert set(g["fold_in_repeat"].unique()) == {1, 2, 3, 4, 5}


def test_02_correct_repeated_cv_metric_names_no_5x3():
    df_mc = pd.read_csv(REP741 / "corrected_model_comparison.csv")
    cols = set(df_mc.columns)
    for req in (
        "rskf_5x2_n_folds",
        "rskf_5x2_roc_auc_pooled",
        "rskf_5x2_roc_auc_mean_rep",
        "rskf_5x2_roc_auc_std_rep",
        "rskf_5x2_roc_auc_mean_fold",
        "rskf_5x2_roc_auc_std_fold",
        "rskf_5x2_roc_auc_obs_avg",
        "rskf_5x2_time_sec",
    ):
        assert req in cols, f"Missing corrected 5x2 column: {req}"
    assert not any("5x3" in c for c in cols)
    reg_text = (REP741 / "experiment_registry.json").read_text(encoding="utf-8")
    assert "rskf_5x3" not in reg_text
    assert "5x3" not in (ROOT / "src/v7_4/experiments.py").read_text(encoding="utf-8")


def test_03_no_substitution_of_ordinary_cv_for_nested_xgboost():
    df_mc = pd.read_csv(REP741 / "corrected_model_comparison.csv")
    df_folds = pd.read_csv(REP741 / "repeated_cv_fold_results.csv")
    for fs in ("4_analytic_v2_no_city", "6_pre_startup_compatible"):
        row = df_mc[(df_mc["feature_set"] == fs) & (df_mc["model_name"] == "XGBoost_NestedTuned")].iloc[0]
        assert int(row["rskf_5x2_n_folds"]) == 10
        assert float(row["rskf_5x2_time_sec"]) > 0.0
        folds = df_folds[(df_folds["feature_set"] == fs) & (df_folds["model_name"] == "XGBoost_NestedTuned")]
        assert len(folds) == 10
        assert (folds["is_nested"] == True).all()  # noqa: E712
        assert folds["selected_params"].str.contains("max_depth").all()
        # Rep 1 and Rep 2 are distinct random partitions so std across folds > 0
        assert float(row["rskf_5x2_roc_auc_std_fold"]) > 0.0


def test_04_correct_repeated_prediction_aggregation_no_overwrite():
    df = build_clean_isbs_dataframe()
    feats = FEATURE_SETS["6_pre_startup_compatible"]
    rskf = RepeatedStratifiedKFold(n_splits=5, n_repeats=2, random_state=RANDOM_SEED)
    splits = list(rskf.split(df, df["target"]))
    res = evaluate_cv(
        df,
        feats,
        lambda: LogisticRegression(max_iter=500, random_state=RANDOM_SEED),
        splits,
        n_splits=5,
        n_repeats=2,
    )
    rep_oof = res["rep_oof_probs"]
    assert rep_oof.shape == (2, len(df))
    assert not np.any(np.isnan(rep_oof))
    # Repetition 1 and Repetition 2 predictions are stored separately and not identical
    assert not np.allclose(rep_oof[0], rep_oof[1])
    # Mean observation OOF equals exact average across the 2 repetitions
    np.testing.assert_allclose(res["oof_probs"], np.mean(rep_oof, axis=0))
    assert len(res["metrics"]["per_rep_roc_aucs"]) == 2


def test_05_positive_prevalence_calculation():
    df_gv = pd.read_csv(REP741 / "corrected_geographic_validation.csv")
    assert "positive_prevalence" in df_gv.columns
    for _, row in df_gv.iterrows():
        cm = ast.literal_eval(row["confusion_matrix"])
        tn, fp, fn, tp = cm[0][0], cm[0][1], cm[1][0], cm[1][1]
        expected_prev = (tp + fn) / (tn + fp + fn + tp)
        assert abs(float(row["positive_prevalence"]) - expected_prev) <= 0.0005


def test_06_true_positive_rate_equals_recall():
    df_gv = pd.read_csv(REP741 / "corrected_geographic_validation.csv")
    df_mc = pd.read_csv(REP741 / "corrected_model_comparison.csv")
    assert "true_positive_rate" in df_gv.columns and "recall" in df_gv.columns
    for _, row in df_gv.iterrows():
        cm = ast.literal_eval(row["confusion_matrix"])
        fn, tp = cm[1][0], cm[1][1]
        expected_tpr = tp / (tp + fn)
        assert abs(float(row["true_positive_rate"]) - float(row["recall"])) <= 1e-6
        assert abs(float(row["true_positive_rate"]) - expected_tpr) <= 0.0005
    for _, row in df_mc.iterrows():
        assert abs(float(row["skf5_true_positive_rate"]) - float(row["skf5_recall"])) <= 1e-6
        assert abs(float(row["loco_pooled_true_positive_rate"]) - float(row["loco_pooled_recall"])) <= 1e-6


def test_07_specificity_calculation_and_undefined_handling():
    df_gv = pd.read_csv(REP741 / "corrected_geographic_validation.csv")
    for _, row in df_gv.iterrows():
        cm = ast.literal_eval(row["confusion_matrix"])
        tn, fp = cm[0][0], cm[0][1]
        expected_spec = tn / (tn + fp)
        assert abs(float(row["specificity"]) - expected_spec) <= 0.0005
    # Verify undefined specificity (all positive y_true -> TN + FP == 0) returns None cleanly
    m_undef = compute_full_metrics(np.array([1, 1, 1]), np.array([0.8, 0.7, 0.2]))
    assert m_undef["specificity"] is None
    assert m_undef["balanced_accuracy"] is None
    assert m_undef["roc_auc"] is None
    assert m_undef["true_positive_rate"] == pytest.approx(2 / 3, abs=0.001)


def test_08_confusion_matrix_mathematical_consistency():
    df_mv = pd.read_csv(REP741 / "metric_verification.csv")
    assert len(df_mv) >= 160
    assert df_mv["all_verified"].all(), f"Failed verifications: {df_mv[~df_mv['all_verified']]}"


def test_09_correct_training_and_testing_sample_sizes():
    df_gv = pd.read_csv(REP741 / "corrected_geographic_validation.csv")
    df_folds = pd.read_csv(REP741 / "repeated_cv_fold_results.csv")
    assert ((df_gv["train_size"] + df_gv["test_size"]) == 1515).all()
    assert ((df_folds["train_size"] + df_folds["val_size"]) == 1515).all()
    expected_city_n = {"Battambang": 263, "Phnom Penh": 679, "Siem Reap": 331, "Sihanoukville": 242}
    for cname, cnt in expected_city_n.items():
        sub = df_gv[df_gv["held_out_city"] == cname]
        assert (sub["test_size"] == cnt).all()
        assert (sub["train_size"] == 1515 - cnt).all()


def test_10_no_overlap_between_training_and_validation_ids():
    df_folds = pd.read_csv(REP741 / "repeated_cv_fold_results.csv")
    assert (df_folds["id_overlap"] == 0).all()
    df = build_clean_isbs_dataframe()
    ids = df["idstd"].to_numpy()
    rskf = RepeatedStratifiedKFold(n_splits=5, n_repeats=2, random_state=RANDOM_SEED)
    for tr, te in rskf.split(df, df["target"]):
        assert len(set(ids[tr]) & set(ids[te])) == 0


def test_11_no_held_out_city_in_training_partitions():
    df = build_clean_isbs_dataframe()
    cities = df["city"].to_numpy()
    logo = LeaveOneGroupOut()
    seen_held = set()
    for tr, te in logo.split(df, df["target"], cities):
        held = set(cities[te])
        assert len(held) == 1
        held_code = next(iter(held))
        assert held_code not in set(cities[tr])
        seen_held.add(held_code)
    assert seen_held == {1.0, 2.0, 3.0, 4.0}


def test_12_preprocessing_fitted_only_on_training_data():
    df = build_clean_isbs_dataframe()
    feats = FEATURE_SETS["6_pre_startup_compatible"]
    X_tr = df.iloc[:1000][feats].copy()
    X_te = df.iloc[1000:][feats].copy()
    X_te_corrupt = X_te.copy()
    X_te_corrupt["b10"] = 1e7
    pre = build_preprocessor(feats, scale_numeric=True).fit(X_tr)
    num_cols = [c for c in feats if FEATURE_TAXONOMY[c]["type"] == "num"]
    b10_i = num_cols.index("b10")
    assert pre.named_transformers_["num"].named_steps["imputer"].statistics_[b10_i] == pytest.approx(float(X_tr["b10"].median()))
    assert pre.transform(X_te).shape == pre.transform(X_te_corrupt).shape


def test_13_experimental_models_remain_disabled():
    cards = sorted((ROOT / "models/experimental/v7_4").glob("*_card.json"))
    assert len(cards) >= 2
    for cp in cards:
        c = json.loads(cp.read_text(encoding="utf-8"))
        assert c["deployment_status"] == "EXPERIMENTAL_DISABLED"
        assert "5x2" in c["evaluation_methodology"]
        assert "5x3" not in c["evaluation_methodology"]
    with TestClient(app) as client:
        r = client.get("/api/v7_3/diagnostics")
        assert r.status_code == 200
        assert r.json()["profitability_prediction_enabled"] is False


def test_14_research_metric_exports_match_recomputed_xgboost_prestartup():
    df = build_clean_isbs_dataframe()
    feats = FEATURE_SETS["6_pre_startup_compatible"]
    skf = list(StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_SEED).split(df, df["target"]))
    factory = lambda: XGBClassifier(n_estimators=80, max_depth=4, learning_rate=0.08, eval_metric="logloss", random_state=RANDOM_SEED, verbosity=0, n_jobs=2)
    r_skf = evaluate_cv(df, feats, factory, skf, n_splits=5, n_repeats=1)
    r_loco = evaluate_loco(df, feats, factory)

    df_mc = pd.read_csv(REP741 / "corrected_model_comparison.csv")
    row = df_mc[(df_mc["feature_set"] == "6_pre_startup_compatible") & (df_mc["model_name"] == "XGBoost_Default")].iloc[0]
    assert abs(float(row["skf5_roc_auc"]) - float(r_skf["metrics"]["roc_auc"])) <= 0.0002
    assert abs(float(row["loco_pooled_roc_auc"]) - float(r_loco["summary"]["pooled_metrics"]["roc_auc"])) <= 0.0002
    assert abs(float(row["loco_mean_city_roc_auc"]) - float(r_loco["summary"]["mean_city_roc_auc"])) <= 0.0002


def test_15_existing_application_runtime_remains_unchanged_v731():
    assert RUNTIME_VERSION == "7.3.1"
    assert app.version in ("7.3.1", "7.5.0", "7.5.1", "7.6.0", "7.6.1", "7.6.2", "7.7.0", "7.7.1", "7.7.2")
    oa = app.openapi()
    assert len(oa["paths"]) >= 206
    with TestClient(app) as client:
        r_rec = client.post(
            "/api/v7_3/recommend",
            json={"profile": {"investment_budget": 5000, "emergency_reserve": 1000, "currency": "USD", "province": "Battambang"}, "top_n": 3},
        )
        assert r_rec.status_code == 200
        assert len(r_rec.json()["recommendations"]) == 3
