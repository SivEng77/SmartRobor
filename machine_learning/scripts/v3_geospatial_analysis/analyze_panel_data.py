"""Unweighted descriptive survey analysis and strictly disjoint temporal experiment."""

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, roc_auc_score

r = Path("datasets/v3/source")
o = Path("reports/v3")
hist = []
for f in sorted(r.glob("*.dta")):
    d = pd.read_stata(f, convert_categoricals=False)
    for k in ["s4_16", "q2_6", "l1", "k30", "m1a", "d2", "d4", "b5"]:
        if k in d and (k != "d4" or "2024" in f.name):
            x = d[k].where(d[k] >= 0).dropna()
            hist.append(
                [
                    f.name,
                    k,
                    len(x),
                    x.median() if k != "m1a" else None,
                    x.mode().iloc[0] if len(x) else None,
                ]
            )
pd.DataFrame(
    hist, columns=["survey", "field", "valid", "median_native_units", "mode"]
).to_csv(o / "historical.csv", index=False)
d = pd.read_stata(next(r.glob("*2023_*dta")), convert_categoricals=False).copy()
assert not d.duplicated(["panelid", "year"]).any()
d.groupby(["year", "eligibility2023"]).size().to_csv(o / "followup.csv")
d.groupby(["year", "m1a"]).size().to_csv(o / "obstacles.csv")
d["sales"] = d._2016_2023_d2.where(d._2016_2023_d2 > 0)
d["employees"] = d.l1.where(d.l1 > 0)
d["finance"] = d.k30.where(d.k30.between(0, 4))


def pairs(y, z):
    a, b = [d[d.year == v].set_index("panelid") for v in (y, z)]
    m = (
        a[["employees", "finance", "sales"]]
        .join(b[["employees", "sales"]], rsuffix="_next", how="inner")
        .dropna(subset=["employees", "employees_next"])
    )
    m["change"] = m.employees_next - m.employees
    m["nominal_sales_change"] = m.sales_next - m.sales
    return m


a, b = pairs(2013, 2016), pairs(2016, 2023)
pd.concat([a, b], keys=["2013-16", "2016-23"]).groupby(level=0).agg(
    ["count", "median"]
).to_csv(o / "panel_summary.csv")
a = a[~a.index.isin(b.index)].dropna(subset=["finance"])
b = b.dropna(subset=["finance"])
assert not set(a.index) & set(b.index)


def xy(x):
    return np.c_[np.log(x.employees), x.finance], (x.change > 0).astype(int)


X, y = xy(a)
T, z = xy(b)
rows = []
for model in [DummyClassifier(strategy="prior"), LogisticRegression()]:
    model.fit(X, y)
    rows.append(
        {
            "model": type(model).__name__,
            "target": "permanent headcount increase",
            "train": "2013-16",
            "test": "2016-23",
            "n_train": len(a),
            "n_test": len(b),
            "firm_overlap": 0,
            "auc": roc_auc_score(z, model.predict_proba(T)[:, 1]),
            "balanced_accuracy": balanced_accuracy_score(z, model.predict(T)),
        }
    )
pd.DataFrame(rows).to_csv(o / "model_comparison.csv", index=False)
print(rows, d[d.eligibility2023.str.startswith("616.")].panelid.nunique())
