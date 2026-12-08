-- Adineh v1.0 foundational schema. Review tenant claim contract before deployment.
create extension if not exists pgcrypto;

create table if not exists public.organizations (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  created_at timestamptz not null default now()
);

create table if not exists public.source_documents (
  id uuid primary key default gen_random_uuid(),
  source_key text not null,
  title text not null,
  edition text,
  doi text,
  source_url text,
  publisher text,
  license_status text not null check (license_status in ('OPEN','NONCOMMERCIAL','PERMISSION_REQUIRED','USER_SUPPLIED','UNKNOWN')),
  sha256 text,
  effective_from date,
  effective_to date,
  status text not null check (status in ('DRAFT','APPROVED','SUPERSEDED','REJECTED')),
  created_at timestamptz not null default now(),
  unique(source_key, edition)
);

create table if not exists public.strain_products (
  id text primary key,
  species text not null default 'Gallus gallus domesticus',
  breeder text not null,
  product_variant text not null,
  feathering_type text,
  status text not null check (status in ('ACTIVE','RETIRED','UNVERIFIED')),
  created_at timestamptz not null default now()
);

create table if not exists public.nutrient_definitions (
  id text primary key,
  canonical_name text not null,
  unit text not null,
  basis text not null,
  system_id text,
  chemical_form text,
  notes text
);

create table if not exists public.scientific_values (
  id uuid primary key default gen_random_uuid(),
  source_document_id uuid not null references public.source_documents(id),
  nutrient_id text not null references public.nutrient_definitions(id),
  strain_product_id text references public.strain_products(id),
  sex_basis text not null,
  value numeric,
  unit text not null,
  basis text not null,
  age_min_day integer,
  age_max_day integer,
  bw_min_g numeric,
  bw_max_g numeric,
  energy_system text,
  aa_system text,
  phosphorus_system text,
  profile_class text not null,
  evidence_class text not null,
  source_locator text not null,
  proxy_for_strain_product_id text references public.strain_products(id),
  status text not null check (status in ('DRAFT','APPROVED','BLOCKED','SUPERSEDED')),
  check (value is null or value >= 0),
  check (age_min_day is null or age_max_day is null or age_min_day <= age_max_day),
  check (bw_min_g is null or bw_max_g is null or bw_min_g <= bw_max_g),
  check ((proxy_for_strain_product_id is null) or (strain_product_id is not null and proxy_for_strain_product_id <> strain_product_id))
);
create index if not exists scientific_values_lookup_idx on public.scientific_values
  (nutrient_id, strain_product_id, sex_basis, profile_class, status);

create table if not exists public.ingredient_catalog (
  id text primary key,
  name text not null,
  variant text not null,
  ingredient_class text not null,
  active boolean not null default true
);

create table if not exists public.ingredient_lots (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  ingredient_id text not null references public.ingredient_catalog(id),
  lot_code text not null,
  supplier text,
  origin_country text,
  origin_region text,
  processing_method text,
  production_date date,
  receipt_date date,
  status text not null check (status in ('PENDING','APPROVED','REJECTED','EXPIRED')),
  created_at timestamptz not null default now(),
  unique(organization_id, ingredient_id, lot_code)
);

create table if not exists public.ingredient_assays (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  ingredient_lot_id uuid not null references public.ingredient_lots(id),
  analyte_id text not null,
  value numeric not null check (value >= 0),
  unit text not null,
  basis text not null check (basis in ('AS_FED','DRY_MATTER','AS_RECEIVED')),
  method_id text not null,
  laboratory text not null,
  sample_date date not null,
  uncertainty_sd numeric check (uncertainty_sd is null or uncertainty_sd >= 0),
  lod numeric,
  loq numeric,
  status text not null check (status in ('PENDING_QC','APPROVED','REJECTED')),
  source_document_id uuid references public.source_documents(id),
  created_at timestamptz not null default now()
);
create index if not exists ingredient_assays_lot_analyte_idx on public.ingredient_assays(ingredient_lot_id, analyte_id, status);

create table if not exists public.safety_rules (
  id uuid primary key default gen_random_uuid(),
  jurisdiction text not null,
  rule_key text not null,
  analyte_id text not null,
  commodity_scope text not null,
  species_scope text not null,
  production_phase text,
  max_value numeric not null check (max_value >= 0),
  unit text not null,
  source_document_id uuid not null references public.source_documents(id),
  effective_from date not null,
  effective_to date,
  status text not null check (status in ('DRAFT','APPROVED','SUPERSEDED','REJECTED')),
  unique(jurisdiction, rule_key, analyte_id, commodity_scope, species_scope, effective_from)
);

create table if not exists public.flock_cycles (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  farm_code text not null,
  house_code text not null,
  flock_code text not null,
  cycle_code text not null,
  strain_product_id text references public.strain_products(id),
  sex_basis text not null,
  placement_date date not null,
  hatch_date date,
  initial_birds integer not null check (initial_birds > 0),
  created_at timestamptz not null default now(),
  unique(organization_id, farm_code, house_code, flock_code, cycle_code)
);

create table if not exists public.flock_daily_observations (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  flock_cycle_id uuid not null references public.flock_cycles(id),
  observed_at timestamptz not null,
  age_day integer not null check (age_day >= 0),
  birds_open integer not null check (birds_open >= 0),
  placements integer not null default 0 check (placements >= 0),
  mortality integer not null default 0 check (mortality >= 0),
  culls integer not null default 0 check (culls >= 0),
  transfers_in integer not null default 0 check (transfers_in >= 0),
  transfers_out integer not null default 0 check (transfers_out >= 0),
  birds_close integer not null check (birds_close >= 0),
  feed_delivered_kg numeric check (feed_delivered_kg is null or feed_delivered_kg >= 0),
  feed_returned_kg numeric check (feed_returned_kg is null or feed_returned_kg >= 0),
  feed_residual_kg numeric check (feed_residual_kg is null or feed_residual_kg >= 0),
  measured_waste_kg numeric check (measured_waste_kg is null or measured_waste_kg >= 0),
  source_record jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);
create index if not exists flock_daily_obs_cycle_day_idx on public.flock_daily_observations(flock_cycle_id, age_day);

create table if not exists public.formulation_runs (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  source_snapshot jsonb not null,
  requirement_profile_snapshot jsonb not null,
  ingredient_matrix_snapshot jsonb not null,
  solver_name text not null,
  solver_version text not null,
  model_hash text not null,
  status text not null check (status in ('OPTIMAL','INFEASIBLE','ERROR','VALIDATION_FAILED','APPROVED','BLOCKED')),
  objective_value numeric,
  diagnostics jsonb not null default '{}'::jsonb,
  independent_validation jsonb,
  created_at timestamptz not null default now()
);

-- All tenant-owned tables are isolated by a signed JWT tenant_id claim.
-- Before deployment, ensure the auth token issuance path sets tenant_id only after membership authorization.
do $$ declare t text; begin
  foreach t in array array['ingredient_lots','ingredient_assays','flock_cycles','flock_daily_observations','formulation_runs'] loop
    execute format('alter table public.%I enable row level security', t);
    execute format('create policy %I on public.%I using (organization_id = (auth.jwt() ->> ''tenant_id'')::uuid) with check (organization_id = (auth.jwt() ->> ''tenant_id'')::uuid)', 'tenant_isolation_' || t, t);
  end loop;
end $$;

alter table public.source_documents enable row level security;
alter table public.strain_products enable row level security;
alter table public.nutrient_definitions enable row level security;
alter table public.scientific_values enable row level security;
alter table public.ingredient_catalog enable row level security;
alter table public.safety_rules enable row level security;
-- Shared scientific reference tables are read-only to authenticated clients; writes must use privileged reviewed service roles.
create policy scientific_reference_read on public.source_documents for select to authenticated using (true);
create policy strain_product_read on public.strain_products for select to authenticated using (true);
create policy nutrient_definition_read on public.nutrient_definitions for select to authenticated using (true);
create policy scientific_values_read on public.scientific_values for select to authenticated using (true);
create policy ingredient_catalog_read on public.ingredient_catalog for select to authenticated using (true);
create policy safety_rules_read on public.safety_rules for select to authenticated using (true);
