"""Phase 10: Generate all 17 Publication-Quality Research Figures (300 DPI PNG + SVG Vector)
under reports/v7_4/figures/ directly from verified experiment_registry.json and clean ISBS data.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.core.paths import resolve_project_root
from src.v7_4.preprocessing import build_clean_isbs_dataframe

# Accessible colorblind-safe Okabe-Ito academic palette
PALETTE = {
    "blue": "#0072B2",
    "orange": "#E69F00",
    "green": "#009E73",
    "red": "#D55E00",
    "purple": "#CC79A7",
    "sky": "#56B4E9",
    "yellow": "#F0E442",
    "dark": "#222222",
    "gray": "#777777",
}

plt.rcParams.update({
    "figure.dpi": 150,
    "savefig.dpi": 300,
    "font.size": 10,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "legend.frameon": True,
    "legend.facecolor": "white",
    "legend.framealpha": 0.9,
})


def _save(fig: plt.Figure, out_dir: Path, stem: str) -> dict[str, str]:
    png = out_dir / f"{stem}.png"
    svg = out_dir / f"{stem}.svg"
    fig.tight_layout()
    fig.savefig(png, dpi=300, bbox_inches="tight")
    fig.savefig(svg, bbox_inches="tight")
    plt.close(fig)
    return {"png": png.name, "svg": svg.name}


def generate_all_17_figures(root: Path | None = None) -> list[dict[str, str]]:
    """Generate all 17 publication-quality V7.4 research figures (PNG 300 DPI + SVG)."""
    base = resolve_project_root(root)
    rep_dir = base / "reports/v7_4"
    fig_dir = rep_dir / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    reg = json.loads((rep_dir / "experiment_registry.json").read_text(encoding="utf-8"))
    audit = reg["audit_summary"]
    city_df = pd.DataFrame(audit["city_quality_table"])
    mc_df = pd.DataFrame(reg["model_comparison"])
    gv_df = pd.DataFrame(reg["geographic_validation"])
    fi_df = pd.DataFrame(reg["feature_importance"])
    sens_df = pd.DataFrame(reg["duplicate_sensitivity_arms"])
    abl_df = pd.DataFrame(reg["feature_ablations"])
    lc_df = pd.DataFrame(reg["learning_curves"])
    df_clean = build_clean_isbs_dataframe(base)

    generated: list[dict[str, str]] = []

    # 1. Dataset source distribution (Cambodia data ecosystem log-scale bar chart)
    fig, ax = plt.subplots(figsize=(9, 4.6))
    sources = [
        ("MoC Activities", 120009, PALETTE["blue"]),
        ("MoC Companies", 30874, PALETTE["sky"]),
        ("OSM Mapped POIs", 18134, PALETTE["green"]),
        ("ISBS 2024 Raw", 1759, PALETTE["orange"]),
        ("ISBS Valid n7", 1515, PALETTE["red"]),
        ("RAG Corpus Chunks", 211, PALETTE["purple"]),
        ("Economic Census Prov.", 25, PALETTE["gray"]),
        ("Simulated Templates", 12, PALETTE["dark"]),
    ]
    labels = [s[0] for s in sources]
    vals = [s[1] for s in sources]
    cols = [s[2] for s in sources]
    y_pos = np.arange(len(labels))
    ax.barh(y_pos, vals, color=cols)
    ax.set_xscale("log")
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    ax.set_xlabel("Record Count (Log Scale)")
    ax.set_title("Fig 1. SmartRobor AI Cambodian Dataset Ecosystem (Verified Record Counts)")
    for i, v in enumerate(vals):
        ax.text(v * 1.15, i, f"{v:,}", va="center", fontsize=9)
    generated.append({"fig": "01_dataset_source_distribution"} | _save(fig, fig_dir, "01_dataset_source_distribution"))

    # 2. Data cleaning and filtering flow
    fig, ax = plt.subplots(figsize=(9, 4.2))
    flow = audit["filtering_flow"]
    stages = [f["stage"].split("(")[0].strip() for f in flow]
    counts = [f["rows"] for f in flow]
    bars = ax.bar(range(len(stages)), counts, color=[PALETTE["blue"], PALETTE["sky"], PALETTE["green"], PALETTE["orange"]], width=0.55)
    ax.set_xticks(range(len(stages)))
    ax.set_xticklabels(stages, rotation=15, ha="right", fontsize=8.5)
    ax.set_ylabel("Number of Survey Records")
    ax.set_ylim(0, max(counts) * 1.18)
    ax.set_title("Fig 2. ISBS 2024 Data Cleaning & Filtering Flow (1,759 Raw -> 1,515 Valid -> 1,237 Distinct)")
    for b, f in zip(bars, flow):
        drop_txt = f"\n(-{f['dropped']})" if f["dropped"] > 0 else ""
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 25, f"{f['rows']:,}{drop_txt}", ha="center", va="bottom", fontsize=9, fontweight="bold")
    generated.append({"fig": "02_data_cleaning_flow"} | _save(fig, fig_dir, "02_data_cleaning_flow"))

    # 3. Missing values by city (exposing city-confounded missingness!)
    fig, ax = plt.subplots(figsize=(8.8, 4.6))
    cities = city_df["city"].tolist()
    x = np.arange(len(cities))
    w = 0.19
    for idx, (col, lbl, clr) in enumerate([
        ("dk_n7_pct", "Target n7 DK (-9)", PALETTE["red"]),
        ("miss_k11e_pct", "Digital Pay (k11e)", PALETTE["blue"]),
        ("miss_d10_pct", "Op. Hours (d10)", PALETTE["orange"]),
        ("miss_l2_pct", "Family Workers (l2)", PALETTE["green"]),
    ]):
        ax.bar(x + (idx - 1.5) * w, city_df[col], width=w, label=lbl, color=clr)
    ax.set_xticks(x)
    ax.set_xticklabels(cities)
    ax.set_ylabel("Missing / Don't Know Rate (%)")
    ax.set_title("Fig 3. City-Confounded Missingness & Target Non-Response Rates (ISBS 2024)")
    ax.legend(loc="upper right", fontsize=8.5)
    generated.append({"fig": "03_missing_values_by_city"} | _save(fig, fig_dir, "03_missing_values_by_city"))

    # 4. Target distribution by city (Unweighted + Wilson 95% CI vs Official wmedian Weighted + Breakdown)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.5))
    x = np.arange(len(cities))
    unw = city_df["unweighted_profit_rate"].to_numpy() * 100
    wmed = city_df["wmedian_profit_rate"].to_numpy() * 100
    yerr_lo = (city_df["unweighted_profit_rate"] - city_df["wilson_95ci_lo"]).to_numpy() * 100
    yerr_hi = (city_df["wilson_95ci_hi"] - city_df["unweighted_profit_rate"]).to_numpy() * 100
    ax1.bar(x - 0.18, unw, width=0.34, yerr=[yerr_lo, yerr_hi], capsize=4, color=PALETTE["blue"], label="Unweighted (95% Wilson CI)")
    ax1.bar(x + 0.18, wmed, width=0.34, color=PALETTE["orange"], label="World Bank wmedian Weighted")
    ax1.set_xticks(x)
    ax1.set_xticklabels(cities, rotation=12)
    ax1.set_ylabel("Profitable Rate (%)")
    ax1.set_ylim(0, 108)
    ax1.set_title("A. Profit Rate: Unweighted vs wmedian Weighted")
    ax1.legend(fontsize=8)
    for i, (u, wm) in enumerate(zip(unw, wmed)):
        ax1.text(i - 0.18, u + yerr_hi[i] + 2, f"{u:.1f}%", ha="center", fontsize=8)

    p_pct = city_df["profit_count"] / city_df["valid_n7"] * 100
    z_pct = city_df["zero_profit_pct_of_valid"]
    l_pct = city_df["loss_pct_of_valid"]
    ax2.bar(x, p_pct, color=PALETTE["green"], label="Profit (n7=1)")
    ax2.bar(x, z_pct, bottom=p_pct, color=PALETTE["sky"], label="Zero Profit (n7=3)")
    ax2.bar(x, l_pct, bottom=p_pct + z_pct, color=PALETTE["red"], label="Loss (n7=2)")
    ax2.set_xticks(x)
    ax2.set_xticklabels(cities, rotation=12)
    ax2.set_ylabel("Share of Valid n7 Responses (%)")
    ax2.set_ylim(0, 108)
    ax2.set_title("B. Exact n7 Composition (Siem Reap = 89.4% Zero Profit)")
    ax2.legend(fontsize=8, loc="upper right")
    fig.suptitle("Fig 4. Target Distribution by City (Chi2 = 622.35, Cramer's V = 0.6409)", fontweight="bold")
    generated.append({"fig": "04_target_distribution_by_city"} | _save(fig, fig_dir, "04_target_distribution_by_city"))

    # 5. Business activity distribution by city
    fig, ax = plt.subplots(figsize=(8.6, 4.4))
    ct_act = pd.crosstab(df_clean["city_name"], df_clean["a41a1"], normalize="index") * 100
    ct_act = ct_act.reindex(cities)
    act_names = {1.0: "Making Goods (Mfg)", 2.0: "Re-selling Goods", 3.0: "Services"}
    bot = np.zeros(len(cities))
    for code, clr in [(1.0, PALETTE["purple"]), (2.0, PALETTE["blue"]), (3.0, PALETTE["green"])]:
        vals = ct_act[code].to_numpy() if code in ct_act.columns else np.zeros(len(cities))
        ax.bar(x, vals, bottom=bot, label=act_names[code], color=clr, width=0.55)
        bot += vals
    ax.set_xticks(x)
    ax.set_xticklabels(cities)
    ax.set_ylabel("Percentage of Businesses (%)")
    ax.set_title("Fig 5. Business Activity Composition (a41a1) Across the 4 Survey Cities")
    ax.legend(loc="upper right")
    generated.append({"fig": "05_business_activity_distribution"} | _save(fig, fig_dir, "05_business_activity_distribution"))

    # 6. Duplicate record sensitivity analysis (Phase 2)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.5))
    dup_city = audit["duplicate_audit"]["by_city"]
    dist_c = [dup_city[c]["distinct_analytic_rows"] for c in cities]
    coll_c = [dup_city[c]["exact_analytic_dups"] for c in cities]
    ax1.bar(x, dist_c, label="Distinct 10-Col Rows", color=PALETTE["blue"])
    ax1.bar(x, coll_c, bottom=dist_c, label="Colliding Legitimate Rows (278 total)", color=PALETTE["orange"])
    ax1.set_xticks(x)
    ax1.set_xticklabels(cities, rotation=12)
    ax1.set_ylabel("Valid Interview Count (0 duplicate idstd)")
    ax1.set_title("A. Feature-Projection Collisions by City")
    ax1.legend(fontsize=8)

    arm_lbls = ["A: Orig 1,515", "B: 0 Dup IDs", "C: Dedup 1,237", "D1: Grp Sig", "D2: Grp Block"]
    xa = np.arange(len(sens_df))
    ax2.bar(xa - 0.18, sens_df["xgb_cv_roc_auc"], width=0.34, color=PALETTE["blue"], label="XGBoost CV ROC-AUC")
    ax2.bar(xa + 0.18, sens_df["xgb_loco_pooled_auc"], width=0.34, color=PALETTE["red"], label="XGBoost LOCO Pooled AUC")
    ax2.axhline(0.5, ls="--", color=PALETTE["gray"], lw=1)
    ax2.set_xticks(xa)
    ax2.set_xticklabels(arm_lbls, rotation=18, ha="right", fontsize=8.5)
    ax2.set_ylim(0, 1.0)
    ax2.set_ylabel("ROC-AUC")
    ax2.set_title("B. Duplicate Sensitivity Arms (CV vs LOCO)")
    ax2.legend(fontsize=8)
    fig.suptitle("Fig 6. Duplicate Record Diagnosis & Sensitivity Analysis (0 Duplicate Interviews)", fontweight="bold")
    generated.append({"fig": "06_duplicate_record_analysis"} | _save(fig, fig_dir, "06_duplicate_record_analysis"))

    # 7. Feature distributions (clean experience, age, workers, log10(d4) exposing Battambang scale anomaly!)
    fig, axes = plt.subplots(2, 2, figsize=(10.5, 7.2))
    for ax, col, title, xlabel in [
        (axes[0, 0], "b10", "Owner Years of Experience (b10)", "Years"),
        (axes[0, 1], "age", "Business Age (2024 - b3)", "Years"),
        (axes[1, 0], "sc2", "Total Workers Last Month (sc2)", "Workers"),
        (axes[1, 1], "d10", "Weekly Operating Hours (d10)", "Hours / Week"),
    ]:
        data_by_c = [df_clean.loc[df_clean["city_name"] == c, col].dropna().to_numpy() for c in cities]
        bp = ax.boxplot(data_by_c, tick_labels=cities, patch_artist=True, showfliers=False)
        for patch, clr in zip(bp["boxes"], [PALETTE["blue"], PALETTE["sky"], PALETTE["orange"], PALETTE["green"]]):
            patch.set_facecolor(clr)
            patch.set_alpha(0.7)
        ax.set_title(title)
        ax.set_ylabel(xlabel)
        ax.tick_params(axis="x", rotation=10)
    fig.suptitle("Fig 7. Clean Feature Distributions Across the 4 Cambodian Cities (Outliers Clipped for Display)", fontweight="bold")
    generated.append({"fig": "07_feature_distributions"} | _save(fig, fig_dir, "07_feature_distributions"))

    # 8. Model performance comparison (8 algorithms on pre-startup features)
    pre_mc = mc_df[mc_df["feature_set"] == "6_pre_startup_compatible"].copy()
    core_models = [
        "DummyClassifier", "LogisticRegression_Default", "LogisticRegression_Regularized",
        "DecisionTree", "RandomForest_Default", "ExtraTrees",
        "XGBoost_Default", "XGBoost_NestedTuned", "XGBoost_Calibrated", "LightGBM", "CatBoost",
    ]
    sub_mc = pre_mc[pre_mc["model_name"].isin(core_models)].copy()
    fig, ax = plt.subplots(figsize=(10.5, 5.2))
    xm = np.arange(len(sub_mc))
    ax.bar(xm - 0.25, sub_mc["skf5_roc_auc"], width=0.24, color=PALETTE["blue"], label="Stratified 5-Fold ROC-AUC")
    ax.bar(xm, sub_mc["loco_mean_city_roc_auc"], width=0.24, color=PALETTE["orange"], label="LOCO Mean City ROC-AUC")
    ax.bar(xm + 0.25, sub_mc["loco_pooled_roc_auc"], width=0.24, color=PALETTE["red"], label="LOCO Pooled ROC-AUC")
    ax.axhline(0.5, ls="--", color=PALETTE["gray"], lw=1.2, label="Random Chance (0.50)")
    ax.set_xticks(xm)
    ax.set_xticklabels(sub_mc["model_name"], rotation=28, ha="right", fontsize=8.5)
    ax.set_ylim(0, 0.95)
    ax.set_ylabel("ROC-AUC")
    ax.set_title("Fig 8. 8-Algorithm Performance Comparison (Pre-Startup-Compatible Features)")
    ax.legend(loc="upper right", fontsize=8.5)
    generated.append({"fig": "08_model_performance_comparison"} | _save(fig, fig_dir, "08_model_performance_comparison"))

    # 9. Random vs Geographic validation across Feature Ablations
    fig, ax = plt.subplots(figsize=(10.0, 4.8))
    xa = np.arange(len(abl_df))
    ax.bar(xa - 0.2, abl_df["xgb_stratified_5f_auc"], width=0.26, color=PALETTE["blue"], label="XGBoost Stratified 5-Fold")
    loco_p = abl_df["xgb_loco_pooled_auc"].fillna(0)
    loco_m = abl_df["xgb_loco_mean_city_auc"].fillna(0)
    ax.bar(xa + 0.06, loco_m, width=0.26, color=PALETTE["orange"], label="XGBoost LOCO Mean City")
    ax.bar(xa + 0.32, loco_p, width=0.26, color=PALETTE["red"], label="XGBoost LOCO Pooled")
    ax.axhline(0.5, ls="--", color=PALETTE["gray"], lw=1)
    ax.set_xticks(xa + 0.06)
    ax.set_xticklabels(abl_df["feature_set"], rotation=22, ha="right", fontsize=8.5)
    ax.set_ylim(0, 1.0)
    ax.set_ylabel("ROC-AUC")
    ax.set_title("Fig 9. Random Stratified CV vs Leave-One-City-Out Across All 7 Feature Ablation Sets")
    ax.legend(loc="upper right", fontsize=8.5)
    generated.append({"fig": "09_random_vs_geographic_validation"} | _save(fig, fig_dir, "09_random_vs_geographic_validation"))

    # 10. ROC curves (Pre-Startup Features: Stratified vs LOCO)
    curves_pre = reg["curves"]["6_pre_startup_compatible"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.0, 4.6))
    for mname, clr in [
        ("LogisticRegression_Default", PALETTE["blue"]),
        ("RandomForest_Default", PALETTE["green"]),
        ("XGBoost_Default", PALETTE["red"]),
        ("LightGBM", PALETTE["orange"]),
        ("CatBoost", PALETTE["purple"]),
    ]:
        if mname not in curves_pre:
            continue
        c = curves_pre[mname]
        ax1.plot(c["skf_roc"]["fpr"], c["skf_roc"]["tpr"], label=f"{mname.replace('_Default','')} (AUC={c['skf_roc']['auc']:.3f})", color=clr, lw=1.8)
        ax2.plot(c["loco_roc"]["fpr"], c["loco_roc"]["tpr"], label=f"{mname.replace('_Default','')} (AUC={c['loco_roc']['auc']:.3f})", color=clr, lw=1.8)
    for ax, ttl in [(ax1, "A. Stratified 5-Fold CV ROC"), (ax2, "B. Leave-One-City-Out Pooled ROC")]:
        ax.plot([0, 1], [0, 1], "k--", lw=1, alpha=0.6)
        ax.set_xlabel("False Positive Rate")
        ax.set_ylabel("True Positive Rate")
        ax.set_title(ttl)
        ax.legend(fontsize=8, loc="lower right")
    fig.suptitle("Fig 10. ROC Curves on Pre-Startup Features: Random CV vs Unseen-City LOCO", fontweight="bold")
    generated.append({"fig": "10_roc_curves"} | _save(fig, fig_dir, "10_roc_curves"))

    # 11. Precision-Recall curves (LOCO on Pre-Startup Features)
    fig, ax = plt.subplots(figsize=(7.2, 4.8))
    base_rate = float(df_clean["target"].mean())
    ax.axhline(base_rate, ls="--", color=PALETTE["gray"], lw=1.2, label=f"No-Skill Baseline ({base_rate:.3f})")
    for mname, clr in [
        ("LogisticRegression_Default", PALETTE["blue"]),
        ("RandomForest_Default", PALETTE["green"]),
        ("XGBoost_Default", PALETTE["red"]),
        ("LightGBM", PALETTE["orange"]),
        ("CatBoost", PALETTE["purple"]),
    ]:
        if mname in curves_pre:
            pr = curves_pre[mname]["loco_pr"]
            ax.plot(pr["recall"], pr["precision"], label=f"{mname.replace('_Default','')} (AP={pr['ap']:.3f})", color=clr, lw=1.8)
    ax.set_xlabel("Recall")
    ax.set_ylabel("Precision")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.05)
    ax.set_title("Fig 11. Precision-Recall Curves Under Leave-One-City-Out Validation")
    ax.legend(fontsize=8.5, loc="lower left")
    generated.append({"fig": "11_precision_recall_curves"} | _save(fig, fig_dir, "11_precision_recall_curves"))

    # 12. Confusion Matrices (LOCO Pooled: Logistic Regression vs XGBoost on Pre-Startup)
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.2))
    for ax, mname, ttl in [
        (axes[0], "LogisticRegression_Default", "Logistic Regression (LOCO Pooled)"),
        (axes[1], "XGBoost_Default", "XGBoost Default (LOCO Pooled)"),
    ]:
        cm = np.array(curves_pre[mname]["loco_cm"])
        im = ax.imshow(cm, cmap="Blues")
        ax.set_xticks([0, 1]); ax.set_yticks([0, 1])
        ax.set_xticklabels(["Pred Non-Profit", "Pred Profit"])
        ax.set_yticklabels(["True Non-Profit", "True Profit"])
        ax.set_title(ttl)
        for r in range(2):
            for c_i in range(2):
                ax.text(c_i, r, f"{cm[r, c_i]:,}", ha="center", va="center", color="white" if cm[r, c_i] > cm.max() / 2 else "black", fontsize=12, fontweight="bold")
    fig.suptitle("Fig 12. Confusion Matrices Under Leave-One-City-Out Validation (n = 1,515)", fontweight="bold")
    generated.append({"fig": "12_confusion_matrices"} | _save(fig, fig_dir, "12_confusion_matrices"))

    # 13. Calibration Curves (LOCO: Default vs Calibrated)
    fig, ax = plt.subplots(figsize=(7.2, 4.8))
    ax.plot([0, 1], [0, 1], "k--", lw=1.2, label="Perfect Calibration")
    for mname, clr in [
        ("LogisticRegression_Default", PALETTE["blue"]),
        ("XGBoost_Default", PALETTE["red"]),
        ("XGBoost_Calibrated", PALETTE["green"]),
        ("RandomForest_Default", PALETTE["orange"]),
    ]:
        if mname in curves_pre:
            cal = curves_pre[mname]["loco_cal"]
            ax.plot(cal["prob_pred"], cal["prob_true"], marker="o", lw=1.8, color=clr, label=f"{mname} (Brier={cal['brier']:.3f}, ECE={cal['ece']:.3f})")
    ax.set_xlabel("Mean Predicted Probability")
    ax.set_ylabel("Observed Fraction of Positives")
    ax.set_title("Fig 13. Probability Calibration Curves (LOCO Unseen-City Predictions)")
    ax.legend(fontsize=8.5, loc="upper left")
    generated.append({"fig": "13_calibration_curves"} | _save(fig, fig_dir, "13_calibration_curves"))

    # 14. Feature Importance (TreeSHAP & Permutation Importance on Pre-Startup & Analytic V2)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 4.8))
    fi_ana = fi_df[fi_df["feature_set"] == "4_analytic_v2_no_city"].sort_values("shap_mean_abs", ascending=True)
    fi_pre = fi_df[fi_df["feature_set"] == "6_pre_startup_compatible"].sort_values("shap_mean_abs", ascending=True).tail(10)
    ax1.barh(fi_ana["feature"], fi_ana["shap_mean_abs"], color=PALETTE["blue"], label="Mean |SHAP|")
    ax1.set_xlabel("Mean |SHAP Value| (Log-Odds Impact)")
    ax1.set_title("A. Analytic V2 Features (No City)")
    ax2.barh(fi_pre["feature"], fi_pre["shap_mean_abs"], color=PALETTE["green"], label="Mean |SHAP|")
    ax2.set_xlabel("Mean |SHAP Value| (Log-Odds Impact)")
    ax2.set_title("B. Top 10 Pre-Startup-Compatible Features")
    fig.suptitle("Fig 14. Held-Out XGBoost TreeSHAP Feature Importance (Associative, Not Causal)", fontweight="bold")
    generated.append({"fig": "14_feature_importance"} | _save(fig, fig_dir, "14_feature_importance"))

    # 15. Geographic performance comparison across the 4 held-out cities
    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    gv_pre = gv_df[(gv_df["feature_set"] == "6_pre_startup_compatible") & (gv_df["model_name"].isin(["LogisticRegression_Default", "RandomForest_Default", "XGBoost_Default", "LightGBM", "CatBoost"]))]
    piv = gv_pre.pivot(index="held_out_city", columns="model_name", values="roc_auc").reindex(cities)
    xc = np.arange(len(cities))
    m_cols = list(piv.columns)
    w = 0.15
    clrs = [PALETTE["blue"], PALETTE["green"], PALETTE["red"], PALETTE["orange"], PALETTE["purple"]]
    for idx, (mc_name, clr) in enumerate(zip(m_cols, clrs)):
        ax.bar(xc + (idx - 2) * w, piv[mc_name], width=w, label=mc_name.replace("_Default", ""), color=clr)
    ax.axhline(0.5, ls="--", color=PALETTE["gray"], lw=1.2)
    ax.set_xticks(xc)
    ax.set_xticklabels(cities)
    ax.set_ylim(0, 0.9)
    ax.set_ylabel("Held-Out City ROC-AUC")
    ax.set_title("Fig 15. Per-City Leave-One-City-Out ROC-AUC (Pre-Startup Features)")
    ax.legend(fontsize=8, ncol=3, loc="upper right")
    generated.append({"fig": "15_geographic_performance_comparison"} | _save(fig, fig_dir, "15_geographic_performance_comparison"))

    # 16. Learning Curves (XGBoost vs Logistic Regression on Pre-Startup Features)
    fig, ax = plt.subplots(figsize=(8.0, 4.6))
    ax.plot(lc_df["n_train"], lc_df["xgb_train_auc"], "o--", color=PALETTE["red"], label="XGBoost Train AUC")
    ax.plot(lc_df["n_train"], lc_df["xgb_val_auc"], "o-", color=PALETTE["red"], lw=2, label="XGBoost 5-Fold Val AUC")
    ax.plot(lc_df["n_train"], lc_df["lr_train_auc"], "s--", color=PALETTE["blue"], label="LogReg Train AUC")
    ax.plot(lc_df["n_train"], lc_df["lr_val_auc"], "s-", color=PALETTE["blue"], lw=2, label="LogReg 5-Fold Val AUC")
    ax.set_xlabel("Training Sample Size (n)")
    ax.set_ylabel("ROC-AUC")
    ax.set_ylim(0.5, 1.02)
    ax.set_title("Fig 16. Learning Curves on Pre-Startup Features (Overfitting Gap & Sample Saturation)")
    ax.legend(fontsize=8.5)
    generated.append({"fig": "16_learning_curves"} | _save(fig, fig_dir, "16_learning_curves"))

    # 17. Generalization Gap Analysis (Train vs Random CV vs Spatial Block vs LOCO Pooled)
    fig, ax = plt.subplots(figsize=(10.2, 4.8))
    gap_models = ["LogisticRegression_Default", "DecisionTree", "RandomForest_Default", "ExtraTrees", "XGBoost_Default", "LightGBM", "CatBoost"]
    g_sub = pre_mc[pre_mc["model_name"].isin(gap_models)].copy()
    xg = np.arange(len(g_sub))
    ax.plot(xg, g_sub["skf5_train_auc"], "o-", color=PALETTE["dark"], lw=2, label="Training Fold AUC")
    ax.plot(xg, g_sub["skf5_roc_auc"], "s-", color=PALETTE["blue"], lw=2, label="Stratified 5-Fold Val AUC")
    ax.plot(xg, g_sub["group_square_roc_auc"], "^-", color=PALETTE["green"], lw=2, label="Spatial-Block GroupKFold AUC")
    ax.plot(xg, g_sub["loco_mean_city_roc_auc"], "d-", color=PALETTE["orange"], lw=2, label="LOCO Mean City AUC")
    ax.plot(xg, g_sub["loco_pooled_roc_auc"], "v-", color=PALETTE["red"], lw=2.2, label="LOCO Pooled Unseen-City AUC")
    ax.axhline(0.5, ls="--", color=PALETTE["gray"], lw=1)
    ax.set_xticks(xg)
    ax.set_xticklabels([m.replace("_Default", "") for m in g_sub["model_name"]], rotation=20, ha="right")
    ax.set_ylim(0.25, 1.02)
    ax.set_ylabel("ROC-AUC")
    ax.set_title("Fig 17. Generalization Gap Spectrum: Training -> Random CV -> Spatial Block -> Unseen City")
    ax.legend(fontsize=8.2, loc="lower left")
    generated.append({"fig": "17_generalization_gap_analysis"} | _save(fig, fig_dir, "17_generalization_gap_analysis"))

    return generated


__all__ = ["generate_all_17_figures"]
