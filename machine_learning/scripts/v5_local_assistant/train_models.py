"""Controlled retrospective benchmarks. No service model export."""

import os

os.environ["OMP_NUM_THREADS"] = "2"
from pathlib import Path
import pandas as pd, numpy as np, json
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.model_selection import GroupKFold, LeaveOneGroupOut, StratifiedKFold
from sklearn.calibration import calibration_curve
from sklearn import metrics as m
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.dummy import DummyClassifier
from sklearn.inspection import permutation_importance
from xgboost import XGBClassifier
from sklearn.base import clone

out = Path("reports/v5")
d = pd.read_csv("datasets/v2/analytic.csv")
y = d.pop("target")
d.assign(target=y).groupby("city").target.agg(["size", "mean", "sum"]).to_csv(
    out / "city.csv"
)
d.isna().groupby(d.city).mean().to_csv(out / "missingness.csv")
(out / "audit_ml.json").write_text(
    json.dumps(
        dict(
            n=len(y),
            positive=int(y.sum()),
            duplicate_feature_rows=int(d.duplicated().sum()),
            duplicate_full_rows=int(d.assign(target=y).duplicated().sum()),
            deployment=False,
        )
    )
)
models = dict(
    prior=DummyClassifier(),
    logistic=LogisticRegression(),
    tree=DecisionTreeClassifier(max_depth=4, random_state=42),
    forest=RandomForestClassifier(
        n_estimators=70, min_samples_leaf=6, random_state=42, n_jobs=1
    ),
    extra=ExtraTreesClassifier(
        n_estimators=70, min_samples_leaf=5, random_state=42, n_jobs=1
    ),
    xgb=XGBClassifier(n_estimators=45, max_depth=3, n_jobs=1, random_state=42),
)
try:
    from catboost import CatBoostClassifier

    models["catboost"] = CatBoostClassifier(
        iterations=55,
        depth=4,
        verbose=False,
        random_seed=42,
        thread_count=2,
        allow_writing_files=False,
    )
except ImportError:
    pass
try:
    from lightgbm import LGBMClassifier

    models["lightgbm"] = LGBMClassifier(
        n_estimators=55, max_depth=4, n_jobs=1, verbosity=-1, random_state=42
    )
except ImportError:
    pass
models.update(
    city_only=LogisticRegression(),
    no_city=LogisticRegression(),
    activity_only=LogisticRegression(),
)
rows = []
cal = []
importance = []
city = []
splits = dict(
    random=list(StratifiedKFold(5, shuffle=True, random_state=42).split(d, y)),
    groups=list(GroupKFold(2).split(d, y, d.city)),
    city=list(LeaveOneGroupOut().split(d, y, d.city)),
)
for name, est in models.items():
    x = {
        "city_only": d[["city"]],
        "no_city": d.drop(columns="city"),
        "activity_only": d[["a41a1"]],
    }.get(name, d)
    cats = [k for k in ["city", "a41a1", "ir4", "k11e"] if k in x]
    numeric = [k for k in x if k not in cats]
    pre = ColumnTransformer(
        [
            (
                "codes",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                cats,
            ),
            (
                "num",
                make_pipeline(
                    SimpleImputer(strategy="median", add_indicator=True),
                    StandardScaler(),
                ),
                numeric,
            ),
        ]
    )
    for scheme, folds in splits.items():
        prob = np.zeros(len(y))
        for j, (a, b) in enumerate(folds):
            model = make_pipeline(clone(pre), clone(est)).fit(x.iloc[a], y.iloc[a])
            prob[b] = model.predict_proba(x.iloc[b])[:, 1]
            if scheme == "city":
                city.append(
                    [
                        name,
                        int(d.city.iloc[b[0]]),
                        y.iloc[a].mean(),
                        y.iloc[b].mean(),
                        prob[b].mean(),
                        m.roc_auc_score(y.iloc[b], prob[b]),
                    ]
                )
                if name in ("logistic", "forest", "xgb"):
                    perm = permutation_importance(
                        model,
                        x.iloc[b],
                        y.iloc[b],
                        scoring="roc_auc",
                        random_state=42,
                        n_repeats=3,
                    )
                    importance.extend(
                        (name, j + 1, col, v)
                        for col, v in zip(x, perm.importances_mean)
                    )
                if name == "forest" and j == 0:
                    try:
                        import shap

                        features = model[0].transform(x.iloc[b])
                        v = np.asarray(
                            shap.TreeExplainer(model[1]).shap_values(features)
                        )
                        if v.ndim == 3:
                            v = v[:, :, 1]
                        pd.Series(
                            np.abs(v).mean(axis=0),
                            index=model[0].get_feature_names_out(),
                        ).to_csv(out / "shap_city1.csv")
                    except (ImportError, ValueError, AttributeError) as e:
                        print("SHAP unavailable", e)
        z = prob >= 0.5
        rows.append(
            dict(
                model=name,
                split=scheme,
                auc=m.roc_auc_score(y, prob),
                pr_auc=m.average_precision_score(y, prob),
                accuracy=m.accuracy_score(y, z),
                balanced=m.balanced_accuracy_score(y, z),
                precision=m.precision_score(y, z, zero_division=0),
                recall=m.recall_score(y, z),
                f1=m.f1_score(y, z),
                brier=m.brier_score_loss(y, prob),
                confusion=str(m.confusion_matrix(y, z).tolist()),
            )
        )
        observed, mean = calibration_curve(y, prob, n_bins=8, strategy="quantile")
        cal.extend((name, scheme, a, b) for a, b in zip(mean, observed))
    print(name, flush=True)
df = pd.DataFrame(rows).round(5)
df.to_csv(out / "ml.csv", index=False)
pd.DataFrame(
    city, columns=["model", "city", "train_share", "test_share", "predicted", "auc"]
).to_csv(out / "geographic.csv", index=False)
pd.DataFrame(importance, columns=["model", "fold", "feature", "auc_drop"]).to_csv(
    out / "importance.csv", index=False
)
curve = pd.DataFrame(cal, columns=["model", "split", "predicted", "observed"])
curve.to_csv(out / "calibration.csv", index=False)
fig, axes = plt.subplots(1, 2, figsize=(13, 6), layout="constrained")
df.pivot(index="model", columns="split", values="auc").plot.barh(
    ax=axes[0], color=["#147769", "#df964b", "#264660"]
)
axes[0].set(xlim=(0, 1), xlabel="Pooled out-of-fold ROC-AUC", ylabel="")
for key, g in curve[curve.model == "forest"].groupby("split"):
    axes[1].plot(g.predicted, g.observed, "o-", label=key)
axes[1].plot([0, 1], [0, 1], "k--")
axes[1].legend()
axes[1].set(
    xlabel="Predicted probability",
    ylabel="Observed share",
    title="Random forest calibration",
)
fig.savefig(out / "validation.png", dpi=300)
