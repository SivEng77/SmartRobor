"""Retrospective, unweighted. The outer city folds hold out complete sites."""

import os

for key in ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"]:
    os.environ[key] = "1"
import numpy as np
import pandas as pd
from catboost import CatBoostClassifier
from lightgbm import LGBMClassifier
from sklearn import metrics as m
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import (
    GridSearchCV,
    GroupKFold,
    LeaveOneGroupOut,
    StratifiedKFold,
    train_test_split,
)
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

from src.v6_5.data import OUT, ROOT

seed = 65
d = pd.read_csv(ROOT / "datasets/v2/analytic.csv")
y = d.pop("target").to_numpy()
groups = d.city.to_numpy()
params = dict(random_state=seed)
models = {
    "prior": DummyClassifier(),
    "logistic": LogisticRegression(max_iter=500),
    "tree": DecisionTreeClassifier(max_depth=4, min_samples_leaf=15, **params),
    "forest": RandomForestClassifier(
        n_estimators=50, min_samples_leaf=10, n_jobs=1, **params
    ),
    "extra": ExtraTreesClassifier(
        n_estimators=50, min_samples_leaf=10, n_jobs=1, **params
    ),
    "knn": KNeighborsClassifier(n_neighbors=31),
    "svm": SVC(C=1),
    "xgboost": XGBClassifier(n_estimators=35, max_depth=3, n_jobs=1, **params),
    "lightgbm": LGBMClassifier(
        n_estimators=35, num_leaves=8, n_jobs=1, verbosity=-1, **params
    ),
    "catboost": CatBoostClassifier(
        iterations=35,
        depth=4,
        verbose=False,
        thread_count=1,
        allow_writing_files=False,
        random_seed=seed,
    ),
    "tuned": LogisticRegression(max_iter=500),
}


def build(name, X):
    cat = [k for k in ["city", "a41a1"] if k in X]
    num = [k for k in X if k not in cat]
    pp = ColumnTransformer(
        [
            (
                "cat",
                make_pipeline(
                    SimpleImputer(strategy="most_frequent"),
                    OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                ),
                cat,
            ),
            (
                "num",
                make_pipeline(
                    SimpleImputer(strategy="median", add_indicator=True),
                    StandardScaler(),
                ),
                num,
            ),
        ]
    )
    est = make_pipeline(pp, models[name])
    if name == "tuned":
        est = GridSearchCV(
            est,
            {
                "logisticregression__C": [0.05, 0.5, 5],
                "logisticregression__class_weight": [None, "balanced"],
            },
            cv=StratifiedKFold(3, shuffle=True, random_state=seed),
            scoring="roc_auc",
        )
    if name in ("tuned", "svm"):
        est = CalibratedClassifierCV(est, cv=3, method="sigmoid")
    return est


def score(a, p):
    b = p >= 0.5
    return dict(
        n=len(a),
        positive=int(a.sum()),
        negative=int(len(a) - a.sum()),
        accuracy=m.accuracy_score(a, b),
        precision=m.precision_score(a, b, zero_division=0),
        recall=m.recall_score(a, b, zero_division=0),
        f1=m.f1_score(a, b, zero_division=0),
        roc_auc=m.roc_auc_score(a, p),
        pr_auc=m.average_precision_score(a, p),
        brier=m.brier_score_loss(a, p),
        calibration_bias=float(np.mean(p - a)),
    )


train, test = train_test_split(
    np.arange(len(y)), test_size=0.2, stratify=y, random_state=seed
)
results = []
local = []
imp = []
bins = []
for context in [False, True]:
    X = d[["a41a1", "b10", "age", "b1"] + (["city"] if context else [])]
    for method, splits in [
        (
            "stratified",
            StratifiedKFold(5, shuffle=True, random_state=seed).split(
                X.iloc[train], y[train]
            ),
        ),
        ("group", GroupKFold(2).split(X, y, groups)),
        ("city", LeaveOneGroupOut().split(X, y, groups)),
        ("independent_random", [(train, test)]),
    ]:
        folds = list(splits)
        for name in models:
            if method == "independent_random" and name not in ["prior", "tuned"]:
                continue
            p = np.full(len(y), np.nan)
            for tr, te in folds:
                if method == "stratified":
                    tr, te = train[tr], train[te]
                est = build(name, X).fit(X.iloc[tr], y[tr])
                p[te] = est.predict_proba(X.iloc[te])[:, 1]
                if method == "city":
                    local.append(
                        dict(
                            context=context,
                            model=name,
                            city=groups[te[0]],
                            **score(y[te], p[te]),
                        )
                    )
                if method == "independent_random" and name == "tuned":
                    imp.extend(
                        dict(context=context, feature=k, roc_drop=v)
                        for k, v in zip(
                            X,
                            permutation_importance(
                                est,
                                X.iloc[te],
                                y[te],
                                n_repeats=8,
                                random_state=seed,
                                scoring="roc_auc",
                            ).importances_mean,
                        )
                    )
            valid = np.isfinite(p)
            a = y[valid]
            b = p[valid]
            row = dict(context=context, method=method, model=name, **score(a, b))
            if method == "independent_random":
                rng = np.random.default_rng(seed)
                bs = [rng.choice(len(a), len(a)) for _ in range(300)]
                row["auc_low"], row["auc_high"] = np.quantile(
                    [m.roc_auc_score(a[i], b[i]) for i in bs], [0.025, 0.975]
                )
            results.append(row)
            for j in range(10):
                mask = np.minimum((b * 10).astype(int), 9) == j
                if mask.any():
                    bins.append(
                        dict(
                            model=name,
                            method=method,
                            context=context,
                            bin=j,
                            n=int(mask.sum()),
                            predicted=b[mask].mean(),
                            actual=a[mask].mean(),
                        )
                    )
            print(method, context, name, round(row["roc_auc"], 3), flush=True)
for file, rows in [
    ("model_comparison", results),
    ("city_metrics", local),
    ("feature_importance", imp),
    ("calibration", bins),
]:
    pd.DataFrame(rows).to_csv(OUT / (file + ".csv"), index=False)
try:
    import shap

    X = d[["a41a1", "b10", "age", "b1", "city"]]
    fit = build("tree", X).fit(X.iloc[train], y[train])
    transformed = fit[0].transform(X.iloc[test])
    shap_values = shap.TreeExplainer(fit[-1])(transformed).values
    pd.DataFrame(
        {
            "feature": fit[0].get_feature_names_out(),
            "mean_absolute_shap": np.abs(shap_values[:, :, 1]).mean(axis=0),
        }
    ).to_csv(OUT / "shap_tree.csv", index=False)
except Exception as e:
    print("SHAP unavailable", repr(e))
