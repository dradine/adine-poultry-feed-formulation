-- Adineh v1.6: multi-parametric analysis, empirical risk, costing,
-- stock projection and pellet-mill screening persistence.
begin;

-- User/site-specific ingredient profile data for pellet-mill screening.
create table if not exists public.ingredient_pellet_mill_profiles (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  site_id uuid,
  ingredient_id text not null references public.ingredient_catalog(id),
  variant_id text not null,
  lot_id uuid,
  sample_date date not null,
  pelletability_score numeric check (pelletability_score is null or pelletability_score between 0 and 100),
  abrasiveness_index numeric check (abrasiveness_index is null or abrasiveness_index >= 0),
  oil_pct numeric check (oil_pct is null or oil_pct between 0 and 100),
  moisture_pct numeric check (moisture_pct is null or moisture_pct between 0 and 100),
  crude_fiber_pct numeric check (crude_fiber_pct is null or crude_fiber_pct between 0 and 100),
  starch_pct numeric check (starch_pct is null or starch_pct between 0 and 100),
  source_id text not null,
  source_locator text not null,
  method_version text not null,
  review_status text not null default 'PENDING_REVIEW'
    check (review_status in ('PENDING_REVIEW','APPROVED','REJECTED','EXPIRED')),
  reviewed_by text,
  reviewed_at timestamptz,
  created_by text not null,
  created_at timestamptz not null default now(),
  unique(id, organization_id),
  foreign key (site_id, organization_id) references public.feed_mill_sites(id, organization_id),
  foreign key (lot_id, organization_id) references public.ingredient_lots(id, organization_id),
  check (review_status <> 'APPROVED' or (reviewed_by is not null and reviewed_at is not null))
);
create index if not exists ingredient_pellet_profile_lookup_idx
  on public.ingredient_pellet_mill_profiles(organization_id, site_id, ingredient_id, variant_id, sample_date desc);

-- A multi-parametric request is one immutable analysis containing multiple isolated cases.
create table if not exists public.multi_parametric_scenario_runs (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  site_id uuid,
  base_formulation_run_id uuid,
  base_formulation_run_option_id uuid,
  request_snapshot jsonb not null,
  result_snapshot jsonb not null default '{}'::jsonb,
  scenario_count integer not null check (scenario_count > 0),
  feasible_scenario_count integer not null default 0
    check (feasible_scenario_count >= 0 and feasible_scenario_count <= scenario_count),
  run_status text not null check (run_status in ('MULTI_PARAMETRIC_COMPLETE','MULTI_PARAMETRIC_PARTIAL','MULTI_PARAMETRIC_NO_FEASIBLE_CASES','ERROR')),
  created_by text not null,
  created_at timestamptz not null default now(),
  production_eligible boolean not null default false check (production_eligible = false),
  unique(id, organization_id),
  foreign key (site_id, organization_id) references public.feed_mill_sites(id, organization_id),
  foreign key (base_formulation_run_id, organization_id) references public.formulation_runs(id, organization_id),
  foreign key (base_formulation_run_option_id, organization_id) references public.formulation_run_options(id, organization_id),
  check (num_nonnulls(base_formulation_run_id, base_formulation_run_option_id) = 1)
);

create table if not exists public.ingredient_entry_price_analyses (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  site_id uuid,
  formulation_run_id uuid,
  formulation_run_option_id uuid,
  ingredient_id text not null references public.ingredient_catalog(id),
  variant_id text,
  current_price_per_kg numeric check (current_price_per_kg is null or current_price_per_kg >= 0),
  entry_price_per_kg numeric check (entry_price_per_kg is null or entry_price_per_kg >= 0),
  currency text not null,
  price_tolerance numeric not null check (price_tolerance > 0),
  iterations integer not null check (iterations between 1 and 100),
  analysis_status text not null check (analysis_status in ('ENTRY_PRICE_ESTIMATED','ALREADY_USED','NOT_SELECTED_EVEN_AT_ZERO_PRICE','NO_FLEXIBLE_INCLUSION','CANDIDATE_SOLVE_FAILED','ERROR')),
  result_snapshot jsonb not null default '{}'::jsonb,
  created_by text not null,
  created_at timestamptz not null default now(),
  production_eligible boolean not null default false check (production_eligible = false),
  foreign key (site_id, organization_id) references public.feed_mill_sites(id, organization_id),
  foreign key (formulation_run_id, organization_id) references public.formulation_runs(id, organization_id),
  foreign key (formulation_run_option_id, organization_id) references public.formulation_run_options(id, organization_id),
  check (num_nonnulls(formulation_run_id, formulation_run_option_id) = 1)
);
create index if not exists ingredient_entry_price_lookup_idx
  on public.ingredient_entry_price_analyses(organization_id, site_id, ingredient_id, created_at desc);

create table if not exists public.empirical_risk_analysis_runs (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  site_id uuid,
  formulation_run_id uuid,
  formulation_run_option_id uuid,
  sample_snapshot jsonb not null,
  settings_snapshot jsonb not null,
  result_snapshot jsonb not null default '{}'::jsonb,
  iterations integer not null check (iterations between 100 and 1000000),
  random_seed bigint not null,
  as_of_date date not null,
  max_sample_age_days integer check (max_sample_age_days is null or max_sample_age_days >= 0),
  overall_probability_all_constraints_met numeric
    check (overall_probability_all_constraints_met is null or overall_probability_all_constraints_met between 0 and 1),
  sampling_method text not null
    check (sampling_method = 'EMPIRICAL_ROW_BOOTSTRAP_WITHIN_INGREDIENT_AND_INDEPENDENT_INGREDIENT_DRAWS'),
  run_status text not null check (run_status in ('EMPIRICAL_BOOTSTRAP_RISK_ANALYSIS_COMPLETE','BLOCKED','ERROR')),
  created_by text not null,
  created_at timestamptz not null default now(),
  production_eligible boolean not null default false check (production_eligible = false),
  unique(id, organization_id),
  foreign key (site_id, organization_id) references public.feed_mill_sites(id, organization_id),
  foreign key (formulation_run_id, organization_id) references public.formulation_runs(id, organization_id),
  foreign key (formulation_run_option_id, organization_id) references public.formulation_run_options(id, organization_id),
  check (num_nonnulls(formulation_run_id, formulation_run_option_id) = 1)
);

create table if not exists public.finished_feed_costing_runs (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  site_id uuid,
  formulation_run_id uuid,
  formulation_run_option_id uuid,
  price_snapshot_id uuid,
  input_snapshot jsonb not null,
  result_snapshot jsonb not null default '{}'::jsonb,
  currency text not null,
  batch_kg numeric not null check (batch_kg > 0),
  finished_feed_cost_per_kg numeric check (finished_feed_cost_per_kg is null or finished_feed_cost_per_kg >= 0),
  selling_price_per_kg_ex_tax numeric check (selling_price_per_kg_ex_tax is null or selling_price_per_kg_ex_tax >= 0),
  costing_status text not null check (costing_status in ('COSTING_COMPLETE','INCOMPLETE','ERROR')),
  created_by text not null,
  created_at timestamptz not null default now(),
  production_eligible boolean not null default false check (production_eligible = false),
  unique(id, organization_id),
  foreign key (site_id, organization_id) references public.feed_mill_sites(id, organization_id),
  foreign key (formulation_run_id, organization_id) references public.formulation_runs(id, organization_id),
  foreign key (formulation_run_option_id, organization_id) references public.formulation_run_options(id, organization_id),
  foreign key (price_snapshot_id, organization_id) references public.ingredient_price_snapshots(id, organization_id),
  check (num_nonnulls(formulation_run_id, formulation_run_option_id) = 1)
);

create table if not exists public.stock_projection_runs (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  site_id uuid not null,
  as_of_date date not null,
  horizon_days integer not null check (horizon_days > 0),
  target_cover_days integer not null check (target_cover_days > 0),
  max_stock_age_days integer not null default 7 check (max_stock_age_days >= 0),
  production_plan_snapshot jsonb not null,
  result_snapshot jsonb not null default '{}'::jsonb,
  run_status text not null check (run_status in ('STOCK_PROJECTION_COMPLETE','INCOMPLETE','ERROR')),
  created_by text not null,
  created_at timestamptz not null default now(),
  production_eligible boolean not null default false check (production_eligible = false),
  unique(id, organization_id),
  foreign key (site_id, organization_id) references public.feed_mill_sites(id, organization_id)
);

create table if not exists public.stock_projection_items (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  stock_projection_run_id uuid not null,
  ingredient_id text not null references public.ingredient_catalog(id),
  variant_id text,
  availability_status text not null
    check (availability_status in ('IN_STOCK','AVAILABLE_FOR_PURCHASE','LIMITED','UNKNOWN','UNAVAILABLE')),
  checked_date date,
  current_stock_kg numeric check (current_stock_kg is null or current_stock_kg >= 0),
  daily_consumption_kg numeric not null check (daily_consumption_kg >= 0),
  days_of_cover numeric check (days_of_cover is null or days_of_cover >= 0),
  projected_stockout_day integer check (projected_stockout_day is null or projected_stockout_day > 0),
  projected_shortage_kg numeric check (projected_shortage_kg is null or projected_shortage_kg >= 0),
  purchase_recommendation_kg numeric check (purchase_recommendation_kg is null or purchase_recommendation_kg >= 0),
  supplier_cap_shortfall_kg numeric check (supplier_cap_shortfall_kg is null or supplier_cap_shortfall_kg >= 0),
  item_status text not null,
  result_snapshot jsonb not null default '{}'::jsonb,
  foreign key (stock_projection_run_id, organization_id)
    references public.stock_projection_runs(id, organization_id) on delete cascade,
  unique(stock_projection_run_id, ingredient_id, variant_id)
);

create table if not exists public.pellet_mill_screen_runs (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  site_id uuid,
  formulation_run_id uuid,
  formulation_run_option_id uuid,
  ingredient_profile_snapshot jsonb not null,
  limits_snapshot jsonb not null,
  result_snapshot jsonb not null default '{}'::jsonb,
  screen_status text not null check (screen_status in ('MODEL_SCREEN_PASS','LIMIT_EXCEEDED','REVIEW_REQUIRED','ERROR')),
  created_by text not null,
  created_at timestamptz not null default now(),
  production_eligible boolean not null default false check (production_eligible = false),
  unique(id, organization_id),
  foreign key (site_id, organization_id) references public.feed_mill_sites(id, organization_id),
  foreign key (formulation_run_id, organization_id) references public.formulation_runs(id, organization_id),
  foreign key (formulation_run_option_id, organization_id) references public.formulation_run_options(id, organization_id),
  check (num_nonnulls(formulation_run_id, formulation_run_option_id) = 1)
);

-- Keep a compact summary on the formulation run/option for the UI, with full immutable
-- evidence retained in the dedicated analysis tables above.
alter table public.formulation_runs
  add column if not exists multi_parametric_summary jsonb not null default '{}'::jsonb,
  add column if not exists empirical_risk_summary jsonb not null default '{}'::jsonb,
  add column if not exists finished_feed_costing_summary jsonb not null default '{}'::jsonb,
  add column if not exists stock_projection_summary jsonb not null default '{}'::jsonb,
  add column if not exists pellet_mill_screen_summary jsonb not null default '{}'::jsonb;

alter table public.formulation_run_options
  add column if not exists multi_parametric_summary jsonb not null default '{}'::jsonb,
  add column if not exists empirical_risk_summary jsonb not null default '{}'::jsonb,
  add column if not exists finished_feed_costing_summary jsonb not null default '{}'::jsonb,
  add column if not exists pellet_mill_screen_summary jsonb not null default '{}'::jsonb;



-- User-entered biological response surfaces. No default coefficients are seeded.
create table if not exists public.quadratic_response_models (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  site_id uuid,
  model_code text not null,
  response_name text not null,
  output_unit text not null,
  intercept numeric not null,
  linear_coefficients jsonb not null,
  quadratic_coefficients jsonb not null default '{}'::jsonb,
  source_nutrient_metadata jsonb not null,
  intake_metadata jsonb not null,
  valid_intake_ranges jsonb not null,
  source_id text not null,
  source_version text not null,
  source_locator text not null,
  method_id text not null,
  population_scope text not null,
  model_status text not null default 'RESEARCH_ONLY'
    check (model_status in ('RESEARCH_ONLY','LOCALLY_CALIBRATED','LOCALLY_VALIDATED')),
  review_status text not null default 'PENDING_REVIEW'
    check (review_status in ('PENDING_REVIEW','APPROVED','REJECTED','EXPIRED')),
  reviewed_by text,
  reviewed_at timestamptz,
  created_by text not null,
  created_at timestamptz not null default now(),
  unique(id, organization_id),
  unique(organization_id, model_code, source_version),
  foreign key (site_id, organization_id) references public.feed_mill_sites(id, organization_id),
  check (review_status <> 'APPROVED' or (reviewed_by is not null and reviewed_at is not null))
);

create table if not exists public.quadratic_response_scenario_runs (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  site_id uuid,
  formulation_run_id uuid,
  formulation_run_option_id uuid,
  quadratic_response_model_id uuid not null,
  feed_intake_kg_bird_day numeric not null check (feed_intake_kg_bird_day > 0),
  max_feed_budget_per_bird_day numeric not null check (max_feed_budget_per_bird_day > 0),
  currency text not null,
  multistarts integer not null check (multistarts between 1 and 50),
  random_seed bigint not null,
  result_snapshot jsonb not null default '{}'::jsonb,
  run_status text not null check (run_status in (
    'QUADRATIC_RESPONSE_LOCAL_CANDIDATE_FOUND',
    'NO_FEASIBLE_QUADRATIC_RESPONSE_CANDIDATE',
    'NO_FEASIBLE_START_UNDER_FEED_BUDGET',
    'ERROR'
  )),
  global_optimum_guaranteed boolean not null default false check (global_optimum_guaranteed = false),
  created_by text not null,
  created_at timestamptz not null default now(),
  production_eligible boolean not null default false check (production_eligible = false),
  unique(id, organization_id),
  foreign key (site_id, organization_id) references public.feed_mill_sites(id, organization_id),
  foreign key (formulation_run_id, organization_id) references public.formulation_runs(id, organization_id),
  foreign key (formulation_run_option_id, organization_id) references public.formulation_run_options(id, organization_id),
  foreign key (quadratic_response_model_id, organization_id)
    references public.quadratic_response_models(id, organization_id),
  check (num_nonnulls(formulation_run_id, formulation_run_option_id) = 1)
);

alter table public.formulation_runs
  add column if not exists quadratic_response_summary jsonb not null default '{}'::jsonb;
alter table public.formulation_run_options
  add column if not exists quadratic_response_summary jsonb not null default '{}'::jsonb;

-- Tenant RLS. Backend still must enforce nutritionist/QA/production role permissions.
do $$ declare t text; begin
  foreach t in array array[
    'ingredient_pellet_mill_profiles','multi_parametric_scenario_runs',
    'ingredient_entry_price_analyses','empirical_risk_analysis_runs',
    'finished_feed_costing_runs','stock_projection_runs',
    'stock_projection_items','pellet_mill_screen_runs',
    'quadratic_response_models','quadratic_response_scenario_runs'
  ] loop
    execute format('alter table public.%I enable row level security', t);
    execute format('drop policy if exists %I on public.%I', 'tenant_isolation_' || t, t);
    execute format(
      'create policy %I on public.%I using (organization_id = (auth.jwt() ->> ''tenant_id'')::uuid) with check (organization_id = (auth.jwt() ->> ''tenant_id'')::uuid)',
      'tenant_isolation_' || t, t
    );
  end loop;
end $$;

-- Analysis records are append-only for authenticated clients; corrections create new versions.
revoke update, delete on public.multi_parametric_scenario_runs from authenticated;
revoke update, delete on public.ingredient_entry_price_analyses from authenticated;
revoke update, delete on public.empirical_risk_analysis_runs from authenticated;
revoke update, delete on public.finished_feed_costing_runs from authenticated;
revoke update, delete on public.stock_projection_runs from authenticated;
revoke update, delete on public.stock_projection_items from authenticated;
revoke update, delete on public.pellet_mill_screen_runs from authenticated;
revoke update, delete on public.quadratic_response_models from authenticated;
revoke update, delete on public.quadratic_response_scenario_runs from authenticated;

commit;

-- Quadratic response models are user-supplied; no coefficients are seeded. Scenario runs
-- are local-search candidates and global_optimum_guaranteed is permanently false.
-- This migration creates persistence only. It does not claim that frontend/API wiring,
-- production validation or commercial release has occurred.
