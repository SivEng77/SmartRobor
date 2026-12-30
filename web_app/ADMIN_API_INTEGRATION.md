# SmartRobor Admin API Integration

All frontend-to-backend communication flows strictly through the Spring Boot REST API (`backend/`). No database credentials, Supabase keys, or internal AI service URLs are ever exposed to the browser.

## Security & Authorization

- **Authentication**: Existing JWT Bearer authentication (`POST /api/v1/auth/login`, `GET /api/v1/auth/me`).
- **Role Enforcement**:
  - `SecurityConfig.java`: `.requestMatchers("/api/v1/admin", "/api/v1/admin/**").hasRole("ADMIN")`
  - `AdminController.java`: `@PreAuthorize("hasRole('ADMIN')")`
  - `JwtAuthenticationFilter.java`: Re-loads the live `public.users` record on every request so suspended accounts or revoked roles lose access immediately.
- **Admin Safety Guards (`AdminService.java`)**:
  - Blocks self-suspension and self-role-downgrade.
  - Blocks suspending or demoting the last active `ADMIN` account.
  - Requires a non-blank rejection note when rejecting provider stores or marketplace listings.
  - Enforces non-negative `minCostUsd <= maxCostUsd` on market benchmarks.

## Endpoint Matrix

| Page | Method & Endpoint | Status | Notes |
|------|-------------------|--------|-------|
| Auth | `POST /api/v1/auth/login` | Existing | Issues HS256 JWT + `UserProfileResponse` |
| Auth | `GET /api/v1/auth/me` | Existing | Returns current active user profile |
| 01 Dashboard | `GET /api/v1/admin/dashboard` | Implemented | Real DB counts, status/role breakdown, recent projects, pending reviews |
| 02 Users | `GET /api/v1/admin/users` | Implemented | Search, role/status/language filters, sort, pagination, KPI counts |
| 02 Users | `POST /api/v1/admin/users` | Implemented | Admin user creation with BCrypt & `PasswordPolicy` validation |
| 02 Users | `PATCH /api/v1/admin/users/{userId}` | Implemented | Update profile, role, language (last-admin protected) |
| 02 Users | `PATCH /api/v1/admin/users/{userId}/status` | Implemented | Suspend / reactivate user (self & last-admin protected) |
| 03 Projects | `GET /api/v1/admin/projects` | Implemented | Search, province/status/entry-mode filters, pagination, stage KPIs |
| 04 AI Ideas | `GET /api/v1/admin/business-ideas` | Implemented | Search, selected filter, sort, pagination, idea KPIs (read-only) |
| 05 Provider Stores | `GET /api/v1/admin/provider-stores` | Implemented | Search, province/status filters, pagination, store KPIs |
| 05 Provider Stores | `PATCH /api/v1/admin/provider-stores/{storeId}/review` | Implemented | Approve / Reject with mandatory rejection note; records `verified_by` & `verified_at` |
| 06 Marketplace | `GET /api/v1/admin/listings` | Implemented | Search, type/status filters, pagination, listing KPIs |
| 06 Marketplace | `PATCH /api/v1/admin/listings/{listingId}/review` | Implemented | Publish / Reject; records `reviewed_by` |
| 07 Quotations | `GET /api/v1/admin/quotations` | Implemented | Read-only monitoring across projects and suppliers |
| 08 Benchmarks | `GET /api/v1/admin/benchmarks` | Implemented | Search, province/type filters, pagination, KPIs |
| 08 Benchmarks | `POST /api/v1/admin/benchmarks` | Implemented | Create verified provincial benchmark (`updated_by` recorded) |
| 08 Benchmarks | `PATCH /api/v1/admin/benchmarks/{benchmarkId}` | Implemented | Update benchmark with range validation |
| 09 AI Reports | `GET /api/v1/admin/reports` | Implemented | Paginated business plans and monthly reports |
| 10 Settings | `PATCH /api/v1/admin/profile` | Implemented | Update admin full name, phone, and language preference |
| 10 Settings | `POST /api/v1/admin/profile/password` | Implemented | Verify current password + update BCrypt hash |

## Database Compatibility & Optional Future Enhancements

- All implemented queries map strictly to existing tables and constraints in `backend/src/main/resources/db/migration/V1__initial_smartrobor_schema.sql`.
- **Zero destructive migrations** were applied, and Hibernate `JPA_DDL_AUTO=validate` remains 100% compatible.
- **Optional Future Additive Migrations** (not required for core V1 operation):
  1. `admin_audit_logs` table for persistent cross-module moderation audit trails.
  2. `moderation_note` column on `marketplace_listings` (currently `provider_stores` has `moderation_note`, whereas V1 `marketplace_listings` only tracks `publication_status` and `reviewed_by`).
  3. Dedicated document-attachment table for provider store verification uploads and Khmer `item_name_km` / `notes` columns on `market_benchmarks`.
