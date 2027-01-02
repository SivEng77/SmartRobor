-- V5: PlasGate Cambodia SMS OTP support alongside Email OTP.
-- Users may register with either an email address or a Cambodian phone number
-- (855XXXXXXXX / 855XXXXXXXXX); at least one verified contact identity is required.

-- ----------------------------------------------------------------------------
-- 1. users: allow nullable email for phone-only accounts and track verified phone
-- ----------------------------------------------------------------------------
alter table public.users
    alter column email drop not null;

alter table public.users
    add column if not exists phone_verified_at timestamptz;

do $$
begin
    if not exists (
        select 1 from pg_constraint
        where conname = 'chk_users_verified_phone_format'
          and conrelid = 'public.users'::regclass
    ) then
        alter table public.users
            add constraint chk_users_verified_phone_format
            check (
                phone_verified_at is null
                or (phone is not null and phone ~ '^855[1-9][0-9]{7,8}$')
            );
    end if;
    if not exists (
        select 1 from pg_constraint
        where conname = 'chk_users_email_non_blank'
          and conrelid = 'public.users'::regclass
    ) then
        alter table public.users
            add constraint chk_users_email_non_blank
            check (email is null or length(btrim(email)) > 0);
    end if;
    if not exists (
        select 1 from pg_constraint
        where conname = 'chk_users_has_contact_identity'
          and conrelid = 'public.users'::regclass
    ) then
        alter table public.users
            add constraint chk_users_has_contact_identity
            check (email is not null or (phone is not null and phone_verified_at is not null));
    end if;
end $$;

-- Partial unique index: unverified optional contact phones never collide,
-- while verified phones uniquely identify an account for login/password reset.
create unique index if not exists uq_users_verified_phone
    on public.users (phone)
    where phone is not null and phone_verified_at is not null;

create index if not exists idx_users_phone
    on public.users (phone)
    where phone is not null;

-- ----------------------------------------------------------------------------
-- 2. registration_email_otps: support EMAIL or SMS verification channel
-- ----------------------------------------------------------------------------
alter table public.registration_email_otps
    add column if not exists otp_channel varchar(10) not null default 'EMAIL';

alter table public.registration_email_otps
    alter column email drop not null;

alter table public.registration_email_otps
    drop constraint if exists chk_reg_otps_email_normalized;

alter table public.registration_email_otps
    drop constraint if exists chk_reg_otps_sms_phone;

do $$
begin
    if not exists (
        select 1 from pg_constraint
        where conname = 'chk_reg_otps_channel'
          and conrelid = 'public.registration_email_otps'::regclass
    ) then
        alter table public.registration_email_otps
            add constraint chk_reg_otps_channel
            check (otp_channel in ('EMAIL', 'SMS'));
    end if;
    if not exists (
        select 1 from pg_constraint
        where conname = 'chk_reg_otps_target'
          and conrelid = 'public.registration_email_otps'::regclass
    ) then
        alter table public.registration_email_otps
            add constraint chk_reg_otps_target
            check (
                (otp_channel = 'EMAIL'
                    and email is not null
                    and email = lower(btrim(email))
                    and length(email) > 0)
                or (otp_channel = 'SMS'
                    and phone is not null
                    and phone ~ '^855[1-9][0-9]{7,8}$'
                    and (email is null or (email = lower(btrim(email)) and length(email) > 0)))
            );
    end if;
end $$;

create index if not exists idx_registration_email_otps_phone_sent
    on public.registration_email_otps (phone, last_sent_at desc)
    where phone is not null;

-- ----------------------------------------------------------------------------
-- 3. password_reset_otps: support EMAIL or SMS target (one required per channel)
-- ----------------------------------------------------------------------------
alter table public.password_reset_otps
    add column if not exists otp_channel varchar(10) not null default 'EMAIL',
    add column if not exists phone varchar(30);

alter table public.password_reset_otps
    alter column email drop not null;

alter table public.password_reset_otps
    drop constraint if exists chk_pwd_reset_email_normalized;

do $$
begin
    if not exists (
        select 1 from pg_constraint
        where conname = 'chk_pwd_reset_channel'
          and conrelid = 'public.password_reset_otps'::regclass
    ) then
        alter table public.password_reset_otps
            add constraint chk_pwd_reset_channel
            check (otp_channel in ('EMAIL', 'SMS'));
    end if;
    if not exists (
        select 1 from pg_constraint
        where conname = 'chk_pwd_reset_target'
          and conrelid = 'public.password_reset_otps'::regclass
    ) then
        alter table public.password_reset_otps
            add constraint chk_pwd_reset_target
            check (
                (otp_channel = 'EMAIL'
                    and email is not null
                    and email = lower(btrim(email))
                    and length(email) > 0)
                or (otp_channel = 'SMS'
                    and phone is not null
                    and phone ~ '^855[1-9][0-9]{7,8}$')
            );
    end if;
end $$;

create index if not exists idx_password_reset_otps_phone_sent
    on public.password_reset_otps (phone, last_sent_at desc)
    where phone is not null;
