# SmartRobor AI V6.6 — Machine Learning Usage Audit

## 1. Live vs Research-Only vs Disabled Artifacts

All **26** serialized model artifacts across `models/`, `models/v4/`, and `models/v5/e5` were audited (full table in `reports/v6_6/model_usage_matrix.csv`):

- **Live Operational ML (1 artifact):** `models/v5/e5/model.safetensors` (`intfloat/multilingual-e5-small`, 384-dim, CPU) — used for hybrid RAG retrieval and offline semantic candidate generation.
- **Research-Only Models (19 artifacts):** V4 tabular classifiers (`LogisticRegression`, `DecisionTree`, `RandomForest`, `ExtraTrees`, `XGBoost`, calibrated/tuned/no-city/prior), World Bank panel headcount growth models, KMeans/Agglomerative UTM grid clustering, and V4 TF-IDF activity retrieval. **None are invoked during live recommendations.**
- **Disabled Legacy Predictors (6 artifacts):** V1 `*.pkl` profitability/classification models.
- **Live Recommendation Engine:** **100% deterministic multi-factor rules** (`src/v6_6/scoring.py`) — explicitly distinguished from ML in both API metadata (`scoring_paradigm: "deterministic_multifactor_rules"`) and UI badges.

## 2. Leakage-Free Geographic Transfer Re-Verification (`reports/v6_6/ml_geographic_audit.csv`)

Evaluated on `datasets/v2/analytic.csv` (n = 1,515 existing firms, preprocessing strictly inside sklearn `Pipeline`):

| Validation Scheme | Feature Set | ROC-AUC | PR-AUC | Precision | Recall | F1 | Brier |
|---|---|---:|---:|---:|---:|---:|---:|
| Stratified 5-Fold CV | With City | **0.8306** | 0.8811 | 0.8015 | 0.9703 | 0.8779 | 0.1361 |
| Leave-One-City-Out (Pooled) | With City | **0.1535** | 0.4666 | 0.6430 | 0.9836 | 0.7777 | 0.3119 |
| Stratified 5-Fold CV | Without City | **0.5482** | 0.6790 | 0.6443 | 0.9836 | 0.7786 | 0.2290 |
| Leave-One-City-Out (Pooled) | Without City | **0.2140** | 0.4831 | 0.6320 | 0.9080 | 0.7453 | 0.2989 |

**Conclusion:** High random-split ROC-AUC is driven by geographic prevalence memorization across four cities. Startup profitability prediction MUST remain disabled until longitudinal, multi-province startup survival and verified financial outcome cohorts are collected across all 25 Cambodian jurisdictions.
