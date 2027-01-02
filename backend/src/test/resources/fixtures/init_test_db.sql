-- Test-only bootstrap for disposable PostGIS Testcontainers instances.
-- Creates a fresh database from template0 so V1__initial_smartrobor_schema.sql
-- installs PostGIS into the 'extensions' schema (mirroring Supabase) rather than relying
-- on a pre-installed public.postgis extension.
CREATE DATABASE smartrobor_test TEMPLATE template0 ENCODING 'UTF8';
\connect smartrobor_test
\i /fixtures/V1__initial_smartrobor_schema.sql
\i /fixtures/V2__v8_ai_integration_tables.sql
\i /fixtures/V3__registration_email_otp.sql
\i /fixtures/V4__password_reset_otps.sql
\i /fixtures/V5__phone_otp_plasgate.sql
