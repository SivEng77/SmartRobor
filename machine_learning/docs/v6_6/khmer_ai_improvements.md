# SmartRobor AI V6.6 — Khmer AI Assistant, Local LLM & RAG Improvements

## 1. Khmer Conversational NLU Upgrades (`src/v6_6/khmer_nlu.py`, `src/v6_6/advisor.py`)

- **Khmer numerals & count words:** Full normalization of `០–៩` and Khmer phrases (`មួយ`, `ពីរ`, `បី`, `ប្រាំ`, `ដប់`, `ពីរដំបូង`, `ល្អបំផុតមួយ`, `ចំនួន ៣`, `ចំនួន ៥`) mapping cleanly to Top 1, 2, 3, 5, and 10.
- **Natural entrepreneur profiles:** Recognizes low-capital queries (`មានលុយត្រឹមតែ ១០០០ ដុល្លារ`), side-income/part-time goals (`ចំណូលបន្ថែមក្រៅម៉ោងការងារ`), IT/computer repair skills (`ចេះជួសជុលកុំព្យូទ័រ`), student evening schedules (`និស្សិត ហើយទំនេរតែពេលល្ងាច`), owned premises (`មានទីតាំងផ្ទាល់ខ្លួននៅខេត្តកំពត`), negative food exclusions (`មិនចង់លក់ម្ហូបអាហារទេ`), and mid-session budget updates (`បន្ថែមដើមទុនដល់ ១០០០០ ដុល្លារ`).
- **Conversation hygiene:** Tracks answered profile keys to avoid repeating questions, never echoes user prompts, never emits empty tables or raw filesystem paths, and preserves deterministic numbers.

## 2. Local LLM Benchmark & Optimization (`src/v6_6/llm.py`)

Hardware verified: Intel Core i7-10870H, 15.84 GB RAM, NVIDIA GTX 1660 Ti (6,144 MiB VRAM).  
Installed local baseline: **`qwen3:4b`** (`Q4_K_M`, 2.50 GB disk, ~3.18 GB VRAM — fits in 6 GB VRAM). Optional comparisons (`gemma3:4b`, `qwen3:8b`) are cataloged with hardware compatibility notes without downloading unapproved models.

By embedding canonical 25-province Khmer-to-English anchors and structured count keys into the V6.6 prompt, live 20-prompt paired benchmark results (`reports/v6_6/llm_benchmark_v66.csv`) improved sharply over V6.5:

| Metric | V6.5 Qwen3 4B (KM / EN) | V6.6 Optimized Prompt (KM / EN) |
|---|---:|---:|
| Canonical Province Accuracy | 9.0% / 94.0% | **80.0% / 100.0%** |
| Tool Selection Accuracy | 35.0% / 54.0% | **50.0% / 90.0%** |
| Amount Extraction | 100% / 100% | **90.0% / 100.0%** |
| Requested Count Extraction | N/A | **90.0% / 100.0%** |
| Mean Latency (seconds) | 0.92 s / 0.92 s | **2.57 s / 1.11 s** |

Every response explicitly exposes `provider`, `model`, and `generation_mode` (`llm` vs `deterministic_fallback`). When Ollama is offline or alters numeric constraints, SmartRobor falls back cleanly to deterministic generation and never attributes template replies to an LLM.

## 3. Audited Hybrid RAG (`src/v6_6/rag.py`)

- Verified operational: `intfloat/multilingual-e5-small` (384-dim), precomputed vector matrix (`211 × 384`), Qdrant local store, and `BM25Okapi` with bilingual query expansion.
- Enforces minimum relevance thresholds (`vector >= 0.80`, `hybrid >= 0.35`, `overlap >= 0.15`), document/text deduplication, public provenance labels (no internal file paths), strict MoC vs OSM separation, and explicit `insufficient_evidence: true` on out-of-domain queries.
