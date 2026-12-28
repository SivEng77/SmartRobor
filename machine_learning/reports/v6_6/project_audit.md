# SmartRobor AI — V6.5 Pre-Upgrade Project Audit (for V6.6)

**Audit date:** 2026-12-24  
**Auditor:** Automated Senior Engineering & ML Handover Audit  
**Workspace:** `D:\AI-Research`  
**Backup created:** `backups/pre-v6_6/`

---

## 1. Independently Verified Baseline Metrics

| Metric | Handover Claim | Independently Verified | Match? | Notes |
|---|---:|---:|---|---|
| Automated tests passed | 352 | **352** | Exact | `pytest -v` completed in 31.63s |
| Skipped tests | 1 | **1** | Exact | `tests/test_v5_live.py` (opt-in via `V5_LIVE=1`) |
| Warnings | 1 | **1** | Exact | `tests/test_collection.py:13` (`Pandas4Warning` on `read_excel` default engine) |
| Research notebooks | 95 | **95** | Exact | `01_data_exploration.ipynb` through `95_v6_5_final_research_results.ipynb` |
| Dataset files (persistent audit) | 73 | **73 audited / 82 total on disk** | Verified | 73 in `reports/v6_5/dataset_audit.csv` (+9 derived/index files on disk) |
| MoC company records | 30,874 | **30,874** | Exact | `datasets/v4/directory.sqlite` (`businesses` where `source='MoC'`) |
| Mapped OSM business records | 18,134 | **18,134** | Exact | `datasets/v4/directory.sqlite` (`businesses` where `source='OSM'`) |
| Business activity records | 120,009 | **120,009** | Exact | Across 1,007 distinct CSIC/ISIC codes (216 3-digit, 791 5-digit) |
| Interviews with financial amounts | 1,448 | **1,448** | Exact | Out of 1,759 ISBS 2024 interviews across 4 cities |
| Discoverable business categories | 115 | **115** | Exact | `datasets/processed/v6_5/taxonomy.json` (62 mapped tags + 53 MoC groups) |
| Simulated startup cost templates | 12 | **12** | Exact | `datasets/processed/business_market_analysis_simulated.csv` |
| Categories without startup costs | 103 | **103** | Exact | 115 − 12 = 103 |
| Unclassified activity records | 101,125 | **101,125** | Exact | 935 of 1,007 distinct codes (`datasets/processed/v6_5/activity_mapping.csv`) |
| Cambodian jurisdictions | 25 | **25** | Exact | All 24 provinces + Phnom Penh |
| Active V6.5 server | `127.0.0.1:8167` | **Listening (PID 8412)** | Verified | Preserved untouched; port `8168` is free for V6.6 |
| Local Ollama server | `qwen3:4b` | **Online (`127.0.0.1:11434`)** | Verified | `qwen3:4b` Q4_K_M installed (2.50 GB); GTX 1660 Ti (6 GB VRAM), 15.84 GB RAM |

---

## 2. Root-Cause Findings Requiring V6.6 Fixes

### 2.1 Recommendation Count Mismatch Bug (Phase 2)
- **Location:** `src/v6/advisor.py:364`, `src/v6_5/planning.py:21`, `src/v5/intent.py:173`.
- **Root cause:**
  1. `src/v6/advisor.py` hardcodes `for r in rows[:2]` when constructing the natural-language answer, truncating explanations to 2 businesses even when 3 or 5 cards are returned.
  2. `respond()` calls `rank(p, cheap=...)` without extracting or passing a user-requested count (`top_n`).
  3. `src/v6_5/planning.py` restricts `Choice.top_n` to `Literal[3, 5, 10]`, blocking Top 1 and Top 2 requests.
  4. Khmer count expressions (`មួយ`, `ពីរ`, `បី`, `ប្រាំ`, `ដប់`, `ពីរដំបូង`, `ល្អបំផុតមួយ`, `ចំនួន ៣`) are not comprehensively parsed.

### 2.2 Recommendation Scoring Collapse to Budget Surplus (Phase 3)
- **Location:** `src/v6/engine.py:398–423`.
- **Root cause:** `config/v65.json` defines 8 weights (`budget: 20, skills: 15, sustainability: 15, location: 10, competition: 10, market: 10, preferences: 15, time: 5`), yet `src/v6/engine.py` leaves `location`, `competition`, `market`, and `time` permanently `None`. For a standard profile specifying only budget ($5,000), reserve ($1,000), and province (Battambang), only `factors["budget"] = spare / available` is non-null, so normalization divides out the weight and yields exact surplus percentages: Fast Food 19.25/100 ($770/$4,000), Clothing Shop 18.50/100 ($740/$4,000), Coffee Shop 5.50/100 ($220/$4,000).

### 2.3 Missing Financial Input Validation (Phase 4)
- **Location:** `src/v6/engine.py:376–378` and `Profile` validator.
- **Root cause:** `reserve > investment_budget` (e.g., $5,001 > $5,000) is not rejected at schema validation; `rank()` silently excludes every business and returns HTTP 200 with `recommendations: []`. Contribution margin violations, missing KHR exchange rates for screening, and non-finite inputs also require explicit HTTP 422 responses in V6.6.

### 2.4 Business Activity Classification Gap (Phase 5)
- **Location:** `scripts/v65_extract.py:123–134`.
- **Root cause:** Only 10 three-digit ISIC/CSIC prefixes (`561, 563, 551, 452, 471, 620, 477, 862, 472, 681`) were mapped, leaving 935 codes and 101,125 rows (84.3% of all activity rows) unclassified—including 32,772 wholesale rows (Division 46), 9,620 construction rows (Divisions 41–43), 6,878 transport/logistics rows (Divisions 49/52), and thousands of retail, real estate, agriculture, education, manufacturing, and professional service codes.

### 2.5 Financial Data Coverage Gap (Phase 6)
- **Verified fact:** ISBS 2024 (`1,759` interviews; `1,448` with nonnegative monetary fields across 4 cities) reports monthly sales, labor, electricity, materials, resale purchases, and net magnitude—all for **existing** firms, with documented KHR units and unverified cross-city scale anomalies (e.g., Battambang median sales 4,000 vs Phnom Penh 1,500,000). It contains zero startup capital, rent, equipment, or setup fields. All 12 launch templates remain simulated; 103 taxonomy categories lack templates and require an interactive user-assumption builder.

### 2.6 Machine Learning Usage & Leakage Audit (Phase 7)
- **Verified fact:** 27 serialized model artifacts exist across `models/`, `models/v2/`, `models/v4/`, and `models/v5/e5`. Only `models/v5/e5` (multilingual E5-small embeddings) is used in live RAG search; all tabular `.pkl` / `.joblib` classifiers (`LogisticRegression`, `DecisionTree`, `RandomForest`, `ExtraTrees`, `XGBoost`, `KMeans`, `AgglomerativeClustering`) are research-only or legacy artifacts. Live recommendation engines (`V2`–`V6.5`) are 100% deterministic rule-based / weighted scoring engines, NOT ML predictions.

### 2.7 Khmer Assistant, Local LLM & RAG Gaps (Phases 8–10)
- **Khmer NLU:** `src/v6/advisor.py` misses natural expressions (part-time side income, IT/computer repair skill, student evening schedule, negative food exclusions in Khmer `មិនចង់លក់ម្ហូបអាហារ`, budget updates `បន្ថែមដើមទុនដល់ ១០០០០ ដុល្លារ`, and already-answered question tracking).
- **Local LLM (`qwen3:4b`):** V6.5 benchmark showed only 9/100 exact canonical province agreement in Khmer (vs 94/100 English) and 35/100 tool accuracy in Khmer due to prompt ambiguity and lack of canonical province list; additionally, V6/V6.5 chat endpoints never actually used Ollama—they returned purely deterministic templates without exposing `provider`/`model`/`generation_mode`.
- **RAG (`src/v5/knowledge.py`, `src/v6_5/knowledge.py`):** E5-small (384-dim) + Qdrant + BM25 + numpy vector matrix (211 chunks) work locally, but need minimum relevance thresholds for hybrid/reranked modes, richer bilingual query expansion, explicit "insufficient evidence" responses, and strict separation of MoC vs OSM provenance.

### 2.8 Dashboard Navigation & UI/UX Complexity (Phase 11–12)
- `web/js/app.js` currently renders **40+ sidebar items** across overlapping V2, V3, V4, V5, V6, and V6.5 sections with duplicated labels (e.g., multiple Recommendation, Financial, Market, and Model screens).
- No unified **System Status** diagnostics screen exposing live FastAPI, Ollama, RAG, DB, ML model status, latency, memory, and honest status badges.

---

## 3. Preservation & Backup Verification

All original files prior to V6.6 modifications have been copied to `backups/pre-v6_6/`:
- `api/`, `src/`, `config/`, `web/`, `tests/`
- `README.md`, `PROJECT_PROGRESS.md`, `requirements.txt`, `requirements-service.txt`, `docs/SmartRobor.postman_collection.json`
- Original `datasets/`, `models/`, and `notebooks/01`–`95` remain untouched in place.
