-- Bootstrap the local development database from template0 so V1__initial_smartrobor_schema.sql
-- installs PostGIS in the 'extensions' schema (mirroring Supabase and Testcontainers)
-- instead of inheriting a pre-installed public.postgis extension.
CREATE DATABASE smartrobor TEMPLATE template0 ENCODING 'UTF8';
\connect smartrobor
\i /migrations/V1__initial_smartrobor_schema.sql
\i /migrations/V2__v8_ai_integration_tables.sql
\i /migrations/V3__registration_email_otp.sql
\i /migrations/V4__password_reset_otps.sql
\i /migrations/V5__phone_otp_plasgate.sql
