# How My AI Works — SmartRobor AI V7.6.2 (របៀបដំណើរការនៃ AI របស់ខ្ញុំ)

*Updated for **`V7.6.2`** (Context-Aware Negation & Exclusions, Structured Range + Reserve Decimal Math, Bilingual Skills/Equipment Ownership Taxonomy, Full Unit-Economics P&L, `rrf_v762` RAG, 7-Class Claim Verification & Real End-to-End FastAPI + Live `qwen3:4b` Evaluation; preserving `V7.6.1`, `V7.6.0`, `V7.5.1`, `V7.5.0`, `V7.3.1` & `V7.4.1`) — written for a Business IT & Fintech student, 100% grounded in verified code & benchmarks.*  
*ធ្វើបច្ចុប្បន្នភាពសម្រាប់ **`V7.6.2`** — សរសេរជាភាសាងាយយល់សម្រាប់និស្សិត Business IT និង Fintech ដោយផ្អែកលើកូដ និងការសាកល្បងពិតក្នុងគម្រោង។*

> **What is new in V7.6.2? / អ្វីដែលថ្មីក្នុង V7.6.2?**  
> - **EN:** V7.6.2 resolves 8 confirmed bugs and runs a single authoritative end-to-end verification (`v762-20261227T051524Z-4118a3`): (1) **Context-Aware Business Negation** (`"I never want to run a bar or nightlife venue."` → `excluded=["bar"]`, **`25/25 = 100%`** end-to-end exclusion compliance); (2) **Structured Budget Range + Reserve Math** (`"between $650 and $950, keep $100 in reserve"` → `available_capital_min=550, available_capital_max=850`, percentage reserves, gross vs net-after-reserve without double subtraction, mixed USD+KHR clarification: **`22/22 = 100%`**); (3) **Bilingual Skill & Equipment Ownership Memory** fixing `REC_12` (`mechanic`), `REC_16` (`មានlaptopស្រាប់`), `REC_14` (`own a laptop`), borrowed/planned vs owned equipment, and full KHR/USD P&L (`6.5M / 3.9M / 2.6M / 1.6M KHR`) lifting 100 multi-turn scenarios to **`99/100 (99.0%)`** (`0` concurrent leaks); (4) **6-Retriever `rrf_v762` RAG** (`Original 260`: **`95.15%` Recall@5 / `100%` abstention**; `Frozen Unseen Challenge 60`: **`87.78%` Recall@5 / `100%` abstention**) and **`24/24 (100%)`** claim verification (`CLM_13` fixed); and (5) **100 NEW Real End-to-End `POST /api/v7_6/chat` + Live Ollama `qwen3:4b` Questions** (**`100/100 = 100%`** pipeline correctness, `61` `LLM_GENERATED`, `2` `FALLBACK_RESPONSE` after fixing Khmer JSON `num_predict=520`, `37` `DETERMINISTIC_GROUNDED`, `163.15 ms` streaming TTFT on GTX 1660 Ti). Human evaluation remains **`NOT EVALUATED`** and profitability prediction stays **DISABLED**.
> - **KM:** V7.6.2 បានជួសជុលកំហុសពិតប្រាកដចំនួន ៨ និងផ្ទៀងផ្ទាត់ដោយដំណើរការតែមួយដាច់ខាត (`v762-20261227T051524Z-4118a3`)៖ (១) **ប្រយោគបដិសេធអាជីវកម្មតាមបរិបទ** (`"I never want to run a bar"` → `excluded=["bar"]`, **`25/25 = 100%`**); (២) **ចន្លោះដើមទុន + ប្រាក់បម្រុងជា `Decimal`** (`$650–$950` ដក `$100` → ទុនប្រើបាន `$550–$850`, ប្រាក់បម្រុងជា `%`, ញែកទុនសរុប និងទុនសល់ក្រោយដកបម្រុង, **`22/22 = 100%`**); (៣) **ការចងចាំជំនាញ និងឧបករណ៍ពីរភាសា** និងការគណនា P&L ពេញលេញ (`6.5M / 3.9M / 2.6M / 1.6M រៀល`) ដោយសម្រេចបាន **`99/100 (99.0%)`** លើសេណារីយ៉ូ ១០០ (`0` ការលេចធ្លាយទិន្នន័យ); (៤) **RAG `rrf_v762`** (`Original 260`: **`95.15%` Recall@5 / `100%` បដិសេធ**; `Frozen 60`: **`87.78%` Recall@5 / `100%` បដិសេធ**) និងការផ្ទៀងផ្ទាត់ការអះអាង **`24/24 (100%)`**; និង (៥) **សាកល្បង API `POST /api/v7_6/chat` ផ្ទាល់ ១០០ សំណួរថ្មីជាមួយ Ollama `qwen3:4b`** (**`100/100`** ភាពត្រឹមត្រូវនៃដំណើរការ, `61` `LLM_GENERATED`, `2` `FALLBACK_RESPONSE`, `37` `DETERMINISTIC_GROUNDED`, `163.15 ms` TTFT)។ ការវាយតម្លៃដោយមនុស្សនៅតែ **`NOT EVALUATED`** ហើយម៉ូដែលព្យាករណ៍ប្រាក់ចំណេញនៅតែ**បិទដដែល**។

> **What was built in V7.5.1 (preserved)?**  
> - **EN:** V7.5.1 resolved the 88 V7.5.0 zero-result profiles (30 legitimately missing-info/contradictory, 58 unserved low-capital profiles) by documenting **52 Cambodian business contexts** across all 8 investment tiers (`<$100` to `>$10,000`) within the preserved 115-category taxonomy, adding **suitability-verified owned-equipment deductions** (e.g., owning a laptop reduces video editing startup costs; unrelated items deduct `$0`), **8 operating configurations**, **MMR diversity (`λ=0.85`)**, **claim-level evidence verification**, and **strict `PASS`/`FAIL`/`NOT_APPLICABLE` evaluation across 510 profiles** (`250` regression + `260` frozen holdout). Affordability strictly requires `available_capital >= startup_after_verified_deductions + working_capital` (never reducing emergency reserves or predicting profit).
> - **KM:** V7.5.1 បានដោះស្រាយបញ្ហាដើមទុនតិច ($100–$1,000) ដោយពង្រីកកាតាឡុកអាជីវកម្មកម្ពុជាដែលមានការកត់ត្រាច្បាស់លាស់ដល់ **៥២ ប្រភេទ** (រក្សាប្រភេទធំ ១១៥ ដដែល) បន្ថែមការ**កាត់បន្ថយថ្លៃឧបករណ៍ដែលមានស្រាប់** (ឧ. មានកុំព្យូទ័រស្រាប់សម្រាប់កាត់តវីដេអូ) ប្រើ **MMR** ដើម្បីបង្កើនភាពចម្រុះ ផ្ទៀងផ្ទាត់ភស្តុតាងតាមការអះអាងនីមួយៗ និងវាយតម្លៃលើប្រវត្តិសរុប **៥១០** (២៥០ ចាស់ + ២៦០ ថ្មី) ដោយបំបែកលទ្ធផលទទេជា `NOT_APPLICABLE` មិនបូកជា `PASS` និងរក្សាការបិទម៉ូដែលព្យាករណ៍ប្រាក់ចំណេញដដែល។

---

## 1. What Is My AI? (តើ AI របស់ខ្ញុំជាអ្វី?)

**English:** SmartRobor AI is a **Hybrid AI System**, NOT a single neural network. It combines:
1. **Your own custom Python software** (Khmer/English NLU rules, 15-factor explainable recommendation scoring, deterministic `Decimal` financial calculator, conversation memory, and 9-rule self-checker).
2. **Real Cambodian business databases** (Ministry of Commerce registry, OpenStreetMap POIs, Economic Census 2022, World Bank ISBS 2024).
3. **Two pretrained open-source AI models running locally on your laptop** (`intfloat/multilingual-e5-small` for semantic search + `qwen3:4b` via Ollama for natural Khmer/English explanations).

**ភាសាខ្មែរ៖** SmartRobor AI គឺជា **ប្រព័ន្ធ AI ចម្រុះ (Hybrid AI System)** មិនមែនជាម៉ូដែលតែមួយទេ។ វារួមបញ្ចូល៖
1. **កូដ Python ដែលអ្នកបានអភិវឌ្ឍផ្ទាល់** (ការយល់ភាសាខ្មែរ/អង់គ្លេស ប្រព័ន្ធដាក់ពិន្ទុ ១៥ កត្តា ការគណនាហិរញ្ញវត្ថុ `Decimal` ការចងចាំការសន្ទនា និងប្រព័ន្ធត្រួតពិនិត្យចម្លើយ)។
2. **ទិន្នន័យអាជីវកម្មពិតនៅកម្ពុជា** (MoC, OSM, ជំរឿនសេដ្ឋកិច្ច ២០២២, ការស្ទង់មតិ ISBS ២០២៤)។
3. **ម៉ូដែល AI ស្រាប់ (Pretrained Models) ចំនួន ២ ដែលដំណើរការក្នុងម៉ាស៊ីនផ្ទាល់** (`multilingual-e5-small` និង `qwen3:4b`)។

---

## 2. What Did I Build vs. What Uses Pretrained Models? (ផ្នែកណាខ្ញុំសរសេរផ្ទាល់ ផ្នែកណាប្រើម៉ូដែលស្រាប់?)

| Component (ផ្នែក) | Built by You (សរសេរផ្ទាល់) | Pretrained Model (ម៉ូដែលស្រាប់) | Where in Repo |
|---|---|---|---|
| Khmer & English NLU (11 financial fields, concepts, what-if) | **Yes** (custom rules + Unicode normalization) | No | `src/v7_3/khmer_nlu.py`, `src/v7_3/financial_concepts.py` |
| 15-Factor Recommendation Scoring & Diversity | **Yes** (transparent rule-based math) | No | `src/v7_3/recommendations.py`, `src/v6_6/scoring.py` |
| Financial Calculations (Break-even, Cash Flow, Stress Tests, Excel) | **Yes** (exact Python `Decimal` math) | No | `src/v7/financial/engine.py`, `src/v7_3/financial_qa.py` |
| Session Memory & Isolation (`sr6` cookie + SQLite WAL) | **Yes** | No | `src/v6/memory.py`, `src/v7_3/memory_advisor.py` |
| AI Response Self-Checker (9 grounding rules) | **Yes** | No | `src/v7_3/self_check.py` |
| MoC FTS5 Fast Search & Data Lineage | **Yes** | No | `src/v7_3/data_intelligence.py` |
| Semantic Search Embeddings (384-dim vectors) | Integration code | **Yes:** `intfloat/multilingual-e5-small` | `src/v5/knowledge.py`, `models/v5/e5/` |
| Conversational Polishing & Plan Narrative | Grounding prompts & JSON schema | **Yes:** `qwen3:4b` (via Ollama) | `src/v7_3/llm_service.py`, `models/v5/ollama/` |
| Historical ML Experiments (ISBS & MoC classification) | **Yes** (trained in scikit-learn/XGBoost/etc.) | No | `models/v2/`, `src/v7_2/ml_audit.py` |

---

## 3. Core AI Concepts Explained Simply (ពន្យល់ពាក្យ AI សំខាន់ៗដោយងាយយល់)

### What is Machine Learning (ML)? / តើ Machine Learning ជាអ្វី?
- **EN:** Instead of writing `if/else` rules by hand, ML learns patterns from historical data (like Random Forest or XGBoost learning to classify MoC business activities into sectors with `92.20%` accuracy).
- **KM:** ជំនួសឱ្យការសរសេរលក្ខខណ្ឌ `if/else` ដោយដៃ ML រៀនលំនាំពីទិន្នន័យចាស់ៗ (ឧ. Random Forest រៀនបែងចែកកូដសកម្មភាពអាជីវកម្ម MoC បានត្រឹមត្រូវ `92.20%`)។

### What is Qwen3 (`qwen3:4b`)? / តើ Qwen3 ជាអ្វី?
- **EN:** Qwen3 4B is an open-weight **Large Language Model (LLM)** with 4 billion parameters created by Alibaba Qwen. In your project, it runs **100% locally** on your GTX 1660 Ti GPU (`~3.0 GB` VRAM, zero API cost) to write natural Khmer and English explanations grounded in your Python calculations.
- **KM:** Qwen3 4B គឺជាម៉ូដែលភាសាធំ (LLM) ទំហំ ៤ ពាន់លានប៉ារ៉ាម៉ែត្រ ដែលដំណើរការផ្ទាល់ក្នុងកុំព្យូទ័ររបស់អ្នកលើ GTX 1660 Ti (`~3.0 GB` VRAM មិនអស់ថ្លៃ API ទេ) ដើម្បីជួយសរសេរការពន្យល់ជាភាសាខ្មែរ និងអង់គ្លេស។

### What is Ollama? / តើ Ollama ជាអ្វី?
- **EN:** Ollama is the local engine (like a server for LLMs) that loads `qwen3:4b` onto your GPU and exposes `http://127.0.0.1:11434/api/generate` so your FastAPI Python code can call it. Your repo includes a portable copy at `.workbook/v5/local/ollama.exe`.
- **KM:** Ollama គឺជាកម្មវិធីម៉ាស៊ីនសម្រាប់ដំណើរការម៉ូដែល LLM (`qwen3:4b`) នៅក្នុងម៉ាស៊ីនផ្ទាល់លើច្រក `11434` ដើម្បីឱ្យ FastAPI អាចហៅប្រើបាន។

### What is Embedding? / តើ Embedding ជាអ្វី?
- **EN:** An embedding converts text (like `"ប្រាក់បម្រុងបន្ទាន់"` or `"emergency reserve"`) into a list of **384 numbers** (a vector) using `multilingual-e5-small`. Texts with similar meaning — even across Khmer and English! — have vectors pointing in the same direction (high cosine similarity).
- **KM:** Embedding បំប្លែងអត្ថបទទៅជាបញ្ជីលេខ **384 តម្លៃ** ដោយប្រើ `multilingual-e5-small`។ អត្ថបទដែលមានន័យដូចគ្នា (ទោះមួយជាខ្មែរ មួយជាអង់គ្លេស) នឹងមានវ៉ិចទ័រជិតគ្នា។

### What is RAG (Retrieval-Augmented Generation)? / តើ RAG ជាអ្វី?
- **EN:** Before answering, SmartRobor searches your local Cambodia knowledge base using **both** keyword search (`BM25`) and semantic vector search (`E5 embeddings`), reranks the top passages, scrubs internal file paths, and attaches those real citations to the answer. This prevents the LLM from making up fake Cambodian facts.
- **KM:** មុនពេលឆ្លើយ SmartRobor ស្វែងរកភស្តុតាងពិតពីទិន្នន័យកម្ពុជាដោយប្រើទាំងការស្វែងរកតាមពាក្យ (`BM25`) និងតាមអត្ថន័យ (`E5 embeddings`) រួចភ្ជាប់ប្រភពពិតទៅក្នុងចម្លើយ ដើម្បីការពារកុំឱ្យ AI ប្រឌិតទិន្នន័យ។

---

## 4. How Each Subsystem Works (របៀបដំណើរការនៃផ្នែកនីមួយៗ)

1. **Khmer & English Understanding (`src/v7_3/khmer_nlu.py` + `financial_concepts.py`):**
   - Normalizes Khmer Unicode (`NFC`), strips zero-width spaces, converts Khmer numerals (`៥០០០ → 5000`), expands scale words (`៥ពាន់ → 5000`, `៥លាន → 5000000`, `២ម៉ឺន → 20000`).
   - Separates **11 financial fields** so mentioning debt (`បំណុល`), loan (`កម្ចី`), rent (`ថ្លៃជួល`), or monthly profit (`ចំណេញ`) NEVER overwrites `investment_budget`.
   - Detects topic switches such as general concept questions (`តើចំណុចរួចដើមមានន័យដូចម្តេច?`) and financial what-if questions (`What happens if sales decrease by 20%?`).
2. **Conversation Memory (`src/v6/memory.py` + `src/v7_3/memory_advisor.py`):**
   - Issues an `HttpOnly`, `SameSite=Strict` browser cookie named `sr6` (64-hex random token).
   - Stores your session profile in thread-safe memory (1-hour expiry) and ONLY persists financial fields to SQLite if you explicitly enable `remember=True` AND `financial_consent=True`.
   - Changing province automatically clears stale district/commune/GPS fields.
3. **Recommendation Scoring (`src/v7_3/recommendations.py`):**
   - **Step A (Hard Eligibility Gate — never bypassed):** Checks valid currency, `emergency_reserve <= investment_budget`, `total_required <= available_capital`, and removes excluded categories.
   - **Step B (15-Factor Soft Scoring):** Scores each eligible option across 15 weighted factors (financial feasibility, skills, experience, location, hours, preferences, premises, equipment, risk tolerance, competition, market context, income goal, complexity, seasonality, evidence reliability). Missing inputs are marked `available: false` and re-normalized honestly.
   - **Step C (Sector Diversity):** Applies a transparent `-4.0` penalty per repeated sector so Top-N mixes distinct business types when possible.
   - **Important:** Suitability score (`0–100`) is a **rule-based fit score**, NOT a probability of profit!
4. **Financial Calculations (`src/v7/financial/engine.py` + `src/v7_3/financial_qa.py`):**
   - Uses exact Python `Decimal` arithmetic (`ROUND_HALF_UP`).
   - Never lets Qwen3 calculate or change a single dollar figure.
   - Verifies month-by-month cash reconciliation (`Closing Cash = Opening Cash + Net Cash Movement`).
5. **Why Are Some Trained ML Models Disabled? (ហេតុអ្វីបានជាម៉ូដែល ML ខ្លះត្រូវបានបិទ?)**
   - Your V2/V7.2 experiments proved that ISBS 2024 profitability models scored `~0.85 AUC` on random splits, **but collapsed to `0.307–0.441 AUC` on Leave-One-City-Out (LOCO) tests** because City 3 had `8.8%` positive labels while City 4 had `95.5%` positive labels, plus `278` duplicate rows and post-launch features.
   - Keeping profitability prediction **DISABLED** is a major **scientific strength** of your thesis: you proved empirically when NOT to deploy an unreliable model!

---

## 5. Which Files Should I Study First? (ឯកសារកូដណាដែលគួរអានមុនគេ?)

Study these **6 core files** first (in order):
1. `api/v73.py` — All V7.3 HTTP endpoints in one clean file.
2. `src/v7_3/khmer_nlu.py` — How Khmer & English text turns into structured intents and numbers.
3. `src/v7_3/memory_advisor.py` — The main conversation "brain" connecting memory, concepts, what-if, recommendations, RAG, LLM, and self-check.
4. `src/v7_3/recommendations.py` — The 15-factor scoring & diversity engine.
5. `src/v7_3/financial_qa.py` — Deterministic financial what-if math & 8 scenarios.
6. `src/v7_3/self_check.py` & `src/v7_3/llm_service.py` — How Ollama Qwen3 is safely called and checked for hallucinations.
