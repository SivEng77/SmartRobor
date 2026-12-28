"""Regenerate figures and conditional city uncertainty estimates."""

import matplotlib

matplotlib.use("Agg")
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.calibration import calibration_curve
from sklearn.metrics import (
    confusion_matrix,
    precision_recall_curve,
    roc_auc_score,
    roc_curve,
)

from scripts.shared.api_examples import financial
from src.financial_engine import Finance, calculate

r = Path("reports/v2")
sns.set_theme(
    style="whitegrid",
    palette=["#155178", "#079480", "#C96739", "#674FA1"],
    rc={"figure.figsize": (9, 5), "axes.spines.top": False, "axes.spines.right": False},
)


def save(name, title, x="", y=""):
    plt.title(title, loc="left", pad=15, fontweight="bold", color="#123856")
    if x:
        plt.xlabel(x)
    if y:
        plt.ylabel(y)
    plt.tight_layout()
    plt.savefig(r / (name + ".png"), dpi=300, bbox_inches="tight")
    plt.close()


def read(name):
    return pd.read_csv(r / (name + ".csv"))


cities = ["Battambang", "Phnom Penh", "Siem Reap", "Sihanoukville"]
a = pd.read_csv("datasets/v2/analytic.csv")
a.city.value_counts().sort_index().set_axis(cities).plot.bar(rot=0)
save("distribution", "Interviews with known profit status by city", y="Businesses")
a.isna().mean().mul(100).sort_values().plot.barh()
save(
    "missing",
    "Missing values after survey code validation",
    "Percent of analytic sample",
)
a.target.value_counts().sort_index().set_axis(["Loss or zero", "Profit"]).plot.bar(
    rot=0
)
save("classes", "Reported result for the last month", y="Businesses")
sns.heatmap(
    a[["age", "b10", "d10", "b1", "l2", "target"]].corr(method="spearman"),
    annot=True,
    cmap="vlag",
    center=0,
    fmt=".2f",
)
save("correlation", "Pairwise Spearman correlations in the analytic sample")
m = (
    read("comparison")
    .query("experiment=='D'")
    .pivot(index="model", columns="scheme", values="auc")
)
m.plot.barh(figsize=(10, 7))
plt.axvline(0.5, ls=":", color="gray")
plt.xlim(0, 1)
save("comparison", "Operating businesses with location included", "Mean fold ROC-AUC")
p = read("predictions")
z = p[p.model == "LogisticRegression"]
for code, fun, title, x, y in [
    ("roc", roc_curve, "ROC curves", "False positive rate", "True positive rate"),
    ("pr", precision_recall_curve, "Precision and recall", "Recall", "Precision"),
    (
        "calibration",
        calibration_curve,
        "Calibration by score bin",
        "Mean predicted probability",
        "Observed profit share",
    ),
]:
    for (scheme, model), part in p.groupby(["scheme", "model"]):
        u, v = fun(
            part.target,
            part.probability,
            **(dict(n_bins=5, strategy="uniform") if code == "calibration" else {}),
        )[:2]
        if code != "roc":
            u, v = v, u
        plt.plot(u, v, label=scheme + " / " + model)
    if code != "pr":
        plt.plot([0, 1], [0, 1], ls=":", color="gray")
    plt.legend(fontsize=9)
    save(code, title + " across pooled D validation predictions", x, y)
fig, axes = plt.subplots(1, 2, figsize=(9, 4))
for ax, (scheme, part) in zip(axes, z.groupby("scheme")):
    sns.heatmap(
        confusion_matrix(part.target, part.probability >= 0.5),
        fmt="d",
        annot=True,
        ax=ax,
        cmap="Blues",
        cbar=False,
    )
    ax.set(
        title=scheme + " folds",
        xlabel="Predicted profit class",
        ylabel="Observed class",
    )
fig.tight_layout()
fig.savefig(r / "confusion.png", dpi=300)
plt.close()
read("importance").groupby(["feature", "scheme"]).change.mean().unstack().plot.barh()
save(
    "importance",
    "Logistic regression with operating features",
    "Mean decrease in validation ROC-AUC after permutation",
)
rng = np.random.default_rng(42)
ci = []
for city, d in z[z.scheme == "city"].groupby("city"):
    t = d.target.to_numpy()
    v = d.probability.to_numpy()

    def draw():
        idx = np.concatenate(
            [rng.choice(i, len(i)) for i in [np.where(t == 0)[0], np.where(t == 1)[0]]]
        )
        return roc_auc_score(t[idx], v[idx])

    ci.append(
        [
            cities[city - 1],
            roc_auc_score(t, v),
            *np.quantile([draw() for _ in range(500)], [0.025, 0.975]),
        ]
    )
ci = pd.DataFrame(ci, columns=["city", "auc", "low", "high"])
ci.to_csv(r / "conditional_intervals.csv", index=False)
plt.errorbar(
    ci.city, ci.auc, yerr=[ci.auc - ci.low, ci.high - ci.auc], fmt="o", capsize=6
)
plt.axhline(0.5, color="gray", ls="--")
plt.ylim(0, 1)
save(
    "geography",
    "Held-out cities for logistic regression D",
    y="ROC-AUC with conditional 95% bootstrap intervals",
)
grid = pd.read_csv("datasets/v2/grid.csv")
sns.scatterplot(data=grid, x="east", y="north", hue="cluster", style="cluster")
save(
    "clusters",
    "Business composition in occupied 1 km cells",
    "UTM 48N easting (km)",
    "Northing (km)",
)
budgets = range(1000, 8500, 250)
plt.plot(
    budgets,
    [
        calculate(Finance(**(financial | dict(investment_budget=i))))[
            "remaining_available_budget"
        ]
        for i in budgets
    ],
)
plt.axhline(0, color="#C96739")
save(
    "budget",
    "Simulated café with a USD 1,000 emergency reserve",
    "Investment (USD)",
    "Remainder after capital requirements (USD)",
)
s = (
    read("sensitivity")
    .query("budget==5000")
    .pivot(index="preference", columns="category", values="suitability")
)
s.loc[[0, 5]].T.plot.bar(rot=0)
plt.legend(["Budget only", "Budget plus café preference"])
save("ranking", "Simulated options with USD 4,000 available", y="Suitability points")
s.plot(marker="o")
save(
    "sensitivity",
    "Effect of café preference on simulated suitability",
    "Preference weight out of 30 active points",
    "Suitability points",
)
plt.hist(read("latency").ms, bins=25)
save("latency", "Warm local recommendation calls", "Response time (ms)", "Requests")
print(ci)
