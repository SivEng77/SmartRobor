# SmartRobor V8.0 — AI Data Flows & Sequence Diagrams

---

## 1. Multi-Turn Bilingual AI Assistant Flow (Isolated Memory + Idempotency)

```mermaid
sequenceDiagram
    actor User as Entrepreneur (Flutter / React)
    participant SB as Spring Boot (AiAssistantService)
    participant PG as PostgreSQL (V2 Tables)
    participant FA as FastAPI (/api/v7_6/chat)
    participant OL as Optional Ollama (qwen3:4b)

    User->>SB: POST /api/v1/ai/conversations (Bearer JWT)
    SB->>PG: INSERT ai_conversations (random 64-hex fastapi_session_token)
    SB-->>User: 201 Created { id, title, language } (token omitted)

    User->>SB: POST /api/v1/ai/conversations/{id}/messages<br/>Headers: Bearer JWT, X-Request-Key
    SB->>PG: Read tx: verify owner == JWT.userId & check idempotency replay
    Note over SB: DB transaction closed before HTTP I/O
    SB->>FA: POST /api/v7_6/chat<br/>Header: Cookie: sr6=<fastapi_session_token>
    FA->>FA: Khmer NLU + 23 entities + 36 intents + 7-layer sr6 memory
    opt use_llm=true and Ollama online
        FA->>OL: Structured Khmer/English synthesis
        OL-->>FA: Polished grounded response
    end
    FA-->>SB: 200 OK { answer, intent, generation_mode, memory_summary, profitability_prediction_enabled: false }
    SB->>SB: Enforce profitability_prediction_enabled == false
    SB->>PG: Write tx: INSERT USER + ASSISTANT ai_chat_messages & UPDATE memory_summary_json
    SB-->>User: 201 Created { userMessage, assistantMessage, memorySummary, idempotentReplay: false }
```

---

## 2. Business Plan Generation & Multi-Format Export Flow

```mermaid
sequenceDiagram
    actor User as Entrepreneur
    participant SB as Spring Boot (AiBusinessPlanService)
    participant PG as PostgreSQL (ai_business_plans)
    participant FA as FastAPI (/api/v7/*)

    User->>SB: POST /api/v1/ai/plans (Bearer JWT, X-Request-Key)
    SB->>SB: Validate province (25 jurisdictions), budget >= emergencyReserve
    SB->>FA: POST /api/v7/auth/session
    FA-->>SB: { token: "u_xxx.hmac" }
    SB->>FA: POST /api/v7/projects (Header: X-V7-Token)
    FA-->>SB: 201 Created { id: "v7_proj_id" }
    SB->>FA: POST /api/v7/projects/{id}/generate (45s timeout, X-V7-Token)
    FA-->>SB: 200 OK { plan (17 sections), swot, canvas, financial, market, roadmap }
    SB->>PG: INSERT ai_business_plans (stores JSON artifacts + server-side v7_token)
    SB-->>User: 201 Created { id, exportReady: true, plan, swot, canvas, ... }

    User->>SB: POST /api/v1/ai/plans/{id}/export/docx
    SB->>PG: Verify owner == JWT.userId; load fastapi_v7_project_id & v7_token
    SB->>FA: POST /api/v7/projects/{v7_id}/export/docx (X-V7-Token)
    FA-->>SB: 200 OK (application/vnd.openxmlformats-officedocument.wordprocessingml.document)
    SB-->>User: 200 OK Content-Disposition: attachment; filename="smartrobor-...-plan.docx"
```

---

## 3. Financial Feasibility & Recommendation Flow (Fail-Closed & Transaction-Safe)

```mermaid
flowchart TD
    REQ["Client Request + JWT + optional X-Request-Key"] --> VAL["1. Bean & Domain Validation<br/>25 Cambodia Jurisdictions, budget >= 0, reserve <= budget"]
    VAL --> IDEM{"2. Existing requestKey<br/>for this userId?"}
    IDEM -->|Yes| REPLAY["Return persisted PostgreSQL record<br/>(no duplicate row, no FastAPI call)"]
    IDEM -->|No| OWN["3. If projectId supplied:<br/>Verify project.entrepreneurId == userId"]
    OWN --> CALL["4. Call FastAPI (outside DB tx)<br/>/api/v7_5/recommend or /api/v7_5/financial/*"]
    CALL -->|503 / Timeout / Offline| ERR503["Return 503 Service Unavailable<br/>(zero mock substitution)"]
    CALL -->|400 / 422| ERR400["Return 400 Bad Request"]
    CALL -->|200 OK| GUARD["5. Scientific Invariant Check<br/>profitability_prediction_enabled == false<br/>predicted_profitability == null"]
    GUARD -->|Violation| ERR502["Return 502 Bad Gateway"]
    GUARD -->|Valid| SAVE["6. Short Write Transaction<br/>Persist JSON + metadata + disclaimer in PostgreSQL"]
    SAVE --> RESP["Return 201 Created ApiResponse"]
```
