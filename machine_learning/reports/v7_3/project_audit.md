# SmartRobor AI V7.3 — Existing System Audit (V7.2 Baseline)

**Audit Date:** 2026-12-25  
**Repository:** `D:\AI-Research`  
**Pre-Upgrade Backup:** `backups/pre-v7_3/`  
**Hardware Verified:** Intel Core i7-10870H (8C/16T), 15.84 GB RAM (6.67 GB free at audit), NVIDIA GeForce GTX 1660 Ti (6,144 MiB VRAM)

## 1. Verified V7.2 Baseline State
- **Ports at Audit Start:** `8171` (V7.2 running, preserved untouched), `8172` (free for V7.3), `11434` (local Ollama stopped — binary located at `.workbook/v5/local/ollama.exe` with local weights at `models/v5/ollama`).
- **Notebooks:** `140` existing notebooks (`01`–`140`) preserved intact.
- **Datasets & Coverage:** 84 audited dataset files, 30,874 MoC registered companies, 120,009 business activities, 18,134 OSM mapped businesses, 166 pending MoC/OSM matching candidates, 25 Cambodian jurisdictions, 115 taxonomy categories (`12` simulated templates, `0` independently verified startup templates, `103` unknown).
- **Automated Tests (V7.2 prior to V7.3):** 434 total (431 passed offline, 3 skipped opt-in live Ollama tests, 24/24 HTTP session regression tests passed).

## 2. Prioritized Issue Inventory Discovered During Audit
1. **P0 — Local Ollama Service Stopped & Raw CoT Leak (`V73-BUG-01`):** Port `11434` was stopped after workstation restart, and raw `/api/generate` on `qwen3:4b` leaked English reasoning text on Khmer prompts even with `think=false`.
2. **P0 — Financial Field Overwrites in Khmer/English NLU (`V73-BUG-02`):** 8 non-budget financial utterances (debt, bank loan, monthly expenses, equipment value, monthly revenue) overwrote `investment_budget` in V7.2 NLU.
3. **P1 — Missing Natural Khmer Premises, Explanation & Risk-Comparison Intents (`V73-BUG-03`):** `ខ្ញុំអត់មានទីតាំងទេ`, `ខ្ញុំមានផ្ទះស្រាប់`, `ហេតុអ្វីបានជាអ្នកណែនាំមុខរបរនេះ?`, and `មួយណាមានហានិភ័យតិចជាង?` fell back to generic retrieval or generic recommendation.
4. **P1 — Slow MoC SQLite `LIKE` Search (`V73-BUG-04`):** `GET /api/v7_2/moc/discover?q=coffee` took `501.46 ms` P50 / `519.13 ms` P95 scanning 120,009 activity rows.
5. **P1 — Missing Chat-Level AI Response Self-Checking (`V73-BUG-05`):** Chat LLM outputs lacked a structured validation + retry + deterministic fallback gate checking numeric grounding, profit guarantees, `<think>` tags, excluded categories, and province consistency.
6. **P2 — Recommendation Factor & Diversity Limitations (`V73-BUG-06`):** V7.2 used 11 factors without risk tolerance, income-goal scale, seasonal exposure, evidence reliability, or sector diversity balancing.
7. **P2 — Developer File Paths in RAG Source Labels (`V73-BUG-07`):** Raw repository paths (`datasets/v4/directory.sqlite`, `docs/v5/guide.json`) appeared in retrieval metadata.
8. **P2 — Financial What-If Q&A & Monetary Serialization Contract (`V73-BUG-08`):** Natural-language financial what-if questions were unsupported in chat, and numeric/string money representations varied across endpoints.
