# SmartRobor AI V6.6 — Remaining Research & Production Limitations

1. **Zero verified startup cost templates:** All 12 built-in USD business templates remain `SIMULATED`; 103 of 115 taxonomy categories have no pre-filled startup cost template and rely on the V6.6 Interactive Financial Assumption Builder (`USER_PROVIDED`). Consented field survey collection across Cambodia is required to establish verified startup benchmarks.
2. **Startup profitability prediction remains disabled:** Leakage-free Leave-One-City-Out validation on ISBS 2024 (n = 1,515) yields pooled ROC-AUC of **0.1535** (with city) and **0.2140** (without city), versus 0.8306 random split. Longitudinal multi-province startup survival and verified financial outcome cohorts across all 25 jurisdictions are required before enabling predictive ML.
3. **ISBS 2024 monetary scale anomaly unresolved:** Documented units are KHR, yet raw median monthly revenues span 4,000 (Battambang) to 2,000,000 (Sihanoukville). Automatic rescaling is intentionally prohibited pending codebook/field confirmation.
4. **Independent human annotation pending:**
   - MoC activity classification: 265 codes (25,197 records) await researcher sign-off; ground-truth accuracy can only be reported after stratified human labeling.
   - Entity resolution: 166 MoC–OSM candidate pairs remain unreviewed (0 auto-approved).
   - RAG relevance: Precision@k and nDCG require independent human relevance labels on pooled query outputs.
   - Khmer LLM fluency: Native Khmer entrepreneur & domain-expert scoring of free-form explanations remains open.
5. **Local LLM model scope:** Only the installed `qwen3:4b` baseline was benchmarked live (`50%` Khmer tool selection, `80%` Khmer canonical province). `gemma3:4b` and `qwen3:8b` were not downloaded without explicit user approval.
6. **Production deployment items:** PostgreSQL/PostGIS migration, Spring Boot gateway integration, identity-based RBAC (replacing the local `SMARTROBOR_RESEARCH_TOKEN`), and containerized Docker verification remain outside local research scope.
