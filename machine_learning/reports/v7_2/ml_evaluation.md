# SmartRobor AI V7.2 — Machine Learning Reliability & LOCO Failure Evaluation

## 1. Serialized Model Inventory (26 Artifacts)

- **Active in Live Requests (1):** `models/v5/e5/model.safetensors` (`intfloat/multilingual-e5-small`, 384-dim dense retrieval & semantic candidate ranking).
- **Disabled (6):** Legacy V1 classifiers (`decision_tree_model.pkl`, `random_forest_model.pkl`, `xgboost_model.pkl`, `profitability_model.pkl`, `improved_profitability_model.pkl`, `business_clustering_model.pkl`).
- **Research-Only (19):** V4 ISBS classifiers, World Bank growth models, UTM grid clustering, TF-IDF retrieval.
- Full artifact matrix: `reports/v7_2/model_usage_matrix.csv`.

## 2. Root-Cause Diagnosis of Geographic LOCO Collapse (`datasets/v2/analytic.csv`)

- **Raw rows:** `1515` | **Exact duplicate rows:** `278` (`18.35%`) | **Deduplicated rows:** `1237`
- **Severe Per-City Label-Rate Shift (Simpson's Paradox):**
  - City 1: `85.93%` positive (`n=263`)
  - City 2: `72.46%` positive (`n=679`)
  - City 3: **`8.76%`** positive (`n=331`)
  - City 4: **`95.45%`** positive (`n=242`)
- **Why pooled LOCO AUC collapsed below 0.50:** Random splits memorize city base rates and leak 278 exact duplicates (`Stratified CV AUC ≈ 0.85–0.90`). When holding out City 3 (`8.8%` positive), models trained on Cities 1/2/4 predict high probabilities (`~0.80`), while holding out City 4 (`95.5%` positive) predicts lower probabilities — inverting pooled global rankings below `0.50`. Moreover, features (`d10`, `l2`, `age`, `ir4`) describe existing enterprises and are **unavailable before startup launch**.

### Six-Model Comparison (Deduplicated `n=1,237`, Leave-One-City-Out)

| Model | Stratified CV AUC (w/ city) | Pooled LOCO AUC | Mean Per-City LOCO AUC | LOCO Acc | LOCO F1 | LOCO PR-AUC | LOCO Brier | LOCO MAE | LOCO RMSE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| LogisticRegression | 0.8717 | 0.4411 | 0.5886 | 0.4745 | 0.5963 | 0.6424 | 0.3003 | 0.4901 | 0.5480 |
| DecisionTree | 0.8724 | 0.4193 | 0.5448 | 0.4382 | 0.5339 | 0.6081 | 0.3362 | 0.5039 | 0.5798 |
| RandomForest | 0.8959 | 0.3072 | 0.5590 | 0.5028 | 0.6367 | 0.4857 | 0.3012 | 0.5136 | 0.5489 |
| XGBoost | 0.9004 | 0.4048 | 0.5543 | 0.4648 | 0.5868 | 0.5910 | 0.3363 | 0.5048 | 0.5799 |
| LightGBM | 0.8972 | 0.3792 | 0.5436 | 0.4762 | 0.6015 | 0.5367 | 0.3385 | 0.5096 | 0.5818 |
| CatBoost | 0.8985 | 0.3816 | 0.5537 | 0.4624 | 0.5913 | 0.5514 | 0.3248 | 0.5077 | 0.5699 |

**Governance Decision:** **`KEEP_PROFITABILITY_PREDICTION_DISABLED`**. No classifier is forced into live startup profitability inference.

## 3. Valid ML Tasks Supported by Current Cambodian Data

### Task A — MoC Business Activity Sector Classification (5-Fold GroupKFold by `activity_code`, Zero Code Leakage)
- Dataset: `987` unique activity descriptions across `731` distinct MoC codes (`16` sectors).

| Model | Accuracy | Macro F1 | Weighted F1 | Validation Scheme |
|---|---:|---:|---:|---|
| LogisticRegression | 0.9078 | 0.8634 | 0.9044 | 5-Fold GroupKFold by activity_code (zero code leakage) |
| DecisionTree | 0.8713 | 0.7159 | 0.8757 | 5-Fold GroupKFold by activity_code (zero code leakage) |
| RandomForest | 0.9220 | 0.8707 | 0.9189 | 5-Fold GroupKFold by activity_code (zero code leakage) |
| LightGBM | 0.9108 | 0.8420 | 0.9092 | 5-Fold GroupKFold by activity_code (zero code leakage) |

### Task B — Bilingual Khmer/English Intent Classification (Held-out Split)
- Samples: `36` (`holdout=12`)
- Accuracy: `0.5833` | Macro F1: `0.6111`

### Task C — MoC ↔ OSM Entity Matching (`datasets/v4/directory.sqlite`)
- Candidate pairs: `166` | Status breakdown: `{'HIGH_CONFIDENCE_CANDIDATE': 29, 'MANUAL_REVIEW': 137}` | Median similarity: `90.0`
- Policy: All unverified matches remain pending human review.
