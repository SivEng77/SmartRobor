# Machine Learning & AI Model Transparency Guide — SmartRobor AI V7.3 (មគ្គុទ្ទេសក៍ម៉ូដែល AI និង ML)

Full machine-readable inventory: [`reports/v7_3/model_usage_matrix.csv`](../../reports/v7_3/model_usage_matrix.csv) & `GET /api/v7_3/ml/inventory`.

---

## 1. Quick Answer: Which AI Components Actually Run When I Press **Send**?
*(តើផ្នែក AI ណាខ្លះដែលដំណើរការពិតប្រាកដពេលខ្ញុំចុចប៊ូតុង Send?)*

When you click **Send** in the AI Business Assistant (`http://127.0.0.1:8172/ui#assistant66`):
1. **Rule-Based Bilingual NLU (`src/v7_3/khmer_nlu.py` + `financial_concepts.py`)** — *Custom Python rules (NOT ML)* — parses your Khmer/English message into intents, 11 financial fields, concepts, or what-if questions.
2. **Deterministic Financial & 15-Factor Recommendation Engine (`src/v7_3/recommendations.py` + `financial_qa.py`)** — *Rule-based math & `Decimal` formulas (NOT a trained ML model!)* — enforces budget/reserve gates, ranks eligible businesses, or computes exact what-if numbers.
3. **Pretrained Embedding Model (`intfloat/multilingual-e5-small` + BM25)** — *Pretrained Transformer (ACTIVE)* — retrieves grounded Cambodian evidence passages.
4. **Pretrained Local LLM (`qwen3:4b` via Ollama, ONLY if you checked "Use local Qwen3 4B polish")** — *Pretrained 4B LLM (ACTIVE ON DEMAND)* — writes natural Khmer/English phrasing using Structured JSON Schema. If unchecked or offline, deterministic bilingual output is returned honestly (`generation_mode="deterministic_fallback"`).
5. **9-Rule AI Response Self-Checker (`src/v7_3/self_check.py`)** — *Deterministic validator (ACTIVE)* — blocks hallucinated numbers, profit guarantees, `<think>` leaks, wrong provinces, and raw file paths.

> **Never say:** *"My recommendation score comes from a trained XGBoost profitability model."*  
> **Always say:** *"My live recommendation engine uses an explainable 15-factor deterministic rule-based scorer, paired with pretrained E5 embeddings for Hybrid RAG and optional local Qwen3 4B for natural language synthesis — while historical profitability ML models were intentionally disabled after failing Leave-One-City-Out geographic validation."*

---

## 2. Clear Classification of All 7 Technical Paradigms in This Project

| Paradigm | What It Is in SmartRobor AI | Actively Used Live? |
|---|---|---|
| **1. Pretrained Language Model (LLM)** | `qwen3:4b` (`Q4_K_M`, `2.50 GB`, GTX 1660 Ti `~3.0 GB` VRAM via local Ollama) | **YES** (optional grounded EN/KM synthesis, `use_llm=True`) |
| **2. Pretrained Embedding Model** | `intfloat/multilingual-e5-small` (`384`-dim dense bilingual vectors) | **YES** (Hybrid RAG retrieval alongside BM25) |
| **3. Rule-Based Recommendation Algorithm** | 15-factor weighted suitability scorer + sector diversity (`src/v7_3/recommendations.py`) | **YES** (live ranking engine — NOT a trained ML classifier) |
| **4. Deterministic Financial Calculations** | Exact Python `Decimal` startup, break-even, 12-month cash flow, what-if & Excel formulas | **YES** (100% deterministic; LLM never changes numbers) |
| **5. Custom-Trained Machine Learning** | (A) ISBS 2024 profitability classifiers (`LR`, `DT`, `RF`, `XGB`, `LGBM`, `CatBoost`)<br/>(B) MoC Activity Sector Classifier (`RF` 5-fold GroupKFold `92.20%` Acc) | **(A) DISABLED** (LOCO failed)<br/>**(B) Research benchmark** (hybrid rule/CSIC pipeline used live) |
| **6. Statistical / Spatial Analysis** | Economic Census 2022 provincial counts, OSM BallTree UTM radius counts, clustering | **YES** (descriptive context only; clustering is research-only) |
| **7. Simulated Data** | 12 USD startup cost templates (`config/v6.json`) + synthetic evaluation profiles (`520` NLU / `2,000` profiles) | **YES** (explicitly labeled `SIMULATED` / `SYNTHETIC_EVALUATION`) |

---

## 3. Complete Inventory of Trained & Pretrained Models

| Model / Artifact | Algorithm | Dataset & Target | Validation Method & Result | Active Live? | Why Enabled or Disabled | How to Retrain / Update |
|---|---|---|---|---|---|---|
| `models/v5/ollama/` (`qwen3:4b`) | 4B Transformer LLM (`Q4_K_M`) | Pretrained multilingual corpus (Alibaba Qwen) | Structured JSON live check: EN `1.22s`, KM `3.99s`, `0` CoT leaks | **YES** | Fits 6 GB VRAM (`3.0 GB` used), free & offline | Pretrained (do not retrain; update via approved Ollama model swap) |
| `models/v5/e5/` (`multilingual-e5-small`) | 384-dim Bi-Encoder Transformer | Pretrained multilingual semantic pairs | Hybrid RAG: `Recall@5=1.000`, `MRR=0.870`, `NDCG@5=0.882`, warm `8.87 ms` | **YES** | Strong Khmer/English semantic matching on CPU | Rebuild index with `.\.venv\Scripts\python.exe -m src.v5.knowledge` |
| `models/v2/` & `models/*.pkl` (ISBS Profit Models) | `LogisticRegression`, `DecisionTree`, `RandomForest`, `XGBoost`, `LightGBM`, `CatBoost` | `datasets/v2/analytic.csv` (ISBS 2024, `n=1,237` deduplicated, 4 cities) → binary operating surplus proxy | Random-split AUC `~0.85` **BUT Leave-One-City-Out (LOCO) pooled ROC-AUC = `0.307–0.441`** | **DISABLED** | Severe city confounding (`City 3=8.8%` vs `City 4=95.5%`), `278` duplicates, post-launch features | Do **not** enable until real longitudinal startup outcome data across provinces is collected; re-run `src/v7_2/ml_audit.py` or Notebook `133` |
| MoC Activity Sector Classifier (`src/v7_2/ml_audit.py`) | `RandomForest` / `LightGBM` on TF-IDF | MoC activity descriptions (`120,009` rows) → CSIC/ISIC business sector | 5-Fold **GroupKFold by `activity_code`** (zero leakage): **RF `92.20%` Acc / `0.9189` Weighted-F1** | **Research benchmark** | Valid ML task; live system still enforces human review for `265` uncertain codes | Run `src/v7_2/ml_audit.py` (`evaluate_valid_ml_tasks()`) or Notebook `133` |
| Spatial Business Clustering (`models/v2/`, `api/v2.py`) | K-Means on UTM cells | OSM Cambodia mapped POIs (`163` UTM cells) | Descriptive cluster silhouette analysis | **Research-only** | Volunteer OSM bias prevents inferring real market demand | Re-run V2 clustering notebooks (`14`–`24`) |
