"""Phases 2, 5, 6, 7, 8 & 12: Leakage-Free 8-Algorithm ML Experiments, Sensitivity Studies,
Feature Ablations, Geographic LOCO Generalization, Calibration, SHAP/Permutation Importance,
Independent Mathematical Metric Verification & Experimental Model Governance (V7.4.1 Corrected).

V7.4.1 Scientific Corrections:
1. Repeated CV explicitly uses 5 folds x 2 repetitions (10 validation folds total): `rskf_5x2_*`.
2. Genuine 5x2 Repeated Nested Cross-Validation executed for `XGBoost_NestedTuned` (never substituting
   ordinary 5-fold CV results), recording all 10 outer-fold metrics, selected hyperparameters, and timing.
3. Repeated CV stores per-repetition out-of-fold predictions separately (never overwriting earlier
   repetitions) and reports fold-level, repetition-level (mean/std), and pooled metrics distinctly.
4. `positive_prevalence` (`np.mean(y_true)`) separated cleanly from `true_positive_rate`
   (`TP / (TP + FN) == recall`), with independent confusion-matrix verification (`metric_verification.csv`).
5. Preserves original `reports/v7_4/` untouched and writes corrected outputs to `reports/v7_4_1/`.
"""

from __future__ import annotations

import csv
import json
import math
import time
import warnings
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import joblib
import numpy as np
import pandas as pd
import shap
from catboost import CatBoostClassifier
from lightgbm import LGBMClassifier
from sklearn.calibration import CalibratedClassifierCV, calibration_curve
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    log_loss,
    matthews_corrcoef,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import (
    GroupKFold,
    LeaveOneGroupOut,
    RepeatedStratifiedKFold,
    StratifiedKFold,
)
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

from src.core.paths import resolve_project_root
from src.v7_4 import RANDOM_SEED, RESEARCH_VERSION
from src.v7_4.data_audit import CITY_CODE_MAP, run_phase1_3_audit
from src.v7_4.preprocessing import (
    DATASET_VERSION,
    FEATURE_SETS,
    FEATURE_TAXONOMY,
    build_clean_isbs_dataframe,
    build_preprocessor,
)

warnings.filterwarnings("ignore")

REPEATED_CV_N_SPLITS = 5
REPEATED_CV_N_REPEATS = 2
REPEATED_CV_TOTAL_FOLDS = REPEATED_CV_N_SPLITS * REPEATED_CV_N_REPEATS


# ---------------------------------------------------------------------------
# Phase 8 & V7.4.1 Corrected Metrics + Independent Mathematical Verification
# ---------------------------------------------------------------------------
def expected_calibration_error(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    """Compute Expected Calibration Error (ECE) over uniform probability bins."""
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    if n == 0:
        return float("nan")
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        mask = (y_prob >= lo) & (y_prob <= hi if i == n_bins - 1 else y_prob < hi)
        if not np.any(mask):
            continue
        acc = float(np.mean(y_true[mask]))
        conf = float(np.mean(y_prob[mask]))
        ece += (np.sum(mask) / n) * abs(acc - conf)
    return round(float(ece), 4)


def bootstrap_roc_auc_ci(
    y_true: np.ndarray, y_prob: np.ndarray, n_boot: int = 200, seed: int = RANDOM_SEED
) -> list[float]:
    rng = np.random.default_rng(seed)
    n = len(y_true)
    aucs: list[float] = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, size=n)
        if len(np.unique(y_true[idx])) < 2:
            continue
        aucs.append(float(roc_auc_score(y_true[idx], y_prob[idx])))
    if not aucs:
        return [float("nan"), float("nan")]
    return [round(float(np.percentile(aucs, 2.5)), 4), round(float(np.percentile(aucs, 97.5)), 4)]


def compute_full_metrics(
    y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5, *, compute_ci: bool = True
) -> dict[str, Any]:
    """Compute full classification and probability reliability metrics with unambiguous naming.

    - `positive_prevalence`: observed positive proportion (TP + FN) / N = mean(y_true).
    - `true_positive_rate`: TP / (TP + FN) == recall (None when TP + FN == 0).
    - `specificity`: TN / (TN + FP) (None when TN + FP == 0).
    """
    y_true = np.asarray(y_true, dtype=int)
    y_prob = np.clip(np.asarray(y_prob, dtype=float), 1e-6, 1.0 - 1e-6)
    y_pred = (y_prob >= threshold).astype(int)
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = (int(cm[0, 0]), int(cm[0, 1]), int(cm[1, 0]), int(cm[1, 1]))
    n = tn + fp + fn + tp

    pos_prevalence = round((tp + fn) / n, 4) if n > 0 else None
    tpr = round(tp / (tp + fn), 4) if (tp + fn) > 0 else None
    spec = round(tn / (tn + fp), 4) if (tn + fp) > 0 else None
    prec = round(tp / (tp + fp), 4) if (tp + fp) > 0 else None
    rec = tpr
    f1_val = round(2 * tp / (2 * tp + fp + fn), 4) if (2 * tp + fp + fn) > 0 else None
    acc = round((tp + tn) / n, 4) if n > 0 else None
    bal_acc = round((tpr + spec) / 2.0, 4) if (tpr is not None and spec is not None) else None
    has_two = len(np.unique(y_true)) == 2

    return {
        "n": int(n),
        "positive_prevalence": pos_prevalence,
        "accuracy": acc,
        "balanced_accuracy": bal_acc,
        "precision": prec,
        "recall": rec,
        "true_positive_rate": tpr,
        "specificity": spec,
        "f1": f1_val,
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4) if n > 0 else None,
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4) if has_two else None,
        "roc_auc_95ci": bootstrap_roc_auc_ci(y_true, y_prob) if (has_two and compute_ci) else None,
        "average_precision": round(float(average_precision_score(y_true, y_prob)), 4) if has_two else None,
        "mcc": round(float(matthews_corrcoef(y_true, y_pred)), 4) if has_two else None,
        "brier_score": round(float(brier_score_loss(y_true, y_prob)), 4) if n > 0 else None,
        "log_loss": round(float(log_loss(y_true, y_prob, labels=[0, 1])), 4) if n > 0 else None,
        "ece": expected_calibration_error(y_true, y_prob) if n > 0 else None,
        "confusion_matrix": [[tn, fp], [fn, tp]],
    }


def verify_metrics_from_confusion_matrix(
    *,
    scope: str,
    feature_set: str,
    model_name: str,
    cm: list[list[int]],
    reported: dict[str, Any],
    tol: float = 0.0005,
) -> dict[str, Any]:
    """Independently recompute every thresholded metric purely from [[TN, FP], [FN, TP]]."""
    tn, fp = int(cm[0][0]), int(cm[0][1])
    fn, tp = int(cm[1][0]), int(cm[1][1])
    n = tn + fp + fn + tp

    exp_prev = (tp + fn) / n if n > 0 else None
    exp_acc = (tp + tn) / n if n > 0 else None
    exp_tpr = tp / (tp + fn) if (tp + fn) > 0 else None
    exp_spec = tn / (tn + fp) if (tn + fp) > 0 else None
    exp_bal = (exp_tpr + exp_spec) / 2.0 if (exp_tpr is not None and exp_spec is not None) else None
    exp_prec = tp / (tp + fp) if (tp + fp) > 0 else None
    exp_f1 = (2 * tp) / (2 * tp + fp + fn) if (2 * tp + fp + fn) > 0 else None
    # Negative class F1 for Macro F1
    f1_neg = (2 * tn) / (2 * tn + fp + fn) if (2 * tn + fp + fn) > 0 else 0.0
    f1_pos = exp_f1 if exp_f1 is not None else 0.0
    exp_macro_f1 = (f1_neg + f1_pos) / 2.0
    denom_mcc = math.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    exp_mcc = ((tp * tn) - (fp * fn)) / denom_mcc if denom_mcc > 0 else 0.0

    def _close(a: Any, b: Any) -> bool:
        if a is None and b is None:
            return True
        if a is None or b is None:
            return False
        if isinstance(a, float) and math.isnan(a):
            return isinstance(b, float) and math.isnan(b)
        return abs(float(a) - float(b)) <= tol

    checks = {
        "n_ok": int(reported.get("n", n)) == n,
        "prevalence_ok": _close(reported.get("positive_prevalence"), exp_prev),
        "accuracy_ok": _close(reported.get("accuracy"), exp_acc),
        "tpr_equals_recall_ok": _close(reported.get("true_positive_rate"), reported.get("recall")) and _close(reported.get("true_positive_rate"), exp_tpr),
        "specificity_ok": _close(reported.get("specificity"), exp_spec),
        "balanced_acc_ok": _close(reported.get("balanced_accuracy"), exp_bal),
        "precision_ok": _close(reported.get("precision"), exp_prec),
        "f1_ok": _close(reported.get("f1"), exp_f1),
        "macro_f1_ok": _close(reported.get("macro_f1"), exp_macro_f1),
        "mcc_ok": _close(reported.get("mcc"), exp_mcc),
    }
    return {
        "scope": scope,
        "feature_set": feature_set,
        "model_name": model_name,
        "n": n,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "tp": tp,
        "expected_prevalence": round(exp_prev, 4) if exp_prev is not None else None,
        "reported_prevalence": reported.get("positive_prevalence"),
        "expected_tpr": round(exp_tpr, 4) if exp_tpr is not None else None,
        "reported_tpr": reported.get("true_positive_rate"),
        "reported_recall": reported.get("recall"),
        "expected_specificity": round(exp_spec, 4) if exp_spec is not None else None,
        "reported_specificity": reported.get("specificity"),
        "expected_accuracy": round(exp_acc, 4) if exp_acc is not None else None,
        "reported_accuracy": reported.get("accuracy"),
        "expected_balanced_acc": round(exp_bal, 4) if exp_bal is not None else None,
        "reported_balanced_acc": reported.get("balanced_accuracy"),
        "expected_f1": round(exp_f1, 4) if exp_f1 is not None else None,
        "reported_f1": reported.get("f1"),
        "expected_mcc": round(exp_mcc, 4),
        "reported_mcc": reported.get("mcc"),
        "all_verified": all(checks.values()),
        "failed_checks": ",".join(k for k, v in checks.items() if not v),
    }


# ---------------------------------------------------------------------------
# Phase 6: 8 Algorithms + Variants
# ---------------------------------------------------------------------------
def get_model_factories() -> dict[str, tuple[str, dict[str, Any], Callable[[], Any]]]:
    """Return all 8 required algorithms + regularized / class-weighted / calibrated variants."""
    return {
        "DummyClassifier": (
            "baseline",
            {"strategy": "most_frequent"},
            lambda: DummyClassifier(strategy="most_frequent"),
        ),
        "LogisticRegression_Default": (
            "default",
            {"max_iter": 500, "random_state": RANDOM_SEED},
            lambda: LogisticRegression(max_iter=500, random_state=RANDOM_SEED),
        ),
        "LogisticRegression_Regularized": (
            "regularized",
            {"C": 0.1, "max_iter": 500, "random_state": RANDOM_SEED},
            lambda: LogisticRegression(C=0.1, max_iter=500, random_state=RANDOM_SEED),
        ),
        "LogisticRegression_ClassWeighted": (
            "class_weighted",
            {"class_weight": "balanced", "max_iter": 500, "random_state": RANDOM_SEED},
            lambda: LogisticRegression(class_weight="balanced", max_iter=500, random_state=RANDOM_SEED),
        ),
        "DecisionTree": (
            "default",
            {"max_depth": 5, "min_samples_leaf": 10, "random_state": RANDOM_SEED},
            lambda: DecisionTreeClassifier(max_depth=5, min_samples_leaf=10, random_state=RANDOM_SEED),
        ),
        "RandomForest_Default": (
            "default",
            {"n_estimators": 80, "max_depth": 8, "min_samples_leaf": 5, "random_state": RANDOM_SEED},
            lambda: RandomForestClassifier(n_estimators=80, max_depth=8, min_samples_leaf=5, random_state=RANDOM_SEED, n_jobs=1),
        ),
        "RandomForest_ClassWeighted": (
            "class_weighted",
            {"n_estimators": 80, "max_depth": 6, "min_samples_leaf": 8, "class_weight": "balanced", "random_state": RANDOM_SEED},
            lambda: RandomForestClassifier(n_estimators=80, max_depth=6, min_samples_leaf=8, class_weight="balanced", random_state=RANDOM_SEED, n_jobs=1),
        ),
        "ExtraTrees": (
            "default",
            {"n_estimators": 80, "max_depth": 8, "min_samples_leaf": 5, "random_state": RANDOM_SEED},
            lambda: ExtraTreesClassifier(n_estimators=80, max_depth=8, min_samples_leaf=5, random_state=RANDOM_SEED, n_jobs=1),
        ),
        "XGBoost_Default": (
            "default",
            {"n_estimators": 80, "max_depth": 4, "learning_rate": 0.08, "random_state": RANDOM_SEED},
            lambda: XGBClassifier(n_estimators=80, max_depth=4, learning_rate=0.08, eval_metric="logloss", random_state=RANDOM_SEED, verbosity=0, n_jobs=2),
        ),
        "XGBoost_Regularized": (
            "regularized",
            {"n_estimators": 60, "max_depth": 3, "learning_rate": 0.05, "reg_lambda": 5.0, "min_child_weight": 10, "subsample": 0.8, "colsample_bytree": 0.8, "random_state": RANDOM_SEED},
            lambda: XGBClassifier(n_estimators=60, max_depth=3, learning_rate=0.05, reg_lambda=5.0, min_child_weight=10, subsample=0.8, colsample_bytree=0.8, eval_metric="logloss", random_state=RANDOM_SEED, verbosity=0, n_jobs=2),
        ),
        "XGBoost_Calibrated": (
            "calibrated",
            {"base": "XGBoost_Regularized", "method": "sigmoid", "cv": 3},
            lambda: CalibratedClassifierCV(
                XGBClassifier(n_estimators=60, max_depth=3, learning_rate=0.05, reg_lambda=5.0, min_child_weight=10, eval_metric="logloss", random_state=RANDOM_SEED, verbosity=0, n_jobs=2),
                method="sigmoid",
                cv=3,
            ),
        ),
        "LightGBM": (
            "default",
            {"n_estimators": 80, "max_depth": 4, "learning_rate": 0.08, "min_child_samples": 15, "random_state": RANDOM_SEED},
            lambda: LGBMClassifier(n_estimators=80, max_depth=4, learning_rate=0.08, min_child_samples=15, random_state=RANDOM_SEED, verbose=-1, n_jobs=2),
        ),
        "CatBoost": (
            "default",
            {"iterations": 80, "depth": 4, "learning_rate": 0.08, "random_seed": RANDOM_SEED},
            lambda: CatBoostClassifier(iterations=80, depth=4, learning_rate=0.08, random_seed=RANDOM_SEED, thread_count=2, allow_writing_files=False, verbose=0),
        ),
    }


def _make_pipeline(features: list[str], clf: Any) -> Pipeline:
    return Pipeline([("pre", build_preprocessor(features, scale_numeric=True)), ("clf", clf)])


def _nested_tune_xgboost(
    X_tr: pd.DataFrame,
    y_tr: np.ndarray,
    features: list[str],
    inner_groups: np.ndarray | None = None,
    inner_seed: int = RANDOM_SEED,
) -> tuple[Pipeline, dict[str, Any]]:
    """Controlled nested hyperparameter tuning strictly inside training partition (never touching validation)."""
    candidates = [
        {"max_depth": 2, "reg_lambda": 5.0, "min_child_weight": 15, "learning_rate": 0.05, "n_estimators": 60},
        {"max_depth": 3, "reg_lambda": 3.0, "min_child_weight": 10, "learning_rate": 0.06, "n_estimators": 80},
        {"max_depth": 4, "reg_lambda": 1.0, "min_child_weight": 5, "learning_rate": 0.08, "n_estimators": 80},
    ]
    best_auc = -1.0
    best_params = candidates[0]
    if inner_groups is not None and len(np.unique(inner_groups)) >= 3:
        splitter = list(GroupKFold(n_splits=min(3, len(np.unique(inner_groups)))).split(X_tr, y_tr, inner_groups))
    else:
        splitter = list(StratifiedKFold(n_splits=3, shuffle=True, random_state=inner_seed).split(X_tr, y_tr))

    for params in candidates:
        oof = np.zeros(len(y_tr))
        for itr, iva in splitter:
            p = _make_pipeline(features, XGBClassifier(**params, eval_metric="logloss", random_state=RANDOM_SEED, verbosity=0, n_jobs=2))
            p.fit(X_tr.iloc[itr], y_tr[itr])
            oof[iva] = p.predict_proba(X_tr.iloc[iva])[:, 1]
        auc = float(roc_auc_score(y_tr, oof)) if len(np.unique(y_tr)) == 2 else 0.5
        if auc > best_auc:
            best_auc = auc
            best_params = params

    final_pipe = _make_pipeline(features, XGBClassifier(**best_params, eval_metric="logloss", random_state=RANDOM_SEED, verbosity=0, n_jobs=2))
    final_pipe.fit(X_tr, y_tr)
    return final_pipe, best_params


def evaluate_cv(
    df: pd.DataFrame,
    features: list[str],
    clf_factory: Callable[[], Any],
    splits: list[tuple[np.ndarray, np.ndarray]],
    *,
    n_splits: int = 5,
    n_repeats: int = 1,
    nested_xgb: bool = False,
    inner_group_col: str | None = None,
) -> dict[str, Any]:
    """Run leakage-free CV across explicit splits with exact per-fold & per-repetition aggregation.

    For repeated CV (`n_repeats > 1`):
    - Each repetition stores its own independent out-of-fold prediction vector `rep_oof_probs[rep]`
      so observations appearing across repetitions NEVER silently overwrite earlier predictions.
    - Reports fold-level (mean/std across all `n_splits * n_repeats` folds), repetition-level
      (mean/std across `n_repeats` full-dataset repetitions), AND pooled across all validation folds.
    """
    X = df[features]
    y = df["target"].to_numpy(dtype=int)
    ids = df["idstd"].to_numpy() if "idstd" in df.columns else np.arange(len(df))
    assert len(splits) == n_splits * n_repeats, f"Expected {n_splits * n_repeats} splits, got {len(splits)}"

    t0 = time.perf_counter()
    all_y_true: list[np.ndarray] = []
    all_y_prob: list[np.ndarray] = []
    fold_records: list[dict[str, Any]] = []
    fold_train_aucs: list[float] = []
    fold_val_aucs: list[float] = []

    rep_oof_probs = np.full((n_repeats, len(y)), np.nan, dtype=float)
    chosen_params_list: list[dict[str, Any]] = []

    for fold_idx, (tr, te) in enumerate(splits):
        rep_idx = fold_idx // n_splits
        fold_in_rep = (fold_idx % n_splits) + 1
        # Enforce strict train/validation disjointness by interview ID
        id_overlap = int(len(set(ids[tr]) & set(ids[te])))
        assert id_overlap == 0, f"Train/val ID overlap detected on fold {fold_idx}: {id_overlap}"

        f_t0 = time.perf_counter()
        if nested_xgb:
            ig = df[inner_group_col].to_numpy()[tr] if inner_group_col else None
            pipe, bp = _nested_tune_xgboost(X.iloc[tr], y[tr], features, inner_groups=ig, inner_seed=RANDOM_SEED + fold_idx)
            chosen_params_list.append(bp)
        else:
            pipe = _make_pipeline(features, clf_factory())
            pipe.fit(X.iloc[tr], y[tr])
            bp = None
        f_elapsed = round(time.perf_counter() - f_t0, 3)

        p_tr = pipe.predict_proba(X.iloc[tr])[:, 1]
        p_te = pipe.predict_proba(X.iloc[te])[:, 1]

        # Ensure this observation has not already been predicted in this repetition
        assert np.all(np.isnan(rep_oof_probs[rep_idx, te])), "Duplicate observation inside same repetition!"
        rep_oof_probs[rep_idx, te] = p_te

        tr_auc = float(roc_auc_score(y[tr], p_tr)) if len(np.unique(y[tr])) == 2 else float("nan")
        fm = compute_full_metrics(y[te], p_te, compute_ci=False)
        if not math.isnan(tr_auc):
            fold_train_aucs.append(tr_auc)
        if fm["roc_auc"] is not None:
            fold_val_aucs.append(float(fm["roc_auc"]))

        fold_records.append({
            "outer_fold_index": fold_idx + 1,
            "repeat": rep_idx + 1,
            "fold_in_repeat": fold_in_rep,
            "train_size": int(len(tr)),
            "val_size": int(len(te)),
            "id_overlap": id_overlap,
            "train_roc_auc": round(tr_auc, 4) if not math.isnan(tr_auc) else None,
            "positive_prevalence": fm["positive_prevalence"],
            "accuracy": fm["accuracy"],
            "balanced_accuracy": fm["balanced_accuracy"],
            "precision": fm["precision"],
            "recall": fm["recall"],
            "true_positive_rate": fm["true_positive_rate"],
            "specificity": fm["specificity"],
            "f1": fm["f1"],
            "macro_f1": fm["macro_f1"],
            "roc_auc": fm["roc_auc"],
            "average_precision": fm["average_precision"],
            "mcc": fm["mcc"],
            "brier_score": fm["brier_score"],
            "log_loss": fm["log_loss"],
            "ece": fm["ece"],
            "confusion_matrix": str(fm["confusion_matrix"]),
            "selected_params": json.dumps(bp) if bp is not None else "",
            "fold_time_sec": f_elapsed,
        })
        all_y_true.append(y[te])
        all_y_prob.append(p_te)

    elapsed = round(time.perf_counter() - t0, 3)
    # Verify every observation received exactly 1 prediction per repetition (no missing, no overwrite)
    assert not np.any(np.isnan(rep_oof_probs)), "Some observations missing from repetition OOF array!"

    # Repetition-level metrics (computed independently on each full repetition)
    rep_aucs: list[float] = []
    rep_briers: list[float] = []
    rep_f1s: list[float] = []
    for r_i in range(n_repeats):
        rm = compute_full_metrics(y, rep_oof_probs[r_i], compute_ci=False)
        if rm["roc_auc"] is not None:
            rep_aucs.append(float(rm["roc_auc"]))
        if rm["brier_score"] is not None:
            rep_briers.append(float(rm["brier_score"]))
        if rm["f1"] is not None:
            rep_f1s.append(float(rm["f1"]))

    # Mean per-observation probability across repetitions (no overwrite)
    mean_obs_oof = np.mean(rep_oof_probs, axis=0)
    # Pooled across all validation fold outputs
    y_cat = np.concatenate(all_y_true)
    p_cat = np.concatenate(all_y_prob)
    metrics = compute_full_metrics(y_cat, p_cat)

    mean_tr_auc = round(float(np.mean(fold_train_aucs)), 4) if fold_train_aucs else None
    mean_va_auc = round(float(np.mean(fold_val_aucs)), 4) if fold_val_aucs else None
    std_va_auc = round(float(np.std(fold_val_aucs, ddof=1)), 4) if len(fold_val_aucs) > 1 else 0.0
    mean_rep_auc = round(float(np.mean(rep_aucs)), 4) if rep_aucs else None
    std_rep_auc = round(float(np.std(rep_aucs, ddof=1)), 4) if len(rep_aucs) > 1 else 0.0
    obs_agg_auc = round(float(roc_auc_score(y, mean_obs_oof)), 4) if len(np.unique(y)) == 2 else None

    metrics["n_splits"] = n_splits
    metrics["n_repeats"] = n_repeats
    metrics["total_folds"] = len(splits)
    metrics["train_roc_auc"] = mean_tr_auc
    metrics["mean_fold_roc_auc"] = mean_va_auc
    metrics["std_fold_roc_auc"] = std_va_auc
    metrics["mean_rep_roc_auc"] = mean_rep_auc
    metrics["std_rep_roc_auc"] = std_rep_auc
    metrics["per_rep_roc_aucs"] = [round(a, 4) for a in rep_aucs]
    metrics["obs_averaged_oof_roc_auc"] = obs_agg_auc
    metrics["train_val_gap"] = round(mean_tr_auc - metrics["roc_auc"], 4) if (mean_tr_auc is not None and metrics["roc_auc"] is not None) else None
    metrics["training_time_sec"] = elapsed
    metrics["avg_train_size"] = int(round(np.mean([len(tr) for tr, _ in splits])))
    metrics["avg_val_size"] = int(round(np.mean([len(te) for _, te in splits])))
    if chosen_params_list:
        metrics["nested_selected_params"] = chosen_params_list

    return {
        "metrics": metrics,
        "oof_probs": mean_obs_oof,
        "rep_oof_probs": rep_oof_probs,
        "fold_records": fold_records,
    }


def evaluate_loco(
    df: pd.DataFrame,
    features: list[str],
    clf_factory: Callable[[], Any],
    *,
    nested_xgb: bool = False,
) -> dict[str, Any]:
    """Leave-One-City-Out validation across all 4 cities (Battambang, Phnom Penh, Siem Reap, Sihanoukville)."""
    X = df[features]
    y = df["target"].to_numpy(dtype=int)
    cities = df["city"].to_numpy(dtype=int)
    ids = df["idstd"].to_numpy() if "idstd" in df.columns else np.arange(len(df))
    logo = LeaveOneGroupOut()

    t0 = time.perf_counter()
    oof_probs = np.full(len(y), np.nan, dtype=float)
    per_city: dict[str, dict[str, Any]] = {}
    train_aucs: list[float] = []

    for tr, te in logo.split(X, y, cities):
        held_code = int(cities[te[0]])
        held_name = CITY_CODE_MAP[held_code]
        assert held_code not in set(cities[tr]), f"Held-out city {held_name} leaked into training!"
        assert len(set(ids[tr]) & set(ids[te])) == 0, "ID overlap in LOCO split!"

        if nested_xgb:
            pipe, bp = _nested_tune_xgboost(X.iloc[tr], y[tr], features, inner_groups=cities[tr])
        else:
            pipe = _make_pipeline(features, clf_factory())
            pipe.fit(X.iloc[tr], y[tr])
            bp = None

        p_tr = pipe.predict_proba(X.iloc[tr])[:, 1]
        p_te = pipe.predict_proba(X.iloc[te])[:, 1]
        oof_probs[te] = p_te
        train_aucs.append(float(roc_auc_score(y[tr], p_tr)))
        cm_city = compute_full_metrics(y[te], p_te)
        cm_city["train_size"] = int(len(tr))
        cm_city["test_size"] = int(len(te))
        cm_city["train_positive_prevalence"] = round(float(np.mean(y[tr])), 4)
        cm_city["mean_pred_prob"] = round(float(np.mean(p_te)), 4)
        if bp is not None:
            cm_city["nested_selected_params"] = bp
        per_city[held_name] = cm_city

    assert not np.any(np.isnan(oof_probs))
    elapsed = round(time.perf_counter() - t0, 3)
    pooled = compute_full_metrics(y, oof_probs)
    city_aucs = [v["roc_auc"] for v in per_city.values() if v["roc_auc"] is not None]
    city_f1s = [v["f1"] for v in per_city.values() if v["f1"] is not None]
    city_accs = [v["accuracy"] for v in per_city.values() if v["accuracy"] is not None]
    worst_city_name = min(per_city, key=lambda k: per_city[k]["roc_auc"])

    summary = {
        "pooled_metrics": pooled,
        "mean_city_roc_auc": round(float(np.mean(city_aucs)), 4),
        "std_city_roc_auc": round(float(np.std(city_aucs, ddof=1)), 4),
        "mean_city_accuracy": round(float(np.mean(city_accs)), 4),
        "mean_city_f1": round(float(np.mean(city_f1s)), 4),
        "worst_city": worst_city_name,
        "worst_city_roc_auc": per_city[worst_city_name]["roc_auc"],
        "mean_train_roc_auc": round(float(np.mean(train_aucs)), 4),
        "train_val_gap_pooled": round(float(np.mean(train_aucs)) - pooled["roc_auc"], 4),
        "training_time_sec": elapsed,
        "per_city": per_city,
    }
    return {"summary": summary, "oof_probs": oof_probs}


def compute_feature_importance_and_shap(
    df: pd.DataFrame,
    features: list[str],
    feature_set_name: str,
) -> list[dict[str, Any]]:
    """Compute held-out Permutation Importance (5-fold) + TreeSHAP (XGBoost) without leakage."""
    X = df[features]
    y = df["target"].to_numpy(dtype=int)
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_SEED)

    perm_accum = {f: [] for f in features}
    shap_accum = {f: [] for f in features}

    for tr, te in skf.split(X, y):
        pipe = _make_pipeline(
            features,
            XGBClassifier(n_estimators=80, max_depth=4, learning_rate=0.08, eval_metric="logloss", random_state=RANDOM_SEED, verbosity=0, n_jobs=2),
        )
        pipe.fit(X.iloc[tr], y[tr])

        pi = permutation_importance(
            pipe, X.iloc[te], y[te], scoring="roc_auc", n_repeats=5, random_state=RANDOM_SEED, n_jobs=1
        )
        for idx, fname in enumerate(features):
            perm_accum[fname].append(float(pi.importances_mean[idx]))

        pre = pipe.named_steps["pre"]
        clf = pipe.named_steps["clf"]
        X_te_t = pre.transform(X.iloc[te])
        out_names = pre.get_feature_names_out()
        explainer = shap.TreeExplainer(clf)
        sv = explainer.shap_values(X_te_t)
        if isinstance(sv, list):
            sv = sv[1]
        abs_mean = np.mean(np.abs(sv), axis=0)
        for fname in features:
            matched = [abs_mean[j] for j, nm in enumerate(out_names) if nm == f"num__{fname}" or nm.startswith(f"cat__{fname}_")]
            shap_accum[fname].append(float(np.sum(matched)))

    rows = []
    for fname in features:
        rows.append({
            "feature_set": feature_set_name,
            "feature": fname,
            "taxonomy_group": FEATURE_TAXONOMY[fname]["group"],
            "pre_startup_safe": FEATURE_TAXONOMY[fname]["pre_startup_safe"],
            "label": FEATURE_TAXONOMY[fname]["label"],
            "perm_importance_roc_auc_mean": round(float(np.mean(perm_accum[fname])), 5),
            "perm_importance_roc_auc_std": round(float(np.std(perm_accum[fname])), 5),
            "shap_mean_abs": round(float(np.mean(shap_accum[fname])), 5),
            "shap_std": round(float(np.std(shap_accum[fname])), 5),
        })
    rows.sort(key=lambda r: -r["shap_mean_abs"])
    return rows


def run_all_v741_experiments(root: Path | None = None, save_artifacts: bool = True) -> dict[str, Any]:
    """Execute the corrected V7.4.1 ML research suite and write all outputs to reports/v7_4_1/
    (preserving original reports/v7_4/ untouched as a recoverable baseline).
    """
    base = resolve_project_root(root)
    rep_dir = base / "reports/v7_4_1"
    exp_model_dir = base / "models/experimental/v7_4"
    rep_dir.mkdir(parents=True, exist_ok=True)
    exp_model_dir.mkdir(parents=True, exist_ok=True)

    # 1. Raw Dataset, Duplicate & Geographic Audit
    audit = run_phase1_3_audit(base)
    df_clean = build_clean_isbs_dataframe(base)
    y_all = df_clean["target"].to_numpy(dtype=int)

    # 2. Duplicate Sensitivity Arms
    ana_feats = FEATURE_SETS["4_analytic_v2_no_city"]
    skf5 = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_SEED)
    gkf5 = GroupKFold(n_splits=5)
    df_dedup_exact = df_clean.drop_duplicates(subset=["city"] + ana_feats + ["target"]).reset_index(drop=True)
    factories = get_model_factories()
    xgb_default_factory = factories["XGBoost_Default"][2]
    lr_default_factory = factories["LogisticRegression_Default"][2]

    sensitivity_arms = []
    for arm_name, df_arm, splitter_fn, desc in [
        ("A_Original_Valid_1515", df_clean, lambda d: list(skf5.split(d, d["target"])), "All 1,515 valid n7 survey interviews (Stratified 5-Fold)"),
        ("B_Confirmed_Dup_Interviews_Removed", df_clean, lambda d: list(skf5.split(d, d["target"])), "0 confirmed duplicate interviews exist (1,759/1,759 unique idstd) -> identical to Arm A (n=1,515)"),
        ("C_Exact_Analytic_Rows_Dedup_1237", df_dedup_exact, lambda d: list(skf5.split(d, d["target"])), "Exact 10-column analytical duplicates dropped (n=1,237; drops 278 legitimate colliding businesses)"),
        ("D1_Grouped_Feature_Signature_1515", df_clean, lambda d: list(gkf5.split(d, d["target"], d["analytic_sig_group"])), "All 1,515 rows grouped by 9-feature signature (prevents identical feature collision leakage)"),
        ("D2_Grouped_Spatial_Block_1515", df_clean, lambda d: list(gkf5.split(d, d["target"], d["id_square"])), "All 1,515 rows grouped by 150m spatial block id_square (885 blocks)"),
    ]:
        splits_arm = splitter_fn(df_arm)
        res_xgb = evaluate_cv(df_arm, ana_feats, xgb_default_factory, splits_arm, n_splits=5, n_repeats=1)
        res_lr = evaluate_cv(df_arm, ana_feats, lr_default_factory, splits_arm, n_splits=5, n_repeats=1)
        res_loco = evaluate_loco(df_arm, ana_feats, xgb_default_factory)
        sensitivity_arms.append({
            "arm": arm_name,
            "description": desc,
            "n_rows": int(len(df_arm)),
            "xgb_cv_roc_auc": res_xgb["metrics"]["roc_auc"],
            "xgb_cv_f1": res_xgb["metrics"]["f1"],
            "xgb_cv_brier": res_xgb["metrics"]["brier_score"],
            "lr_cv_roc_auc": res_lr["metrics"]["roc_auc"],
            "xgb_loco_pooled_auc": res_loco["summary"]["pooled_metrics"]["roc_auc"],
            "xgb_loco_mean_city_auc": res_loco["summary"]["mean_city_roc_auc"],
        })

    # 3. Feature Ablation Experiments (7 sets)
    splits_skf5_clean = list(skf5.split(df_clean, y_all))
    ablation_rows = []
    for fset_name, feats in FEATURE_SETS.items():
        r_xgb_skf = evaluate_cv(df_clean, feats, xgb_default_factory, splits_skf5_clean, n_splits=5, n_repeats=1)
        r_lr_skf = evaluate_cv(df_clean, feats, lr_default_factory, splits_skf5_clean, n_splits=5, n_repeats=1)
        if "city" not in feats:
            r_xgb_loco = evaluate_loco(df_clean, feats, xgb_default_factory)
            r_lr_loco = evaluate_loco(df_clean, feats, lr_default_factory)
            xgb_loco_pooled = r_xgb_loco["summary"]["pooled_metrics"]["roc_auc"]
            xgb_loco_mean_city = r_xgb_loco["summary"]["mean_city_roc_auc"]
            xgb_loco_worst = r_xgb_loco["summary"]["worst_city_roc_auc"]
            lr_loco_pooled = r_lr_loco["summary"]["pooled_metrics"]["roc_auc"]
        else:
            xgb_loco_pooled = None
            xgb_loco_mean_city = None
            xgb_loco_worst = None
            lr_loco_pooled = None
        ablation_rows.append({
            "feature_set": fset_name,
            "n_features": len(feats),
            "features": ", ".join(feats),
            "xgb_stratified_5f_auc": r_xgb_skf["metrics"]["roc_auc"],
            "lr_stratified_5f_auc": r_lr_skf["metrics"]["roc_auc"],
            "xgb_loco_pooled_auc": xgb_loco_pooled,
            "xgb_loco_mean_city_auc": xgb_loco_mean_city,
            "xgb_loco_worst_city_auc": xgb_loco_worst,
            "lr_loco_pooled_auc": lr_loco_pooled,
            "random_vs_loco_gap": round(r_xgb_skf["metrics"]["roc_auc"] - xgb_loco_pooled, 4) if xgb_loco_pooled is not None else None,
        })

    # 4. Complete 8-Algorithm + Genuine 5x2 Repeated Nested XGBoost Comparison
    rskf_5x2 = RepeatedStratifiedKFold(
        n_splits=REPEATED_CV_N_SPLITS,
        n_repeats=REPEATED_CV_N_REPEATS,
        random_state=RANDOM_SEED,
    )
    splits_rskf_5x2 = list(rskf_5x2.split(df_clean, y_all))
    assert len(splits_rskf_5x2) == REPEATED_CV_TOTAL_FOLDS
    splits_grp_sq = list(gkf5.split(df_clean, y_all, df_clean["id_square"]))

    model_comparison_rows: list[dict[str, Any]] = []
    geo_validation_rows: list[dict[str, Any]] = []
    repeated_cv_fold_rows: list[dict[str, Any]] = []
    metric_verification_rows: list[dict[str, Any]] = []
    curve_payload: dict[str, Any] = {}

    for fset_name in ("4_analytic_v2_no_city", "6_pre_startup_compatible"):
        feats = FEATURE_SETS[fset_name]
        curve_payload[fset_name] = {}

        model_list: list[tuple[str, str, dict[str, Any], Callable[[], Any], bool]] = [
            (mname, variant, hp, fn, False) for mname, (variant, hp, fn) in factories.items()
        ]
        model_list.append((
            "XGBoost_NestedTuned",
            "nested_tuned",
            {"inner_cv": "3-fold nested inside outer train", "grid": "depth {2,3,4} x lambda {5,3,1}"},
            xgb_default_factory,
            True,
        ))

        for mname, variant, hp, fn, is_nested in model_list:
            # A. Stratified 5-Fold (5 folds)
            res_skf = evaluate_cv(df_clean, feats, fn, splits_skf5_clean, n_splits=5, n_repeats=1, nested_xgb=is_nested)
            # B. Genuine Repeated Stratified 5x2 (10 folds — INCLUDING genuine nested CV for XGBoost_NestedTuned!)
            res_rskf = evaluate_cv(
                df_clean,
                feats,
                fn,
                splits_rskf_5x2,
                n_splits=REPEATED_CV_N_SPLITS,
                n_repeats=REPEATED_CV_N_REPEATS,
                nested_xgb=is_nested,
            )
            # C. Spatial-Block Grouped 5-Fold (885 id_square blocks)
            res_grp = evaluate_cv(df_clean, feats, fn, splits_grp_sq, n_splits=5, n_repeats=1, nested_xgb=is_nested, inner_group_col="id_square")
            # D. Leave-One-City-Out (4 city holdouts)
            res_loco = evaluate_loco(df_clean, feats, fn, nested_xgb=is_nested)

            m_skf = res_skf["metrics"]
            m_rskf = res_rskf["metrics"]
            m_grp = res_grp["metrics"]
            s_loco = res_loco["summary"]
            p_loco = s_loco["pooled_metrics"]

            # Save every single one of the 10 repeated 5x2 fold results
            for fr in res_rskf["fold_records"]:
                repeated_cv_fold_rows.append(
                    {"feature_set": fset_name, "model_name": mname, "variant": variant, "is_nested": is_nested} | fr
                )

            # Verify pooled LOCO & SKF5 confusion matrices mathematically
            metric_verification_rows.append(
                verify_metrics_from_confusion_matrix(
                    scope="skf5_pooled", feature_set=fset_name, model_name=mname,
                    cm=m_skf["confusion_matrix"], reported=m_skf,
                )
            )
            metric_verification_rows.append(
                verify_metrics_from_confusion_matrix(
                    scope="loco_pooled", feature_set=fset_name, model_name=mname,
                    cm=p_loco["confusion_matrix"], reported=p_loco,
                )
            )

            row = {
                "dataset_version": DATASET_VERSION,
                "research_version": RESEARCH_VERSION,
                "feature_set": fset_name,
                "model_name": mname,
                "variant": variant,
                "random_seed": RANDOM_SEED,
                "train_size_5f": m_skf["avg_train_size"],
                "val_size_5f": m_skf["avg_val_size"],
                "skf5_positive_prevalence": m_skf["positive_prevalence"],
                "skf5_accuracy": m_skf["accuracy"],
                "skf5_balanced_acc": m_skf["balanced_accuracy"],
                "skf5_precision": m_skf["precision"],
                "skf5_recall": m_skf["recall"],
                "skf5_true_positive_rate": m_skf["true_positive_rate"],
                "skf5_specificity": m_skf["specificity"],
                "skf5_f1": m_skf["f1"],
                "skf5_macro_f1": m_skf["macro_f1"],
                "skf5_roc_auc": m_skf["roc_auc"],
                "skf5_roc_auc_95ci": str(m_skf["roc_auc_95ci"]),
                "skf5_pr_auc": m_skf["average_precision"],
                "skf5_mcc": m_skf["mcc"],
                "skf5_brier": m_skf["brier_score"],
                "skf5_log_loss": m_skf["log_loss"],
                "skf5_ece": m_skf["ece"],
                "skf5_train_auc": m_skf["train_roc_auc"],
                "skf5_train_val_gap": m_skf["train_val_gap"],
                # Corrected 5x2 Repeated CV columns (10 folds — genuine nested CV for XGBoost_NestedTuned!)
                "rskf_5x2_n_folds": m_rskf["total_folds"],
                "rskf_5x2_roc_auc_pooled": m_rskf["roc_auc"],
                "rskf_5x2_roc_auc_mean_rep": m_rskf["mean_rep_roc_auc"],
                "rskf_5x2_roc_auc_std_rep": m_rskf["std_rep_roc_auc"],
                "rskf_5x2_roc_auc_mean_fold": m_rskf["mean_fold_roc_auc"],
                "rskf_5x2_roc_auc_std_fold": m_rskf["std_fold_roc_auc"],
                "rskf_5x2_roc_auc_obs_avg": m_rskf["obs_averaged_oof_roc_auc"],
                "rskf_5x2_time_sec": m_rskf["training_time_sec"],
                "group_square_roc_auc": m_grp["roc_auc"],
                # Corrected LOCO Pooled & City-Level metrics
                "loco_pooled_positive_prevalence": p_loco["positive_prevalence"],
                "loco_pooled_accuracy": p_loco["accuracy"],
                "loco_pooled_balanced_acc": p_loco["balanced_accuracy"],
                "loco_pooled_precision": p_loco["precision"],
                "loco_pooled_recall": p_loco["recall"],
                "loco_pooled_true_positive_rate": p_loco["true_positive_rate"],
                "loco_pooled_specificity": p_loco["specificity"],
                "loco_pooled_f1": p_loco["f1"],
                "loco_pooled_macro_f1": p_loco["macro_f1"],
                "loco_pooled_roc_auc": p_loco["roc_auc"],
                "loco_pooled_roc_auc_95ci": str(p_loco["roc_auc_95ci"]),
                "loco_pooled_pr_auc": p_loco["average_precision"],
                "loco_pooled_mcc": p_loco["mcc"],
                "loco_pooled_brier": p_loco["brier_score"],
                "loco_pooled_log_loss": p_loco["log_loss"],
                "loco_pooled_ece": p_loco["ece"],
                "loco_mean_city_roc_auc": s_loco["mean_city_roc_auc"],
                "loco_std_city_roc_auc": s_loco["std_city_roc_auc"],
                "loco_worst_city": s_loco["worst_city"],
                "loco_worst_city_roc_auc": s_loco["worst_city_roc_auc"],
                "random_vs_loco_gap": round(m_skf["roc_auc"] - p_loco["roc_auc"], 4),
                "loco_confusion_matrix": str(p_loco["confusion_matrix"]),
                "training_time_sec": round(m_skf["training_time_sec"] + m_rskf["training_time_sec"] + s_loco["training_time_sec"], 3),
                "hyperparameters": json.dumps(hp),
            }
            model_comparison_rows.append(row)

            # Per-city geographic validation rows with CORRECTED positive_prevalence & true_positive_rate == recall!
            for cname, cm in s_loco["per_city"].items():
                metric_verification_rows.append(
                    verify_metrics_from_confusion_matrix(
                        scope=f"loco_city:{cname}", feature_set=fset_name, model_name=mname,
                        cm=cm["confusion_matrix"], reported=cm,
                    )
                )
                geo_validation_rows.append({
                    "feature_set": fset_name,
                    "model_name": mname,
                    "held_out_city": cname,
                    "train_size": cm["train_size"],
                    "test_size": cm["test_size"],
                    "train_positive_prevalence": cm["train_positive_prevalence"],
                    "positive_prevalence": cm["positive_prevalence"],
                    "mean_predicted_prob": cm["mean_pred_prob"],
                    "accuracy": cm["accuracy"],
                    "balanced_accuracy": cm["balanced_accuracy"],
                    "precision": cm["precision"],
                    "recall": cm["recall"],
                    "true_positive_rate": cm["true_positive_rate"],
                    "specificity": cm["specificity"],
                    "f1": cm["f1"],
                    "macro_f1": cm["macro_f1"],
                    "roc_auc": cm["roc_auc"],
                    "roc_auc_95ci": str(cm["roc_auc_95ci"]),
                    "pr_auc": cm["average_precision"],
                    "mcc": cm["mcc"],
                    "brier_score": cm["brier_score"],
                    "log_loss": cm["log_loss"],
                    "ece": cm["ece"],
                    "confusion_matrix": str(cm["confusion_matrix"]),
                })

            if mname in ("DummyClassifier", "LogisticRegression_Default", "RandomForest_Default", "XGBoost_Default", "XGBoost_Calibrated", "LightGBM", "CatBoost"):
                fpr_s, tpr_s, _ = roc_curve(y_all, res_skf["oof_probs"])
                fpr_l, tpr_l, _ = roc_curve(y_all, res_loco["oof_probs"])
                pr_p, pr_r, _ = precision_recall_curve(y_all, res_loco["oof_probs"])
                cal_t, cal_p = calibration_curve(y_all, np.clip(res_loco["oof_probs"], 0, 1), n_bins=8, strategy="quantile")
                curve_payload[fset_name][mname] = {
                    "skf_roc": {"fpr": np.round(fpr_s, 4).tolist(), "tpr": np.round(tpr_s, 4).tolist(), "auc": m_skf["roc_auc"]},
                    "loco_roc": {"fpr": np.round(fpr_l, 4).tolist(), "tpr": np.round(tpr_l, 4).tolist(), "auc": p_loco["roc_auc"]},
                    "loco_pr": {"precision": np.round(pr_p, 4).tolist(), "recall": np.round(pr_r, 4).tolist(), "ap": p_loco["average_precision"]},
                    "loco_cal": {"prob_true": np.round(cal_t, 4).tolist(), "prob_pred": np.round(cal_p, 4).tolist(), "brier": p_loco["brier_score"], "ece": p_loco["ece"]},
                    "loco_cm": p_loco["confusion_matrix"],
                }

    # 5. Feature Importance (Permutation + TreeSHAP)
    fi_rows = (
        compute_feature_importance_and_shap(df_clean, FEATURE_SETS["4_analytic_v2_no_city"], "4_analytic_v2_no_city")
        + compute_feature_importance_and_shap(df_clean, FEATURE_SETS["6_pre_startup_compatible"], "6_pre_startup_compatible")
    )

    # 6. Learning Curves (XGBoost & LogisticRegression on 6_pre_startup_compatible)
    lc_rows = []
    pre_feats = FEATURE_SETS["6_pre_startup_compatible"]
    X_pre = df_clean[pre_feats]
    for frac in (0.2, 0.4, 0.6, 0.8, 1.0):
        tr_scores_xgb, va_scores_xgb, tr_scores_lr, va_scores_lr = [], [], [], []
        for tr, te in splits_skf5_clean:
            n_sub = max(50, int(round(len(tr) * frac)))
            sub_tr = tr[:n_sub]
            for clf_fn, tr_acc, va_acc in [
                (xgb_default_factory, tr_scores_xgb, va_scores_xgb),
                (lr_default_factory, tr_scores_lr, va_scores_lr),
            ]:
                p = _make_pipeline(pre_feats, clf_fn())
                p.fit(X_pre.iloc[sub_tr], y_all[sub_tr])
                tr_acc.append(float(roc_auc_score(y_all[sub_tr], p.predict_proba(X_pre.iloc[sub_tr])[:, 1])))
                va_acc.append(float(roc_auc_score(y_all[te], p.predict_proba(X_pre.iloc[te])[:, 1])))
        lc_rows.append({
            "train_fraction": frac,
            "n_train": int(round(len(splits_skf5_clean[0][0]) * frac)),
            "xgb_train_auc": round(float(np.mean(tr_scores_xgb)), 4),
            "xgb_val_auc": round(float(np.mean(va_scores_xgb)), 4),
            "lr_train_auc": round(float(np.mean(tr_scores_lr)), 4),
            "lr_val_auc": round(float(np.mean(va_scores_lr)), 4),
        })

    # 7. Update Experimental Model Governance Cards (STRICTLY ISOLATED, EXPERIMENTAL_DISABLED)
    governance_cards = []
    if save_artifacts:
        for exp_name, algo_label, factory_key in [
            ("v74_exp_logreg_prestartup", "LogisticRegression (Regularized L2 C=0.1)", "LogisticRegression_Regularized"),
            ("v74_exp_xgboost_prestartup", "XGBoost (Regularized depth=3 lambda=5)", "XGBoost_Regularized"),
        ]:
            _, hp, fn = factories[factory_key]
            pipe = _make_pipeline(pre_feats, fn())
            pipe.fit(X_pre, y_all)
            art_path = exp_model_dir / f"{exp_name}.joblib"
            joblib.dump(pipe, art_path)

            matched_row = next(
                r for r in model_comparison_rows
                if r["feature_set"] == "6_pre_startup_compatible" and r["model_name"] == factory_key
            )
            card = {
                "model_name": exp_name,
                "algorithm": algo_label,
                "artifact_path": art_path.relative_to(base).as_posix(),
                "research_version": RESEARCH_VERSION,
                "dataset_version": DATASET_VERSION,
                "training_samples": int(len(df_clean)),
                "feature_set": "6_pre_startup_compatible",
                "feature_definitions": {f: FEATURE_TAXONOMY[f]["label"] for f in pre_feats},
                "target_definition": "n7 == 1 (self-reported last-month operating profit of existing informal firm, vs Zero profit/Loss)",
                "training_methodology": "Leakage-free sklearn Pipeline (median/most_frequent imputer + StandardScaler + OneHotEncoder fit inside training folds only)",
                "evaluation_methodology": "Stratified 5-Fold CV, Repeated 5x2 CV (10 folds), Spatial-Block GroupKFold (885 blocks), and 4-City Leave-One-City-Out (LOCO)",
                "performance_metrics": {
                    "skf5_roc_auc": matched_row["skf5_roc_auc"],
                    "skf5_brier": matched_row["skf5_brier"],
                    "rskf_5x2_roc_auc_mean_rep": matched_row["rskf_5x2_roc_auc_mean_rep"],
                    "rskf_5x2_roc_auc_std_rep": matched_row["rskf_5x2_roc_auc_std_rep"],
                    "group_square_roc_auc": matched_row["group_square_roc_auc"],
                    "loco_pooled_roc_auc": matched_row["loco_pooled_roc_auc"],
                    "loco_mean_city_roc_auc": matched_row["loco_mean_city_roc_auc"],
                    "loco_worst_city": matched_row["loco_worst_city"],
                    "loco_worst_city_roc_auc": matched_row["loco_worst_city_roc_auc"],
                    "loco_brier": matched_row["loco_pooled_brier"],
                    "loco_ece": matched_row["loco_pooled_ece"],
                },
                "geographic_limitations": "Trained on only 4 Cambodian cities (Battambang, Phnom Penh, Siem Reap, Sihanoukville) with severe city base-rate shift (8.76% to 95.45%); fails unseen-city transfer and probability calibration.",
                "intended_use": "Academic thesis research, reproducibility, and methodological demonstration of geographic distribution shift.",
                "prohibited_use": "STRICTLY PROHIBITED for live startup profitability prediction, credit scoring, or advising Cambodian entrepreneurs on expected business success.",
                "deployment_status": "EXPERIMENTAL_DISABLED",
                "created_utc": datetime.now(timezone.utc).isoformat(),
            }
            (exp_model_dir / f"{exp_name}_card.json").write_text(
                json.dumps(card, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            governance_cards.append(card)

    # 8. Assert 100% of confusion-matrix verifications passed
    all_math_verified = all(r["all_verified"] for r in metric_verification_rows)
    assert all_math_verified, f"Metric verification failed: {[r for r in metric_verification_rows if not r['all_verified']][:3]}"

    def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
        if not rows:
            return
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)

    if save_artifacts:
        _write_csv(rep_dir / "corrected_model_comparison.csv", model_comparison_rows)
        _write_csv(rep_dir / "corrected_geographic_validation.csv", geo_validation_rows)
        _write_csv(rep_dir / "repeated_cv_fold_results.csv", repeated_cv_fold_rows)
        _write_csv(rep_dir / "metric_verification.csv", metric_verification_rows)

        registry_payload = {
            "research_version": RESEARCH_VERSION,
            "generated_utc": datetime.now(timezone.utc).isoformat(),
            "dataset_version": DATASET_VERSION,
            "random_seed": RANDOM_SEED,
            "repeated_cv_design": {
                "n_splits": REPEATED_CV_N_SPLITS,
                "n_repeats": REPEATED_CV_N_REPEATS,
                "total_folds": REPEATED_CV_TOTAL_FOLDS,
                "nested_xgboost_repeated_cv_executed": True,
                "prediction_aggregation": "Separate per-repetition OOF arrays (zero silent overwrites); mean/std across repetitions and folds reported separately from pooled.",
            },
            "metric_verification_summary": {
                "total_matrices_verified": len(metric_verification_rows),
                "all_verified": all_math_verified,
            },
            "profitability_prediction_runtime_enabled": False,
            "audit_summary": audit,
            "duplicate_sensitivity_arms": sensitivity_arms,
            "feature_ablations": ablation_rows,
            "learning_curves": lc_rows,
            "model_comparison": model_comparison_rows,
            "geographic_validation": geo_validation_rows,
            "repeated_cv_fold_count": len(repeated_cv_fold_rows),
            "feature_importance": fi_rows,
            "governance_cards": governance_cards,
            "curves": curve_payload,
        }
        (rep_dir / "experiment_registry.json").write_text(
            json.dumps(registry_payload, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    return {
        "audit": audit,
        "sensitivity_arms": sensitivity_arms,
        "feature_ablations": ablation_rows,
        "learning_curves": lc_rows,
        "model_comparison": model_comparison_rows,
        "geographic_validation": geo_validation_rows,
        "repeated_cv_fold_results": repeated_cv_fold_rows,
        "metric_verification": metric_verification_rows,
        "feature_importance": fi_rows,
        "governance_cards": governance_cards,
        "curves": curve_payload,
    }


# Backward-compatible alias
run_all_v74_experiments = run_all_v741_experiments

__all__ = [
    "REPEATED_CV_N_SPLITS",
    "REPEATED_CV_N_REPEATS",
    "REPEATED_CV_TOTAL_FOLDS",
    "expected_calibration_error",
    "bootstrap_roc_auc_ci",
    "compute_full_metrics",
    "verify_metrics_from_confusion_matrix",
    "get_model_factories",
    "evaluate_cv",
    "evaluate_loco",
    "compute_feature_importance_and_shap",
    "run_all_v741_experiments",
    "run_all_v74_experiments",
]
