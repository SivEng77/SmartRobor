# SmartRobor AI V7.4 — Machine Learning Research, Data Quality Audit & Geographic Generalization Report

**Research Version:** `V7.4` (`7.4.0-research`, built on preserved runtime baseline `V7.3.1`) · **Date:** `2026-12-26`  
**Repository:** `D:\AI-Research` · **Reusable Research Module:** `src/v7_4/` · **Experimental Artifacts:** `models/experimental/v7_4/`  
**Supporting Deliverables:** [`dataset_quality_audit.csv`](dataset_quality_audit.csv) · [`model_comparison.csv`](model_comparison.csv) · [`geographic_validation.csv`](geographic_validation.csv) · [`feature_importance.csv`](feature_importance.csv) · [`experiment_registry.json`](experiment_registry.json) · [`figures/`](figures/) (`17` PNG 300 DPI + `17` SVG vector files)  
**Research Notebooks (`156`–`159`):** `02_data_preparation/156_world_bank_data_quality_audit.ipynb` · `05_model_training/157_feature_engineering_and_model_comparison.ipynb` · `06_model_evaluation/158_geographic_generalization_validation.ipynb` · `12_thesis_results/159_final_ml_research_findings.ipynb`

> **Governance Decision:** Startup profitability prediction **MUST REMAIN DISABLED** in SmartRobor AI active runtime (`V7.3.1`). All V7.4 models are stored exclusively under `models/experimental/v7_4/` with `deployment_status: "EXPERIMENTAL_DISABLED"`.

---

## 1. Research Background

SmartRobor AI is a Business Information Technology and Fintech thesis platform designed to assist Cambodian entrepreneurs with business discovery, financial feasibility screening, and structured business planning. Earlier prototypes (`V1`–`V2`) explored training supervised machine learning classifiers on the World Bank Group's **2024 Informal Sector Enterprise Surveys in Cities in Cambodia (ISBS 2024)** to predict whether an enterprise reported last-month profitability. Although standard random cross-validation initially yielded seemingly strong performance (`ROC-AUC ≈ 0.90`), subsequent audits (`V6.5`–`V7.3.1`) revealed severe collapse under unseen-city validation (`ROC-AUC ≈ 0.40`). V7.4 conducts a rigorous, end-to-end scientific investigation from the raw World Bank Stata `.dta` microdata and official World Bank Implementation Report to establish exact root causes, test whether rigorous preprocessing, feature engineering, regularization, class weighting, calibration, or alternative algorithms can achieve reliable geographic generalization, and formulate defensible thesis conclusions.

---

## 2. Problem Statement

On the previously derived table `datasets/v2/analytic.csv` (`1,515` rows; `278` repeated rows; `1,237` distinct rows; `4` cities), XGBoost achieved `0.9004` ROC-AUC under stratified cross-validation with `city`, `0.8056` without `city`, and collapsed to **`0.4048`** under Leave-One-City-Out (LOCO) validation—worse than random guessing (`0.5000`), with Siem Reap reaching `0.2774` ROC-AUC and `8.76%` observed profitability compared to Battambang (`85.93%`), Phnom Penh (`72.46%`), and Sihanoukville (`95.45%`). Deploying such a model would mislead Cambodian entrepreneurs with inverted probability scores.

---

## 3. Research Objectives

1. Audit the original raw World Bank ISBS 2024 Stata `.dta` (`1,759 × 192`) and official World Bank Implementation Report (`Cities in Cambodia2024_Informal Sector Enterprise Surveys_Implementation Report.pdf`) to verify every variable definition, value label, sampling weight, and filtering rule.
2. Diagnose the exact origin of the `278` repeated analytical rows and evaluate model sensitivity across 5 duplicate/grouping protocols.
3. Statistically investigate geographic heterogeneity across all 4 cities—especially Siem Reap—testing weighting, missingness, seasonality, business composition, and monetary measurement units.
4. Build a leakage-free `scikit-learn` preprocessing and feature-engineering pipeline strictly separating pre-startup features from post-launch and leakage variables.
5. Benchmark 8 algorithms (and regularized, class-weighted, calibrated, and nested-tuned variants) under identical Stratified, Repeated Stratified, Spatial-Block Grouped, and 4-City LOCO validation protocols with full classification and probability-calibration metrics.
6. Establish formal experimental model governance and determine the appropriate role of every Cambodian dataset in the repository.

---

## 4. Research Questions

1. **RQ1:** Are the `278` repeated rows in `datasets/v2/analytic.csv` duplicated interviews or legitimate distinct businesses collapsed by feature projection, and how strongly do they affect CV and LOCO performance?
2. **RQ2:** What explains the extreme divergence in observed profitability across Battambang (`85.93%`), Phnom Penh (`72.46%`), Siem Reap (`8.76%`), and Sihanoukville (`95.45%`)?
3. **RQ3:** Why does random cross-validation *without* `city` still achieve `~0.80` ROC-AUC while Leave-One-City-Out collapses below `0.50`, and why does Pooled LOCO ROC-AUC differ sharply from Mean City-Level ROC-AUC?
4. **RQ4:** Can leakage-free preprocessing, scientifically defensible pre-startup features, regularization, class weighting, calibration, or any of 8 ML algorithms achieve reliable unseen-city generalization on ISBS 2024?

---

## 5. Dataset Sources & Verified Variable Definitions

Primary ML research dataset: `datasets/raw/Cambodia-2024-ISBS-full-data.dta` (`1,759` rows × `192` variables), documented by `datasets/v3/source/Cities in Cambodia2024_Informal Sector Enterprise Surveys_Implementation Report.pdf` and `datasets/v3/source/Cambodia Informal Sector Enterprise Survey_2024.pdf`.

### Official World Bank Variable Audit (Phase 1)

| Variable | Official World Bank `.dta` Label | Values / Missingness (`n = 1,515` valid `n7`) | Previous Misconception / Audit Finding |
|---|---|---|---|
| `city` | Name of city | `1`=Battambang (`263`), `2`=Phnom Penh (`679`), `3`=Siem Reap (`331`), `4`=Sihanoukville (`242`) | Only 4 urban areas; not representative of 25 provinces |
| `a41a1` | Type of activity | `1`=Manufacturing (`27` raw), `2`=Re-selling goods (`1,233`), `3`=Services (`499`) | Very coarse 3-level taxonomy |
| `b10` | Owner Years of Experience | `1–42` yrs; `-9`=Don't know (`61` raw / `55` valid → `NaN`) | Pre-startup compatible |
| `age` | *Derived:* `2024 - b3` ("Year this Business originally Started") | `0–34` yrs; matches `1,514/1,514` valid `b3` (`1` row `b3=-9` → `NaN`) | **Post-launch only** (unavailable before startup) |
| `b1` | Num. of Owners in this Business | `1–6` in valid `n7` (`0%` missing) | Pre-startup compatible |
| `ir4` | Business Keeps Written Business Records | `1`=Yes, `2`=No; `8` valid rows `-9` → `NaN` | Post-launch operational habit |
| `k11e` | Uses Digital Money to Receive Payments from Customers | `1`=Yes, `2`=No; **`699/1,515` (`46.1%`) missing** | **City-confounded missingness (`32.9%–78.5%`)** |
| `d10` | **Hours of Normal Operation** | `1–168` hrs/wk; **`557/1,515` (`36.8%`) missing** | **NOT sales!** City-confounded missingness (`1.1%–63.3%`) |
| `l2` | Num. of People Who Worked Last Month: Family Members | `0–8`; `137/1,515` (`9.0%`) `-9` → `NaN` | Post-launch only; city-confounded missingness (`0.4%–13.9%`) |
| `n7` | Profitability of the Business in the Last Month | `1`=Profit (`978`), `3`=Zero profit (`516`), `2`=Loss (`21`), `-9`=Don't know (`244`) | Binary `target = (n7 == 1)` merges Zero Profit & Loss; self-reported single-month snapshot of *existing* informal firms |

### Complete Filtering Flow (`1,759 → 1,515 → 1,237`)
1. **Raw ISBS 2024 `.dta`:** `1,759` interviews (`100%` unique `idstd` and `id`).
2. **Exclude `n7 == -9` ("Don't know (spontaneous)"):** `-244` rows (`13.87%` overall; **27.25% in Siem Reap** vs **1.22% in Sihanoukville**) → **`1,515` valid rows**.
3. **Analytic V2 projection (`datasets/v2/analytic.csv`):** `1,515` rows × `10` columns (`9` features + `target`), converting `-9` to `NaN` and deriving `age = 2024 - b3`.
4. **Sensitivity Arm C (exact 10-column deduplication):** `-278` colliding rows → `1,237` distinct analytical rows.

### Cambodian Dataset Utilization Matrix (Phase 9)
- **ISBS 2024 (`1,759` rows, 4 cities):** Supervised ML research & informal-sector descriptive analysis only (profitability prediction **DISABLED**).
- **World Bank Enterprise Surveys (`2007/2013/2016/2023` + Panel) & Informal `2013`:** Historical/formal-firm longitudinal research only; incompatible schema/target with 2024 informal monthly profit `n7`.
- **MoC Company Registry (`30,874` firms / `120,009` activities):** Active directory search (`has_gps=False`), supplier discovery, RAG, and GroupKFold sector classification (`92.20%` Acc); never assigned profit labels.
- **OpenStreetMap & Cambodia POI (`18,134` mapped POIs):** Geographic analysis, neutral peer density, spatial radius & RAG; never merged with MoC without human review.
- **NIS Economic Census 2022 (`25` provinces):** Provincial macro context & RAG only.
- **MEF / New Business Registration CSV (`12` rows):** Reference only (external publisher provenance unverified).
- **12 Simulated USD Startup Templates (`config/v6.json`):** Financial scenario testing & hard budget gate only; **never** used to train ML targets.

---

## 6. Data Collection Methodology & Sampling Design

Per the official World Bank Implementation Report (*Cities in Cambodia 2024*, Mekong Economics Ltd & MRTS Consulting, fieldwork **July–October 2024**):
- **Universe:** Informal businesses (not registered with MoC Business Registration Department or lacking Tax ID) inside `150m × 150m` spatial grid blocks (`56,907` universe blocks; `3,040` blocks enumerated; `24,272` informal units listed; `1,759` random CAPI interviews completed across `989` squares / `359` clusters).
- **Design:** Two-stage **Stratified Adaptive Cluster Sampling (ACS)** across 5 strata (Residential, CBD, Other Business Districts, Market Centers [SRS], Everything Else), tracked via Oruxmaps GPS on Survey Solutions CAPI tablets, with 3 official two-stage weights (`wstrict <= wmedian <= wweak`; World Bank standard = `wmedian`).
- **Official World Bank Caveat (p. 6):** Representative only of informal businesses within the 4 covered urban grids—not provincial or national populations.

---

## 7. Data Preprocessing & Duplicate Investigation (Phases 2 & 4)

### Proof Regarding the 278 Repeated Analytical Rows
- `unique_idstd = 1,759 / 1,759` (**`0` confirmed duplicate interviews**).
- `valid_raw_full_row_duplicates = 0` across all `190` non-ID columns of the `.dta`.
- All `278` repeated analytical rows (`312` feature-only duplicates, including **`34` groups / `127` rows with identical 9 features and opposite targets `0` vs `1`**) were introduced purely by projecting `192` variables onto `9` coarse features.

### Duplicate Sensitivity Experiments (`XGBoost_Default`, Analytic V2 No-City Features)

| Sensitivity Arm | Sample `n` | XGB CV ROC-AUC | LR CV ROC-AUC | XGB LOCO Pooled AUC | XGB LOCO Mean-City AUC |
|---|---:|---:|---:|---:|---:|
| **A. Original Valid Survey Records** | `1,515` | `0.8022` | `0.7444` | `0.4088` | `0.5393` |
| **B. Confirmed Duplicate Interviews Removed** | `1,515` (`0` dup IDs) | `0.8022` | `0.7444` | `0.4088` | `0.5393` |
| **C. Exact 10-Col Analytical Rows Deduplicated** | `1,237` | `0.7993` | `0.7354` | `0.3962` | `0.5333` |
| **D1. Grouped CV by 9-Feature Signature** | `1,515` | `0.8021` | `0.7443` | `0.4088` | `0.5393` |
| **D2. Grouped CV by 150m Spatial Block (`id_square`)** | `1,515` | `0.8087` | `0.7414` | `0.4088` | `0.5393` |

**Finding:** Removing or grouping colliding rows changes CV ROC-AUC by `< 0.003` and LOCO by `~0.012`. Duplicate collisions are **not** the primary cause of the `0.80 → 0.40` collapse.

### Leakage-Free Preprocessing Pipeline (`src/v7_4/preprocessing.py`)
- Row-independent schema validation converts all World Bank special codes (`-9, -8, -7, -6, -5`) to `NaN` and clips physically impossible hours (`> 168`/wk) or months (`> 12`/yr).
- `ColumnTransformer` + `Pipeline` (`SimpleImputer(median)` + `StandardScaler` for numeric; `SimpleImputer(most_frequent)` + `OneHotEncoder(handle_unknown="ignore")` for categorical) is fit **exclusively inside each training fold** (verified by unit tests in `tests/test_v74.py`).
- Direct leakage / corrupted-scale monetary fields (`n7a`, `d4`, `d6`) are programmatically blocked via `assert_no_leakage_features()`.

---

## 8. Feature Engineering & Ablation Analysis (Phase 5)

Every candidate variable was audited against raw `.dta` definitions and classified into:
- **A. Pre-Startup Compatible (`14` features):** `a41a1`, `b1`, `b10`, `b11` (education), `b6a`–`b6d` (startup motivations), `c1a` (premises type), `c4` (owns location), `c31` (needs electricity), `c38` (uses water), `c42a` (computer/tablet), `c42c` (cellphone/smartphone).
- **B. Post-Launch / Existing-Business Only (`7` features):** `age`, `sc2`, `l2`, `ir4`, `k11e`, `d9`, `d10`.
- **C. Geographic Context (`2`):** `city`, `strata`.
- **D. Target Leakage (Excluded):** `n7a`, `d4`, `d6`. **E. Unsupported (Excluded):** `b12` (`86.7%` missing), `c5` (`75.1%` skip).

### 7 Feature Ablation Experiments (`XGBoost_Default` & `LogisticRegression_Default`, `n = 1,515`)

| Feature Set | `#` | XGB Stratified 5-Fold | LR Stratified 5-Fold | XGB LOCO Pooled | XGB LOCO Mean-City | XGB Worst City | Random vs LOCO Gap |
|---|---:|---:|---:|---:|---:|---:|---:|
| `1_city_only` | 1 | **`0.8232`** | `0.8232` | N/A | N/A | N/A | — |
| `2_activity_only` (`a41a1`) | 1 | `0.4539` | `0.4547` | `0.1967` | `0.4600` | `0.4050` | `+0.2572` |
| `3_experience_and_owner` | 7 | `0.5871` | `0.5736` | `0.2326` | `0.4097` | `0.2643` | `+0.3545` |
| `4_analytic_v2_no_city` | 8 | `0.8022` | `0.7444` | `0.4088` | `0.5393` | `0.2431` | **`+0.3934`** |
| `5_analytic_v2_with_city` | 9 | **`0.9050`** | `0.8805` | N/A | N/A | N/A | — |
| `6_pre_startup_compatible` | 14 | `0.7175` | `0.6651` | **`0.2415`** | **`0.4729`** | `0.3145` | **`+0.4760`** |
| `7_existing_business_rich_no_city` | 21 | `0.8425` | `0.7995` | `0.3220` | `0.4922` | `0.2784` | **`+0.5205`** |

**Top Associative TreeSHAP / Permutation Features (`6_pre_startup_compatible`, associative—not causal):** `c1a` premises type (`SHAP = 0.4857`, `Perm = 0.1048`), `c42a` computer/tablet (`0.2453` / `0.0676`), `b10` owner experience (`0.2361` / `0.0376`), `c31` electricity (`0.1394` / `0.0333`), `b11` education (`0.1270`), `c42c` smartphone (`0.1200`). Activity `a41a1` has near-zero permutation importance (`-0.00046`).

---

## 9–11. Model Selection, Experimental Design & Evaluation Metrics (Phases 6–8)

All **8 required algorithms** (`DummyClassifier`, `LogisticRegression`, `DecisionTree`, `RandomForest`, `ExtraTrees`, `XGBoost`, `LightGBM`, `CatBoost`) plus regularized, class-weighted, sigmoid-calibrated, and nested-tuned variants (`14` configurations total) were evaluated using identical splits (`RANDOM_SEED = 42`) across:
- **A.** Stratified 5-Fold CV · **B.** Repeated Stratified CV (`5×2`) · **C.** Spatial-Block GroupKFold (`885` `id_square` blocks) · **D.** Leave-One-City-Out (4 city holdouts; nested tuning strictly within the 3 training cities).
- **Temporal Validation Note (Protocol E):** ISBS 2024 is a single July–October 2024 cross-section; historical World Bank Enterprise Surveys (`2013/2016/2023`) measure formal firms' employment growth rather than informal monthly profit `n7`, so compatible independent temporal validation data does not exist.

Metrics computed for every experiment (full table in [`model_comparison.csv`](model_comparison.csv)): Accuracy, Balanced Accuracy, Precision, Recall, Specificity, F1, Macro F1, ROC-AUC (with 95% bootstrap CI), Average Precision (PR-AUC), MCC, Confusion Matrix, Brier Score, Log Loss, Expected Calibration Error (ECE), Train-vs-Val Gap, Random-vs-Geographic Gap, and Worst-City Performance.

---

## 12. Experimental Results (8 Algorithms + Variants)

### Table A — Strictly Pre-Startup-Compatible Features (`6_pre_startup_compatible`, 14 features, `n = 1,515`)

| Model | Variant | SKF5 AUC | Spatial-Grp AUC | LOCO Pooled AUC | LOCO Mean-City AUC | Worst City (AUC) | LOCO Brier | LOCO ECE | Random→LOCO Gap |
|---|---|---:|---:|---:|---:|---|---:|---:|---:|
| **DummyClassifier** | baseline | `0.5000` | `0.5000` | **`0.5000`** | **`0.5000`** | Battambang (`0.5000`) | `0.3545` | `0.3545` | `0.0000` |
| **LogisticRegression** | default | `0.6651` | `0.6576` | `0.2158` | `0.4682` | Battambang (`0.3591`) | `0.3816` | `0.4267` | `+0.4493` |
| **LogisticRegression** | regularized | `0.6677` | `0.6613` | `0.1919` | `0.4470` | Battambang (`0.3131`) | `0.3674` | `0.4239` | `+0.4758` |
| **LogisticRegression** | class_weighted | `0.6656` | `0.6607` | `0.3088` | `0.4734` | Battambang (`0.3635`) | `0.3521` | `0.3605` | `+0.3568` |
| **DecisionTree** | default | `0.6833` | `0.6751` | `0.2469` | `0.4678` | Siem Reap (`0.3632`) | `0.3920` | `0.3914` | `+0.4364` |
| **RandomForest** | default | `0.7241` | `0.7239` | `0.2014` | `0.4599` | Battambang (`0.2977`) | `0.3532` | `0.3922` | `+0.5227` |
| **RandomForest** | class_weighted | `0.7138` | `0.7120` | `0.3068` | `0.4516` | Battambang (`0.2761`) | `0.3155` | `0.3049` | `+0.4070` |
| **ExtraTrees** | default | `0.7222` | `0.7219` | `0.2182` | `0.4784` | Battambang (`0.3216`) | `0.3524` | `0.3682` | `+0.5040` |
| **XGBoost** | default | `0.7175` | `0.7098` | `0.2415` | `0.4729` | Battambang (`0.3145`) | `0.3845` | `0.4049` | `+0.4760` |
| **XGBoost** | regularized | `0.6785` | `0.6819` | `0.1853` | `0.4417` | Battambang (`0.2788`) | `0.3505` | `0.4038` | `+0.4932` |
| **XGBoost** | calibrated | `0.6201` | `0.6056` | `0.1592` | `0.4366` | Battambang (`0.2971`) | `0.3309` | `0.4096` | `+0.4609` |
| **XGBoost** | nested_tuned | `0.7147` | `0.7068` | `0.2359` | `0.4647` | Battambang (`0.3212`) | `0.3836` | `0.3948` | `+0.4788` |
| **LightGBM** | default | `0.7180` | `0.7190` | `0.2289` | `0.4598` | Battambang (`0.3040`) | `0.3894` | `0.4057` | `+0.4891` |
| **CatBoost** | default | `0.7158` | `0.7115` | `0.2054` | `0.4592` | Battambang (`0.3069`) | `0.3769` | `0.4158` | `+0.5104` |

### Table B — Analytic V2 Features Without City (`4_analytic_v2_no_city`, 8 features, `n = 1,515`)
- **XGBoost Default:** SKF5 `0.8022` → LOCO Pooled **`0.4088`** / Mean-City `0.5393` (Worst: Siem Reap `0.2431`, Brier `0.3214`, ECE `0.2678`).
- **LogisticRegression ClassWeighted:** SKF5 `0.7443` → LOCO Pooled **`0.6296`** / Mean-City `0.5962` (Worst: Battambang `0.5197`, Brier `0.2404`, ECE `0.1303`) — highest LOCO score across all 28 model×feature-set runs, yet still weak (`0.5197` on Battambang; uses post-launch features `age`, `ir4`, `k11e`, `d10`, `l2`, NOT usable before startup!).

---

## 13. Geographic Generalization & Siem Reap Anomaly Investigation (Phase 3 & 7)

### City-Level Data Quality & Statistical Findings (`χ² = 622.35`, `p = 1.44×10⁻¹³⁴`, `Cramer's V = 0.6409`; Fisher Exact Siem Reap vs Rest `OR = 0.0241`)

| City | Raw `n` | Valid `n7` | `n7` DK (`-9`) | Unweighted Profit % [95% Wilson CI] | Official `wmedian` Weighted % | Zero Profit (`n7=3`) | Loss (`n7=2`) | `d10` Missing % | `k11e` Missing % | Median `d4` Sales (`>0`) | `d4 < 50K` % |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| **Battambang** | `312` | `263` | `15.71%` | `85.93%` `[81.21, 89.62]` | `79.21%` | `11.79%` | `2.28%` | `1.14%` | `43.73%` | **`4,000`** | **`96.83%`** |
| **Phnom Penh** | `747` | `679` | `9.10%` | `72.46%` `[68.98, 75.69]` | `74.25%` | `26.51%` | `1.03%` | **`63.33%`** | `41.97%` | `1,600,000` | `8.55%` |
| **Siem Reap** | `455` | `331` | **`27.25%`** | **`8.76%`** `[6.17, 12.30]` | **`9.16%`** | **`89.43%`** | `1.81%` | `11.18%` | `32.93%` | `800,000` | `38.40%` |
| **Sihanoukville** | `245` | `242` | `1.22%` | `95.45%` `[92.05, 97.44]` | `95.08%` | `3.72%` | `0.83%` | `35.95%` | **`78.51%`** | `2,000,000` | `28.84%` |

### Four Root Causes Proven by V7.4
1. **Why Siem Reap is `8.76%`:** Not losses (`1.81%`, same as other cities), but **`89.43%` "Zero profit" (`n7=3`)** and **`27.25%` "Don't know" (`n7=-9`)**. Sampling weights (`wmedian`) do NOT explain it (`8.76% → 9.16%`). Converging evidence points to **(a) monsoon low-season tourism depression** during July–October 2024 (median sales `800K KHR` = half of Phnom Penh; `6.25×` high/low seasonal swing `1.25M` vs `200K KHR`; September `a14m=9` profitability `4.68%` vs October `17.31%`; CBD & Market Center `0%` profit), AND **(b) potential response-framing/fieldwork effects** (extreme `89.4%` zero-profit & `27.3%` DK clustering; enumerator IDs are absent from the public `.dta`, so interviewer effects cannot be ruled out).
2. **Why Random CV Without `city` Still Hits `0.80`:** Missingness rates of `d10` (`χ²` across cities, `1.1%` vs `63.3%`) and `k11e` (`32.9%` vs `78.5%`) act as stealth proxies for `city`!
3. **Why Pooled LOCO ROC-AUC Collapses Below Mean City-Level ROC-AUC (Cross-Fold Prior Inversion):** When Siem Reap (`8.76%` true positive) is held out, the other 3 training cities average `81.8%` positive, so `XGBoost_Default` assigns Siem Reap a mean predicted probability of **`0.8448`** (pre-startup) / **`0.7934`** (analytic V2). When Sihanoukville (`95.45%` true positive) is held out, Siem Reap pulls the training base rate down to `58.6%`, so `XGBoost_Default` assigns Sihanoukville only **`0.5051`** / **`0.5426`**. Pooling both folds ranks Siem Reap's negatives *above* Sihanoukville's positives, driving pooled AUC below `0.50`! Balancing training priors (`LogisticRegression_ClassWeighted`) eliminates cross-fold prior inversion (`0.4675 → 0.6296` on analytic V2), yet fails completely on pre-startup features (`0.3088` pooled / `0.4734` mean city).
4. **Monetary Unit / Scale Corruption in Raw `.dta`:** Despite the report stating all monetary fields are in KHR, `96.83%` of Battambang `d4` sales and `100%` of Battambang `n7a` profits are `< 50,000` (median `4,000` vs Phnom Penh `1,600,000`), confirming mixed USD/thousands-of-KHR/KHR recording.

---

## 14. Model Reliability & Governance (Phase 12)

Predicted probabilities are **unreliable** for unseen cities (`ECE = 0.3049–0.4267` on pre-startup features; Siem Reap `ECE = 0.7572` for `XGBoost_Default`, predicting `84.5%` probability on a city with `8.8%` observed profitability). Sigmoid calibration inside training cities cannot correct out-of-distribution prior shift (`XGBoost_Calibrated` LOCO `ECE = 0.4096`). Two experimental pipelines (`v74_exp_logreg_prestartup.joblib`, `v74_exp_xgboost_prestartup.joblib`) are saved under `models/experimental/v7_4/` with complete JSON governance cards marked **`EXPERIMENTAL_DISABLED`** and **`PROHIBITED`** for live entrepreneur advice.

---

## 15–19. Discussion, Limitations, Conclusions, Recommendations & Future Research

- **Key Scientific Conclusion:** Reliable geographic generalization of startup profitability prediction is **not achievable** with World Bank ISBS 2024 (`4` cities, `n = 1,515` existing informal businesses, single-month self-reported `n7`). This is a **scientifically valid, high-rigor negative result** that directly justifies SmartRobor AI's safety architecture.
- **Limitations:** Only 4 urban clusters (not 25 provinces); cross-sectional existing informal firms (not pre-startup cohorts tracked 12–24 months post-launch); no enumerator IDs in public `.dta`; mixed monetary scales in `d4`/`n7a`; `0` independently verified startup cost templates.
- **Recommendations & Future Research:**
  1. Keep profitability prediction **DISABLED** in production.
  2. Continue investing in deterministic Decimal financial feasibility, 15-factor explainable screening, fast MoC/OSM/Census data intelligence, and grounded bilingual LLM/RAG explanations.
  3. Collect a **multi-province longitudinal Cambodian startup cohort** (covering ≥10 provinces, pre-launch baseline capital/skills/rent recorded *before* launch, standardized currency validation in CAPI, and verified 6/12/24-month survival & cash-flow outcomes) before revisiting supervised profitability modeling.

---

## 20. References & Primary Repository Evidence

1. World Bank Group, Enterprise Analysis Unit (DECEA). (2024). *The Informal Sector Enterprise Surveys in Cities in Cambodia, 2024 — Implementation Report* (Fieldwork: Mekong Economics Ltd & MRTS Consulting, July–October 2024). Repository: `datasets/v3/source/Cities in Cambodia2024_Informal Sector Enterprise Surveys_Implementation Report.pdf`.
2. World Bank Group. (2024). *Cambodia Informal Sector Enterprise Survey 2024 Questionnaire & Microdata (`Cambodia-2024-ISBS-full-data.dta`)*. Repository: `datasets/raw/Cambodia-2024-ISBS-full-data.dta`, `datasets/v3/source/Cambodia Informal Sector Enterprise Survey_2024.pdf`.
3. Aga, G., Francis, D., Jolevski, F., Rodriguez Meza, J., & Wimpey, J. (2022). *Surveying Informal Businesses: Methodology and Applications*. World Bank Policy Research Working Paper No. WPS 9905.
4. Aberra, A., Aga, G., Jolevski, F., & Karalashvili, N. (2022). *Understanding Informality: Comprehensive Business-level Data and Descriptive Findings*. World Bank Policy Research Working Paper No. WPS 10208.
5. Thompson, S. K. (1990, 1991). *Adaptive Cluster Sampling* & *Stratified Adaptive Cluster Sampling*. JASA 85(412) & Biometrika 78(2).
6. National Institute of Statistics (NIS) Cambodia (2022). *Economic Census of Cambodia 2022*; Ministry of Commerce Cambodia (`businessregistration.moc.gov.kh`); OpenStreetMap Contributors (ODbL).

---

## Appendix — Bilingual Thesis Defense Answers (English & Khmer)

### Q1: Why were there 278 repeated rows in `analytic.csv`, and did removing them fix the model?
- **English:** Our audit of the raw World Bank `.dta` proved all `1,759` business IDs (`idstd`) are 100% unique with `0` duplicate interviews across 190 raw columns. The `278` repeated rows were legitimate distinct businesses that collided after projecting 192 variables onto 9 coarse columns (including 34 identical-feature groups with opposite targets). Sensitivity testing proved deduplication barely changed XGBoost performance (`0.8022 → 0.7993` CV; `0.4088 → 0.3962` LOCO), demonstrating that geographic shift—not duplicates—caused the collapse.
- **ភាសាខ្មែរ៖** ការត្រួតពិនិត្យឯកសារដើម `.dta` បង្ហាញថា លេខសម្គាល់អាជីវកម្ម (`idstd`) ទាំង `១,៧៥៩` ខុសគ្នាទាំងអស់ (គ្មានការសម្ភាសន៍ស្ទួនឡើយ)។ ជួរដូចគ្នាចំនួន `២៧៨` កើតឡើងដោយសារការបង្រួមអថេរ ១៩២ មកត្រឹម ៩ អថេរធំៗ ដែលធ្វើឱ្យអាជីវកម្មតូចៗផ្សេងគ្នាមានតម្លៃដូចគ្នា។ ការសាកល្បងលុបជួរស្ទួនផ្លាស់ប្តូរពិន្ទុ ROC-AUC តិចតួចណាស់ (`0.8022 → 0.7993`) ដែលបញ្ជាក់ថា ភាពខុសគ្នារវាងទីក្រុងគឺជាមូលហេតុពិតប្រាកដ មិនមែនទិន្នន័យស្ទួនទេ។

### Q2: Why does Siem Reap have only 8.76% profitability, and why did all 8 ML models fail on unseen cities?
- **English:** Siem Reap did not report high losses (`1.81%`, similar to other cities); instead `89.43%` reported "Zero profit" (`n7=3`) and `27.25%` answered "Don't know" (`n7=-9`). Official `wmedian` sampling weights barely change it (`9.16%`). Evidence points to July–October 2024 monsoon low-season tourism slowdown (median sales half of Phnom Penh; September profitability `4.68%`) alongside possible survey response framing. Because the 4 cities span `8.76%` to `95.45%` positive rates, models trained on 3 cities assign `84.5%` predicted probability to Siem Reap while assigning only `50.5%` to Sihanoukville—inverting rankings when pooled (`0.16–0.31` AUC on pre-startup features across all 8 algorithms). Therefore, keeping startup profitability prediction disabled is the only scientifically responsible choice.
- **ភាសាខ្មែរ៖** សៀមរាបមិនមែនមានអាជីវកម្មខាតច្រើនទេ (`Loss` មានតែ `១.៨១%`) ប៉ុន្តែ `៨៩.៤៣%` ឆ្លើយថា «រួចដើម/គ្មានចំណេញ» (`Zero profit`) និង `២៧.២៥%` ឆ្លើយថា «មិនដឹង»។ ទម្ងន់ស្ទង់មតិ `wmedian` មិនអាចពន្យល់ភាពខុសគ្នានេះបានទេ (`៨.៧៦% → ៩.១៦%`)។ ភស្តុតាងបង្ហាញពីផលប៉ះពាល់នៃរដូវវស្សាដែលភ្ញៀវទេសចរតិច (ខែកក្កដា–តុលា ២០២៤ ចំណូលលក់កណ្តាលនៅសៀមរាបមានត្រឹមពាក់កណ្តាលនៃភ្នំពេញ) រួមជាមួយឥទ្ធិពលដែលអាចកើតមានពីរបៀបឆ្លើយសំណួរ។ ដោយសារភាពខុសគ្នាខ្លាំងពី `៨.៧៦%` ដល់ `៩៥.៤៥%` ក្បួន ML ទាំង ៨ បរាជ័យលើទីក្រុងថ្មី (`AUC < 0.50` លើអថេរមុនបើកអាជីវកម្ម) ដូច្នេះ SmartRobor AI រក្សាការបិទមុខងារព្យាករណ៍ប្រាក់ចំណេញដើម្បីការពារសហគ្រិន។
