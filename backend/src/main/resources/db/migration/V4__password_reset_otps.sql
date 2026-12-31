-- V4: User token/optimistic versioning and password reset OTPs.
-- Unknown/suspended requests share rows and cooldowns without sending email.

-- Track JWT credential version and optimistic lock version on users.
alter table public.users
    add column if not exists token_version bigint not null default 0,
    add column if not exists version bigint not null default 0;

do $$
begin
    if not exists (
        select 1 from pg_constraint
        where conname = 'chk_users_token_version'
          and conrelid = 'public.users'::regclass
    ) then
        alter table public.users
            add constraint chk_users_token_version check (token_version >= 0);
    end if;
    if not exists (
        select 1 from pg_constraint
        where conname = 'chk_users_version'
          and conrelid = 'public.users'::regclass
    ) then
        alter table public.users
            add constraint chk_users_version check (version >= 0);
    end if;
end $$;
create table if not exists public.password_reset_otps (
    id uuid primary key default gen_random_uuid(),
    reset_id varchar(64) not null,
    user_id uuid references public.users(id) on delete cascade,
    email varchar(255) not null,
    otp_hash varchar(255) not null,
    otp_verified_at timestamptz,
    reset_token_hash varchar(255),
    reset_token_expires_at timestamptz,
    attempt_count integer not null default 0,
    max_attempts integer not null default 5,
    resend_count integer not null default 0,
    last_sent_at timestamptz not null default now(),
    expires_at timestamptz not null,
    request_expires_at timestamptz not null,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),

    constraint uq_password_reset_otps_reset_id
        unique (reset_id),
    constraint chk_pwd_reset_email_normalized
        check (email = lower(btrim(email)) and length(email) > 0),
    constraint chk_pwd_reset_attempt_count
        check (attempt_count >= 0),
    constraint chk_pwd_reset_max_attempts
        check (max_attempts >= 1),
    constraint chk_pwd_reset_resend_count
        check (resend_count >= 0),
    constraint chk_pwd_reset_expiry
        check (expires_at > created_at),
    constraint chk_pwd_reset_request_expiry
        check (request_expires_at > created_at),
    constraint chk_pwd_reset_otp_within_request
        check (expires_at <= request_expires_at),
    constraint chk_pwd_reset_token_consistency
        check (
            (otp_verified_at is null and reset_token_hash is null and reset_token_expires_at is null)
            or (
                user_id is not null
                and otp_verified_at is not null
                and reset_token_hash is not null
                and reset_token_expires_at is not null
                and reset_token_expires_at > otp_verified_at
                and reset_token_expires_at <= request_expires_at
            )
        )
);

-- Per-email resend cooldown lookup.
create index if not exists idx_password_reset_otps_email_sent
    on public.password_reset_otps (lower(email), last_sent_at desc);

create index if not exists idx_password_reset_otps_user_id
    on public.password_reset_otps (user_id)
    where user_id is not null;

-- Cleanup indexes for expired OTPs and reset sessions.
create index if not exists idx_password_reset_otps_expires_at
    on public.password_reset_otps (expires_at);

create index if not exists idx_password_reset_otps_req_expires_at
    on public.password_reset_otps (request_expires_at);

-- Enable RLS and block PostgREST anon/authenticated roles.
alter table public.password_reset_otps enable row level security;

do $$
begin
    if exists (select 1 from pg_roles where rolname = 'anon') then
        execute 'revoke all on table public.password_reset_otps from anon';
    end if;
    if exists (select 1 from pg_roles where rolname = 'authenticated') then
        execute 'revoke all on table public.password_reset_otps from authenticated';
    end if;
end $$;
