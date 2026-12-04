-- Adineh v0.5 schema blueprint; NOT a production migration.
create table if not exists public.source_documents (
  id uuid primary key default gen_random_uuid(),
  source_code text not null unique, title text not null, publisher text,
  doi_or_url text, source_type text not null, created_at timestamptz not null default now()
);
create table if not exists public.source_versions (
  id uuid primary key default gen_random_uuid(),
  source_id uuid not null references public.source_documents(id),
  version_label text not null, publication_date date, access_date date,
  page_table_ref text, evidence_tier text not null, confidence_class text,
  checksum text, unique(source_id, version_label)
);
create table if not exists public.nutrient_definitions (
  id uuid primary key default gen_random_uuid(), nutrient_code text not null unique,
  nutrient_name text not null, canonical_unit text not null, basis_type text not null,
  chemical_form text, digestibility_system text, energy_system text
);
create table if not exists public.strain_profiles (
  id uuid primary key default gen_random_uuid(), strain_code text not null,
  commercial_line text not null, species text not null default 'broiler',
  is_proxy boolean not null default false,
  proxy_source_profile_id uuid references public.strain_profiles(id),
  unique(strain_code, commercial_line)
);
create table if not exists public.strain_profile_versions (
  id uuid primary key default gen_random_uuid(), profile_id uuid not null references public.strain_profiles(id),
  version_label text not null, sex_basis text not null, age_min_day numeric, age_max_day numeric,
  bw_min_g numeric, bw_max_g numeric, source_version_id uuid references public.source_versions(id),
  confidence_class text, active boolean not null default false
);
create table if not exists public.requirement_policies (
  id uuid primary key default gen_random_uuid(), policy_code text not null unique,
  policy_name text not null, policy_type text not null, energy_system text not null,
  nutrient_basis text not null, margin_policy jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);
create table if not exists public.requirement_values (
  id uuid primary key default gen_random_uuid(),
  profile_version_id uuid not null references public.strain_profile_versions(id),
  policy_id uuid not null references public.requirement_policies(id),
  nutrient_id uuid not null references public.nutrient_definitions(id),
  value_min numeric, value_target numeric, value_max numeric, unit text not null, basis text not null,
  bw_min_g numeric, bw_max_g numeric, age_min_day numeric, age_max_day numeric,
  source_version_id uuid references public.source_versions(id), confidence_class text,
  status text not null default 'candidate'
);
create table if not exists public.ingredient_catalog (
  id uuid primary key default gen_random_uuid(), ingredient_code text not null unique,
  ingredient_name text not null, ingredient_group text,
  default_dm_fraction numeric check (default_dm_fraction > 0 and default_dm_fraction <= 1)
);
create table if not exists public.ingredient_lots (
  id uuid primary key default gen_random_uuid(), ingredient_id uuid not null references public.ingredient_catalog(id),
  lot_code text not null, supplier text, sample_date date, lab_name text, analytical_method text,
  coa_uri text, moisture_pct numeric, status text not null default 'candidate',
  unique(ingredient_id, lot_code)
);
create table if not exists public.ingredient_analyses (
  id uuid primary key default gen_random_uuid(), lot_id uuid not null references public.ingredient_lots(id),
  nutrient_id uuid not null references public.nutrient_definitions(id), value numeric not null,
  unit text not null, basis text not null, analytical_method text,
  uncertainty_sd numeric, source_version_id uuid references public.source_versions(id)
);
create table if not exists public.flocks (
  id uuid primary key default gen_random_uuid(), tenant_id uuid, farm_code text, house_code text,
  flock_code text not null, profile_version_id uuid references public.strain_profile_versions(id),
  placement_date date, sex_basis text, status text not null default 'active'
);
create table if not exists public.flock_observations (
  id uuid primary key default gen_random_uuid(), flock_id uuid not null references public.flocks(id),
  age_day numeric not null, live_count integer, mortality_count integer, avg_weight_g numeric,
  weight_sd_g numeric, feed_issued_kg numeric, feed_waste_kg numeric, feed_intake_kg numeric,
  house_temp_c numeric, relative_humidity_pct numeric, feed_lot_id uuid references public.ingredient_lots(id),
  observed_at timestamptz not null default now()
);
create table if not exists public.engine_runs (
  id uuid primary key default gen_random_uuid(), tenant_id uuid, engine_type text not null,
  status text not null, input_hash text not null, formula_version text not null,
  source_snapshot jsonb not null, request_payload jsonb not null, result_payload jsonb,
  created_at timestamptz not null default now(), completed_at timestamptz
);
create table if not exists public.audit_events (
  id uuid primary key default gen_random_uuid(), tenant_id uuid, actor_id uuid,
  event_type text not null, entity_type text not null, entity_id uuid,
  before_state jsonb, after_state jsonb, created_at timestamptz not null default now()
);
-- RLS, grants and operation-specific policies must be added in reviewed migrations.
