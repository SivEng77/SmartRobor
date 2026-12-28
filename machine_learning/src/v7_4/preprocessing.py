"""Phases 4 & 5: Reproducible, Leakage-Free Preprocessing Pipeline & Verified Feature Taxonomy.

- Strict schema & survey missing-code cleaning (-9, -8, -7 -> NaN BEFORE any splitting/imputation)
- All imputers, scalers, and one-hot encoders fit EXCLUSIVELY inside training folds via sklearn Pipeline
- Verified feature classification into:
  A. Pre-startup compatible
  B. Existing-business (post-launch) only
  C. Geographic / market context
  D. Target leakage (strictly excluded from prediction!)
  E. Unsupported / unreliable (mixed-scale KHR/USD monetary fields — strictly excluded!)
- Supports all 7 Phase 5 feature ablation sets.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.core.paths import resolve_project_root
from src.v7_4.data_audit import CITY_CODE_MAP, SPECIAL_MISSING_CODES, load_raw_isbs

DATASET_VERSION = "ISBS_2024_V74_CLEAN_v1"

FEATURE_TAXONOMY: dict[str, dict[str, Any]] = {
    # A. Pre-startup compatible (knowable BEFORE launching a business)
    "a41a1": {"group": "A_PRE_STARTUP", "type": "cat", "label": "Type of activity (Manufacturing / Reselling / Services)", "pre_startup_safe": True},
    "b1": {"group": "A_PRE_STARTUP", "type": "num", "label": "Number of business owners", "pre_startup_safe": True},
    "b10": {"group": "A_PRE_STARTUP", "type": "num", "label": "Owner years of experience", "pre_startup_safe": True},
    "b11": {"group": "A_PRE_STARTUP", "type": "cat", "label": "Owner highest level of completed education", "pre_startup_safe": True},
    "b6a": {"group": "A_PRE_STARTUP", "type": "cat", "label": "Reason started: convenience of location/hours", "pre_startup_safe": True},
    "b6b": {"group": "A_PRE_STARTUP", "type": "cat", "label": "Reason started: opportunity for profitable business", "pre_startup_safe": True},
    "b6c": {"group": "A_PRE_STARTUP", "type": "cat", "label": "Reason started: secondary income source", "pre_startup_safe": True},
    "b6d": {"group": "A_PRE_STARTUP", "type": "cat", "label": "Reason started: unable to find other income (necessity)", "pre_startup_safe": True},
    "c1a": {"group": "A_PRE_STARTUP", "type": "cat", "label": "Type of business premises", "pre_startup_safe": True},
    "c4": {"group": "A_PRE_STARTUP", "type": "cat", "label": "Owner owns the business location", "pre_startup_safe": True},
    "c31": {"group": "A_PRE_STARTUP", "type": "cat", "label": "Business requires electricity", "pre_startup_safe": True},
    "c38": {"group": "A_PRE_STARTUP", "type": "cat", "label": "Business uses water", "pre_startup_safe": True},
    "c42a": {"group": "A_PRE_STARTUP", "type": "cat", "label": "Uses computers or tablets", "pre_startup_safe": True},
    "c42c": {"group": "A_PRE_STARTUP", "type": "cat", "label": "Uses cellphone or smartphone", "pre_startup_safe": True},
    # B. Existing-business / post-launch only (observed ONLY AFTER operating)
    "age": {"group": "B_POST_LAUNCH", "type": "num", "label": "Business age in years (2024 - b3)", "pre_startup_safe": False},
    "sc2": {"group": "B_POST_LAUNCH", "type": "num", "label": "Total workers last month", "pre_startup_safe": False},
    "l2": {"group": "B_POST_LAUNCH", "type": "num", "label": "Family members who worked last month", "pre_startup_safe": False},
    "ir4": {"group": "B_POST_LAUNCH", "type": "cat", "label": "Keeps written business records", "pre_startup_safe": False},
    "k11e": {"group": "B_POST_LAUNCH", "type": "cat", "label": "Uses digital money to receive customer payments (46.1% missing)", "pre_startup_safe": False},
    "d9": {"group": "B_POST_LAUNCH", "type": "num", "label": "Months of operation per year", "pre_startup_safe": False},
    "d10": {"group": "B_POST_LAUNCH", "type": "num", "label": "Hours of normal operation per week (36.8% missing)", "pre_startup_safe": False},
    # C. Geographic / sampling context
    "city": {"group": "C_GEOGRAPHIC", "type": "cat", "label": "City identifier (4 survey cities)", "pre_startup_safe": True},
    "strata": {"group": "C_GEOGRAPHIC", "type": "cat", "label": "Sampling stratum (CBD / Residential / Market / etc.)", "pre_startup_safe": True},
    # D. Target leakage (STRICTLY EXCLUDED from all models)
    "n7a": {"group": "D_TARGET_LEAKAGE", "type": "excluded", "label": "Reported net profit amount — direct target leakage", "pre_startup_safe": False},
    "d4": {"group": "D_TARGET_LEAKAGE", "type": "excluded", "label": "Last month total sales — financial outcome + mixed KHR/USD units", "pre_startup_safe": False},
    "d6": {"group": "D_TARGET_LEAKAGE", "type": "excluded", "label": "Regular month sales — financial outcome + mixed KHR/USD units", "pre_startup_safe": False},
    # E. Unsupported / unreliable
    "b12": {"group": "E_UNSUPPORTED", "type": "excluded", "label": "Years lived in city (86.7% missing)", "pre_startup_safe": False},
    "c5": {"group": "E_UNSUPPORTED", "type": "excluded", "label": "Pays rent (75.1% structural skip)", "pre_startup_safe": False},
}

# All 7 Phase 5 Feature Ablation Sets
FEATURE_SETS: dict[str, list[str]] = {
    "1_city_only": ["city"],
    "2_activity_only": ["a41a1"],
    "3_experience_and_owner": ["b10", "b1", "b11", "b6a", "b6b", "b6c", "b6d"],
    "4_analytic_v2_no_city": ["a41a1", "b10", "age", "b1", "ir4", "k11e", "d10", "l2"],
    "5_analytic_v2_with_city": ["city", "a41a1", "b10", "age", "b1", "ir4", "k11e", "d10", "l2"],
    "6_pre_startup_compatible": [
        "a41a1", "b1", "b10", "b11", "b6a", "b6b", "b6c", "b6d",
        "c1a", "c4", "c31", "c38", "c42a", "c42c",
    ],
    "7_existing_business_rich_no_city": [
        "a41a1", "b1", "b10", "b11", "b6a", "b6b", "b6c", "b6d",
        "c1a", "c4", "c31", "c38", "c42a", "c42c",
        "age", "sc2", "l2", "ir4", "d9", "d10", "k11e",
    ],
}

LEAKAGE_COLUMNS: set[str] = {
    k for k, v in FEATURE_TAXONOMY.items() if v["group"] in ("D_TARGET_LEAKAGE", "E_UNSUPPORTED")
} | {"n7", "target"}


def build_clean_isbs_dataframe(root: Path | None = None) -> pd.DataFrame:
    """Build deterministic, schema-validated ISBS 2024 modeling table directly from raw .dta.

    - Filters strictly to valid target responses n7 in {1, 2, 3} (1,515 rows).
    - Converts all World Bank special missing codes (-9, -8, -7, -6, -5) to NaN deterministically
      (row-independent transformation -> zero train/test leakage).
    - Clips physically impossible values (e.g., age < 0, d10 > 168 hrs/week).
    - Retains idstd, id_square, id_cluster, city, city_name, wmedian, and target for grouped/weighted CV.
    """
    base = resolve_project_root(root)
    df_num, _, _, _ = load_raw_isbs(base)

    valid = df_num[df_num["n7"].isin([1, 2, 3])].copy().reset_index(drop=True)
    out = pd.DataFrame(index=valid.index)

    # Identifiers & weights (metadata only — never passed as ML features)
    out["idstd"] = valid["idstd"].astype(int)
    out["id_square"] = valid["id_square"].astype(int)
    out["id_cluster"] = valid["id_cluster"].astype(int)
    out["wmedian"] = pd.to_numeric(valid["wmedian"], errors="coerce").astype(float)
    out["city_name"] = valid["city"].map(CITY_CODE_MAP)
    out["target"] = (valid["n7"] == 1).astype(int)

    # Derive age = 2024 - b3 (invalid/special b3 <= 1900 -> NaN)
    b3 = pd.to_numeric(valid["b3"], errors="coerce")
    out["age"] = np.where((b3 >= 1950) & (b3 <= 2024), 2024.0 - b3, np.nan)

    # Clean every usable feature column (row-independent negative missing-code conversion)
    for col, meta in FEATURE_TAXONOMY.items():
        if meta["type"] == "excluded" or col == "age":
            continue
        s = pd.to_numeric(valid[col], errors="coerce").astype(float)
        s = s.mask(s.isin(SPECIAL_MISSING_CODES) | (s < 0), np.nan)
        if col == "d10":
            s = s.mask(s > 168.0, np.nan)
        if col == "d9":
            s = s.mask((s < 1.0) | (s > 12.0), np.nan)
        out[col] = s

    # Add deterministic feature-signature group ID on the 8 analytic V2 non-city features (for Sensitivity Arm D)
    sig_cols = ["city", "a41a1", "b10", "age", "b1", "ir4", "k11e", "d10", "l2"]
    out["analytic_sig_group"] = (
        out[sig_cols].fillna(-999).astype(str).agg("|".join, axis=1).astype("category").cat.codes
    )

    validate_schema(out)
    return out


def validate_schema(df: pd.DataFrame) -> None:
    """Assert strict schema, target integrity, and zero special negative missing codes in features."""
    required = {"idstd", "id_square", "id_cluster", "city", "city_name", "wmedian", "target"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing required schema columns: {sorted(missing)}")
    if not set(df["target"].unique()).issubset({0, 1}):
        raise ValueError(f"Target must be binary {{0, 1}}, got {df['target'].unique()}")
    for col, meta in FEATURE_TAXONOMY.items():
        if meta["type"] == "excluded" or col not in df.columns:
            continue
        s = pd.to_numeric(df[col], errors="coerce")
        if (s < 0).any():
            raise ValueError(f"Negative survey missing code leaked into column '{col}'")


def assert_no_leakage_features(features: list[str]) -> None:
    """Guardrail preventing target leakage or excluded unreliable columns from entering any pipeline."""
    bad = sorted(set(features) & LEAKAGE_COLUMNS)
    if bad:
        raise ValueError(f"Leakage/excluded columns forbidden in modeling pipeline: {bad}")


def build_preprocessor(features: list[str], *, scale_numeric: bool = True) -> ColumnTransformer:
    """Construct a leakage-free sklearn ColumnTransformer fit strictly inside training folds."""
    assert_no_leakage_features(features)
    num_cols = [c for c in features if FEATURE_TAXONOMY[c]["type"] == "num"]
    cat_cols = [c for c in features if FEATURE_TAXONOMY[c]["type"] == "cat"]

    transformers = []
    if num_cols:
        num_steps: list[tuple[str, Any]] = [("imputer", SimpleImputer(strategy="median"))]
        if scale_numeric:
            num_steps.append(("scaler", StandardScaler()))
        transformers.append(("num", Pipeline(num_steps), num_cols))
    if cat_cols:
        cat_pipe = Pipeline([
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("ohe", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ])
        transformers.append(("cat", cat_pipe, cat_cols))

    return ColumnTransformer(transformers=transformers, remainder="drop")


__all__ = [
    "DATASET_VERSION",
    "FEATURE_TAXONOMY",
    "FEATURE_SETS",
    "LEAKAGE_COLUMNS",
    "build_clean_isbs_dataframe",
    "validate_schema",
    "assert_no_leakage_features",
    "build_preprocessor",
]
