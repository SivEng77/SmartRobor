-- ============================================================================
-- SmartRobor V8.0 - AI Integration Persistence Schema (Versioned Migration V2)
-- Additive & idempotent migration preserving all 14 existing V1 tables and data.
-- Supports:
--   15. user_business_profiles   (persistent entrepreneur AI profile)
--   16. ai_recommendation_runs   (recommendation history + AI version metadata)
--   17. ai_financial_simulations (startup cost, break-even, scenario & what-if runs)
--   18. ai_risk_assessments      (12-category business risk vs data uncertainty)
--   19. ai_conversations         (owner-isolated bilingual AI assistant sessions)
--   20. ai_chat_messages         (multi-turn chat history with provenance metadata)
--   21. ai_business_plans        (17-section plans, SWOT, BMC, roadmap & export refs)
--   22. ai_user_feedback         (consumer app feedback, separate from V7.7 thesis eval)
-- ============================================================================

set search_path to public, extensions;

-- ============================================================================
-- 15. user_business_profiles
-- ============================================================================
create table if not exists public.user_business_profiles (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null unique references public.users(id) on delete cascade,
    province varchar(100),
    latitude double precision,
    longitude double precision,
    preferred_language varchar(5) not null default 'km',
    investment_budget numeric(14,2),
    emergency_reserve numeric(14,2),
    currency varchar(3) not null default 'USD',
    premises varchar(20),
    work_commitment varchar(20),
    available_hours_per_week double precision,
    risk_tolerance varchar(20),
    skills_json jsonb,
    goals_json jsonb,
    business_modes_json jsonb,
    preferred_categories_json jsonb,
    excluded_categories_json jsonb,
    existing_equipment_json jsonb,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),

    constraint chk_user_business_profiles_lang
        check (preferred_language in ('km', 'en')),
    constraint chk_user_business_profiles_currency
        check (currency in ('USD', 'KHR')),
    constraint chk_user_business_profiles_budget
        check (investment_budget is null or investment_budget >= 0),
    constraint chk_user_business_profiles_reserve
        check (emergency_reserve is null or emergency_reserve >= 0),
    constraint chk_user_business_profiles_reserve_le_budget
        check (investment_budget is null or emergency_reserve is null or emergency_reserve <= investment_budget),
    constraint chk_user_business_profiles_premises
        check (premises is null or premises in ('own', 'rent', 'home', 'mobile', 'online')),
    constraint chk_user_business_profiles_commitment
        check (work_commitment is null or work_commitment in ('full_time', 'part_time', 'flexible')),
    constraint chk_user_business_profiles_hours
        check (available_hours_per_week is null or (available_hours_per_week >= 0 and available_hours_per_week <= 112)),
    constraint chk_user_business_profiles_risk
        check (risk_tolerance is null or risk_tolerance in ('low', 'moderate', 'high')),
    constraint chk_user_business_profiles_coords_pair
        check ((latitude is null) = (longitude is null))
);

create index if not exists idx_user_business_profiles_user_id
    on public.user_business_profiles (user_id);

-- ============================================================================
-- 16. ai_recommendation_runs
-- ============================================================================
create table if not exists public.ai_recommendation_runs (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references public.users(id) on delete cascade,
    project_id uuid references public.business_projects(id) on delete set null,
    request_key uuid,
    province varchar(100),
    investment_budget numeric(14,2),
    emergency_reserve numeric(14,2),
    currency varchar(3) not null default 'USD',
    top_n integer not null,
    recommendation_status varchar(40) not null,
    returned_count integer not null default 0,
    request_payload_json jsonb not null,
    response_payload_json jsonb not null,
    ai_version varchar(40) not null,
    ai_engine varchar(80) not null,
    profitability_prediction_enabled boolean not null default false,
    disclaimer text not null,
    created_at timestamptz not null default now(),

    constraint chk_ai_rec_runs_currency
        check (currency in ('USD', 'KHR')),
    constraint chk_ai_rec_runs_budget
        check (investment_budget is null or investment_budget >= 0),
    constraint chk_ai_rec_runs_reserve
        check (emergency_reserve is null or emergency_reserve >= 0),
    constraint chk_ai_rec_runs_reserve_le_budget
        check (investment_budget is null or emergency_reserve is null or emergency_reserve <= investment_budget),
    constraint chk_ai_rec_runs_top_n
        check (top_n in (1, 2, 3, 5, 10)),
    constraint chk_ai_rec_runs_returned_count
        check (returned_count >= 0),
    -- Scientific invariant: startup profitability ML prediction remains strictly disabled.
    constraint chk_ai_rec_runs_profitability_disabled
        check (profitability_prediction_enabled = false)
);

create index if not exists idx_ai_rec_runs_user_created
    on public.ai_recommendation_runs (user_id, created_at desc);
create index if not exists idx_ai_rec_runs_project_id
    on public.ai_recommendation_runs (project_id);
create unique index if not exists uq_ai_rec_runs_user_request_key
    on public.ai_recommendation_runs (user_id, request_key)
    where request_key is not null;

-- ============================================================================
-- 17. ai_financial_simulations
-- ============================================================================
create table if not exists public.ai_financial_simulations (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references public.users(id) on delete cascade,
    project_id uuid references public.business_projects(id) on delete set null,
    request_key uuid,
    simulation_type varchar(20) not null,
    business_id varchar(80) not null,
    what_if_type varchar(40),
    investment_budget numeric(14,2) not null,
    emergency_reserve numeric(14,2) not null default 0,
    currency varchar(3) not null default 'USD',
    premises varchar(20) not null default 'rent',
    is_simulated_estimate boolean not null default true,
    startup_cost_base numeric(14,2),
    monthly_fixed_cost_base numeric(14,2),
    break_even_revenue numeric(14,2),
    break_even_units numeric(14,2),
    funding_gap_base numeric(14,2),
    request_payload_json jsonb not null,
    response_payload_json jsonb not null,
    ai_version varchar(40) not null,
    ai_engine varchar(80) not null,
    disclaimer text not null,
    created_at timestamptz not null default now(),

    constraint chk_ai_fin_sim_type
        check (simulation_type in ('SCENARIOS', 'WHAT_IF')),
    constraint chk_ai_fin_sim_currency
        check (currency in ('USD', 'KHR')),
    constraint chk_ai_fin_sim_premises
        check (premises in ('own', 'rent', 'home', 'mobile', 'online')),
    constraint chk_ai_fin_sim_budget_reserve
        check (investment_budget >= 0 and emergency_reserve >= 0 and emergency_reserve <= investment_budget),
    -- Research integrity: AI financial outputs are explicitly labeled as simulated estimates.
    constraint chk_ai_fin_sim_labeled_simulated
        check (is_simulated_estimate = true)
);

create index if not exists idx_ai_fin_sim_user_created
    on public.ai_financial_simulations (user_id, created_at desc);
create index if not exists idx_ai_fin_sim_project_id
    on public.ai_financial_simulations (project_id);
create unique index if not exists uq_ai_fin_sim_user_request_key
    on public.ai_financial_simulations (user_id, request_key)
    where request_key is not null;

-- ============================================================================
-- 18. ai_risk_assessments
-- ============================================================================
create table if not exists public.ai_risk_assessments (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references public.users(id) on delete cascade,
    project_id uuid references public.business_projects(id) on delete set null,
    business_id varchar(80) not null,
    province varchar(100),
    business_risk_level varchar(30) not null,
    data_uncertainty_level varchar(30) not null,
    request_payload_json jsonb not null,
    response_payload_json jsonb not null,
    ai_version varchar(40) not null,
    ai_engine varchar(80) not null,
    profitability_prediction_enabled boolean not null default false,
    created_at timestamptz not null default now(),

    constraint chk_ai_risk_levels
        check (
            business_risk_level in ('LOW', 'MODERATE', 'HIGH', 'INSUFFICIENT_EVIDENCE') and
            data_uncertainty_level in ('LOW', 'MODERATE', 'HIGH', 'INSUFFICIENT_EVIDENCE')
        ),
    constraint chk_ai_risk_profitability_disabled
        check (profitability_prediction_enabled = false)
);

create index if not exists idx_ai_risk_user_created
    on public.ai_risk_assessments (user_id, created_at desc);
create index if not exists idx_ai_risk_project_id
    on public.ai_risk_assessments (project_id);

-- ============================================================================
-- 19. ai_conversations
-- ============================================================================
create table if not exists public.ai_conversations (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references public.users(id) on delete cascade,
    project_id uuid references public.business_projects(id) on delete set null,
    title varchar(200) not null,
    language varchar(5) not null default 'km',
    -- Server-side 64-hex token mapping cleanly to FastAPI sr6 session memory (never exposed to clients).
    fastapi_session_token varchar(64) not null unique,
    memory_summary_json jsonb,
    status varchar(20) not null default 'ACTIVE',
    last_message_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),

    constraint chk_ai_conversations_lang
        check (language in ('km', 'en')),
    constraint chk_ai_conversations_status
        check (status in ('ACTIVE', 'ARCHIVED')),
    constraint chk_ai_conversations_token_len
        check (length(fastapi_session_token) = 64)
);

create index if not exists idx_ai_conversations_user_updated
    on public.ai_conversations (user_id, updated_at desc);
create index if not exists idx_ai_conversations_project_id
    on public.ai_conversations (project_id);

-- ============================================================================
-- 20. ai_chat_messages
-- ============================================================================
create table if not exists public.ai_chat_messages (
    id uuid primary key default gen_random_uuid(),
    conversation_id uuid not null references public.ai_conversations(id) on delete cascade,
    user_id uuid not null references public.users(id) on delete cascade,
    request_key uuid,
    role varchar(15) not null,
    content text not null,
    language varchar(5) not null default 'km',
    intent varchar(80),
    generation_mode varchar(40),
    ai_version varchar(40),
    ai_engine varchar(80),
    profitability_prediction_enabled boolean not null default false,
    metadata_json jsonb,
    created_at timestamptz not null default now(),

    constraint chk_ai_chat_messages_role
        check (role in ('USER', 'ASSISTANT')),
    constraint chk_ai_chat_messages_lang
        check (language in ('km', 'en')),
    constraint chk_ai_chat_messages_profitability_disabled
        check (profitability_prediction_enabled = false)
);

create index if not exists idx_ai_chat_messages_conv_created
    on public.ai_chat_messages (conversation_id, created_at asc);
create index if not exists idx_ai_chat_messages_user_id
    on public.ai_chat_messages (user_id);
create unique index if not exists uq_ai_chat_messages_conv_request_role
    on public.ai_chat_messages (conversation_id, request_key, role)
    where request_key is not null;

-- ============================================================================
-- 21. ai_business_plans
-- ============================================================================
create table if not exists public.ai_business_plans (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references public.users(id) on delete cascade,
    project_id uuid references public.business_projects(id) on delete set null,
    request_key uuid,
    title varchar(200) not null,
    business_name varchar(180) not null,
    business_category varchar(80) not null,
    province varchar(100) not null,
    language varchar(5) not null default 'en',
    version_no integer not null default 1,
    -- Server-side references to FastAPI V7 project & signed session token for document exports.
    fastapi_v7_project_id varchar(80),
    fastapi_v7_token varchar(128),
    plan_json jsonb not null,
    swot_json jsonb,
    canvas_json jsonb,
    financial_json jsonb,
    market_json jsonb,
    roadmap_json jsonb,
    ai_version varchar(40) not null,
    ai_engine varchar(80) not null,
    profitability_prediction_enabled boolean not null default false,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),

    constraint chk_ai_business_plans_lang
        check (language in ('km', 'en')),
    constraint chk_ai_business_plans_version_no
        check (version_no >= 1),
    constraint chk_ai_business_plans_profitability_disabled
        check (profitability_prediction_enabled = false)
);

create index if not exists idx_ai_business_plans_user_updated
    on public.ai_business_plans (user_id, updated_at desc);
create index if not exists idx_ai_business_plans_project_id
    on public.ai_business_plans (project_id);
create unique index if not exists uq_ai_business_plans_user_request_key
    on public.ai_business_plans (user_id, request_key)
    where request_key is not null;

-- ============================================================================
-- 22. ai_user_feedback (Strictly separate from V7.7 thesis human evaluation)
-- ============================================================================
create table if not exists public.ai_user_feedback (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references public.users(id) on delete cascade,
    target_type varchar(30) not null,
    target_id uuid not null,
    rating integer,
    helpful boolean,
    comment text,
    ai_version varchar(40),
    feedback_scope varchar(30) not null default 'APP_USER_FEEDBACK',
    created_at timestamptz not null default now(),

    constraint chk_ai_user_feedback_target_type
        check (target_type in ('RECOMMENDATION', 'CHAT_MESSAGE', 'FINANCIAL_SIMULATION', 'RISK_ASSESSMENT', 'BUSINESS_PLAN', 'IDEA')),
    constraint chk_ai_user_feedback_rating
        check (rating is null or rating between 1 and 5),
    constraint chk_ai_user_feedback_has_signal
        check (rating is not null or helpful is not null or (comment is not null and length(trim(comment)) > 0)),
    -- Never mix consumer app feedback with controlled academic human evaluation data.
    constraint chk_ai_user_feedback_scope
        check (feedback_scope = 'APP_USER_FEEDBACK')
);

create index if not exists idx_ai_user_feedback_user_created
    on public.ai_user_feedback (user_id, created_at desc);
create index if not exists idx_ai_user_feedback_target
    on public.ai_user_feedback (target_type, target_id);

-- ============================================================================
-- Cross-User & Cross-Project Ownership Isolation Trigger (V8.0 Tables)
-- ============================================================================
create or replace function public.fn_enforce_v8_ai_ownership()
returns trigger
language plpgsql
security invoker
set search_path = public
as $$
begin
    if tg_table_name in ('ai_recommendation_runs', 'ai_financial_simulations', 'ai_risk_assessments', 'ai_conversations', 'ai_business_plans') then
        if new.project_id is not null then
            if not exists (
                select 1 from public.business_projects
                where id = new.project_id and entrepreneur_id = new.user_id
            ) then
                raise exception 'project_id must belong to the same user_id';
            end if;
        end if;
    elsif tg_table_name = 'ai_chat_messages' then
        if not exists (
            select 1 from public.ai_conversations
            where id = new.conversation_id and user_id = new.user_id
        ) then
            raise exception 'conversation_id must belong to the same user_id';
        end if;
    end if;

    return new;
end;
$$;

drop trigger if exists trg_v8_ownership_rec_runs on public.ai_recommendation_runs;
create trigger trg_v8_ownership_rec_runs
    before insert or update of user_id, project_id on public.ai_recommendation_runs
    for each row execute function public.fn_enforce_v8_ai_ownership();

drop trigger if exists trg_v8_ownership_fin_sim on public.ai_financial_simulations;
create trigger trg_v8_ownership_fin_sim
    before insert or update of user_id, project_id on public.ai_financial_simulations
    for each row execute function public.fn_enforce_v8_ai_ownership();

drop trigger if exists trg_v8_ownership_risk on public.ai_risk_assessments;
create trigger trg_v8_ownership_risk
    before insert or update of user_id, project_id on public.ai_risk_assessments
    for each row execute function public.fn_enforce_v8_ai_ownership();

drop trigger if exists trg_v8_ownership_conversations on public.ai_conversations;
create trigger trg_v8_ownership_conversations
    before insert or update of user_id, project_id on public.ai_conversations
    for each row execute function public.fn_enforce_v8_ai_ownership();

drop trigger if exists trg_v8_ownership_chat_messages on public.ai_chat_messages;
create trigger trg_v8_ownership_chat_messages
    before insert or update of user_id, conversation_id on public.ai_chat_messages
    for each row execute function public.fn_enforce_v8_ai_ownership();

drop trigger if exists trg_v8_ownership_business_plans on public.ai_business_plans;
create trigger trg_v8_ownership_business_plans
    before insert or update of user_id, project_id on public.ai_business_plans
    for each row execute function public.fn_enforce_v8_ai_ownership();

-- ============================================================================
-- Supabase Row Level Security (RLS) & PostgREST Role Lockdown (Mirrors V1)
-- ============================================================================
alter table public.user_business_profiles   enable row level security;
alter table public.ai_recommendation_runs   enable row level security;
alter table public.ai_financial_simulations enable row level security;
alter table public.ai_risk_assessments      enable row level security;
alter table public.ai_conversations         enable row level security;
alter table public.ai_chat_messages         enable row level security;
alter table public.ai_business_plans        enable row level security;
alter table public.ai_user_feedback         enable row level security;

do $$
begin
    if exists (select 1 from pg_roles where rolname = 'anon') then
        execute 'revoke all on table '
            || 'public.user_business_profiles, public.ai_recommendation_runs, '
            || 'public.ai_financial_simulations, public.ai_risk_assessments, '
            || 'public.ai_conversations, public.ai_chat_messages, '
            || 'public.ai_business_plans, public.ai_user_feedback '
            || 'from anon';
    end if;
    if exists (select 1 from pg_roles where rolname = 'authenticated') then
        execute 'revoke all on table '
            || 'public.user_business_profiles, public.ai_recommendation_runs, '
            || 'public.ai_financial_simulations, public.ai_risk_assessments, '
            || 'public.ai_conversations, public.ai_chat_messages, '
            || 'public.ai_business_plans, public.ai_user_feedback '
            || 'from authenticated';
    end if;
end $$;
