-- ============================================================================
-- SmartRobor - Supabase PostgreSQL 16 + PostGIS Schema
-- Source: SmartRobor System Analysis & Design (14 Tables, 28 Relationships)
-- Usage : Paste directly into Supabase Dashboard -> SQL Editor -> Run
-- ============================================================================

-- Install PostGIS (uses 'extensions' schema on fresh projects; search_path covers both 'public' and 'extensions')
create schema if not exists extensions;
create extension if not exists postgis with schema extensions;
set search_path to public, extensions;

-- ============================================================================
-- 01. users (User accounts)
-- ============================================================================
create table if not exists public.users (
    id uuid primary key default gen_random_uuid(),
    email varchar(255) not null unique,
    password_hash varchar(255) not null,
    full_name varchar(150) not null,
    phone varchar(30),
    role varchar(20) not null,
    account_status varchar(20) not null default 'ACTIVE',
    language_preference varchar(5) default 'km',
    created_at timestamptz not null default now(),

    constraint chk_users_role
        check (role in ('ENTREPRENEUR', 'PROVIDER', 'ADMIN')),
    constraint chk_users_account_status
        check (account_status in ('ACTIVE', 'SUSPENDED')),
    constraint chk_users_language
        check (language_preference is null or language_preference in ('km', 'en'))
);

-- Enforce case-insensitive email uniqueness so User@x.com and user@x.com cannot both register
create unique index if not exists idx_users_email_lower
    on public.users (lower(email));

-- ============================================================================
-- 02. product_categories (Product and service categories)
-- ============================================================================
create table if not exists public.product_categories (
    id uuid primary key default gen_random_uuid(),
    parent_id uuid references public.product_categories(id) on delete restrict,
    name_km varchar(120) not null,
    name_en varchar(120) not null,
    listing_type varchar(20) not null,
    is_active boolean not null default true,

    constraint chk_product_categories_listing_type
        check (listing_type in ('PRODUCT', 'SERVICE', 'RENTAL')),
    -- Prevent direct self-reference; multi-hop cycles are blocked by trigger below
    constraint chk_product_categories_no_self_parent
        check (parent_id is null or parent_id <> id)
);

create index if not exists idx_product_categories_parent_id
    on public.product_categories (parent_id);

-- ============================================================================
-- 03. market_benchmarks (Local market benchmarks)
-- ============================================================================
create table if not exists public.market_benchmarks (
    id uuid primary key default gen_random_uuid(),
    category_id uuid references public.product_categories(id) on delete set null,
    updated_by uuid references public.users(id) on delete set null,
    benchmark_type varchar(30) not null,
    item_name varchar(200) not null,
    province varchar(100) not null,
    min_cost_usd numeric(14,2) not null,
    max_cost_usd numeric(14,2) not null,
    unit_label varchar(40) not null,
    source_org varchar(200) not null,
    last_verified_at date not null,

    constraint chk_market_benchmarks_type
        check (benchmark_type in ('MARKET_PRICE', 'REGULATORY_FEE')),
    constraint chk_market_benchmarks_cost_range
        check (min_cost_usd >= 0 and max_cost_usd >= min_cost_usd)
);

create index if not exists idx_market_benchmarks_category_id
    on public.market_benchmarks (category_id);
create index if not exists idx_market_benchmarks_updated_by
    on public.market_benchmarks (updated_by);

-- ============================================================================
-- 04. business_projects (Business projects)
-- Note: selected_idea_id FK is added after ai_business_ideas to resolve circular dependency
-- ============================================================================
create table if not exists public.business_projects (
    id uuid primary key default gen_random_uuid(),
    entrepreneur_id uuid not null references public.users(id) on delete restrict,
    selected_idea_id uuid unique,
    title varchar(200) not null,
    budget_amount numeric(14,2),
    currency varchar(3) not null default 'USD',
    province varchar(100) not null,
    location_point geography(Point, 4326),
    skills text,
    goals text,
    status varchar(20) not null default 'DRAFT',
    created_at timestamptz not null default now(),
    entry_mode varchar(10) not null,
    opened_on date,

    constraint chk_business_projects_budget
        check (budget_amount is null or budget_amount >= 0),
    constraint chk_business_projects_currency
        check (currency = 'USD'),
    constraint chk_business_projects_status
        check (status in ('DRAFT', 'PLANNING', 'READY', 'OPERATING')),
    constraint chk_business_projects_entry_mode
        check (entry_mode in ('NEW', 'EXISTING')),
    -- Operating businesses must record an actual opening date
    constraint chk_business_projects_opened_on
        check (status <> 'OPERATING' or opened_on is not null)
);

create index if not exists idx_business_projects_entrepreneur_id
    on public.business_projects (entrepreneur_id);
create index if not exists idx_business_projects_location_gix
    on public.business_projects using gist (location_point);

-- ============================================================================
-- 05. ai_business_ideas (AI business ideas)
-- ============================================================================
create table if not exists public.ai_business_ideas (
    id uuid primary key default gen_random_uuid(),
    project_id uuid not null references public.business_projects(id) on delete cascade,
    title varchar(200) not null,
    summary text not null,
    assumptions_json jsonb,
    risks_json jsonb,
    validation_checklist_json jsonb,
    created_at timestamptz not null default now()
);

create index if not exists idx_ai_business_ideas_project_id
    on public.ai_business_ideas (project_id);

-- Complete circular FK: business_projects.selected_idea_id -> ai_business_ideas.id
do $$
begin
    if not exists (
        select 1 from pg_constraint
        where conname = 'fk_business_projects_selected_idea'
          and conrelid = 'public.business_projects'::regclass
    ) then
        alter table public.business_projects
            add constraint fk_business_projects_selected_idea
            foreign key (selected_idea_id)
            references public.ai_business_ideas(id)
            on delete set null;
    end if;
end $$;

-- ============================================================================
-- 06. financial_scenarios (Immutable financial projections)
-- ============================================================================
create table if not exists public.financial_scenarios (
    id uuid primary key default gen_random_uuid(),
    project_id uuid not null references public.business_projects(id) on delete cascade,
    idea_id uuid references public.ai_business_ideas(id) on delete set null,
    scenario_type varchar(20) not null,
    revision_no integer not null,
    orders_per_day integer not null,
    avg_order_price numeric(14,2) not null,
    operating_days integer not null,
    variable_cost_ratio numeric(5,2) not null,
    startup_cost_total numeric(14,2) not null,
    monthly_fixed_cost numeric(14,2) not null,
    projected_monthly_revenue numeric(14,2) not null,
    projected_monthly_profit numeric(14,2) not null,
    break_even_orders_per_day integer,
    funding_gap numeric(14,2) not null,
    computed_at timestamptz not null default now(),
    break_even_revenue numeric(14,2),
    budget_snapshot numeric(14,2) not null,

    -- Immutable revision key prevents overwriting historical projections
    constraint uq_financial_scenarios_revision
        unique (project_id, scenario_type, revision_no),
    constraint chk_financial_scenarios_type
        check (scenario_type in ('PESSIMISTIC', 'BASE', 'OPTIMISTIC')),
    constraint chk_financial_scenarios_revision_no
        check (revision_no >= 1),
    constraint chk_financial_scenarios_orders
        check (orders_per_day >= 0),
    constraint chk_financial_scenarios_avg_price
        check (avg_order_price > 0),
    constraint chk_financial_scenarios_operating_days
        check (operating_days between 1 and 31),
    constraint chk_financial_scenarios_variable_ratio
        check (variable_cost_ratio between 0 and 100),
    constraint chk_financial_scenarios_non_negative_totals
        check (startup_cost_total >= 0 and monthly_fixed_cost >= 0 and funding_gap >= 0 and budget_snapshot >= 0)
);

create index if not exists idx_financial_scenarios_idea_id
    on public.financial_scenarios (idea_id);

-- ============================================================================
-- 07. scenario_cost_items (Budget lines)
-- Note: quotation_id FK is added after quotations table to resolve circular dependency
-- ============================================================================
create table if not exists public.scenario_cost_items (
    id uuid primary key default gen_random_uuid(),
    scenario_id uuid not null references public.financial_scenarios(id) on delete cascade,
    benchmark_id uuid references public.market_benchmarks(id) on delete set null,
    quotation_id uuid,
    item_name varchar(200) not null,
    cost_category varchar(50) not null,
    source_type varchar(25) not null,
    quantity numeric(14,2) not null,
    unit_price numeric(14,2) not null,
    total_cost numeric(14,2) generated always as (round(quantity * unit_price, 2)) stored,
    -- Stable identifier tracking the same logical budget item across immutable revisions
    line_key uuid not null default gen_random_uuid(),

    constraint uq_scenario_cost_items_line_key
        unique (scenario_id, line_key),
    constraint chk_scenario_cost_items_category
        check (cost_category in ('STARTUP', 'FIXED_MONTHLY')),
    constraint chk_scenario_cost_items_source_type
        check (source_type in ('ESTIMATE', 'BENCHMARK', 'QUOTATION')),
    constraint chk_scenario_cost_items_qty_price
        check (quantity > 0 and unit_price >= 0),
    -- Enforce exclusive FK matching source_type
    constraint chk_scenario_cost_items_source_fk
        check (
            (source_type = 'ESTIMATE'  and benchmark_id is null     and quotation_id is null) or
            (source_type = 'BENCHMARK' and benchmark_id is not null and quotation_id is null) or
            (source_type = 'QUOTATION' and benchmark_id is null     and quotation_id is not null)
        )
);

create index if not exists idx_scenario_cost_items_benchmark_id
    on public.scenario_cost_items (benchmark_id);
create index if not exists idx_scenario_cost_items_quotation_id
    on public.scenario_cost_items (quotation_id);

-- ============================================================================
-- 08. provider_stores (Supplier stores)
-- ============================================================================
create table if not exists public.provider_stores (
    id uuid primary key default gen_random_uuid(),
    provider_id uuid not null references public.users(id) on delete restrict,
    verified_by uuid references public.users(id) on delete set null,
    store_name varchar(200) not null,
    contact_phone varchar(30) not null,
    province varchar(100) not null,
    address_text varchar(255),
    location_point geography(Point, 4326),
    moderation_status varchar(20) not null default 'PENDING',
    moderation_note text,
    verified_at timestamptz,

    constraint chk_provider_stores_moderation_status
        check (moderation_status in ('PENDING', 'APPROVED', 'REJECTED'))
);

create index if not exists idx_provider_stores_provider_id
    on public.provider_stores (provider_id);
create index if not exists idx_provider_stores_verified_by
    on public.provider_stores (verified_by);
-- PostGIS spatial index for fast nearby supplier distance searches
create index if not exists idx_provider_stores_location_gix
    on public.provider_stores using gist (location_point);

-- ============================================================================
-- 09. marketplace_listings (Goods, services and rentals)
-- ============================================================================
create table if not exists public.marketplace_listings (
    id uuid primary key default gen_random_uuid(),
    store_id uuid not null references public.provider_stores(id) on delete cascade,
    category_id uuid not null references public.product_categories(id) on delete restrict,
    reviewed_by uuid references public.users(id) on delete set null,
    title varchar(200) not null,
    description text,
    listing_type varchar(20) not null,
    unit_price numeric(14,2) not null,
    unit_label varchar(40) not null,
    quantity_available integer not null,
    min_order_quantity integer not null default 1,
    image_url text,
    publication_status varchar(20) not null default 'PENDING',
    created_at timestamptz not null default now(),

    constraint chk_marketplace_listings_type
        check (listing_type in ('PRODUCT', 'SERVICE', 'RENTAL')),
    constraint chk_marketplace_listings_price_stock
        check (unit_price >= 0 and quantity_available >= 0 and min_order_quantity >= 1),
    constraint chk_marketplace_listings_pub_status
        check (publication_status in ('PENDING', 'PUBLISHED', 'REJECTED'))
);

create index if not exists idx_marketplace_listings_pub_cat_store
    on public.marketplace_listings (publication_status, category_id, store_id);
create index if not exists idx_marketplace_listings_store_id
    on public.marketplace_listings (store_id);
create index if not exists idx_marketplace_listings_category_id
    on public.marketplace_listings (category_id);
create index if not exists idx_marketplace_listings_reviewed_by
    on public.marketplace_listings (reviewed_by);

-- ============================================================================
-- 10. quotations (Supplier quotations)
-- ============================================================================
create table if not exists public.quotations (
    id uuid primary key default gen_random_uuid(),
    project_id uuid not null references public.business_projects(id) on delete cascade,
    listing_id uuid not null references public.marketplace_listings(id) on delete restrict,
    requested_quantity numeric(14,2) not null,
    entrepreneur_note text,
    offered_unit_price numeric(14,2),
    offered_total_price numeric(14,2),
    provider_terms_note text,
    valid_until date,
    status varchar(25) not null default 'PENDING',
    created_at timestamptz not null default now(),
    decided_at timestamptz,
    target_item_id uuid not null references public.scenario_cost_items(id) on delete restrict,

    constraint chk_quotations_requested_qty
        check (requested_quantity > 0),
    constraint chk_quotations_offered_prices
        check (
            (offered_unit_price is null or offered_unit_price >= 0) and
            (offered_total_price is null or offered_total_price >= 0)
        ),
    constraint chk_quotations_status
        check (status in ('PENDING', 'OFFERED', 'ACCEPTED', 'DECLINED', 'EXPIRED'))
);

-- Guarantee at most one ACCEPTED quotation per target budget line (Test Case 03)
create unique index if not exists idx_quotations_accepted_target_uidx
    on public.quotations (target_item_id)
    where status = 'ACCEPTED';

create index if not exists idx_quotations_project_status
    on public.quotations (project_id, status);
create index if not exists idx_quotations_listing_id
    on public.quotations (listing_id);
create index if not exists idx_quotations_target_item_id
    on public.quotations (target_item_id);

-- Complete circular FK: scenario_cost_items.quotation_id -> quotations.id
do $$
begin
    if not exists (
        select 1 from pg_constraint
        where conname = 'fk_scenario_cost_items_quotation'
          and conrelid = 'public.scenario_cost_items'::regclass
    ) then
        alter table public.scenario_cost_items
            add constraint fk_scenario_cost_items_quotation
            foreign key (quotation_id)
            references public.quotations(id)
            on delete restrict;
    end if;
end $$;

-- ============================================================================
-- 11. ai_reports (Business reports: PLAN & MONTHLY)
-- ============================================================================
create table if not exists public.ai_reports (
    id uuid primary key default gen_random_uuid(),
    project_id uuid not null references public.business_projects(id) on delete cascade,
    baseline_scenario_id uuid references public.financial_scenarios(id) on delete restrict,
    version_no integer not null,
    executive_summary text not null,
    report_sections_json jsonb not null,
    generated_at timestamptz not null default now(),
    report_type varchar(16) not null,
    period_month date,
    compare_mode varchar(20),
    metrics_json jsonb,

    constraint uq_ai_reports_project_version
        unique (project_id, version_no),
    constraint chk_ai_reports_version_no
        check (version_no >= 1),
    constraint chk_ai_reports_type
        check (report_type in ('PLAN', 'MONTHLY')),
    constraint chk_ai_reports_compare_mode
        check (compare_mode is null or compare_mode in ('PLAN', 'PREVIOUS_MONTH', 'NONE')),
    -- Use extract(day from period_month) = 1 because it is IMMUTABLE across all timezones
    constraint chk_ai_reports_required_fields
        check (
            (report_type = 'PLAN' and baseline_scenario_id is not null) or
            (report_type = 'MONTHLY'
                and period_month is not null
                and extract(day from period_month) = 1
                and compare_mode is not null
                and metrics_json is not null)
        )
);

create index if not exists idx_ai_reports_project_period
    on public.ai_reports (project_id, period_month);
create index if not exists idx_ai_reports_baseline_scenario_id
    on public.ai_reports (baseline_scenario_id);

-- ============================================================================
-- 14. ai_recommendations (AI recommendations from MONTHLY reports)
-- Created before project_tasks so project_tasks.recommendation_id references it directly
-- ============================================================================
create table if not exists public.ai_recommendations (
    id uuid primary key default gen_random_uuid(),
    report_id uuid not null references public.ai_reports(id) on delete cascade,
    title varchar(200) not null,
    rationale text not null,
    created_at timestamptz not null default now()
);

create index if not exists idx_ai_recommendations_report_id
    on public.ai_recommendations (report_id);

-- ============================================================================
-- 12. project_tasks (90-day startup, procurement, and AI improvement tasks)
-- ============================================================================
create table if not exists public.project_tasks (
    id uuid primary key default gen_random_uuid(),
    project_id uuid not null references public.business_projects(id) on delete cascade,
    -- Separate UNIQUE constraints prevent duplicate tasks from double-click retries (Tests 03 & 06)
    quotation_id uuid unique references public.quotations(id) on delete restrict,
    title varchar(200) not null,
    phase_label varchar(30),
    task_type varchar(20) not null,
    status varchar(20) not null default 'TODO',
    due_date date,
    completed_at timestamptz,
    recommendation_id uuid unique references public.ai_recommendations(id) on delete restrict,
    plan_report_id uuid references public.ai_reports(id) on delete set null,

    constraint chk_project_tasks_type
        check (task_type in ('STARTUP', 'PROCUREMENT', 'IMPROVEMENT')),
    constraint chk_project_tasks_status
        check (status in ('TODO', 'IN_PROGRESS', 'DONE')),
    constraint chk_project_tasks_requirements
        check (
            (task_type = 'STARTUP'     and due_date is not null) or
            (task_type = 'PROCUREMENT' and quotation_id is not null) or
            (task_type = 'IMPROVEMENT' and recommendation_id is not null and due_date is not null)
        ),
    constraint chk_project_tasks_completed_at
        check (status <> 'DONE' or completed_at is not null)
);

create index if not exists idx_project_tasks_project_status_due
    on public.project_tasks (project_id, status, due_date);
create index if not exists idx_project_tasks_plan_report_id
    on public.project_tasks (plan_report_id);

-- ============================================================================
-- 13. financial_entries (Actual income and expenses ledger)
-- ============================================================================
create table if not exists public.financial_entries (
    id uuid primary key default gen_random_uuid(),
    project_id uuid not null references public.business_projects(id) on delete cascade,
    entry_type varchar(10) not null,
    amount numeric(14,2) not null,
    entry_date date not null,
    category varchar(80) not null,
    -- One full purchase record per accepted quote
    quotation_id uuid unique references public.quotations(id) on delete restrict,
    note text,
    -- Client-supplied idempotency key prevents duplicate expenses on network retry (Test 04)
    request_key uuid not null,
    created_at timestamptz not null default now(),
    expense_scope varchar(12),

    constraint uq_financial_entries_request_key
        unique (project_id, request_key),
    constraint chk_financial_entries_type
        check (entry_type in ('INCOME', 'EXPENSE')),
    constraint chk_financial_entries_amount
        check (amount > 0),
    -- Separate startup equipment purchases from monthly operating costs; income has neither scope nor quote
    constraint chk_financial_entries_scope_and_quote
        check (
            (entry_type = 'INCOME'  and expense_scope is null and quotation_id is null) or
            (entry_type = 'EXPENSE' and expense_scope in ('STARTUP', 'OPERATING'))
        )
);

create index if not exists idx_financial_entries_project_date
    on public.financial_entries (project_id, entry_date);

-- ============================================================================
-- Cross-Table Integrity & Project Isolation Triggers (Test Case 07)
-- Uses SECURITY INVOKER so triggers respect caller permissions and RLS
-- ============================================================================

-- 1. Prevent cycles in product_categories hierarchy
create or replace function public.fn_prevent_category_cycle()
returns trigger
language plpgsql
security invoker
set search_path = public
as $$
declare
    v_has_cycle boolean;
begin
    if new.parent_id is null then
        return new;
    end if;

    with recursive ancestors as (
        select parent_id from public.product_categories where id = new.parent_id
        union all
        select c.parent_id
        from public.product_categories c
        join ancestors a on c.id = a.parent_id
        where a.parent_id is not null
    )
    select exists (select 1 from ancestors where parent_id = new.id)
    into v_has_cycle;

    if v_has_cycle then
        raise exception 'Cycle detected in product_categories hierarchy for id %', new.id;
    end if;

    return new;
end;
$$;

drop trigger if exists trg_prevent_category_cycle on public.product_categories;
create trigger trg_prevent_category_cycle
    before insert or update of parent_id on public.product_categories
    for each row execute function public.fn_prevent_category_cycle();

-- 2. Enforce strict cross-project isolation across related entities (Test Case 07)
-- Check TG_TABLE_NAME alone in each IF/ELSIF branch before accessing table-specific NEW columns
-- so PL/pgSQL never evaluates fields that do not exist on the triggering table's record type.
create or replace function public.fn_enforce_project_isolation()
returns trigger
language plpgsql
security invoker
set search_path = public
as $$
begin
    if tg_table_name = 'business_projects' then
        if new.selected_idea_id is not null then
            if not exists (
                select 1 from public.ai_business_ideas
                where id = new.selected_idea_id and project_id = new.id
            ) then
                raise exception 'selected_idea_id must belong to the same business_project';
            end if;
        end if;

    elsif tg_table_name = 'financial_scenarios' then
        if new.idea_id is not null then
            if not exists (
                select 1 from public.ai_business_ideas
                where id = new.idea_id and project_id = new.project_id
            ) then
                raise exception 'idea_id must belong to the same business_project';
            end if;
        end if;

    elsif tg_table_name = 'quotations' then
        if not exists (
            select 1
            from public.scenario_cost_items sci
            join public.financial_scenarios fs on fs.id = sci.scenario_id
            where sci.id = new.target_item_id and fs.project_id = new.project_id
        ) then
            raise exception 'target_item_id must belong to the same business_project';
        end if;

    elsif tg_table_name = 'ai_reports' then
        if new.baseline_scenario_id is not null then
            if not exists (
                select 1 from public.financial_scenarios
                where id = new.baseline_scenario_id and project_id = new.project_id
            ) then
                raise exception 'baseline_scenario_id must belong to the same business_project';
            end if;
        end if;

    elsif tg_table_name = 'project_tasks' then
        if new.quotation_id is not null then
            if not exists (
                select 1 from public.quotations
                where id = new.quotation_id and project_id = new.project_id and status = 'ACCEPTED'
            ) then
                raise exception 'quotation_id must be an ACCEPTED quote in the same business_project';
            end if;
        end if;

        if new.plan_report_id is not null then
            if not exists (
                select 1 from public.ai_reports
                where id = new.plan_report_id and project_id = new.project_id and report_type = 'PLAN'
            ) then
                raise exception 'plan_report_id must be a PLAN report in the same business_project';
            end if;
        end if;

        if new.recommendation_id is not null then
            if not exists (
                select 1
                from public.ai_recommendations ar
                join public.ai_reports rep on rep.id = ar.report_id
                where ar.id = new.recommendation_id and rep.project_id = new.project_id
            ) then
                raise exception 'recommendation_id must belong to the same business_project';
            end if;
        end if;

    elsif tg_table_name = 'financial_entries' then
        if new.quotation_id is not null then
            if not exists (
                select 1 from public.quotations
                where id = new.quotation_id and project_id = new.project_id and status = 'ACCEPTED'
            ) then
                raise exception 'financial_entries.quotation_id must reference an ACCEPTED quote in the same project';
            end if;
        end if;
    end if;

    return new;
end;
$$;

drop trigger if exists trg_isolation_business_projects on public.business_projects;
create trigger trg_isolation_business_projects
    before insert or update of selected_idea_id on public.business_projects
    for each row execute function public.fn_enforce_project_isolation();

drop trigger if exists trg_isolation_financial_scenarios on public.financial_scenarios;
create trigger trg_isolation_financial_scenarios
    before insert or update of idea_id, project_id on public.financial_scenarios
    for each row execute function public.fn_enforce_project_isolation();

drop trigger if exists trg_isolation_quotations on public.quotations;
create trigger trg_isolation_quotations
    before insert or update of target_item_id, project_id on public.quotations
    for each row execute function public.fn_enforce_project_isolation();

drop trigger if exists trg_isolation_ai_reports on public.ai_reports;
create trigger trg_isolation_ai_reports
    before insert or update of baseline_scenario_id, project_id on public.ai_reports
    for each row execute function public.fn_enforce_project_isolation();

drop trigger if exists trg_isolation_project_tasks on public.project_tasks;
create trigger trg_isolation_project_tasks
    before insert or update of quotation_id, plan_report_id, recommendation_id, project_id on public.project_tasks
    for each row execute function public.fn_enforce_project_isolation();

drop trigger if exists trg_isolation_financial_entries on public.financial_entries;
create trigger trg_isolation_financial_entries
    before insert or update of quotation_id, project_id on public.financial_entries
    for each row execute function public.fn_enforce_project_isolation();

-- ============================================================================
-- Supabase Row Level Security (RLS)
-- Locks down Supabase's public PostgREST Data API (anon/authenticated keys) by default
-- while allowing Spring Boot JDBC backend connections (postgres/service role) full access.
-- ============================================================================
alter table public.users                 enable row level security;
alter table public.product_categories    enable row level security;
alter table public.market_benchmarks     enable row level security;
alter table public.business_projects     enable row level security;
alter table public.ai_business_ideas     enable row level security;
alter table public.financial_scenarios   enable row level security;
alter table public.scenario_cost_items   enable row level security;
alter table public.provider_stores       enable row level security;
alter table public.marketplace_listings  enable row level security;
alter table public.quotations            enable row level security;
alter table public.ai_reports            enable row level security;
alter table public.ai_recommendations    enable row level security;
alter table public.project_tasks         enable row level security;
alter table public.financial_entries     enable row level security;

-- On Supabase, revoke default PostgREST role grants on the 14 application tables as defense-in-depth
-- alongside RLS because SmartRobor authenticates via Spring Boot JWT + public.users only.
do $$
begin
    if exists (select 1 from pg_roles where rolname = 'anon') then
        execute 'revoke all on table '
            || 'public.users, public.product_categories, public.market_benchmarks, '
            || 'public.business_projects, public.ai_business_ideas, public.financial_scenarios, '
            || 'public.scenario_cost_items, public.provider_stores, public.marketplace_listings, '
            || 'public.quotations, public.ai_reports, public.ai_recommendations, '
            || 'public.project_tasks, public.financial_entries '
            || 'from anon';
    end if;
    if exists (select 1 from pg_roles where rolname = 'authenticated') then
        execute 'revoke all on table '
            || 'public.users, public.product_categories, public.market_benchmarks, '
            || 'public.business_projects, public.ai_business_ideas, public.financial_scenarios, '
            || 'public.scenario_cost_items, public.provider_stores, public.marketplace_listings, '
            || 'public.quotations, public.ai_reports, public.ai_recommendations, '
            || 'public.project_tasks, public.financial_entries '
            || 'from authenticated';
    end if;
end $$;

-- ============================================================================
-- OPTIONAL EXTENSIONS (Uncomment if aligning with Agile Project Planning doc)
-- ============================================================================
-- 1. Persist ML profitability score directly on each immutable scenario revision (FR-08):
-- alter table public.financial_scenarios
--     add column if not exists ml_profitability_label varchar(30),
--     add column if not exists ml_confidence numeric(5,4),
--     add column if not exists ml_model_version varchar(50),
--     add column if not exists request_key uuid;

-- 2. Add external supplier contact link (Telegram / Facebook / Website) for FR-11:
-- alter table public.provider_stores
--     add column if not exists external_contact_url text;
