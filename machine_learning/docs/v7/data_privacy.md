# SmartRobor AI V7 — Data Privacy & Security Architecture

## 1. User Isolation & Authentication Boundaries

- **No client-supplied identity trust:** V7 never accepts raw unsigned `user_id` headers or body parameters.
- **Server-signed HMAC identity (`src/v7/projects/repository.py`):** Every request resolves its verified `owner_id` exclusively from a cryptographically signed `X-V7-Token` header or HttpOnly `SameSite=Strict` cookie (`sr7_uid`) signed with `SMARTROBOR_V7_SESSION_SECRET`.
- **Ownership enforcement:** Every project read, update, duplicate, archive, restore, version history, generation, and export checks `row.owner_id == verified_owner_id`, returning **HTTP 403** on cross-user access and **HTTP 401** on tampered tokens.

## 2. Local Research Persistence & Test Isolation

- Local projects persist inside `.workbook/v7/projects.sqlite` (outside web static assets and outside `datasets/`).
- Automated tests override `V7_PROJECTS_DB` to ephemeral `tmp_path` directories and never modify research datasets.
- HTTP responses under `/api/v7/*` set `Cache-Control: no-store`, `X-Request-ID`, and strict Content-Security-Policy on `/ui`.

## 3. Spreadsheet & Export Security

- All Excel exports neutralize formula-injection payloads (`=`, `+`, `-`, `@`, `\t`, `\r`) via `sanitize_spreadsheet_cell()`.
- PDF exports enforce a 25 MB output cap (`MAX_EXPORT_BYTES`).
- Personal household financial fields remain strictly separate from business projections and are never shared across users.
