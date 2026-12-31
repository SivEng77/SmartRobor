-- V3: Pending registration email OTPs (hashed password/OTP, opaque registration_id).
-- Users are created in public.users only after OTP verification.
create table if not exists public.registration_email_otps (
    id uuid primary key default gen_random_uuid(),
    registration_id varchar(64) not null,
    email varchar(255) not null,
    password_hash varchar(255) not null,
    full_name varchar(150) not null,
    phone varchar(30),
    role varchar(20) not null default 'ENTREPRENEUR',
    language_preference varchar(5) not null default 'km',
    otp_hash varchar(255) not null,
    attempt_count integer not null default 0,
    max_attempts integer not null default 5,
    resend_count integer not null default 0,
    last_sent_at timestamptz not null default now(),
    expires_at timestamptz not null,
    registration_expires_at timestamptz not null,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),

    constraint uq_registration_email_otps_registration_id
        unique (registration_id),
    constraint chk_reg_otps_email_normalized
        check (email = lower(btrim(email)) and length(email) > 0),
    constraint chk_reg_otps_role
        check (role in ('ENTREPRENEUR', 'PROVIDER')),
    constraint chk_reg_otps_language
        check (language_preference in ('km', 'en')),
    constraint chk_reg_otps_attempt_count
        check (attempt_count >= 0),
    constraint chk_reg_otps_max_attempts
        check (max_attempts >= 1),
    constraint chk_reg_otps_resend_count
        check (resend_count >= 0),
    constraint chk_reg_otps_expiry
        check (expires_at > created_at),
    constraint chk_reg_otps_registration_expiry
        check (registration_expires_at > created_at),
    constraint chk_reg_otps_otp_within_registration
        check (expires_at <= registration_expires_at)
);

-- Per-email resend cooldown lookup.
create index if not exists idx_registration_email_otps_email_sent
    on public.registration_email_otps (lower(email), last_sent_at desc);

-- Cleanup indexes for expired OTPs and abandoned signups.
create index if not exists idx_registration_email_otps_expires_at
    on public.registration_email_otps (expires_at);

create index if not exists idx_registration_email_otps_reg_expires_at
    on public.registration_email_otps (registration_expires_at);

-- Enable RLS and block PostgREST anon/authenticated roles.
alter table public.registration_email_otps enable row level security;

do $$
begin
    if exists (select 1 from pg_roles where rolname = 'anon') then
        execute 'revoke all on table public.registration_email_otps from anon';
    end if;
    if exists (select 1 from pg_roles where rolname = 'authenticated') then
        execute 'revoke all on table public.registration_email_otps from authenticated';
    end if;
end $$;
