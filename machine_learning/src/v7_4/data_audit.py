"""Phases 1, 2, 3 & 9: World Bank Cambodia ISBS 2024 Raw Dataset Audit, Duplicate Diagnosis,
Geographic Data Quality Statistics & Cambodian Dataset Utilization Matrix.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from src.core.paths import resolve_project_root

CITY_CODE_MAP: dict[int, str] = {
    1: "Battambang",
    2: "Phnom Penh",
    3: "Siem Reap",
    4: "Sihanoukville",
}

SPECIAL_MISSING_CODES: tuple[int, ...] = (-9, -8, -7, -6, -5)


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """Compute 95% Wilson score confidence interval for a binomial proportion."""
    if n <= 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1.0 + (z**2) / n
    center = (p + (z**2) / (2.0 * n)) / denom
    half = (z / denom) * np.sqrt((p * (1.0 - p) + (z**2) / (4.0 * n)) / n)
    return (round(float(max(0.0, center - half)), 4), round(float(min(1.0, center + half)), 4))


def load_raw_isbs(root: Path | None = None) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, str], dict[str, Any]]:
    """Load raw World Bank Cambodia ISBS 2024 Stata .dta (numeric + labeled + metadata) read-only."""
    base = resolve_project_root(root)
    dta_path = base / "datasets/raw/Cambodia-2024-ISBS-full-data.dta"
    with pd.io.stata.StataReader(dta_path) as sr:
        var_labels = sr.variable_labels()
        val_labels = sr.value_labels()
    df_num = pd.read_stata(dta_path, convert_categoricals=False)
    df_cat = pd.read_stata(dta_path, convert_categoricals=True)
    return df_num, df_cat, var_labels, val_labels


def load_analytic_v2(root: Path | None = None) -> pd.DataFrame:
    """Load existing V2 analytical table read-only."""
    base = resolve_project_root(root)
    return pd.read_csv(base / "datasets/v2/analytic.csv")


def compute_smd(x1: np.ndarray, x2: np.ndarray) -> float:
    """Compute Standardized Mean Difference (Cohen's d / SMD) between two numeric samples."""
    x1 = x1[~np.isnan(x1)]
    x2 = x2[~np.isnan(x2)]
    if len(x1) < 2 or len(x2) < 2:
        return float("nan")
    s1, s2 = float(np.var(x1, ddof=1)), float(np.var(x2, ddof=1))
    pooled = np.sqrt((s1 + s2) / 2.0)
    if pooled == 0.0:
        return 0.0
    return round(float((np.mean(x1) - np.mean(x2)) / pooled), 4)


def compute_psi(expected: np.ndarray, actual: np.ndarray, bins: int = 8) -> float:
    """Compute Population Stability Index (PSI) measuring numeric feature distribution shift."""
    e = expected[~np.isnan(expected)]
    a = actual[~np.isnan(actual)]
    if len(e) < 5 or len(a) < 5:
        return float("nan")
    quantiles = np.unique(np.quantile(e, np.linspace(0, 1, bins + 1)))
    if len(quantiles) < 3:
        return 0.0
    quantiles[0] = -np.inf
    quantiles[-1] = np.inf
    e_cnt, _ = np.histogram(e, bins=quantiles)
    a_cnt, _ = np.histogram(a, bins=quantiles)
    e_pct = np.clip(e_cnt / max(1, e_cnt.sum()), 1e-4, 1.0)
    a_pct = np.clip(a_cnt / max(1, a_cnt.sum()), 1e-4, 1.0)
    return round(float(np.sum((a_pct - e_pct) * np.log(a_pct / e_pct))), 4)


def run_phase1_3_audit(root: Path | None = None) -> dict[str, Any]:
    """Execute complete Phase 1 (raw .dta), Phase 2 (duplicates), and Phase 3 (geographic quality) audit."""
    base = resolve_project_root(root)
    df_num, df_cat, var_labels, val_labels = load_raw_isbs(base)
    df_ana = load_analytic_v2(base)

    # Canonicalize city display name
    df_num = df_num.copy()
    df_num["city_name"] = df_num["city"].map(CITY_CODE_MAP)

    # Phase 1: Exact 1,759 -> 1,515 filtering flow
    n7_valid_mask = df_num["n7"].isin([1, 2, 3])
    valid_raw = df_num.loc[n7_valid_mask].reset_index(drop=True)
    valid_raw["target"] = (valid_raw["n7"] == 1).astype(int)
    valid_raw["age"] = np.where(valid_raw["b3"] > 1900, 2024 - valid_raw["b3"], np.nan)

    filtering_flow = [
        {"stage": "1. Raw ISBS 2024 interviews (Cambodia-2024-ISBS-full-data.dta)", "rows": int(len(df_num)), "dropped": 0, "reason": "Full World Bank CAPI survey across 4 cities (July–Oct 2024)"},
        {"stage": "2. Exclude n7 == -9 ('Don't know (spontaneous)')", "rows": int(n7_valid_mask.sum()), "dropped": int((~n7_valid_mask).sum()), "reason": "Target n7 missing/unknown cannot be assigned profit vs non-profit"},
        {"stage": "3. Analytic V2 projection (9 features + target)", "rows": int(len(df_ana)), "dropped": 0, "reason": "Matches valid_n7 rows 1:1 (age = 2024 - b3 exact on 1,514/1,514 valid b3)"},
        {"stage": "4. Exact 10-column analytical deduplication (sensitivity Arm C)", "rows": int(len(df_ana.drop_duplicates())), "dropped": int(df_ana.duplicated().sum()), "reason": "278 rows share identical coarse 9-feature+target tuple despite unique idstd"},
    ]

    # Verified variable definitions (10 analytic columns)
    analytic_var_defs = {
        "city": {"official_label": var_labels.get("city", ""), "source": "Raw .dta", "values": "1=Battambang, 2=Phnom Penh, 3=Siem Reap, 4=Sihanoukville"},
        "a41a1": {"official_label": var_labels.get("a41a1", ""), "source": "Raw .dta", "values": "1=Making goods (Manufacturing), 2=Re-selling goods (Services), 3=Provision of services"},
        "b10": {"official_label": var_labels.get("b10", ""), "source": "Raw .dta", "values": "Numeric years; -9=Don't know (61 raw / 55 in valid_n7 -> NaN)"},
        "age": {"official_label": "Derived: 2024 - b3 ('Year this Business or activity originally Started')", "source": "Derived in V2", "values": "Years (0–34); 1 row b3=-9 -> NaN"},
        "b1": {"official_label": var_labels.get("b1", ""), "source": "Raw .dta", "values": "Integer owners (1–6 in valid_n7)"},
        "ir4": {"official_label": var_labels.get("ir4", ""), "source": "Raw .dta", "values": "1=Yes, 2=No; -9=Don't know (8 in valid_n7 -> NaN)"},
        "k11e": {"official_label": var_labels.get("k11e", ""), "source": "Raw .dta", "values": "1=Yes, 2=No; structural skip/missing in 699/1,515 (46.1%)"},
        "d10": {"official_label": var_labels.get("d10", ""), "source": "Raw .dta", "values": "Weekly hours of normal operation (NOT sales!); missing in 557/1,515 (36.8%)"},
        "l2": {"official_label": var_labels.get("l2", ""), "source": "Raw .dta", "values": "Family members who worked last month; -9=Don't know (137 in valid_n7 -> NaN)"},
        "n7": {"official_label": var_labels.get("n7", ""), "source": "Raw .dta (target = n7==1)", "values": "1=Profit (978), 2=Loss (21), 3=Zero profit (516), -9=Don't know (244)"},
    }

    # Phase 2: Duplicate Investigation
    non_id_cols = [c for c in valid_raw.columns if c not in ("idstd", "id", "city_name", "target", "age")]
    feat_cols = [c for c in df_ana.columns if c != "target"]
    grp_feat = df_ana.groupby(feat_cols, dropna=False)["target"].nunique()
    conflicting_groups = int((grp_feat > 1).sum())
    conflicting_rows = int(df_ana.groupby(feat_cols, dropna=False).filter(lambda g: g["target"].nunique() > 1).shape[0])

    # Check duplicate collision rate by city
    df_ana_city = df_ana.copy()
    df_ana_city["city_name"] = df_ana_city["city"].map(CITY_CODE_MAP)
    dup_by_city = {}
    for cname, g in df_ana_city.groupby("city_name"):
        dup_by_city[cname] = {
            "rows": int(len(g)),
            "exact_analytic_dups": int(g.duplicated().sum()),
            "distinct_analytic_rows": int(len(g.drop_duplicates())),
            "dup_pct": round(100.0 * float(g.duplicated().mean()), 2),
        }

    duplicate_audit = {
        "raw_total_interviews": int(len(df_num)),
        "unique_idstd": int(df_num["idstd"].nunique()),
        "unique_firm_id": int(df_num["id"].nunique()),
        "confirmed_duplicate_interviews": int(len(df_num) - df_num["idstd"].nunique()),
        "valid_raw_full_row_duplicates": int(valid_raw.duplicated(subset=non_id_cols).sum()),
        "analytic_exact_row_duplicates": int(df_ana.duplicated().sum()),
        "analytic_feature_only_duplicates": int(df_ana.duplicated(subset=feat_cols).sum()),
        "conflicting_target_feature_groups": conflicting_groups,
        "rows_in_conflicting_feature_groups": conflicting_rows,
        "unique_id_square_valid": int(valid_raw["id_square"].nunique()),
        "unique_id_cluster_valid": int(valid_raw["id_cluster"].nunique()),
        "by_city": dup_by_city,
        "scientific_conclusion": (
            "Zero duplicated interviews exist (1,759/1,759 unique idstd; 0 full-row duplicates across 190 raw columns). "
            "All 278 repeated rows in analytic.csv are legitimate distinct informal businesses whose coarse 9-feature "
            "projections collided, including 34 feature groups (127 rows) with opposite targets."
        ),
    }

    # Phase 3: Geographic Data Quality & Statistical Comparisons
    city_rows = []
    for code, cname in CITY_CODE_MAP.items():
        g_raw = df_num[df_num["city"] == code]
        gv = valid_raw[valid_raw["city"] == code]
        ga = df_ana[df_ana["city"] == code]
        k = int(gv["target"].sum())
        n = int(len(gv))
        ci_lo, ci_hi = wilson_ci(k, n)
        w_med = float(np.average(gv["target"], weights=gv["wmedian"]))
        w_str = float(np.average(gv["target"], weights=gv["wstrict"]))
        w_wk = float(np.average(gv["target"], weights=gv["wweak"]))

        # Monetary scale check (d4 = last month sales, n7a = net profit)
        d4 = pd.to_numeric(gv["d4"], errors="coerce")
        d4_pos = d4[d4 > 0]
        n7a = pd.to_numeric(gv["n7a"], errors="coerce")
        n7a_pos = n7a[n7a > 0]

        # SMD & PSI of Siem Reap vs Rest (or each city vs Rest) on key clean numeric features
        other = valid_raw[valid_raw["city"] != code]
        b10_c = pd.to_numeric(gv["b10"], errors="coerce").where(lambda s: s >= 0).to_numpy(dtype=float)
        b10_o = pd.to_numeric(other["b10"], errors="coerce").where(lambda s: s >= 0).to_numpy(dtype=float)
        age_c = gv["age"].to_numpy(dtype=float)
        age_o = other["age"].to_numpy(dtype=float)
        sc2_c = pd.to_numeric(gv["sc2"], errors="coerce").where(lambda s: s >= 0).to_numpy(dtype=float)
        sc2_o = pd.to_numeric(other["sc2"], errors="coerce").where(lambda s: s >= 0).to_numpy(dtype=float)

        city_rows.append({
            "city_code": code,
            "city": cname,
            "raw_interviews": int(len(g_raw)),
            "valid_n7": n,
            "dk_n7_count": int((g_raw["n7"] == -9).sum()),
            "dk_n7_pct": round(100.0 * float((g_raw["n7"] == -9).mean()), 2),
            "profit_count": k,
            "zero_profit_count": int((gv["n7"] == 3).sum()),
            "zero_profit_pct_of_valid": round(100.0 * float((gv["n7"] == 3).mean()), 2),
            "loss_count": int((gv["n7"] == 2).sum()),
            "loss_pct_of_valid": round(100.0 * float((gv["n7"] == 2).mean()), 2),
            "unweighted_profit_rate": round(k / n, 4),
            "wilson_95ci_lo": ci_lo,
            "wilson_95ci_hi": ci_hi,
            "wmedian_profit_rate": round(w_med, 4),
            "wstrict_profit_rate": round(w_str, 4),
            "wweak_profit_rate": round(w_wk, 4),
            "miss_d10_pct": round(100.0 * float(ga["d10"].isna().mean()), 2),
            "miss_k11e_pct": round(100.0 * float(ga["k11e"].isna().mean()), 2),
            "miss_l2_pct": round(100.0 * float(ga["l2"].isna().mean()), 2),
            "miss_b10_pct": round(100.0 * float(ga["b10"].isna().mean()), 2),
            "pct_reselling_a41a1_2": round(100.0 * float((gv["a41a1"] == 2).mean()), 2),
            "pct_services_a41a1_3": round(100.0 * float((gv["a41a1"] == 3).mean()), 2),
            "median_b10_exp": round(float(np.nanmedian(b10_c)), 2),
            "median_age": round(float(np.nanmedian(age_c)), 2),
            "median_sc2_workers": round(float(np.nanmedian(sc2_c)), 2),
            "smd_b10_vs_rest": compute_smd(b10_c, b10_o),
            "smd_age_vs_rest": compute_smd(age_c, age_o),
            "psi_b10_vs_rest": compute_psi(b10_o, b10_c),
            "psi_age_vs_rest": compute_psi(age_o, age_c),
            "d4_median_pos": float(d4_pos.median()) if len(d4_pos) else None,
            "d4_pct_lt_50000": round(100.0 * float((d4_pos < 50000).mean()), 2) if len(d4_pos) else None,
            "n7a_median_pos": float(n7a_pos.median()) if len(n7a_pos) else None,
            "n7a_pct_lt_50000": round(100.0 * float((n7a_pos < 50000).mean()), 2) if len(n7a_pos) else None,
        })

    # Statistical tests across cities
    ct_t = pd.crosstab(valid_raw["city_name"], valid_raw["target"])
    chi2_t, p_t, _, _ = stats.chi2_contingency(ct_t)
    cv_t = float(np.sqrt(chi2_t / (ct_t.to_numpy().sum() * (min(ct_t.shape) - 1))))

    # Fisher's exact test: Siem Reap vs Other 3 Cities combined
    sr_mask = valid_raw["city"] == 3
    sr_table = [
        [int(valid_raw.loc[sr_mask, "target"].sum()), int((valid_raw.loc[sr_mask, "target"] == 0).sum())],
        [int(valid_raw.loc[~sr_mask, "target"].sum()), int((valid_raw.loc[~sr_mask, "target"] == 0).sum())],
    ]
    fisher_or, fisher_p = stats.fisher_exact(sr_table)

    # Chi-square on missingness of d10 and k11e across cities
    ct_d10 = pd.crosstab(df_ana["city"], df_ana["d10"].isna())
    chi2_d10, p_d10, _, _ = stats.chi2_contingency(ct_d10)
    cv_d10 = float(np.sqrt(chi2_d10 / ct_d10.to_numpy().sum()))

    ct_k11e = pd.crosstab(df_ana["city"], df_ana["k11e"].isna())
    chi2_k11e, p_k11e, _, _ = stats.chi2_contingency(ct_k11e)
    cv_k11e = float(np.sqrt(chi2_k11e / ct_k11e.to_numpy().sum()))

    # Siem Reap by interview month (July-Oct 2024)
    sr_valid = valid_raw[valid_raw["city"] == 3]
    sr_months = {
        int(m): {"n": int(len(g)), "profit_rate": round(float(g["target"].mean()), 4)}
        for m, g in sr_valid.groupby("a14m")
    }

    # Phase 9: Cambodian Dataset Utilization Classification
    dataset_utilization = [
        {"dataset": "World Bank ISBS 2024 (.dta, 1,759 rows / 4 cities)", "role": "Supervised ML research & descriptive informal-sector analysis ONLY", "runtime_ml_profit": "DISABLED", "reason": "Existing informal firms in 4 cities; severe city confounding & mixed monetary scales; not pre-startup outcomes."},
        {"dataset": "World Bank Enterprise Surveys (2007/2013/2016/2023 + Panel)", "role": "Descriptive historical & formal-firm longitudinal employment research", "runtime_ml_profit": "DISABLED", "reason": "Covers formal registered firms; incompatible target/population with informal startup profit (n7)."},
        {"dataset": "World Bank Informal Survey 2013 (.dta)", "role": "Descriptive historical comparison only", "runtime_ml_profit": "DISABLED", "reason": "11-year temporal gap & different questionnaire schema; unsuitable for 2024+ startup prediction."},
        {"dataset": "Ministry of Commerce (MoC) Company Registry (30,874 firms / 120,009 activities)", "role": "Business directory discovery, supplier candidates, RAG & GroupKFold sector classification", "runtime_ml_profit": "NO PROFIT LABELS", "reason": "Administrative registrations lack GPS and verified operating/profit outcomes."},
        {"dataset": "OpenStreetMap (OSM) & Cambodia POI (18,134 mapped records)", "role": "Geographic analysis, neutral peer density, spatial radius & RAG", "runtime_ml_profit": "NO PROFIT LABELS", "reason": "Urban-skewed crowdsourced map layer; never merged with MoC without human review."},
        {"dataset": "NIS Economic Census of Cambodia 2022 (25 provinces)", "role": "Geographic macro market context, recommendation context & RAG", "runtime_ml_profit": "NO FIRM TARGET", "reason": "Provincial aggregate counts only; does not measure street-level demand."},
        {"dataset": "MEF / New Business Registration (2022–2024 summary CSV)", "role": "Reference data only", "runtime_ml_profit": "NO FIRM TARGET", "reason": "12-row national aggregate table; original publisher provenance requires external confirmation."},
        {"dataset": "SmartRobor 12 Simulated USD Cost Templates (config/v6.json)", "role": "Financial scenario testing & hard budget-gate screening", "runtime_ml_profit": "NEVER FOR ML TRAINING", "reason": "Simulated illustrative assumptions only; 0 independently verified field startup cost surveys."},
    ]

    return {
        "filtering_flow": filtering_flow,
        "analytic_variable_definitions": analytic_var_defs,
        "duplicate_audit": duplicate_audit,
        "city_quality_table": city_rows,
        "statistical_tests": {
            "city_vs_target_chi2": round(float(chi2_t), 2),
            "city_vs_target_p": float(p_t),
            "city_vs_target_cramers_v": round(cv_t, 4),
            "siem_reap_vs_rest_fisher_odds_ratio": round(float(fisher_or), 4),
            "siem_reap_vs_rest_fisher_p": float(fisher_p),
            "city_vs_d10_missing_chi2": round(float(chi2_d10), 2),
            "city_vs_d10_missing_p": float(p_d10),
            "city_vs_d10_missing_cramers_v": round(cv_d10, 4),
            "city_vs_k11e_missing_chi2": round(float(chi2_k11e), 2),
            "city_vs_k11e_missing_p": float(p_k11e),
            "city_vs_k11e_missing_cramers_v": round(cv_k11e, 4),
        },
        "siem_reap_by_month": sr_months,
        "dataset_utilization_matrix": dataset_utilization,
    }


__all__ = [
    "CITY_CODE_MAP",
    "SPECIAL_MISSING_CODES",
    "wilson_ci",
    "load_raw_isbs",
    "load_analytic_v2",
    "compute_smd",
    "compute_psi",
    "run_phase1_3_audit",
]
