# SmartRobor V8.0 — PostgreSQL / PostGIS Database Schema

> **Migration 1 (Preserved):** `backend/src/main/resources/db/migration/V1__initial_smartrobor_schema.sql` (14 tables)  
> **Migration 2 (Additive V8.0):** `backend/src/main/resources/db/migration/V2__v8_ai_integration_tables.sql` (8 tables)  
> **Hibernate Mode:** `spring.jpa.hibernate.ddl-auto=validate` (schema strictly managed by versioned SQL migrations)

---

## 1. Entity Relationship Diagram (V1 Reused + V2 V8.0 Tables)

```mermaid
erDiagram
    users ||--o| user_business_profiles : "has 1:1 AI profile"
    users ||--o{ business_projects : "owns"
    users ||--o{ ai_recommendation_runs : "runs"
    users ||--o{ ai_financial_simulations : "simulates"
    users ||--o{ ai_risk_assessments : "assesses"
    users ||--o{ ai_conversations : "owns"
    users ||--o{ ai_business_plans : "generates"
    users ||--o{ ai_user_feedback : "submits"

    business_projects ||--o{ ai_business_ideas : "contains (V1)"
    business_projects ||--o{ ai_recommendation_runs : "optional link"
    business_projects ||--o{ ai_financial_simulations : "optional link"
    business_projects ||--o{ ai_risk_assessments : "optional link"
    business_projects ||--o{ ai_conversations : "optional link"
    business_projects ||--o{ ai_business_plans : "optional link"

    ai_conversations ||--o{ ai_chat_messages : "contains turns"
```

---

## 2. Reused V1 Tables (Unmodified)

- `public.users` — Authentication, roles (`ENTREPRENEUR`, `PROVIDER`, `ADMIN`), `account_status`, `language_preference`.
- `public.business_projects` — Entrepreneur business projects, PostGIS `location_point`, `budget_amount`, `province`, `selected_idea_id`.
- `public.ai_business_ideas` — SP1-05 saved & generated project business ideas.
- `public.market_benchmarks` — Local verified market prices & regulatory fees.
- All other 10 V1 tables (`product_categories`, `financial_scenarios`, `scenario_cost_items`, `provider_stores`, `marketplace_listings`, `quotations`, `ai_reports`, `ai_recommendations`, `project_tasks`, `financial_entries`) remain untouched.

---

## 3. New V2 Tables (`V2__v8_ai_integration_tables.sql`)

| # | Table | Key Columns & Constraints | Indexes |
| --- | --- | --- | --- |
| 15 | `user_business_profiles` | `user_id UNIQUE FK -> users(id)`, `preferred_language IN ('km','en')`, `currency IN ('USD','KHR')`, `CHECK (emergency_reserve <= investment_budget)`, `CHECK ((latitude IS NULL) = (longitude IS NULL))`, `skills_json`, `goals_json`, `business_modes_json`, `existing_equipment_json` | `idx_user_business_profiles_user_id` |
| 16 | `ai_recommendation_runs` | `user_id FK`, `project_id FK (ON DELETE SET NULL)`, `request_key`, `top_n IN (1,2,3,5,10)`, `CHECK (emergency_reserve <= investment_budget)`, `CHECK (profitability_prediction_enabled = false)`, `ai_version`, `ai_engine`, `request_payload_json`, `response_payload_json` | `idx_ai_rec_runs_user_created`, `idx_ai_rec_runs_project_id`, `uq_ai_rec_runs_user_request_key` (partial unique) |
| 17 | `ai_financial_simulations` | `user_id FK`, `project_id FK`, `simulation_type IN ('SCENARIOS','WHAT_IF')`, `CHECK (emergency_reserve <= investment_budget)`, `CHECK (is_simulated_estimate = true)`, `startup_cost_base`, `monthly_fixed_cost_base`, `break_even_revenue`, `break_even_units`, `funding_gap_base`, `ai_version`, `ai_engine`, `disclaimer` | `idx_ai_fin_sim_user_created`, `idx_ai_fin_sim_project_id`, `uq_ai_fin_sim_user_request_key` (partial unique) |
| 18 | `ai_risk_assessments` | `user_id FK`, `project_id FK`, `business_risk_level`, `data_uncertainty_level`, `CHECK (profitability_prediction_enabled = false)`, `ai_version`, `ai_engine`, `response_payload_json` | `idx_ai_risk_user_created`, `idx_ai_risk_project_id` |
| 19 | `ai_conversations` | `user_id FK`, `project_id FK`, `language IN ('km','en')`, `fastapi_session_token VARCHAR(64) UNIQUE CHECK (length = 64)`, `memory_summary_json`, `status IN ('ACTIVE','ARCHIVED')` | `idx_ai_conversations_user_updated`, `idx_ai_conversations_project_id` |
| 20 | `ai_chat_messages` | `conversation_id FK (ON DELETE CASCADE)`, `user_id FK`, `role IN ('USER','ASSISTANT')`, `intent`, `generation_mode`, `ai_version`, `ai_engine`, `CHECK (profitability_prediction_enabled = false)`, `metadata_json` | `idx_ai_chat_messages_conv_created`, `idx_ai_chat_messages_user_id`, `uq_ai_chat_messages_conv_request_role` (partial unique) |
| 21 | `ai_business_plans` | `user_id FK`, `project_id FK`, `version_no >= 1`, `fastapi_v7_project_id`, `fastapi_v7_token`, `plan_json`, `swot_json`, `canvas_json`, `financial_json`, `market_json`, `roadmap_json`, `CHECK (profitability_prediction_enabled = false)` | `idx_ai_business_plans_user_updated`, `idx_ai_business_plans_project_id`, `uq_ai_business_plans_user_request_key` (partial unique) |
| 22 | `ai_user_feedback` | `user_id FK`, `target_type`, `target_id`, `rating BETWEEN 1 AND 5`, `helpful`, `comment`, `CHECK (feedback_scope = 'APP_USER_FEEDBACK')` | `idx_ai_user_feedback_user_created`, `idx_ai_user_feedback_target` |

---

## 4. Database-Level Security & Ownership Enforcement

- **Cross-User Ownership Trigger (`public.fn_enforce_v8_ai_ownership`):**
  - Ensures any non-null `project_id` on `ai_recommendation_runs`, `ai_financial_simulations`, `ai_risk_assessments`, `ai_conversations`, or `ai_business_plans` belongs to the exact same `user_id`.
  - Ensures every `ai_chat_messages` row references an `ai_conversations` row owned by the exact same `user_id`.
- **Supabase RLS & Role Hardening:** Row Level Security is enabled on all 8 new tables and `anon` / `authenticated` PostgREST grants are revoked, matching V1 security rules.
- **Applying V2 to an Existing Database Without Data Loss:**
  Because `V2__v8_ai_integration_tables.sql` uses `IF NOT EXISTS` and `CREATE OR REPLACE`, existing volumes/databases can be upgraded in place without resetting or losing any records:
  ```bash
  docker compose exec -T postgis psql -U postgres -d smartrobor -v ON_ERROR_STOP=1 < backend/src/main/resources/db/migration/V2__v8_ai_integration_tables.sql
  ```
