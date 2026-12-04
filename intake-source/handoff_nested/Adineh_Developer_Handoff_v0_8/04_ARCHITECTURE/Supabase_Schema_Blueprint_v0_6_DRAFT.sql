-- ADINEH v0.6 SCHEMA BLUEPRINT — DRAFT ONLY; NOT A DEPLOYABLE MIGRATION.
-- Review with the actual Supabase project, auth model, roles, backup and RLS tests
-- before applying. Tenant IDs are derived from authenticated membership, never
-- accepted as trusted client input. Master-data writes are backend/service-role only.

create table if not exists public.tenants (
  tenant_id uuid primary key default gen_random_uuid(),
  tenant_name text not null,
  status text not null default 'active' check (status in ('active','suspended','closed')),
  created_at timestamptz not null default now()
);

create table if not exists public.tenant_memberships (
  tenant_id uuid not null references public.tenants(tenant_id) on delete restrict,
  user_id uuid not null references auth.users(id) on delete restrict,
  role text not null check (role in ('owner','nutritionist','farm_manager','lab_technician','viewer')),
  is_active boolean not null default true,
  created_at timestamptz not null default now(),
  primary key (tenant_id,user_id)
);

-- Global, versioned scientific source registry. Do not overwrite published versions.
create table if not exists public.source_documents (
  source_document_id uuid primary key default gen_random_uuid(),
  source_id text not null unique,
  title text not null,
  publisher text,
  doi text,
  source_url text,
  source_type text not null,
  access_class text not null check (access_class in ('public','licensed_noncommercial','user_provided','restricted')),
  created_at timestamptz not null default now()
);

create table if not exists public.source_versions (
  source_version_id uuid primary key default gen_random_uuid(),
  source_document_id uuid not null references public.source_documents(source_document_id) on delete restrict,
  version_label text not null,
  publication_date date,
  sha256 text,
  approval_status text not null default 'draft' check (approval_status in ('draft','reviewed','approved','superseded','rejected')),
  source_scope jsonb not null default '{}'::jsonb,
  notes text,
  unique(source_document_id,version_label)
);

create table if not exists public.nutrient_definitions (
  nutrient_id text primary key,
  display_name text not null,
  canonical_unit text not null,
  allowed_bases text[] not null,
  digestibility_system text check (digestibility_system in ('none','total','AID','SID','available','digestible','not_applicable')),
  energy_system text check (energy_system in ('none','ME','AME','AMEn','NE','not_applicable')),
  is_active boolean not null default true,
  check (cardinality(allowed_bases) > 0)
);

create table if not exists public.strain_profiles (
  profile_id text primary key,
  company text not null,
  commercial_line text not null,
  variant text,
  species text not null default 'broiler_chicken',
  is_proxy boolean not null default false,
  proxy_source_profile_id text references public.strain_profiles(profile_id) on delete restrict,
  proxy_note text,
  check ((is_proxy = false and proxy_source_profile_id is null) or
         (is_proxy = true and proxy_source_profile_id is not null and proxy_note is not null))
);

create table if not exists public.strain_profile_versions (
  profile_version_id uuid primary key default gen_random_uuid(),
  profile_id text not null references public.strain_profiles(profile_id) on delete restrict,
  source_version_id uuid not null references public.source_versions(source_version_id) on delete restrict,
  version_label text not null,
  sex_basis text not null check (sex_basis in ('male','female','as_hatched','mixed','unknown')),
  market_weight_min_g numeric check (market_weight_min_g is null or market_weight_min_g > 0),
  market_weight_max_g numeric check (market_weight_max_g is null or market_weight_max_g > 0),
  start_day integer check (start_day is null or start_day >= 0),
  end_day integer check (end_day is null or end_day >= 0),
  energy_system text check (energy_system in ('ME','AME','AMEn','NE')),
  approval_status text not null default 'draft' check (approval_status in ('draft','reviewed','approved','superseded','blocked')),
  payload jsonb not null,
  check (market_weight_min_g is null or market_weight_max_g is null or market_weight_min_g <= market_weight_max_g),
  check (start_day is null or end_day is null or start_day <= end_day)
);

create table if not exists public.requirement_profiles (
  requirement_profile_id uuid primary key default gen_random_uuid(),
  profile_version_id uuid not null references public.strain_profile_versions(profile_version_id) on delete restrict,
  source_version_id uuid not null references public.source_versions(source_version_id) on delete restrict,
  evidence_class text not null check (evidence_class in ('NASEM_minimum','breeder_recommendation','factorial_candidate','farm_target')),
  policy_label text not null,
  approval_status text not null default 'draft' check (approval_status in ('draft','reviewed','approved','blocked','superseded')),
  scope jsonb not null default '{}'::jsonb
);

create table if not exists public.requirement_values (
  requirement_value_id uuid primary key default gen_random_uuid(),
  requirement_profile_id uuid not null references public.requirement_profiles(requirement_profile_id) on delete restrict,
  nutrient_id text not null references public.nutrient_definitions(nutrient_id) on delete restrict,
  age_day_min integer check (age_day_min is null or age_day_min >= 0),
  age_day_max integer check (age_day_max is null or age_day_max >= 0),
  bw_g_min numeric check (bw_g_min is null or bw_g_min > 0),
  bw_g_max numeric check (bw_g_max is null or bw_g_max > 0),
  lower_value numeric check (lower_value is null or lower_value >= 0),
  target_value numeric check (target_value is null or target_value >= 0),
  upper_value numeric check (upper_value is null or upper_value >= 0),
  unit text not null,
  basis text not null check (basis in ('as_fed','dry_matter','per_bird_day')),
  digestibility_system text check (digestibility_system in ('total','AID','SID','available','digestible','not_applicable')),
  energy_system text check (energy_system in ('ME','AME','AMEn','NE')),
  source_locator text not null,
  check (lower_value is null or target_value is null or lower_value <= target_value),
  check (target_value is null or upper_value is null or target_value <= upper_value),
  check (lower_value is null or upper_value is null or lower_value <= upper_value),
  check (age_day_min is null or age_day_max is null or age_day_min <= age_day_max),
  check (bw_g_min is null or bw_g_max is null or bw_g_min <= bw_g_max)
);

-- Global ingredient identity only; numeric composition is versioned by source/lot.
create table if not exists public.ingredient_catalog (
  ingredient_id text primary key,
  canonical_name text not null,
  aafco_id text,
  nanp_id text,
  ingredient_group text not null,
  is_active boolean not null default true
);

create table if not exists public.ingredient_lots (
  lot_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references public.tenants(tenant_id) on delete restrict,
  ingredient_id text not null references public.ingredient_catalog(ingredient_id) on delete restrict,
  supplier_name text,
  supplier_item_code text,
  lot_code text not null,
  origin_country text,
  production_date date,
  arrival_date date,
  sample_id text,
  dry_matter_fraction numeric check (dry_matter_fraction is null or (dry_matter_fraction > 0 and dry_matter_fraction <= 1)),
  coa_document_ref text,
  status text not null default 'unverified' check (status in ('unverified','provisional','verified','rejected','expired')),
  created_at timestamptz not null default now(),
  unique(tenant_id,ingredient_id,lot_code)
);

create table if not exists public.ingredient_analyses (
  analysis_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references public.tenants(tenant_id) on delete restrict,
  lot_id uuid not null references public.ingredient_lots(lot_id) on delete restrict,
  nutrient_id text not null references public.nutrient_definitions(nutrient_id) on delete restrict,
  value numeric check (value is null or value >= 0), -- NULL means unknown; never coerce to zero
  unit text not null,
  basis text not null check (basis in ('as_fed','dry_matter')),
  method text not null,
  lab_name text,
  lab_accreditation text,
  uncertainty numeric check (uncertainty is null or uncertainty >= 0),
  sample_date date,
  source_version_id uuid references public.source_versions(source_version_id) on delete restrict,
  created_at timestamptz not null default now()
);

create table if not exists public.model_registry (
  model_id text primary key,
  model_name text not null,
  model_class text not null,
  approval_status text not null default 'draft' check (approval_status in ('draft','research_candidate','approved','blocked','retired')),
  scope jsonb not null default '{}'::jsonb
);

create table if not exists public.model_parameters (
  parameter_id uuid primary key default gen_random_uuid(),
  model_id text not null references public.model_registry(model_id) on delete restrict,
  source_version_id uuid not null references public.source_versions(source_version_id) on delete restrict,
  profile_version_id uuid references public.strain_profile_versions(profile_version_id) on delete restrict,
  parameter_code text not null,
  parameter_value numeric not null,
  unit text not null,
  validity_domain jsonb not null,
  approval_status text not null default 'draft' check (approval_status in ('draft','reviewed','approved','blocked','superseded')),
  unique(model_id,source_version_id,profile_version_id,parameter_code)
);

create table if not exists public.engine_versions (
  engine_version_id uuid primary key default gen_random_uuid(),
  engine_id text not null,
  semantic_version text not null,
  code_commit text,
  approval_status text not null default 'draft' check (approval_status in ('draft','test_passed','approved','blocked','retired')),
  test_report_hash text,
  created_at timestamptz not null default now(),
  unique(engine_id,semantic_version)
);

-- Tenant-scoped operational records.
create table if not exists public.flocks (
  flock_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references public.tenants(tenant_id) on delete restrict,
  profile_version_id uuid not null references public.strain_profile_versions(profile_version_id) on delete restrict,
  flock_name text not null,
  placement_date date,
  sex_basis text not null check (sex_basis in ('male','female','as_hatched','mixed','unknown')),
  target_market_weight_g numeric check (target_market_weight_g is null or target_market_weight_g > 0),
  status text not null default 'active' check (status in ('active','closed','archived')),
  created_at timestamptz not null default now()
);

create table if not exists public.flock_observations (
  observation_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references public.tenants(tenant_id) on delete restrict,
  flock_id uuid not null references public.flocks(flock_id) on delete restrict,
  observation_date date not null,
  age_day integer not null check (age_day >= 0),
  metric_id text not null,
  value numeric,
  unit text not null,
  measurement_method text,
  sample_size integer check (sample_size is null or sample_size > 0),
  source_note text,
  created_at timestamptz not null default now()
);

create table if not exists public.feed_mill_constraints (
  mill_constraint_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references public.tenants(tenant_id) on delete restrict,
  mill_name text not null,
  batch_size_kg numeric check (batch_size_kg is null or batch_size_kg > 0),
  min_inclusion_pct jsonb not null default '{}'::jsonb,
  max_inclusion_pct jsonb not null default '{}'::jsonb,
  max_ingredients integer check (max_ingredients is null or max_ingredients > 0),
  constraint_version text not null,
  status text not null default 'unverified' check (status in ('unverified','verified','inactive'))
);

create table if not exists public.engine_runs (
  engine_run_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references public.tenants(tenant_id) on delete restrict,
  engine_version_id uuid not null references public.engine_versions(engine_version_id) on delete restrict,
  flock_id uuid references public.flocks(flock_id) on delete restrict,
  source_snapshot_hash text not null,
  input_snapshot jsonb not null,
  output_snapshot jsonb,
  status text not null check (status in ('queued','running','completed','failed','blocked')),
  result_class text not null check (result_class in ('analysis','candidate_only')),
  created_at timestamptz not null default now(),
  completed_at timestamptz
);

create table if not exists public.formula_candidates (
  formula_candidate_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references public.tenants(tenant_id) on delete restrict,
  engine_run_id uuid not null references public.engine_runs(engine_run_id) on delete restrict,
  formula_name text not null,
  status text not null default 'candidate' check (status in ('candidate','approved','rejected','archived')),
  approved_by uuid references auth.users(id) on delete restrict,
  approved_at timestamptz,
  cost_currency text,
  cost_per_kg_as_fed numeric check (cost_per_kg_as_fed is null or cost_per_kg_as_fed >= 0),
  check (status <> 'approved' or (approved_by is not null and approved_at is not null))
);

create table if not exists public.formula_lines (
  formula_line_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references public.tenants(tenant_id) on delete restrict,
  formula_candidate_id uuid not null references public.formula_candidates(formula_candidate_id) on delete restrict,
  ingredient_id text not null references public.ingredient_catalog(ingredient_id) on delete restrict,
  lot_id uuid references public.ingredient_lots(lot_id) on delete restrict,
  inclusion_fraction numeric not null check (inclusion_fraction >= 0 and inclusion_fraction <= 1),
  created_at timestamptz not null default now()
);

create table if not exists public.audit_events (
  audit_event_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references public.tenants(tenant_id) on delete restrict,
  actor_user_id uuid references auth.users(id) on delete restrict,
  event_type text not null,
  object_type text not null,
  object_id text not null,
  before_hash text,
  after_hash text,
  event_payload jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

-- RLS: global reference tables are read-only to authenticated clients.
alter table public.source_documents enable row level security;
alter table public.source_versions enable row level security;
alter table public.nutrient_definitions enable row level security;
alter table public.strain_profiles enable row level security;
alter table public.strain_profile_versions enable row level security;
alter table public.requirement_profiles enable row level security;
alter table public.requirement_values enable row level security;
alter table public.ingredient_catalog enable row level security;
alter table public.model_registry enable row level security;
alter table public.model_parameters enable row level security;
alter table public.engine_versions enable row level security;

create policy source_documents_read on public.source_documents for select to authenticated using (true);
create policy source_versions_read on public.source_versions for select to authenticated using (approval_status in ('reviewed','approved','superseded'));
create policy nutrients_read on public.nutrient_definitions for select to authenticated using (is_active);
create policy strain_profiles_read on public.strain_profiles for select to authenticated using (true);
create policy strain_profile_versions_read on public.strain_profile_versions for select to authenticated using (approval_status in ('reviewed','approved'));
create policy requirement_profiles_read on public.requirement_profiles for select to authenticated using (approval_status = 'approved');
create policy requirement_values_read on public.requirement_values for select to authenticated using (
  exists (select 1 from public.requirement_profiles rp where rp.requirement_profile_id = requirement_values.requirement_profile_id and rp.approval_status = 'approved')
);
create policy ingredient_catalog_read on public.ingredient_catalog for select to authenticated using (is_active);
create policy model_registry_read on public.model_registry for select to authenticated using (approval_status in ('research_candidate','approved'));
create policy model_parameters_read on public.model_parameters for select to authenticated using (approval_status = 'approved');
create policy engine_versions_read on public.engine_versions for select to authenticated using (approval_status in ('test_passed','approved'));

-- Tenant membership: user may read their own memberships; membership changes are backend-only.
alter table public.tenants enable row level security;
alter table public.tenant_memberships enable row level security;
create policy tenants_read_member on public.tenants for select to authenticated using (
  exists (select 1 from public.tenant_memberships tm where tm.tenant_id = tenants.tenant_id and tm.user_id = auth.uid() and tm.is_active)
);
create policy memberships_read_self on public.tenant_memberships for select to authenticated using (user_id = auth.uid());

-- Tenant-scoped RLS. Inserts/updates by trusted roles; engine outputs/audit are backend-only.
alter table public.ingredient_lots enable row level security;
alter table public.ingredient_analyses enable row level security;
alter table public.flocks enable row level security;
alter table public.flock_observations enable row level security;
alter table public.feed_mill_constraints enable row level security;
alter table public.engine_runs enable row level security;
alter table public.formula_candidates enable row level security;
alter table public.formula_lines enable row level security;
alter table public.audit_events enable row level security;

create policy ingredient_lots_read on public.ingredient_lots for select to authenticated using (
  exists (select 1 from public.tenant_memberships tm where tm.tenant_id = ingredient_lots.tenant_id and tm.user_id = auth.uid() and tm.is_active)
);
create policy ingredient_lots_write on public.ingredient_lots for all to authenticated using (
  exists (select 1 from public.tenant_memberships tm where tm.tenant_id = ingredient_lots.tenant_id and tm.user_id = auth.uid() and tm.is_active and tm.role in ('owner','nutritionist','lab_technician'))
) with check (
  exists (select 1 from public.tenant_memberships tm where tm.tenant_id = ingredient_lots.tenant_id and tm.user_id = auth.uid() and tm.is_active and tm.role in ('owner','nutritionist','lab_technician'))
);
create policy ingredient_analyses_read on public.ingredient_analyses for select to authenticated using (
  exists (select 1 from public.tenant_memberships tm where tm.tenant_id = ingredient_analyses.tenant_id and tm.user_id = auth.uid() and tm.is_active)
);
create policy ingredient_analyses_write on public.ingredient_analyses for all to authenticated using (
  exists (select 1 from public.tenant_memberships tm where tm.tenant_id = ingredient_analyses.tenant_id and tm.user_id = auth.uid() and tm.is_active and tm.role in ('owner','nutritionist','lab_technician'))
) with check (
  exists (select 1 from public.tenant_memberships tm where tm.tenant_id = ingredient_analyses.tenant_id and tm.user_id = auth.uid() and tm.is_active and tm.role in ('owner','nutritionist','lab_technician'))
);
create policy flocks_read on public.flocks for select to authenticated using (
  exists (select 1 from public.tenant_memberships tm where tm.tenant_id = flocks.tenant_id and tm.user_id = auth.uid() and tm.is_active)
);
create policy flocks_write on public.flocks for all to authenticated using (
  exists (select 1 from public.tenant_memberships tm where tm.tenant_id = flocks.tenant_id and tm.user_id = auth.uid() and tm.is_active and tm.role in ('owner','nutritionist','farm_manager'))
) with check (
  exists (select 1 from public.tenant_memberships tm where tm.tenant_id = flocks.tenant_id and tm.user_id = auth.uid() and tm.is_active and tm.role in ('owner','nutritionist','farm_manager'))
);
create policy flock_observations_read on public.flock_observations for select to authenticated using (
  exists (select 1 from public.tenant_memberships tm where tm.tenant_id = flock_observations.tenant_id and tm.user_id = auth.uid() and tm.is_active)
);
create policy flock_observations_write on public.flock_observations for all to authenticated using (
  exists (select 1 from public.tenant_memberships tm where tm.tenant_id = flock_observations.tenant_id and tm.user_id = auth.uid() and tm.is_active and tm.role in ('owner','nutritionist','farm_manager'))
) with check (
  exists (select 1 from public.tenant_memberships tm where tm.tenant_id = flock_observations.tenant_id and tm.user_id = auth.uid() and tm.is_active and tm.role in ('owner','nutritionist','farm_manager'))
);
create policy feed_mill_constraints_read on public.feed_mill_constraints for select to authenticated using (
  exists (select 1 from public.tenant_memberships tm where tm.tenant_id = feed_mill_constraints.tenant_id and tm.user_id = auth.uid() and tm.is_active)
);
create policy feed_mill_constraints_write on public.feed_mill_constraints for all to authenticated using (
  exists (select 1 from public.tenant_memberships tm where tm.tenant_id = feed_mill_constraints.tenant_id and tm.user_id = auth.uid() and tm.is_active and tm.role in ('owner','nutritionist','farm_manager'))
) with check (
  exists (select 1 from public.tenant_memberships tm where tm.tenant_id = feed_mill_constraints.tenant_id and tm.user_id = auth.uid() and tm.is_active and tm.role in ('owner','nutritionist','farm_manager'))
);
create policy engine_runs_read on public.engine_runs for select to authenticated using (
  exists (select 1 from public.tenant_memberships tm where tm.tenant_id = engine_runs.tenant_id and tm.user_id = auth.uid() and tm.is_active)
);
create policy formula_candidates_read on public.formula_candidates for select to authenticated using (
  exists (select 1 from public.tenant_memberships tm where tm.tenant_id = formula_candidates.tenant_id and tm.user_id = auth.uid() and tm.is_active)
);
create policy formula_lines_read on public.formula_lines for select to authenticated using (
  exists (select 1 from public.tenant_memberships tm where tm.tenant_id = formula_lines.tenant_id and tm.user_id = auth.uid() and tm.is_active)
);
create policy audit_events_read on public.audit_events for select to authenticated using (
  exists (select 1 from public.tenant_memberships tm where tm.tenant_id = audit_events.tenant_id and tm.user_id = auth.uid() and tm.is_active)
);

-- Intentionally absent: client write policies for engine_runs, formula_lines and audit_events.
-- Backend service_role writes these immutable records. Approval should be a server-side
-- transaction that verifies independent validation, inserts an audit_event, and changes
-- formula_candidates.status with an authenticated approver identity.
