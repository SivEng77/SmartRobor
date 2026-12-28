# Data Management, Privacy & Retention Procedure (V7.7.2)

- **Project:** SmartRobor AI (`V7.7.2` · Questionnaire `V7.7.2-Q3`)
- **Study Code:** `STUDY-SMARTROBOR-V77`
- **Researcher (Draft):** Namchheav *(confirm full legal name prior to REAL study)*
- **University (Draft):** ACLEDA University of Business
- **Research Fields / Program (Draft):** Business Information Technology and Financial Technology
- **Faculty / Department:** [Pending confirmation] / [Pending confirmation]
- **Thesis Supervisor:** [Pending supervisor name]
- **Academic Contact Email:** [Pending official academic email]
- **Academic Year:** [Pending academic year]
- **Approval Status:** `PENDING_SUPERVISOR_REVIEW` (Ref: [Not yet issued])
- **Evaluation Mode & Real Data Status:** Default `TEST` · `REAL participants = 0` (`NOT_STARTED`)


## 1. Pseudonymous Privacy & Data Minimization
- **No direct PII columns** exist in `.workbook/v7_7/evaluation.sqlite` (no full names, emails, phone numbers, national IDs, bank accounts, exact household finances, or residential addresses).
- Because linkable pseudonymous IDs (`P-*`), timestamps, and optional transcripts may exist, documentation accurately describes participation as **pseudonymous** rather than claiming absolute irreversibility.
- **Transcript Consent:** Disabled by default (`consent_conversation_logging = 0`). When declined, zero raw chat messages are stored in `evaluation_events` or server logs.
- **Credential Hygiene:** Withdrawal codes (`WDR-*`) and resume credentials (`RSM-*`) are stored only as per-record salted SHA-256 hashes, never placed in URLs, logs, `localStorage`, or exports. Admin tokens live only in process environment (`SMARTROBOR_EVAL_ADMIN_TOKEN`) and volatile browser page memory.
- **Local AI Only:** No participant evaluation data is transmitted to external cloud AI providers; inference runs strictly on local FastAPI + optional local Ollama `qwen3:4b`.

## 2. Retention & Deletion Procedure
- **Retention Period:** Until thesis defense completion and institutional verification period (exact months pending supervisor confirmation)
- **Participant Withdrawal:** Supported for both incomplete and submitted evaluations via `POST /api/v7_7/withdraw` (purges responses, tasks, judgments, feedback, and AI interaction events; retains only minimal non-identifying audit timestamp).
- **Spreadsheet & Small-Cell Safety:** Formula injection characters (`=,+,-,@`) are escaped; free-text PII patterns are redacted; demographic cells `0 < n < 5` are suppressed as `"<5"`.
