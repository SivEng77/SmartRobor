# Legacy & Disabled Models (Profitability Prediction Intentionally DISABLED)

Historical serialized models in `models/v2/`, `models/v4/`, and root `models/*.pkl` (Logistic Regression, Decision Tree, Random Forest, XGBoost, Extra Trees, LightGBM, CatBoost trained on ISBS 2024 `datasets/v2/analytic.csv`) are **DISABLED** in live FastAPI endpoints because Leave-One-City-Out (LOCO) geographic validation collapsed to `0.307–0.441` ROC-AUC due to 4-city base-rate confounding (`City 3=8.8%` vs `City 4=95.5%`), 278 exact duplicates, and post-launch feature leakage.
