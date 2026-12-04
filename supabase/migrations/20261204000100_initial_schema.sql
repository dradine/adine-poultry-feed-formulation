-- Adineh MVP schema v0.9.0
-- Apply only to a Supabase STAGING project after backup and review.
-- Client writes are deliberately narrow. Engine runs/candidates/audit writes are backend-only.
-- All tenant-owned child references use composite (tenant_id, id) foreign keys.

create table if not exists public.tenants (
  tenant_id uuid primary key default gen_random_uuid(),
  tenant_name text not null,
  created_at timestamptz not null default now()
);

create table if not exists public.tenant_memberships (
  tenant_membership_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references public.tenants(tenant_id) on delete restrict,
  user_id uuid not null references auth.users(id) on delete restrict,
  role text not null check (role in ('owner','nutritionist','lab_technician','farm_manager','viewer')),
  is_active boolean not null default true,
  created_at timestamptz not null default now(),
  unique (tenant_id, user_id),
  unique (tenant_id, tenant_membership_id)
);

create schema if not exists private;
revoke all on schema private from public;
grant usage on schema private to authenticated;

create or replace function private.adineh_is_tenant_member(p_tenant_id uuid)
returns boolean
language sql stable security definer
set search_path = pg_catalog
as $$
  select auth.uid() is not null and exists (
    select 1 from public.tenant_memberships tm
    where tm.tenant_id = p_tenant_id
      and tm.user_id = auth.uid()
      and tm.is_active = true
  );
$$;

create or replace function private.adineh_has_tenant_role(p_tenant_id uuid, p_roles text[])
returns boolean
language sql stable security definer
set search_path = pg_catalog
as $$
  select auth.uid() is not null and exists (
    select 1 from public.tenant_memberships tm
    where tm.tenant_id = p_tenant_id
      and tm.user_id = auth.uid()
      and tm.is_active = true
      and tm.role = any(p_roles)
  );
$$;

revoke all on function private.adineh_is_tenant_member(uuid) from public;
revoke all on function private.adineh_has_tenant_role(uuid,text[]) from public;
grant execute on function private.adineh_is_tenant_member(uuid) to authenticated;
grant execute on function private.adineh_has_tenant_role(uuid,text[]) to authenticated;

create table if not exists public.source_documents (
  source_document_id uuid primary key default gen_random_uuid(),
  source_id text not null unique,
  title text not null,
  publisher text,
  publication_year integer,
  canonical_url text,
  license_status text not null default 'unknown'
    check (license_status in ('unknown','research_only','non_commercial','commercial_permitted','public_domain')),
  created_at timestamptz not null default now()
);

create table if not exists public.source_versions (
  source_version_id uuid primary key default gen_random_uuid(),
  source_document_id uuid not null references public.source_documents(source_document_id) on delete restrict,
  version_label text not null,
  retrieved_at timestamptz,
  sha256 text not null check (sha256 ~ '^[0-9a-fA-F]{64}$'),
  locator text,
  approval_status text not null default 'draft'
    check (approval_status in ('draft','reviewed','approved','superseded','blocked')),
  unique (source_document_id, version_label, sha256),
  unique (source_version_id, sha256)
);

create table if not exists public.nutrient_definitions (
  nutrient_id text primary key,
  canonical_name text not null,
  unit_dimension text not null,
  description text,
  is_active boolean not null default true
);

create table if not exists public.strain_profiles (
  strain_profile_id text primary key,
  canonical_name text not null,
  manufacturer text,
  variant_code text not null,
  is_proxy boolean not null default false,
  proxy_source_profile_id text references public.strain_profiles(strain_profile_id) on delete restrict,
  check ((is_proxy and proxy_source_profile_id is not null) or (not is_proxy and proxy_source_profile_id is null))
);

create table if not exists public.strain_profile_versions (
  profile_version_id uuid primary key default gen_random_uuid(),
  strain_profile_id text not null references public.strain_profiles(strain_profile_id) on delete restrict,
  source_version_id uuid references public.source_versions(source_version_id) on delete restrict,
  version_label text not null,
  sex_basis text not null check (sex_basis in ('male','female','as_hatched','mixed','unknown')),
  start_day integer check (start_day is null or start_day >= 0),
  end_day integer check (end_day is null or end_day >= 0),
  approval_status text not null default 'draft'
    check (approval_status in ('draft','reviewed','approved','superseded','blocked')),
  payload jsonb not null default '{}'::jsonb,
  unique (strain_profile_id, version_label),
  unique (profile_version_id, strain_profile_id),
  check (start_day is null or end_day is null or start_day <= end_day)
);

create table if not exists public.requirement_profiles (
  requirement_profile_id uuid primary key default gen_random_uuid(),
  profile_version_id uuid not null references public.strain_profile_versions(profile_version_id) on delete restrict,
  source_version_id uuid not null references public.source_versions(source_version_id) on delete restrict,
  evidence_class text not null check (evidence_class in
    ('NASEM_minimum','breeder_recommendation','factorial_candidate','farm_target')),
  policy_label text not null,
  approval_status text not null default 'draft'
    check (approval_status in ('draft','reviewed','approved','blocked','superseded')),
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
  digestibility_system text check (digestibility_system in
    ('total','AID','SID','available','digestible','not_applicable')),
  energy_system text check (energy_system in ('ME','AME','AMEn','NE')),
  source_locator text not null,
  check (lower_value is null or target_value is null or lower_value <= target_value),
  check (target_value is null or upper_value is null or target_value <= upper_value),
  check (lower_value is null or upper_value is null or lower_value <= upper_value),
  check (age_day_min is null or age_day_max is null or age_day_min <= age_day_max),
  check (bw_g_min is null or bw_g_max is null or bw_g_min <= bw_g_max)
);

create table if not exists public.ingredient_catalog (
  ingredient_id text primary key,
  canonical_name text not null,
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
  sample_id text,
  dry_matter_fraction numeric check (dry_matter_fraction is null or dry_matter_fraction between 0.000001 and 1),
  coa_document_ref text,
  status text not null default 'unverified'
    check (status in ('unverified','provisional','verified','rejected','expired')),
  record_version integer not null default 1 check (record_version > 0),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  deleted_at timestamptz,
  unique (tenant_id, ingredient_id, lot_code),
  unique (tenant_id, lot_id)
);

create table if not exists public.ingredient_analyses (
  analysis_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null,
  lot_id uuid not null,
  nutrient_id text not null references public.nutrient_definitions(nutrient_id) on delete restrict,
  value numeric check (value is null or value >= 0),
  unit text not null,
  basis text not null check (basis in ('as_fed','dry_matter')),
  digestibility_system text not null check (digestibility_system in
    ('total','AID','SID','available','digestible','not_applicable')),
  energy_system text check (energy_system in ('ME','AME','AMEn','NE')),
  method text not null,
  lab_name text,
  uncertainty numeric check (uncertainty is null or uncertainty >= 0),
  sample_date date,
  source_version_id uuid references public.source_versions(source_version_id) on delete restrict,
  created_at timestamptz not null default now(),
  foreign key (tenant_id, lot_id) references public.ingredient_lots(tenant_id, lot_id) on delete restrict
);

create table if not exists public.model_registry (
  model_id text primary key,
  model_name text not null,
  model_class text not null,
  approval_status text not null default 'draft'
    check (approval_status in ('draft','research_candidate','approved','blocked','retired')),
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
  approval_status text not null default 'draft'
    check (approval_status in ('draft','reviewed','approved','blocked','superseded'))
);

create table if not exists public.engine_versions (
  engine_version_id uuid primary key default gen_random_uuid(),
  engine_id text not null,
  semantic_version text not null,
  code_commit text,
  approval_status text not null default 'draft'
    check (approval_status in ('draft','test_passed','approved','blocked','retired')),
  test_report_hash text,
  created_at timestamptz not null default now(),
  unique (engine_id, semantic_version)
);

create table if not exists public.flocks (
  flock_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references public.tenants(tenant_id) on delete restrict,
  profile_version_id uuid not null references public.strain_profile_versions(profile_version_id) on delete restrict,
  flock_name text not null,
  placement_date date,
  sex_basis text not null check (sex_basis in ('male','female','as_hatched','mixed','unknown')),
  target_market_weight_g numeric check (target_market_weight_g is null or target_market_weight_g > 0),
  status text not null default 'active' check (status in ('active','closed','archived')),
  record_version integer not null default 1 check (record_version > 0),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  deleted_at timestamptz,
  unique (tenant_id, flock_id)
);

create table if not exists public.flock_observations (
  observation_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null,
  flock_id uuid not null,
  observation_date date not null,
  age_day integer not null check (age_day >= 0),
  metric_id text not null,
  value numeric,
  unit text not null,
  measurement_method text,
  sample_size integer check (sample_size is null or sample_size > 0),
  source_note text,
  created_at timestamptz not null default now(),
  foreign key (tenant_id, flock_id) references public.flocks(tenant_id, flock_id) on delete restrict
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
  status text not null default 'unverified' check (status in ('unverified','verified','inactive')),
  record_version integer not null default 1 check (record_version > 0),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  deleted_at timestamptz,
  unique (tenant_id, mill_constraint_id)
);

create table if not exists public.engine_runs (
  engine_run_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references public.tenants(tenant_id) on delete restrict,
  engine_version_id uuid not null references public.engine_versions(engine_version_id) on delete restrict,
  source_snapshot_hash text not null check (source_snapshot_hash ~ '^[0-9a-fA-F]{64}$'),
  input_snapshot jsonb not null,
  output_snapshot jsonb,
  status text not null check (status in ('queued','running','completed','failed','blocked')),
  result_class text not null check (result_class in ('analysis','candidate_only')),
  created_at timestamptz not null default now(),
  completed_at timestamptz,
  unique (tenant_id, engine_run_id)
);

create table if not exists public.formula_candidates (
  formula_candidate_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null,
  engine_run_id uuid not null,
  formula_name text not null,
  status text not null default 'candidate' check (status in ('candidate','approved','rejected','archived')),
  approved_by uuid references auth.users(id) on delete restrict,
  approved_at timestamptz,
  record_version integer not null default 1 check (record_version > 0),
  updated_at timestamptz not null default now(),
  deleted_at timestamptz,
  cost_currency text,
  cost_per_kg_as_fed numeric check (cost_per_kg_as_fed is null or cost_per_kg_as_fed >= 0),
  created_at timestamptz not null default now(),
  unique (tenant_id, formula_candidate_id),
  foreign key (tenant_id, engine_run_id) references public.engine_runs(tenant_id, engine_run_id) on delete restrict,
  check (status <> 'approved' or (approved_by is not null and approved_at is not null))
);

create table if not exists public.formula_lines (
  formula_line_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null,
  formula_candidate_id uuid not null,
  ingredient_id text not null references public.ingredient_catalog(ingredient_id) on delete restrict,
  lot_id uuid,
  inclusion_fraction numeric not null check (inclusion_fraction between 0 and 1),
  created_at timestamptz not null default now(),
  foreign key (tenant_id, formula_candidate_id)
    references public.formula_candidates(tenant_id, formula_candidate_id) on delete restrict,
  foreign key (tenant_id, lot_id)
    references public.ingredient_lots(tenant_id, lot_id) on delete restrict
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

create table if not exists public.sync_operations (
  sync_operation_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references public.tenants(tenant_id) on delete restrict,
  operation_id uuid not null,
  actor_user_id uuid not null references auth.users(id) on delete restrict,
  device_id text,
  entity_type text not null check (entity_type in ('ingredient_lot','flock','feed_mill_constraint')),
  entity_id uuid not null,
  action text not null check (action in ('upsert','delete')),
  base_version integer not null check (base_version >= 0),
  payload jsonb not null,
  status text not null default 'received'
    check (status in ('received','applied','conflict','rejected')),
  response_payload jsonb,
  created_at timestamptz not null default now(),
  processed_at timestamptz,
  unique (tenant_id, operation_id),
  unique (tenant_id, sync_operation_id)
);

create index if not exists tenant_memberships_user_active_idx
  on public.tenant_memberships(user_id, is_active);
create index if not exists sync_operations_tenant_created_idx
  on public.sync_operations(tenant_id, created_at desc);

create or replace function public.create_tenant_for_current_user(p_tenant_name text)
returns uuid
language plpgsql
security definer
set search_path = pg_catalog
as $$
declare
  v_tenant_id uuid;
begin
  if auth.uid() is null then
    raise exception 'Authentication required' using errcode = '28000';
  end if;
  if p_tenant_name is null or length(btrim(p_tenant_name)) < 2 or length(btrim(p_tenant_name)) > 120 then
    raise exception 'Workspace name must contain 2 to 120 characters' using errcode = '22023';
  end if;
  insert into public.tenants (tenant_name)
  values (btrim(p_tenant_name))
  returning tenant_id into v_tenant_id;
  insert into public.tenant_memberships (tenant_id, user_id, role)
  values (v_tenant_id, auth.uid(), 'owner');
  return v_tenant_id;
end;
$$;
revoke all on function public.create_tenant_for_current_user(text) from public;
grant execute on function public.create_tenant_for_current_user(text) to authenticated;

create or replace function private.touch_record_version()
returns trigger
language plpgsql
set search_path = pg_catalog
as $$
begin
  new.updated_at := pg_catalog.now();
  new.record_version := old.record_version + 1;
  return new;
end;
$$;
revoke all on function private.touch_record_version() from public;

create trigger ingredient_lots_touch_version
before update on public.ingredient_lots
for each row execute function private.touch_record_version();
create trigger flocks_touch_version
before update on public.flocks
for each row execute function private.touch_record_version();
create trigger feed_mill_constraints_touch_version
before update on public.feed_mill_constraints
for each row execute function private.touch_record_version();
create trigger formula_candidates_touch_version
before update on public.formula_candidates
for each row execute function private.touch_record_version();

-- Enable RLS on all tenant and reference tables.
alter table public.tenants enable row level security;
alter table public.tenant_memberships enable row level security;
alter table public.source_documents enable row level security;
alter table public.source_versions enable row level security;
alter table public.nutrient_definitions enable row level security;
alter table public.strain_profiles enable row level security;
alter table public.strain_profile_versions enable row level security;
alter table public.requirement_profiles enable row level security;
alter table public.requirement_values enable row level security;
alter table public.ingredient_catalog enable row level security;
alter table public.ingredient_lots enable row level security;
alter table public.ingredient_analyses enable row level security;
alter table public.model_registry enable row level security;
alter table public.model_parameters enable row level security;
alter table public.engine_versions enable row level security;
alter table public.flocks enable row level security;
alter table public.flock_observations enable row level security;
alter table public.feed_mill_constraints enable row level security;
alter table public.engine_runs enable row level security;
alter table public.formula_candidates enable row level security;
alter table public.formula_lines enable row level security;
alter table public.audit_events enable row level security;
alter table public.sync_operations enable row level security;

-- Read-only public reference snapshots. Only backend/service_role can modify these tables.
create policy source_documents_read on public.source_documents for select to authenticated using (true);
create policy source_versions_read on public.source_versions for select to authenticated
  using (approval_status in ('reviewed','approved','superseded'));
create policy nutrient_definitions_read on public.nutrient_definitions for select to authenticated using (is_active);
create policy strain_profiles_read on public.strain_profiles for select to authenticated using (true);
create policy strain_profile_versions_read on public.strain_profile_versions for select to authenticated
  using (approval_status in ('reviewed','approved'));
create policy requirement_profiles_read on public.requirement_profiles for select to authenticated
  using (approval_status = 'approved');
create policy requirement_values_read on public.requirement_values for select to authenticated
  using (exists (
    select 1 from public.requirement_profiles rp
    where rp.requirement_profile_id = requirement_values.requirement_profile_id
      and rp.approval_status = 'approved'
  ));
create policy ingredient_catalog_read on public.ingredient_catalog for select to authenticated using (is_active);
create policy model_registry_read on public.model_registry for select to authenticated
  using (approval_status in ('research_candidate','approved'));
create policy model_parameters_read on public.model_parameters for select to authenticated
  using (approval_status = 'approved');
create policy engine_versions_read on public.engine_versions for select to authenticated
  using (approval_status in ('test_passed','approved'));

create policy tenants_read_member on public.tenants for select to authenticated
  using (private.adineh_is_tenant_member(tenant_id));
create policy memberships_read_self on public.tenant_memberships for select to authenticated
  using (user_id = auth.uid());

-- Tenant data: membership required for read; role-specific client writes for data capture only.
create policy ingredient_lots_read on public.ingredient_lots for select to authenticated
  using (private.adineh_is_tenant_member(tenant_id));
create policy ingredient_lots_insert on public.ingredient_lots for insert to authenticated
  with check (private.adineh_has_tenant_role(tenant_id, array['owner','nutritionist','lab_technician']));
create policy ingredient_lots_update on public.ingredient_lots for update to authenticated
  using (private.adineh_has_tenant_role(tenant_id, array['owner','nutritionist','lab_technician']))
  with check (private.adineh_has_tenant_role(tenant_id, array['owner','nutritionist','lab_technician']));

create policy ingredient_analyses_read on public.ingredient_analyses for select to authenticated
  using (private.adineh_is_tenant_member(tenant_id));
create policy ingredient_analyses_insert on public.ingredient_analyses for insert to authenticated
  with check (private.adineh_has_tenant_role(tenant_id, array['owner','nutritionist','lab_technician']));

create policy flocks_read on public.flocks for select to authenticated
  using (private.adineh_is_tenant_member(tenant_id));
create policy flocks_insert on public.flocks for insert to authenticated
  with check (private.adineh_has_tenant_role(tenant_id, array['owner','nutritionist','farm_manager']));
create policy flocks_update on public.flocks for update to authenticated
  using (private.adineh_has_tenant_role(tenant_id, array['owner','nutritionist','farm_manager']))
  with check (private.adineh_has_tenant_role(tenant_id, array['owner','nutritionist','farm_manager']));

create policy flock_observations_read on public.flock_observations for select to authenticated
  using (private.adineh_is_tenant_member(tenant_id));
create policy flock_observations_insert on public.flock_observations for insert to authenticated
  with check (private.adineh_has_tenant_role(tenant_id, array['owner','nutritionist','farm_manager']));

create policy feed_mill_constraints_read on public.feed_mill_constraints for select to authenticated
  using (private.adineh_is_tenant_member(tenant_id));
create policy feed_mill_constraints_insert on public.feed_mill_constraints for insert to authenticated
  with check (private.adineh_has_tenant_role(tenant_id, array['owner','nutritionist','farm_manager']));
create policy feed_mill_constraints_update on public.feed_mill_constraints for update to authenticated
  using (private.adineh_has_tenant_role(tenant_id, array['owner','nutritionist','farm_manager']))
  with check (private.adineh_has_tenant_role(tenant_id, array['owner','nutritionist','farm_manager']));

-- Engine results and approvals are backend-only. Authenticated users get read access only.
create policy engine_runs_read on public.engine_runs for select to authenticated
  using (private.adineh_is_tenant_member(tenant_id));
create policy formula_candidates_read on public.formula_candidates for select to authenticated
  using (private.adineh_is_tenant_member(tenant_id));
create policy formula_lines_read on public.formula_lines for select to authenticated
  using (private.adineh_is_tenant_member(tenant_id));
create policy audit_events_read on public.audit_events for select to authenticated
  using (private.adineh_is_tenant_member(tenant_id));
create policy sync_operations_read on public.sync_operations for select to authenticated
  using (private.adineh_is_tenant_member(tenant_id));

-- No authenticated INSERT/UPDATE/DELETE policies on:
-- tenants, tenant_memberships, reference tables, model parameters, engine_runs,
-- formula_candidates, formula_lines, audit_events. Backend service_role only.

-- Exact profile identities only; numeric requirement payloads are intentionally NOT seeded.
insert into public.strain_profiles
  (strain_profile_id, canonical_name, manufacturer, variant_code, is_proxy, proxy_source_profile_id)
values
  ('ROSS_308', 'Ross 308', 'Aviagen', '308', false, null),
  ('ROSS_308_AP', 'Ross 308 AP', 'Aviagen', '308_AP', false, null),
  ('COBB500', 'Cobb500', 'Cobb-Vantress', '500', false, null),
  ('HUBBARD_EFFICIENCY_PLUS', 'Hubbard Efficiency Plus', 'Hubbard', 'Efficiency_Plus', false, null),
  ('ARBOR_ACRES_PLUS', 'Arbor Acres Plus', 'Aviagen', 'Plus', false, null),
  ('ARBOR_ACRES_PLUS_S', 'Arbor Acres Plus S', 'Aviagen', 'Plus_S', false, null)
on conflict (strain_profile_id) do nothing;

insert into public.strain_profiles
  (strain_profile_id, canonical_name, manufacturer, variant_code, is_proxy, proxy_source_profile_id)
values
  ('ARIAN', 'Arian', 'Arian', 'Arian_Proxy_Ross308', true, 'ROSS_308')
on conflict (strain_profile_id) do nothing;

-- Explicit grants: RLS policies still decide which rows are visible/writable.
grant usage on schema public to authenticated, service_role;
revoke all on all tables in schema public from anon;
grant select on public.source_documents, public.source_versions, public.nutrient_definitions,
  public.strain_profiles, public.strain_profile_versions, public.requirement_profiles,
  public.requirement_values, public.ingredient_catalog, public.model_registry,
  public.model_parameters, public.engine_versions to authenticated;
grant select on public.tenants, public.tenant_memberships, public.ingredient_lots,
  public.ingredient_analyses, public.flocks, public.flock_observations,
  public.feed_mill_constraints, public.engine_runs, public.formula_candidates,
  public.formula_lines, public.audit_events, public.sync_operations to authenticated;
grant insert, update on public.ingredient_lots, public.flocks,
  public.feed_mill_constraints to authenticated;
grant insert on public.ingredient_analyses, public.flock_observations to authenticated;
grant all privileges on all tables in schema public to service_role;

