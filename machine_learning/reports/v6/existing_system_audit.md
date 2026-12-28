# Existing System Audit

The baseline in baseline-verified.log passed 282 tests with one opt-in integration skipped. Two earlier runs encountered Windows temporary directory access errors. The verified run used a separate base directory. Port 8000 reported SmartRobor AI 5.1.0 before any new service started. Hardware inspection found a GTX 1660 Ti with 6144 MiB. Ollama's tags endpoint reported qwen3:4b only.

## Route tracing

api/v5.py sends /recommend and /explain to service.direct. /business/compare selects compare_businesses. Both tool registrations use service.rank and V4 recommend, which wraps V3 and V2. Chat and stream use preliminary from src/v5/screening.py when appropriate fields are missing and otherwise execute the registered tool. Unsupported requests can ask for clarification or route to search, reports or knowledge. Intent extraction, business search, supplier search and retrieval do not independently rank business opportunities. V5 knowledge parsing, chunking and embeddings remain isolated from money calculations. The V5.1 historical evaluation used 36 development observations and cannot substitute for user judgments.

The former home card read engine_version from /api/v3/datasets and the header hardcoded a V5.1 string. That inventory version did not identify the active recommendation route. The card now identifies the V3 inventory and the V6 screens use /api/v6. The root response still carries the original V1 contract. Use OpenAPI and V6 health to identify the running build.

## Evidence and duplication

The original catalog loads business_market_analysis_simulated.csv, with 12 physical types and embedded Phnom Penh example metrics. V6 recomputes costs and avoids those fixed market scores. The legacy V2/V3/V4 chain and V5 preliminary path separately implement eligibility and weighted scoring. A common cost function is reused for V6 ranking. V6 custom simulation uses transaction inputs to handle negative contribution, unlike the legacy bounded margin input. Previously trained classifier files are preserved and excluded from V6 financial claims.

dataset_utilization.csv enumerates 74 dataset files. Fifty-one had no literal filename reference in the scanned application and script modules. Raw surveys, PDFs and dynamically constructed paths require lineage review before concluding disuse. The audit samples code, contracts, reports and runtime behavior. It does not independently revalidate every raw record, model or historical notebook. See backups/pre-v6 for the original versions of changed files.
