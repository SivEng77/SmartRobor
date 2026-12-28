"""Generate SmartRobor AI V7.7.2 Future API Integration Reference & Updated Thesis Docs.

Reads the ACTUAL live FastAPI OpenAPI specification (`api.main:app.openapi()`) and produces:
  1. docs/integration/SMARTROBOR_AI_API_REFERENCE.md
     Separating Production-Candidate AI Endpoints (for future Spring Boot backend),
     Human Evaluation Participant Endpoints, Researcher Admin Endpoints,
     Diagnostic/Health Endpoints, and Historical Compatibility Endpoints.
  2. Regenerates all 15 Markdown docs, 6 .docx forms, and QUESTIONNAIRE_REVIEW_MATRIX.xlsx
     under docs/thesis/human_evaluation/.

Does NOT implement Spring Boot or Flutter code.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from api.main import app  # noqa: E402
from src.v7_7 import QUESTIONNAIRE_VERSION, VERSION  # noqa: E402
from src.v7_7.thesis_docs_generator import generate_all_thesis_docs  # noqa: E402


PRODUCTION_CANDIDATE_PREFIXES = (
    "/api/v7_6/",
    "/api/v7_5/recommend",
    "/api/v7_5/profile",
    "/api/v7_5/catalog",
    "/api/v7_5/financial",
    "/api/v7_5/location",
    "/api/v7_5/compare",
    "/api/v7_5/plan",
    "/api/v7_3/llm/health",
    "/api/v7_3/chat",
    "/api/v7/projects",
    "/api/v7/plans",
)

DIAGNOSTIC_PATHS = {
    "/",
    "/health",
    "/ui",
    "/evaluation",
    "/evaluation/admin",
    "/api/v7_3/llm/health",
    "/api/v7_6/health",
}


def classify_path(path: str) -> str:
    if path.startswith("/api/v7_7/admin/"):
        return "evaluation_admin"
    if path.startswith("/api/v7_7/"):
        return "evaluation_participant"
    if path in DIAGNOSTIC_PATHS or path.endswith("/health") or path.endswith("/status") or path.startswith("/ui"):
        return "diagnostic_ui"
    if any(path.startswith(p) for p in PRODUCTION_CANDIDATE_PREFIXES):
        return "production_candidate"
    if path.startswith(("/api/v7_5/", "/api/v7_3/", "/api/v7_2/", "/api/v7_1/", "/api/v7/")):
        return "research_and_planning"
    return "historical_compatibility"


def _extract_schema_summary(spec: dict, op: dict) -> tuple[str, str]:
    req_schema = "None"
    rb = op.get("requestBody") or {}
    content = rb.get("content") or {}
    if "application/json" in content:
        sch = content["application/json"].get("schema") or {}
        ref = sch.get("$ref")
        if ref:
            req_schema = ref.split("/")[-1]
        else:
            req_schema = sch.get("type", "object")

    resp_codes = ", ".join(sorted((op.get("responses") or {}).keys()))
    return req_schema, resp_codes or "200"


def generate_api_reference() -> Path:
    spec = app.openapi()
    paths: dict = spec.get("paths") or {}

    buckets: dict[str, list[tuple[str, str, str, str, str]]] = {
        "production_candidate": [],
        "evaluation_participant": [],
        "evaluation_admin": [],
        "diagnostic_ui": [],
        "research_and_planning": [],
        "historical_compatibility": [],
    }

    for path in sorted(paths.keys()):
        cat = classify_path(path)
        item = paths[path]
        for method in ("get", "post", "put", "patch", "delete"):
            if method in item:
                op = item[method]
                req_s, resp_c = _extract_schema_summary(spec, op)
                summary = (op.get("summary") or op.get("operationId") or "").replace("|", "/")
                buckets[cat].append((method.upper(), path, req_s, resp_c, summary))

    total_paths = len(paths)
    total_ops = sum(len(v) for v in buckets.values())

    def _render_table(rows: list[tuple[str, str, str, str, str]]) -> str:
        lines = [
            "| Method | Path | Request Schema | Responses | Summary |",
            "|---|---|---|---|---|",
        ]
        for m, p, rq, rc, sm in rows:
            lines.append(f"| `{m}` | `{p}` | `{rq}` | `{rc}` | {sm} |")
        return "\n".join(lines)

    out_path = ROOT / "docs" / "integration" / "SMARTROBOR_AI_API_REFERENCE.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    md = f"""# SmartRobor AI — Future Integration API Reference (V{VERSION})

> **Auto-generated from live FastAPI OpenAPI specification (`api.main:app`)**  
> **Application Version:** `{spec.get("info", {}).get("version", VERSION)}`  
> **Questionnaire Version:** `{QUESTIONNAIRE_VERSION}`  
> **Total OpenAPI Path Keys:** `{total_paths}` (`{total_ops}` HTTP operations)  
> **Scope Notice:** This document prepares the existing FastAPI AI microservice contract for future **Spring Boot** backend and **Flutter** mobile integration. **No Spring Boot, Flutter, or PostgreSQL code has been implemented in V{VERSION}.**

---

## 1. Integration Architecture Boundary (FastAPI AI Microservice)

When integrating SmartRobor AI into the future production stack (`Flutter Mobile App -> Spring Boot Core Backend + PostgreSQL -> FastAPI AI Microservice`):

1. **Spring Boot owns:** User accounts, JWT/OAuth2 authentication, billing/subscriptions, persistent PostgreSQL business profiles, rate limiting, and audit logs.
2. **FastAPI AI Microservice owns:** Stateless/session-scoped Khmer & English NLU (`src/v7_6/`), deterministic financial calculations (`Decimal`), 52-opportunity personalized recommendation ranking (`src/v7_5/`), hybrid RAG retrieval (`E5-small + Qdrant + BM25`), local LLM explanation synthesis (`Ollama qwen3:4b` with deterministic fallback), and document exports (`PDF/DOCX/XLSX`).
3. **Hard Scientific Invariants (MUST be preserved by Spring Boot & Flutter clients):**
   - **Startup profitability ML prediction is DISABLED** (`profitability_prediction_enabled: false`). Clients must never display recommendation scores as profit probabilities.
   - **Financial figures are simulated Cambodian estimates** unless verified field surveys are added later. Always surface the returned disclaimer banner.
   - **Hard budget affordability** (`available_capital = investment_budget - emergency_reserve`) is enforced server-side; clients must not override eligibility rules.

---

## 2. Authentication, Headers, Timeouts & Error Contract

| Concern | Current FastAPI Behavior | Recommended Spring Boot Client Policy |
|---|---|---|
| **Session Memory Cookie** | `sr6` HttpOnly cookie managed automatically via middleware (`src/v6/memory.py`) | Persist or proxy per-user session ID / stateless profile payload from PostgreSQL |
| **Evaluation Admin Auth** | `X-Researcher-Token: <SMARTROBOR_EVAL_ADMIN_TOKEN>` (HTTP `401` if invalid/missing) | Never expose researcher admin endpoints to public Flutter clients |
| **Participant Eval Auth** | `session_id` + private `resume_token` (`RSM-*`) verified via salted SHA-256 | Pass in POST JSON body only — never in query strings or URLs |
| **Deterministic Endpoints Timeout** | Typical latency `15–250 ms` | Connect timeout `3s`, Read timeout `10s` |
| **Live Ollama LLM Endpoints (`use_llm=true`)** | Local GTX 1660 Ti (`qwen3:4b`): `4–25s`; falls back cleanly if Ollama offline | Connect timeout `3s`, Read timeout `45s`, fallback flag checked (`generation_mode`) |
| **Standard Error Codes** | `400` Bad Request, `401` Unauthorized, `403` Forbidden, `404` Not Found, `409` Draft Conflict, `410` Session Expired, `422` Validation Error, `500` Internal Error | Parse FastAPI JSON `{{"detail": "..."}}` and map to typed Spring Boot error DTOs |

### Example Request / Response — Conversational AI Advisor (`POST /api/v7_6/chat`)

```json
// Request
{{
  "message": "ខ្ញុំមានដើមទុន ៣០០០ ដុល្លារ ចង់ទុកបម្រុង ៥០០ ដុល្លារ នៅភ្នំពេញ សូមណែនាំអាជីវកម្ម ៣",
  "language": "km",
  "use_llm": false,
  "top_n": 3
}}
```

```json
// Key Response Fields
{{
  "version": "7.6.2",
  "language": "km",
  "intent": "business_recommendation",
  "generation_mode": "deterministic",
  "profitability_prediction_enabled": false,
  "recommendations": [
    {{
      "business_id": "mobile_coffee_cart",
      "name_en": "Mobile Coffee Cart",
      "required_capital_usd": 1200,
      "evidence_quality": "simulated_template"
    }}
  ],
  "memory_summary": {{
    "layer_2_confirmed_profile": {{
      "investment_budget": 3000.0,
      "emergency_reserve": 500.0,
      "available_capital": 2500.0,
      "currency": "USD",
      "province": "Phnom Penh"
    }}
  }}
}}
```

---

## 3. Endpoint Inventory by Integration Category ({total_paths} Paths)

### 3.1 Production-Candidate AI Microservice Endpoints ({len(buckets["production_candidate"])} operations)
*Primary endpoints recommended for Spring Boot backend integration.*

{_render_table(buckets["production_candidate"])}

### 3.2 Diagnostic, Health & Testing UI Endpoints ({len(buckets["diagnostic_ui"])} operations)
*Use `/health` and `/api/v7_3/llm/health` for Spring Boot liveness/readiness probes and Ollama monitoring.*

{_render_table(buckets["diagnostic_ui"])}

### 3.3 Human Evaluation Participant Endpoints ({len(buckets["evaluation_participant"])} operations — Research Study)
*Academic thesis human evaluation portal endpoints (`TEST` / `PILOT` / `REAL` mode isolated).*

{_render_table(buckets["evaluation_participant"])}

### 3.4 Researcher Evaluation Admin Endpoints ({len(buckets["evaluation_admin"])} operations — Internal Restricted)
*Protected by `X-Researcher-Token`. Do NOT expose to consumer mobile apps.*

{_render_table(buckets["evaluation_admin"])}

### 3.5 Extended Planning & Research Endpoints ({len(buckets["research_and_planning"])} operations)
*Supporting V7.x business planning, financial modeling, and research inspection routes.*

{_render_table(buckets["research_and_planning"])}

### 3.6 Historical Compatibility Endpoints — V1 through V6.6 ({len(buckets["historical_compatibility"])} operations)
*Retained strictly for backward compatibility and regression test verification. New Spring Boot integrations should prefer Section 3.1 (`v7_6`, `v7_5`, `v7_3`, `v7`).*

{_render_table(buckets["historical_compatibility"])}
"""

    out_path.write_text(md.strip() + "\n", encoding="utf-8")
    return out_path


def main() -> None:
    api_ref = generate_api_reference()
    thesis = generate_all_thesis_docs()
    print(
        json.dumps(
            {
                "api_reference": str(api_ref),
                "thesis_counts": {k: len(v) for k, v in thesis.items()},
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
