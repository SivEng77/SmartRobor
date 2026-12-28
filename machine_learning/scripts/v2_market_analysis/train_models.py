"""Retrospective validation. No deployed model is written."""

import os

os.environ["OMP_NUM_THREADS"] = "2"
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn import metrics as M
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import (
    ExtraTreesClassifier,
    GradientBoostingClassifier,
    HistGradientBoostingClassifier,
    RandomForestClassifier,
)
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import (
    GridSearchCV,
    GroupKFold,
    LeaveOneGroupOut,
    RandomizedSearchCV,
    StratifiedKFold,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier, plot_tree
from xgboost import XGBClassifier

R = Path("reports/v2")
d = pd.read_stata(next(Path("datasets/raw").glob("*.dta")), convert_categoricals=False)
d = d[d.n7.isin([1, 2, 3])].copy()
d["age"] = 2024 - d.b3.where(d.b3.between(1900, 2024))
d["target"] = (d.n7 == 1).astype(int)
groups = d.city.to_numpy()
y = d.target.to_numpy()
features = {
    "A": "city",
    "B": "a41a1 b10 age b1",
    "C": "city a41a1 b10 age b1",
    "D": "city a41a1 b10 age b1 ir4 k11e d10 l2",
    "E": "a41a1",
    "F": "a41a1 b10 age b1 ir4 k11e d10 l2",
}
X = d[features["D"].split()]
X = X.where(X >= 0)
X.assign(target=y).to_csv("datasets/v2/analytic.csv", index=False)
X[["a41a1"]].to_csv("datasets/v2/launch_proxy.csv", index=False)
d.groupby("city").apply(
    lambda a: pd.Series(
        {w: np.average(a.target, weights=a[w]) for w in ["wweak", "wmedian", "wstrict"]}
        | {"observed": a.target.mean(), "n": len(a)}
    )
).to_csv(R / "weights.csv")
models = [
    DummyClassifier(),
    LogisticRegression(max_iter=500),
    DecisionTreeClassifier(max_depth=4, min_samples_leaf=15, random_state=42),
    RandomForestClassifier(n_estimators=80, min_samples_leaf=8, random_state=42),
    ExtraTreesClassifier(n_estimators=80, min_samples_leaf=8, random_state=42),
    GradientBoostingClassifier(n_estimators=60, random_state=42),
    HistGradientBoostingClassifier(max_iter=60, max_leaf_nodes=8, random_state=42),
    XGBClassifier(n_estimators=60, max_depth=3, n_jobs=2, random_state=42),
]
rows = []
pred = []
effects = []
local = []
params = []
for experiment, cols in features.items():
    x = X[cols.split()]
    cat = [c for c in x if c in ["city", "a41a1", "ir4", "k11e"]]
    num = [c for c in x if c not in cat]
    prep = ColumnTransformer(
        [
            ("code", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat),
            (
                "value",
                make_pipeline(
                    SimpleImputer(strategy="median", add_indicator=True),
                    StandardScaler(),
                ),
                num,
            ),
        ]
    )
    for model in models + (
        ["nested", "search", "calibrated"] if experiment == "D" else []
    ):
        name = model if isinstance(model, str) else type(model).__name__
        for scheme, cv in [
            ("random", StratifiedKFold(5, shuffle=True, random_state=42)),
            ("city", LeaveOneGroupOut()),
        ]:
            for fold, (a, b) in enumerate(
                cv.split(x, y, groups if scheme == "city" else None)
            ):
                pipe = make_pipeline(
                    prep, models[1] if isinstance(model, str) else model
                )
                inner = (
                    list(GroupKFold(3).split(x.iloc[a], y[a], groups[a]))
                    if scheme == "city"
                    else 3
                )
                if name in ["nested", "search"]:
                    grid = {
                        "logisticregression__alpha": [100, 10, 1, 0.1],
                        "logisticregression__class_weight": [None, "balanced"],
                    }
                    pipe = (GridSearchCV if name == "nested" else RandomizedSearchCV)(
                        pipe,
                        grid,
                        scoring="roc_auc",
                        cv=inner,
                        **({} if name == "nested" else dict(n_iter=4, random_state=42)),
                    )
                if name == "calibrated":
                    pipe = CalibratedClassifierCV(pipe, cv=inner)
                pipe.fit(x.iloc[a], y[a])
                if hasattr(pipe, "best_params_"):
                    params.append(
                        [name, scheme, fold, pipe.best_params_, pipe.best_score_]
                    )
                z = x.iloc[b]
                t = y[b]
                p = pipe.predict_proba(z)[:, 1]
                h = (p >= 0.5).astype(int)
                rows.append(
                    dict(
                        experiment=experiment,
                        model=name,
                        scheme=scheme,
                        fold=fold,
                        n=len(b),
                        accuracy=M.accuracy_score(t, h),
                        balanced=M.balanced_accuracy_score(t, h),
                        precision=M.precision_score(t, h, zero_division=0),
                        recall=M.recall_score(t, h),
                        f1=M.f1_score(t, h),
                        macro=M.f1_score(t, h, average="macro"),
                        auc=M.roc_auc_score(t, p),
                        average_precision=M.average_precision_score(t, p),
                        pr_auc=M.auc(*M.precision_recall_curve(t, p)[:2][::-1]),
                        log_loss=M.log_loss(t, p),
                        brier=M.brier_score_loss(t, p),
                        **dict(
                            zip(
                                ["tn", "fp", "fn", "tp"],
                                M.confusion_matrix(t, h).ravel(),
                            )
                        ),
                    )
                )
                if experiment == "D" and name in ["LogisticRegression", "calibrated"]:
                    pred.extend(
                        zip([scheme] * len(b), [name] * len(b), b, groups[b], t, p)
                    )
                    if name == "LogisticRegression":
                        imp = permutation_importance(
                            pipe, z, t, scoring="roc_auc", random_state=42, n_repeats=5
                        )
                        effects.extend(
                            (scheme, fold, c, v)
                            for c, v in zip(x, imp.importances_mean)
                        )
                        if fold == 0 and scheme == "city":
                            coef = pipe[-1].coef_[0]
                            local = list(
                                zip(
                                    pipe[0].get_feature_names_out(),
                                    coef,
                                    coef * pipe[0].transform(z.iloc[:1])[0],
                                )
                            )
                            local.append(
                                (
                                    "intercept",
                                    pipe[-1].intercept_[0],
                                    pipe[-1].intercept_[0],
                                )
                            )
                if (
                    experiment == "D"
                    and name == "DecisionTreeClassifier"
                    and fold == 0
                    and scheme == "random"
                ):
                    plt.figure(figsize=(16, 7))
                    plot_tree(
                        pipe[-1],
                        feature_names=pipe[0].get_feature_names_out(),
                        max_depth=2,
                        filled=True,
                        fontsize=9,
                    )
                    plt.savefig(R / "tree.png", dpi=300)
                    plt.close()
    print(experiment, flush=True)
r = pd.DataFrame(rows)
r.to_csv(R / "folds.csv", index=False)
r.groupby(["experiment", "model", "scheme"]).mean().to_csv(R / "comparison.csv")
for file, data, columns in [
    ("predictions", pred, "scheme model row city target probability"),
    ("importance", effects, "scheme fold feature change"),
    ("local", local, "feature coefficient contribution"),
    ("tuning", params, "method scheme fold parameters inner_auc"),
]:
    pd.DataFrame(data, columns=columns.split()).to_csv(R / (file + ".csv"), index=False)

import hashlib, json, platform
from importlib.metadata import version


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


manifest = dict(
    seed=42,
    python=platform.python_version(),
    features=features,
    packages={k: version(k) for k in ["scikit-learn", "xgboost", "pandas", "numpy"]},
    algorithms={type(m).__name__: m.get_params() for m in models},
    files={
        str(f): digest(f)
        for f in [
            Path(__file__).relative_to(Path.cwd()),
            next(Path("datasets/raw").glob("*.dta")),
            "datasets/v2/analytic.csv",
            "reports/v2/folds.csv",
        ]
    },
    deployment=False,
)
Path("models/v2/experiment.json").write_text(
    json.dumps(manifest, default=str, indent=2).replace("NaN", "null")
)
