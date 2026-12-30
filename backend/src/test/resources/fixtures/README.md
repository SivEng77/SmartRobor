# Test-Only Database Bootstrap Fixture

- **Single SQL Source of Truth:** Integration tests mount
  `backend/src/main/resources/db/migration/V1__initial_smartrobor_schema.sql` directly from the
  classpath inside a disposable `postgis/postgis:16-3.4` container via `init_test_db.sql`.
- **Key Schema Fixes Preserved in `V1__initial_smartrobor_schema.sql`:**
  1. Fixed PL/pgSQL record field resolution in `public.fn_enforce_project_isolation()` so
     `TG_TABLE_NAME` is checked before accessing table-specific `NEW.<column>` fields.
  2. Added an idempotent Supabase-only `DO` block revoking direct PostgREST `anon` and
     `authenticated` table privileges on the 14 application tables alongside RLS (no-op on
     standard PostgreSQL containers).
- **Database Isolation Safeguard:** Automated tests run exclusively against disposable Testcontainers
  or explicitly validated loopback test databases (`IsolatedTestDatabaseValidator`), never against
  shared Supabase or regular development databases. See [`backend/README.md`](../../../../README.md)
  for full test and migration coordination notes.
