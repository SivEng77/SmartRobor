# SmartRobor AI V7.4.1 — Research Correction & Scientific Verification Report

**Research Version:** `V7.4.1` (`7.4.1-research`, correcting V7.4 reporting defects while preserving original `reports/v7_4/` untouched)  
**Active Application Runtime:** `V7.3.1` (`206` API paths preserved; startup profitability prediction remains **DISABLED**)  
**Backup Baseline:** `backups/pre-v7_4_1/` · **Date:** `2026-12-26`  
**Corrected Artifacts in This Folder:** [`corrected_model_comparison.csv`](corrected_model_comparison.csv) · [`corrected_geographic_validation.csv`](corrected_geographic_validation.csv) · [`repeated_cv_fold_results.csv`](repeated_cv_fold_results.csv) · [`metric_verification.csv`](metric_verification.csv) · [`experiment_registry.json`](experiment_registry.json)

---

## 1. Original Problems Confirmed by Independent Code Review

An independent scientific review identified **three genuine research-reporting defects** in V7.4 (`src/v7_4/experiments.py` and its exported CSV/JSON outputs):

1. **Defect 1 — Misleading Repeated Cross-Validation Label (`rskf_5x3_roc_auc`):** `RepeatedStratifiedKFold(n_splits=5, n_repeats=2, random_state=42)` executed **5 folds × 2 repetitions (10 folds)**, yet exported the column as `rskf_5x3_roc_auc` and documented "Repeated 5×3 CV (15 folds)" in comments and experimental governance cards.
2. **Defect 2 — Invalid Substitution of Ordinary CV for Nested XGBoost Repeated CV:** Line 542 contained `res_rskf = evaluate_cv(...) if not is_nested else res_skf`, silently copying single-pass 5-fold stratified CV scores into the repeated-CV column for `XGBoost_NestedTuned` instead of executing genuine repeated nested cross-validation.
3. **Defect 3 — Misnamed `true_positive_rate` Column Containing Positive Prevalence:** Line 613 exported `"true_positive_rate": cm["positive_rate"]` (`np.mean(y_true) = (TP + FN) / N`), which is **observed positive prevalence**, NOT True Positive Rate (`TPR = TP / (TP + FN) == Recall`). For example, on Siem Reap (`XGBoost_Default`, pre-startup features), observed positive prevalence is `0.0876` (`29/331`), whereas actual `TPR = Recall = 29 / (29 + 0) = 1.0000` (with `Specificity = 3 / 302 = 0.0099` and `299` false positives).

Additionally, our V7.4.1 audit caught one minor metadata discrepancy (`LogisticRegression_Regularized` listed `l1_ratio: 0.0` in metadata while invoking default L2 `LogisticRegression(C=0.1)`) and sharpened notebook `156` to strictly distinguish **verified observations** from **unproven causal hypotheses** regarding Siem Reap.

---

## 2. Root Causes

1. **Incomplete Refactor During Performance Optimization:** When `n_repeats` was reduced from `3` to `2` in V7.4 to keep Windows CPU runtime bounded, the variable name (`rskf_5x3`), CSV column (`rskf_5x3_roc_auc`), inline comment, and governance card string were not updated to `5x2`.
2. **Shortcut in `XGBoost_NestedTuned` Branch:** To avoid running inner 3-fold tuning across 10 outer folds, the conditional fallback `else res_skf` reused the 5-fold result rather than executing genuine repeated nested CV or recording `NaN`/`NOT EVALUATED`.
3. **Terminology Conflation in Export Dict:** The per-city export loop mapped `cm["positive_rate"]` (ground-truth prevalence) to the key `"true_positive_rate"` instead of `"positive_prevalence"` and omitted exporting actual `TPR = TP / (TP + FN)` alongside `recall`.

---

## 3. Source Files & Notebooks Affected

- **Source Code:** `src/v7_4/__init__.py`, `src/v7_4/experiments.py`
- **Model Metadata:** `models/experimental/v7_4/v74_exp_logreg_prestartup_card.json`, `models/experimental/v7_4/v74_exp_xgboost_prestartup_card.json`
- **Research Notebooks (Updated & Re-Executed, Original Numbering Preserved):**
  - `notebooks/02_data_preparation/156_world_bank_data_quality_audit.ipynb`
  - `notebooks/05_model_training/157_feature_engineering_and_model_comparison.ipynb`
  - `notebooks/06_model_evaluation/158_geographic_generalization_validation.ipynb`
  - `notebooks/12_thesis_results/159_final_ml_research_findings.ipynb`
- **Regression Tests:** `tests/test_v741.py` (15 new scientific verification tests)
- **Documentation (7 Updated):** `AI_RESEARCH_EVALUATION.md`, `THESIS_DEFENSE_GUIDE.md`, `MODEL_REGISTRY.md`, `DATASET_REGISTRY.md`, `PROJECT_STATUS.md`, `CHANGELOG.md`, `notebooks/README.md` (+ `PROJECT_PROGRESS.md`)

---

## 4. Previous Implementation vs. 5. Corrected Implementation

| Area | Previous V7.4 Implementation | Corrected V7.4.1 Implementation |
|---|---|---|
| **Repeated CV Label & Folds** | `rskf_5x3 = RepeatedStratifiedKFold(n_splits=5, n_repeats=2)` exported as `rskf_5x3_roc_auc` | `rskf_5x2 = RepeatedStratifiedKFold(n_splits=5, n_repeats=2)` (`10` folds); exported explicitly as `rskf_5x2_n_folds`, `rskf_5x2_roc_auc_pooled`, `rskf_5x2_roc_auc_mean_rep`, `rskf_5x2_roc_auc_std_rep`, `rskf_5x2_roc_auc_mean_fold`, `rskf_5x2_roc_auc_std_fold`, `rskf_5x2_roc_auc_obs_avg`, `rskf_5x2_time_sec` |
| **Nested XGBoost Repeated CV** | `res_rskf = ... if not is_nested else res_skf` (copied 5-fold CV!) | Genuine **10-outer-fold (`5×2`) Repeated Nested CV** (`nested_xgb=True`) with inner 3-fold tuning strictly inside each outer training partition (`n_tr=1,212`, `n_va=303`, `id_overlap=0`), recording all 10 outer-fold metrics, selected hyperparameters & timing in `repeated_cv_fold_results.csv` |
| **Repeated Prediction Aggregation** | Added into single `oof_probs` sum without per-repetition tracking | Separate `rep_oof_probs` matrix of shape `(2, 1515)` (zero overwrites; verified every observation gets exactly 1 prediction per repetition), reporting per-repetition mean/std, per-fold mean/std, observation-averaged OOF, and pooled distinctly |
| **Prevalence vs. TPR** | `"true_positive_rate": cm["positive_rate"]` (`np.mean(y_true)`) | `"positive_prevalence": (TP + FN) / N` and `"true_positive_rate": TP / (TP + FN)` verified `== recall` (returning `None` cleanly when denominator is `0`) |
| **Metric Verification** | None automated | Independent `verify_metrics_from_confusion_matrix()` checks every single confusion matrix (`168 / 168`) and exports `metric_verification.csv` |

---

## 6. Before and After Results

### A. Genuine 5×2 Repeated Nested Cross-Validation (`XGBoost_NestedTuned`, 10 Outer Folds)

| Feature Set | V7.4 Previous (Invalid 5-Fold Reuse) | V7.4.1 Genuine 5×2 Repeated Nested CV (10 Outer Folds) | Actual Runtime |
|---|---:|---|---:|
| **`4_analytic_v2_no_city`** | `0.7936` (copied from `SKF5`) | Pooled `0.7928` · **Mean Rep `0.7929 ± 0.0010`** · Mean Fold `0.7955 ± 0.0293` (`10/10` folds, `0` ID overlap) | `4.425s` |
| **`6_pre_startup_compatible`** | `0.7147` (copied from `SKF5`) | Pooled `0.7166` · **Mean Rep `0.7166 ± 0.0026`** · Mean Fold `0.7183 ± 0.0263` (`10/10` folds, `0` ID overlap) | `5.166s` |

### B. Reproducibility Check & Corrected Geographic Validation (`XGBoost_Default`, `6_pre_startup_compatible`)
- **Stratified 5-Fold ROC-AUC:** `0.7175` (exact match to reference `0.7175`)
- **Repeated 5×2 ROC-AUC:** Mean Rep `0.7213 ± 0.0054` · Mean Fold `0.7239 ± 0.0301`
- **Leave-One-City-Out Pooled ROC-AUC:** `0.2415` (exact match to reference `0.2415`)
- **Leave-One-City-Out Mean City-Level ROC-AUC:** `0.4729` (exact match to reference `0.4729`)

| Held-Out City | `n` | **Positive Prevalence** *(was mislabeled TPR)* | Train Prevalence | Mean Pred Prob | ROC-AUC | Bal. Acc | Precision | **Recall = Actual TPR** | Specificity | F1 | Brier | Confusion Matrix `[[TN,FP],[FN,TP]]` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **Battambang** | `263` | `0.8593` | `0.6006` | `0.4932` | `0.3145` | `0.3854` | `0.8045` | **`0.4735`** | `0.2973` | `0.5961` | `0.3279` | `[[11, 26], [119, 107]]` |
| **Phnom Penh** | `679` | `0.7246` | `0.5813` | `0.5682` | `0.4000` | `0.4386` | `0.6865` | **`0.6098`** | `0.2674` | `0.6459` | `0.3035` | `[[50, 137], [192, 300]]` |
| **Siem Reap** | `331` | `0.0876` | `0.8015` | `0.8448` | `0.3923` | `0.5050` | `0.0884` | **`1.0000`** | **`0.0099`** | `0.1625` | `0.6660` | `[[3, 299], [0, 29]]` |
| **Sihanoukville** | `242` | `0.9545` | `0.5868` | `0.5051` | `0.7849` | `0.7446` | `1.0000` | **`0.4892`** | `1.0000` | `0.6570` | `0.2883` | `[[11, 0], [118, 113]]` |

**Why Pooled Geographic ROC-AUC (`0.2415`) Diverges Sharply from Mean City-Level ROC-AUC (`0.4729`):**  
Because each LOCO fold is trained on a different 3-city mixture, training-city positive prevalence jumps to **`0.8015`** when Siem Reap (`0.0876` actual prevalence) is held out, causing the model to output a mean probability of **`0.8448`** for Siem Reap (predicting positive for `328/331` firms → `TPR = 1.0000`, `Specificity = 0.0099`, `299` false positives). Conversely, when Sihanoukville (`0.9545` actual prevalence) is held out, Siem Reap pulls training prevalence down to **`0.5868`**, yielding a mean predicted probability of only **`0.5051`**. When pooled into one global ROC curve, cross-fold probability scales are incomparable: Siem Reap's `299` false-positive negatives outrank Sihanoukville's `118` false-negative positives, driving pooled ROC-AUC (`0.2415`) far below the average within-city ROC-AUC (`0.4729`). Predictions are **never** artificially reversed.

---

## 7. Independent Mathematical Verification

[`metric_verification.csv`](metric_verification.csv) independently re-derives `positive_prevalence`, `accuracy`, `true_positive_rate`, `recall`, `specificity`, `balanced_accuracy`, `precision`, `f1`, `macro_f1`, and `mcc` purely from `[[TN, FP], [FN, TP]]` across all **168 confusion matrices** (`28` model×feature runs × `[skf5_pooled, loco_pooled, 4 per-city holdouts]`):
- **Result:** **`168 / 168` (`100.0%`) verified within `<= 0.0005` rounding tolerance**, `0` discrepancies, `TPR == Recall` on `100%` of rows, `train_size + test_size == 1,515` on `100%` of folds.

---

## 8. Regression Test & Integrity Verification Results

- **New Scientific Regression Tests (`tests/test_v741.py`):** `15 / 15` passed (fold counts, zero `5x3` names, genuine nested `5×2` execution, zero OOF overwrite, prevalence vs `TPR == Recall`, specificity + undefined handling, `168/168` CM verification, exact sample sizes, `0` ID overlap, zero held-out city leakage, train-only preprocessing, disabled experimental models, live metric reproducibility, and `V7.3.1` runtime invariance).
- **Complete Automated Test Suite (`V5_LIVE=1 V7_LIVE_OLLAMA=1`):** Verified after all code & notebook edits (see final summary / `v741_final_pytest.xml`).
- **Preservation Checks:** `206 / 206` OpenAPI paths unchanged (`V7.3.1` runtime), `85 / 85` original dataset SHA-256 identical, `44 / 44` original model SHA-256 identical, `159 / 159` notebooks present, and `4 / 4` updated notebooks (`156`–`159`) executed cleanly (`0` errors).

---

## 9. Remaining Research Limitations

1. **Four Surveyed Cities Only:** ISBS 2024 covers Battambang, Phnom Penh, Siem Reap, and Sihanoukville—not all 25 Cambodian provinces; nationwide generalization cannot be claimed.
2. **Existing Informal Firms ≠ Future Startups:** `n7` captures single-month self-reported profitability of existing informal enterprises, not 12–24 month post-launch startup survival.
3. **Unresolved Cause of Siem Reap Distribution:** Observations (`89.43%` Zero profit, `27.25%` DK, `1.81%` Loss, `wmedian` `9.16%`) are verified, while causal attribution to monsoon seasonality, local economic shock, or interviewer framing remains unproven (enumerator IDs are absent from the public `.dta`).
4. **No Compatible Longitudinal Temporal Validation:** Historical World Bank Enterprise Surveys measure formal firms' employment growth rather than informal monthly `n7`.
5. **Independent Human Evaluation Pending:** Khmer language fluency (`/5`), recommendation `Precision@5`, and entrepreneur satisfaction (`/5`) require independent human reviewers.

---

## 10. Thesis Defense Explanations (English & Khmer)

### Q1. Where does your AI training data come from? / តើទិន្នន័យហ្វឹកហាត់ AI របស់អ្នកមកពីណា?
- **English:** Our ML profitability experiments use the World Bank Group's **2024 Informal Sector Enterprise Surveys in Cities in Cambodia** (`Cambodia-2024-ISBS-full-data.dta`: `1,759` unique informal business interviews across 4 cities, `1,515` valid `n7` responses after excluding `244` "Don't know" answers). For active business intelligence (non-profitability), SmartRobor uses Ministry of Commerce registrations (`30,874` firms / `120,009` activities, no GPS), OpenStreetMap POIs (`18,134`), NIS Economic Census 2022 (`25` provinces), and `12` clearly labeled simulated USD templates.
- **ភាសាខ្មែរ៖** ការពិសោធន៍ Machine Learning ប្រើប្រាស់ទិន្នន័យស្ទង់មតិផ្លូវការរបស់ធនាគារពិភពលោកឆ្នាំ ២០២៤ (`Cambodia-2024-ISBS-full-data.dta`) ដែលមានអាជីវកម្មក្រៅប្រព័ន្ធខុសគ្នាចំនួន `១,៧៥៩` នៅទីក្រុង ៤ (`១,៥១៥` ចម្លើយត្រឹមត្រូវក្រោយដក `២៤៤` ចម្លើយ «មិនដឹង»)។ ចំណែកមុខងារព័ត៌មានទីផ្សារប្រើទិន្នន័យក្រសួងពាណិជ្ជកម្ម MoC (`៣០,៨៧៤` ក្រុមហ៊ុន), OpenStreetMap (`១៨,១៣៤`), ជំរឿនសេដ្ឋកិច្ច ២០២២ (`២៥` ខេត្ត/រាជធានី) និងគំរូដើមទុនសន្មត `១២`។

### Q2. How do you ensure your model works on new data? / តើអ្នកធានាថាម៉ូដែលដំណើរការល្អលើទិន្នន័យថ្មីដោយរបៀបណា?
- **English:** We do NOT rely on ordinary random cross-validation alone. We test every model across four progressively stricter protocols using leakage-free `scikit-learn` pipelines fitted strictly inside training partitions: Stratified 5-Fold CV, genuine **5×2 Repeated Nested CV (`10` folds)**, Spatial-Block GroupKFold (`885` `150m×150m` grid squares), and **Leave-One-City-Out (LOCO)** across all 4 cities—verifying zero interview-ID overlap and zero held-out-city leakage.
- **ភាសាខ្មែរ៖** យើងមិនពឹងផ្អែកតែលើការបែងចែកចៃដន្យឡើយ។ យើងសាកល្បងម៉ូដែលដោយប្រើ Pipeline ការពារការលេចធ្លាយទិន្នន័យតាម ៤ កម្រិត៖ Stratified 5-Fold, Repeated Nested CV `5×2` (`១០` ផ្នែក) ពិតប្រាកដ, Spatial-Block GroupKFold (`៨៨៥` ប្លុក) និង Leave-One-City-Out ដកទីក្រុងមួយចេញម្តងៗ ដោយផ្ទៀងផ្ទាត់ថាគ្មានការជាន់គ្នានៃលេខសម្គាល់ `idstd` ឡើយ។

### Q3. How do you measure prediction accuracy and reliability? / តើអ្នកវាស់ភាពត្រឹមត្រូវ និងភាពជឿទុកចិត្តនៃការព្យាករណ៍ដោយរបៀបណា?
- **English:** We separate thresholded classification metrics (`Accuracy`, `Balanced Accuracy`, `Precision`, `Recall = True Positive Rate`, `Specificity`, `F1`, `Macro F1`, `MCC`, `Confusion Matrix`) from ranking metrics (`ROC-AUC` with 95% bootstrap CIs, `Average Precision`) and probability reliability metrics (`Brier Score`, `Log Loss`, `Expected Calibration Error`, `Calibration Curves`), and independently verify `168/168` confusion matrices mathematically. We never report a single accuracy percentage as overall system accuracy.
- **ភាសាខ្មែរ៖** យើងវាស់ដោយឡែករវាងម៉ែត្រចាត់ថ្នាក់ (`Accuracy`, `Balanced Accuracy`, `Precision`, `Recall = TPR`, `Specificity`, `F1`, `MCC`), ម៉ែត្រតម្រៀប (`ROC-AUC`, `PR-AUC`) និងភាពជឿទុកចិត្តនៃប្រូបាប៊ីលីតេ (`Brier Score`, `Log Loss`, `ECE`) ព្រមទាំងផ្ទៀងផ្ទាត់គណិតវិទ្យា `១៦៨/១៦៨` តារាង Confusion Matrix ដោយឯករាជ្យ។

### Q4. Why does geographic generalization fail? / ហេតុអ្វីបានជាការផ្ទេរឆ្លងទីក្រុង (Geographic Generalization) បរាជ័យ?
- **English:** Two verified structural reasons: (1) Extreme city-level prevalence divergence (`8.76%` in Siem Reap vs `95.45%` in Sihanoukville, `χ² = 622.35`, `Cramer's V = 0.6409`), which causes cross-fold probability prior inversion (models trained without Siem Reap predict `0.8448` probability on Siem Reap's `8.76%` prevalence, yielding `299` false positives and `0.0099` specificity); and (2) within-city feature/missingness patterns (`d10` missing `1.1%–63.3%`, `k11e` missing `32.9%–78.5%`) act as city proxies in random CV but do not transfer to unseen cities, driving every algorithm below `0.50` ROC-AUC on pre-startup features under LOCO (`0.159–0.309` pooled; `0.437–0.478` mean city).
- **ភាសាខ្មែរ៖** មូលហេតុសំខាន់ ២ គឺ៖ (១) អត្រាវិជ្ជមានខុសគ្នាខ្លាំងរវាងទីក្រុង (`៨.៧៦%` នៅសៀមរាប ធៀបនឹង `៩៥.៤៥%` នៅព្រះសីហនុ) ដែលបណ្តាលឱ្យប្រូបាប៊ីលីតេឆ្លងទីក្រុងបញ្ច្រាសគ្នា (ម៉ូដែលទាយប្រូបាប៊ីលីតេ `0.8448` លើសៀមរាប បង្កកំហុស False Positive `២៩៩` និង Specificity ត្រឹម `0.0099`) និង (២) អត្រាខ្វះទិន្នន័យ (`d10`, `k11e`) ដើរតួជាសញ្ញាទីក្រុងក្នុងការបែងចែកចៃដន្យ ប៉ុន្តែមិនអាចផ្ទេរទៅទីក្រុងថ្មីបានទេ ធ្វើឱ្យក្បួនទាំង ៨ ធ្លាក់ទាបជាង `0.50` ROC-AUC។

### Q5. Why is startup profitability prediction disabled? / ហេតុអ្វីបានជាមុខងារព្យាករណ៍ប្រាក់ចំណេញសម្រាប់អាជីវកម្មថ្មីត្រូវបានបិទ?
- **English:** Because (1) every algorithm failed unseen-city validation and probability calibration (`LOCO ECE 0.305–0.427`), and (2) existing informal enterprises' last-month profit (`n7`) is fundamentally a different target from future startup survival across Cambodia's 25 provinces. Keeping it disabled is an intentional, evidence-based AI governance safeguard that prevents misleading financial advice.
- **ភាសាខ្មែរ៖** ពីព្រោះ (១) ក្បួន ML ទាំងអស់បរាជ័យលើទីក្រុងថ្មី និងមានកំហុសប្រូបាប៊ីលីតេខ្ពស់ (`ECE 0.305–0.427`) និង (២) ប្រាក់ចំណេញខែមុនរបស់អាជីវកម្មក្រៅប្រព័ន្ធដែលមានស្រាប់មិនដូចគ្នានឹងភាពជោគជ័យរបស់អាជីវកម្មថ្មីនាពេលអនាគតទេ។ ការបិទមុខងារនេះគឺជាវិធានការអភិបាលកិច្ច AI ប្រកបដោយក្រមសីលធម៌វិទ្យាសាស្ត្រ។

### Q6. What is the actual contribution of SmartRobor AI? / តើគុណតម្លៃ និងការរួមចំណែកពិតប្រាកដរបស់ SmartRobor AI គឺជាអ្វី?
- **English:** SmartRobor AI provides Cambodian entrepreneurs with a transparent, auditable decision-support system: (1) bilingual Khmer/English NLU & multi-turn session memory (`sr6`), (2) explainable 15-factor business screening with strict budget & emergency-reserve protection (`0` over-budget violations), (3) exact Python `Decimal` 12-month financial projections, stress tests, and 658-formula Excel/PDF/DOCX business plans, (4) real Cambodian data intelligence (fast FTS5 search over `30,874` MoC firms separated from `18,134` OSM POIs + Economic Census 2022) with Hybrid RAG (`multilingual-e5-small`) and Self-Checked local `qwen3:4b`, and (5) rigorous, reproducible ML research demonstrating why geographic validation and governance matter in emerging-market Fintech AI.
- **ភាសាខ្មែរ៖** SmartRobor AI រួមចំណែកបង្កើតប្រព័ន្ធជំនួយការសម្រេចចិត្តដែលមានតម្លាភាពសម្រាប់សហគ្រិនកម្ពុជា រួមមាន៖ (១) ការយល់ភាសាខ្មែរ/អង់គ្លេស និងការចងចាំការសន្ទនា, (២) ការវិភាគជម្រើសអាជីវកម្ម ១៥ កត្តាដែលគោរពកម្រិតដើមទុន និងប្រាក់បម្រុង ១០០%, (៣) ការគណនាហិរញ្ញវត្ថុ `Decimal` ១២ ខែ និងការនាំចេញផែនការអាជីវកម្ម PDF/DOCX/Excel ៦៥៨ រូបមន្ត, (៤) ព័ត៌មានទិន្នន័យកម្ពុជាពិត (MoC, OSM, ជំរឿនសេដ្ឋកិច្ច ២០២២) ជាមួយ Hybrid RAG និង `qwen3:4b` និង (៥) ការស្រាវជ្រាវ ML ប្រកបដោយសុចរិតភាពវិទ្យាសាស្ត្រ។
