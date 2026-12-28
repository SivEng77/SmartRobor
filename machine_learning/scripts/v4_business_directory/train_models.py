"""Research only. No model is loaded by FastAPI."""

import os

os.environ["OMP_NUM_THREADS"] = "1"
import joblib
import matplotlib
import numpy as np
import pandas as pd
from sklearn import metrics as m
from sklearn.calibration import CalibratedClassifierCV
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, LeaveOneGroupOut, StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier, plot_tree
from xgboost import XGBClassifier

from src.directory import OUT, ROOT

matplotlib.use("Agg")
import matplotlib.pyplot as plt

dest = ROOT / "models/v4"
dest.mkdir(exist_ok=True)
results = []


def report(task, key, scheme, y, p, n):
    z = p >= 0.5
    results.append(
        dict(
            task=task,
            model=key,
            validation=scheme,
            n_train_min=n,
            n_test=len(y),
            accuracy=m.accuracy_score(y, z),
            balanced=m.balanced_accuracy_score(y, z),
            precision=m.precision_score(y, z, zero_division=0),
            recall=m.recall_score(y, z),
            f1=m.f1_score(y, z),
            macro_f1=m.f1_score(y, z, average="macro"),
            auc=m.roc_auc_score(y, p),
            average_precision=m.average_precision_score(y, p),
            brier=m.brier_score_loss(y, p),
            confusion=str(m.confusion_matrix(y, z).tolist()),
        )
    )


d = pd.read_csv(ROOT / "datasets/v2/analytic.csv")
y = d.pop("target")
models = dict(
    prior=DummyClassifier(),
    logit=LogisticRegression(),
    tree=DecisionTreeClassifier(max_depth=4, random_state=42),
    forest=RandomForestClassifier(n_estimators=70, min_samples_leaf=6, random_state=42),
    extra=ExtraTreesClassifier(n_estimators=70, min_samples_leaf=5, random_state=42),
    boost=XGBClassifier(n_estimators=45, max_depth=3, n_jobs=1, random_state=42),
    tuned=LogisticRegression(),
    calibrated=LogisticRegression(),
    no_city=LogisticRegression(),
)
importance = []
for key, est in models.items():
    x = d.drop(columns="city") if key == "no_city" else d
    cats = [k for k in ["city", "a41a1", "ir4", "k11e"] if k in x]
    pre = ColumnTransformer(
        [
            (
                "codes",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                cats,
            ),
            (
                "numeric",
                make_pipeline(
                    SimpleImputer(strategy="median", add_indicator=True),
                    StandardScaler(),
                ),
                [k for k in x if k not in cats],
            ),
        ]
    )
    model = make_pipeline(pre, est)
    if key == "tuned":
        model = GridSearchCV(
            model, {"logisticregression__C": [0.05, 0.5, 5]}, cv=3, scoring="roc_auc"
        )
    if key == "calibrated":
        model = CalibratedClassifierCV(model, cv=3)
    for scheme, split in [
        ("random", StratifiedKFold(5, shuffle=True, random_state=42).split(x, y)),
        ("city", LeaveOneGroupOut().split(x, y, d.city)),
    ]:
        pred = np.zeros(len(y))
        sizes = []
        for a, b in split:
            model.fit(x.iloc[a], y.iloc[a])
            sizes.append(len(a))
            pred[b] = model.predict_proba(x.iloc[b])[:, 1]
            if scheme == "city" and key in ["logit", "forest", "no_city"]:
                imp = permutation_importance(
                    model,
                    x.iloc[b],
                    y.iloc[b],
                    scoring="roc_auc",
                    random_state=42,
                    n_repeats=4,
                )
                importance.extend(
                    (key, d.city.iloc[b[0]], k, v)
                    for k, v in zip(x, imp.importances_mean)
                )
        report("profit", key, scheme, y, pred, min(sizes))
    model.fit(x, y)
    joblib.dump(model, dest / (key + "-4.0.joblib"), compress=3)
    if key in ["logit", "forest", "tree"]:
        names = pre.get_feature_names_out()
        pd.Series(
            est.coef_[0] if key == "logit" else est.feature_importances_, index=names
        ).to_csv(OUT / (key + "_importance.csv"))
        if key == "tree":
            plt.figure(figsize=(18, 7))
            plot_tree(est, feature_names=list(names), filled=True, fontsize=7)
            plt.savefig(OUT / "tree.png", dpi=300)
            plt.close()
pd.DataFrame(importance, columns=["model", "city", "feature", "auc_drop"]).to_csv(
    OUT / "permutation.csv", index=False
)
panel = pd.read_stata(
    next((ROOT / "datasets/v3/source").glob("*2023_*dta")), convert_categoricals=False
)


def pair(t, u):
    a, b = [
        panel[(panel.year == v) & (panel.l1 > 0)].set_index("panelid") for v in (t, u)
    ]
    return a[a.k30.between(0, 4)][["l1", "k30"]].join(
        b.l1.rename("future"), how="inner"
    )


a, b = pair(2013, 2016), pair(2016, 2023)
a = a[~a.index.isin(b.index)]
for model in [
    DummyClassifier(),
    LogisticRegression(),
    ExtraTreesClassifier(random_state=42, min_samples_leaf=8),
]:
    key = type(model).__name__
    model.fit(np.c_[np.log(a.l1), a.k30], a.future > a.l1)
    report(
        "headcount",
        key,
        "temporal",
        b.future > b.l1,
        model.predict_proba(np.c_[np.log(b.l1), b.k30])[:, 1],
        len(a),
    )
    joblib.dump(model, dest / ("growth-" + key + "-4.0.joblib"))
grid = pd.read_csv(ROOT / "datasets/v2/grid.csv").drop(
    columns=["east", "north", "cluster"]
)
for n in (3, 5, 7):
    for est in [KMeans(n, n_init=20, random_state=42), AgglomerativeClustering(n)]:
        model = make_pipeline(StandardScaler(), est)
        labels = model.fit_predict(np.log1p(grid))
        x = model[0].transform(np.log1p(grid))
        key = type(est).__name__ + str(n)
        results.append(
            dict(
                task="grid",
                model=key,
                validation="internal",
                n_train_min=len(x),
                silhouette=m.silhouette_score(x, labels),
                davies=m.davies_bouldin_score(x, labels),
                calinski=m.calinski_harabasz_score(x, labels),
            )
        )
        joblib.dump(model, dest / (key + "-4.0.joblib"))
pd.DataFrame(results).round(5).to_csv(OUT / "model_comparison.csv", index=False)
