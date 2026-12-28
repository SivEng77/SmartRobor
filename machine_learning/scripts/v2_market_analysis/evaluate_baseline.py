import os

os.environ["OMP_NUM_THREADS"] = "2"
import joblib
import numpy as np
import pandas as pd
from fastapi.testclient import TestClient
from sklearn.metrics import silhouette_score
from sklearn.model_selection import (
    LeaveOneGroupOut,
    StratifiedKFold,
    cross_validate,
    train_test_split,
)

from api.main import app

c = TestClient(
    app,
    headers={"Authorization": "Bearer " + os.getenv("SMARTROBOR_TOKEN", "")}
    if os.getenv("SMARTROBOR_TOKEN")
    else {},
)
print(
    [c.get(x).status_code for x in ["/", "/health", "/categories", "/provinces"]],
    c.post("/recommend", json={}).text[:500],
)
d = pd.read_csv("datasets/processed/business_features.csv")
from pathlib import Path

raw = pd.read_stata(
    next(Path("datasets/raw").glob("*.dta")), convert_categoricals=False
)
raw = raw[raw.n7.isin([1, 2, 3]) & (raw.b10 >= 0)]
assert np.array_equal(
    raw[["city", "a41a1", "b10", "n7"]].values,
    d[["city", "business_type", "experience", "profit_status"]].values,
)
assert np.array_equal(raw.n7 == 1, d.target)
a, b = train_test_split(d, test_size=0.2, stratify=d.target, random_state=42)
for n in [
    "profitability",
    "decision_tree",
    "random_forest",
    "improved_profitability",
    "xgboost",
]:
    m = joblib.load("models/" + n + "_model.pkl")
    if "n_jobs" in m[-1].get_params():
        m[-1].set_params(n_jobs=2)
    for cv in [StratifiedKFold(5, shuffle=True, random_state=42)] + (
        [LeaveOneGroupOut()] if n.startswith("im") else []
    ):
        r = cross_validate(
            m,
            a[m.feature_names_in_],
            a.target,
            groups=a.city if isinstance(cv, LeaveOneGroupOut) else None,
            cv=cv,
            scoring=["accuracy", "roc_auc"],
        )
        print(n, r["test_accuracy"].mean(), r["test_roc_auc"].mean(), r["test_roc_auc"])
m = joblib.load("models/business_clustering_model.pkl")
x = m["grid_counts"]
print(
    x.shape, silhouette_score(np.sqrt(x.div(x.sum(axis=1), axis=0)), m["model"].labels_)
)
