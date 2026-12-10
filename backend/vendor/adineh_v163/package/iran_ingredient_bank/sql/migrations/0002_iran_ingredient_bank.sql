-- Adineh v1.2 additive migration: Iranian ingredient research bank.
-- Apply after core_engine/supabase/migrations/0001_scientific_registry.sql.
-- Review against the target Supabase schema before production deployment.
begin;

-- Extend the canonical ingredient catalog without changing existing records.
alter table public.ingredient_catalog
  add column if not exists name_fa text,
  add column if not exists name_en text,
  add column if not exists development_priority text,
  add column if not exists evidence_status text,
  add column if not exists default_solver_eligible boolean not null default false,
  add column if not exists default_min_inclusion_pct numeric,
  add column if not exists default_max_inclusion_pct numeric,
  add column if not exists inclusion_bound_status text;

alter table public.ingredient_catalog
  drop constraint if exists ingredient_catalog_solver_must_be_false;
alter table public.ingredient_catalog
  add constraint ingredient_catalog_solver_must_be_false
  check (default_solver_eligible = false);

-- Versioned ingredient grades, processing classes and study-specific samples.
create table if not exists public.ingredient_variants (
  variant_id text primary key,
  ingredient_id text not null references public.ingredient_catalog(id),
  name_fa text not null,
  name_en text not null,
  processing_class text not null,
  variant_definition text,
  solver_eligible_default boolean not null default false check (solver_eligible_default = false)
);

-- Research-source registry is distinct from legal rules and operational COAs.
create table if not exists public.ingredient_research_sources (
  source_id text primary key,
  title text not null,
  publication_year text,
  source_type text,
  url_or_doi text,
  scope_used text,
  limitations_and_use_rule text,
  solver_eligible boolean not null default false check (solver_eligible = false),
  accessed_date date
);

create table if not exists public.ingredient_observations (
  observation_id text primary key,
  source_id text not null references public.ingredient_research_sources(source_id),
  ingredient_id text not null references public.ingredient_catalog(id),
  variant_id text not null references public.ingredient_variants(variant_id),
  analyte text not null,
  value numeric not null,
  unit text not null,
  basis text not null,
  energy_system text,
  digestibility_system text,
  geography text,
  sample_n text,
  replicate_n text,
  sd numeric,
  min numeric,
  max numeric,
  population text,
  age_sex text,
  method text,
  source_locator text,
  evidence_class text,
  solver_eligible boolean not null default false check (solver_eligible = false),
  notes text,
  check (min is null or max is null or min <= max)
);
create index if not exists ingredient_observations_lookup_idx
  on public.ingredient_observations(ingredient_id, variant_id, analyte, source_id);

create table if not exists public.ingredient_qc_analyte_definitions (
  ingredient_group text not null,
  analyte text not null,
  rationale text,
  method_hint text,
  priority text,
  numeric_limit numeric,
  limit_status text,
  primary key (ingredient_group, analyte)
);

-- Study data are immutable benchmark/reference data and cannot be Solver constraints.
create table if not exists public.ingredient_study_diet_formulations (
  study_diet_row_id bigint generated always as identity primary key,
  source_id text not null references public.ingredient_research_sources(source_id),
  phase text not null,
  diet_arm text not null,
  ingredient_id text not null references public.ingredient_catalog(id),
  ingredient_name_as_paper text,
  inclusion_pct numeric not null,
  basis text not null,
  evidence_type text,
  solver_eligible boolean not null default false check (solver_eligible = false),
  notes text
);

create table if not exists public.ingredient_study_diet_nutrients (
  study_nutrient_id bigint generated always as identity primary key,
  source_id text not null references public.ingredient_research_sources(source_id),
  phase text not null,
  diet_arm text not null,
  measurement_type text not null,
  nutrient text not null,
  value numeric not null,
  unit text not null,
  basis text not null,
  energy_system text,
  digestibility_system text,
  solver_eligible boolean not null default false check (solver_eligible = false),
  source_locator text,
  notes text
);

create table if not exists public.ingredient_study_diet_validation (
  source_id text not null references public.ingredient_research_sources(source_id),
  phase text not null,
  diet_arm text not null,
  sum_inclusion_pct numeric not null,
  target_pct numeric not null,
  difference_pct_points numeric not null,
  status text not null,
  note text,
  primary key (source_id, phase, diet_arm)
);

create table if not exists public.ingredient_study_premix_specs (
  study_premix_id bigint generated always as identity primary key,
  source_id text not null references public.ingredient_research_sources(source_id),
  premix_type text not null,
  basis text not null,
  component text not null,
  value numeric not null,
  unit text not null
);

create table if not exists public.ingredient_study_qc_evidence (
  study_qc_id bigint generated always as identity primary key,
  source_id text not null references public.ingredient_research_sources(source_id),
  matrix text not null,
  analyte_or_endpoint text not null,
  sample_n integer,
  positive_or_isolate_frequency_pct numeric,
  range_or_result text,
  unit text,
  method text,
  geography text,
  notes_and_limitations text
);

create table if not exists public.ingredient_study_design_context (
  study_design_id bigint generated always as identity primary key,
  source_id text not null references public.ingredient_research_sources(source_id),
  field text not null,
  value text,
  notes text
);

create table if not exists public.ingredient_study_sample_registry (
  study_sample_id bigint generated always as identity primary key,
  source_id text not null references public.ingredient_research_sources(source_id),
  ingredient_id_or_group text not null,
  sample_description text,
  sample_or_replicate_count text,
  population text,
  measurements text,
  limitation text
);

create table if not exists public.ingredient_study_source_issues (
  source_issue_id bigint generated always as identity primary key,
  source_id text not null references public.ingredient_research_sources(source_id),
  issue text not null,
  figure_value text,
  detailed_table_value text,
  implementation_choice text,
  reason text
);

create table if not exists public.ingredient_study_energy_quarantine (
  unresolved_energy_id bigint generated always as identity primary key,
  source_id text not null references public.ingredient_research_sources(source_id),
  ingredient_id text not null references public.ingredient_catalog(id),
  table_name text not null,
  age_or_bioassay text not null,
  energy_system text not null,
  value numeric not null,
  unit_as_printed text,
  method_text_unit text,
  unit_status text not null,
  solver_eligible boolean not null default false check (solver_eligible = false),
  notes text
);

-- Link a physical lot to a specific grade/processing variant.
alter table public.ingredient_lots
  add column if not exists variant_id text references public.ingredient_variants(variant_id);

-- Keep the energy/digestibility systems and approval provenance on lot assay records.
alter table public.ingredient_assays
  add column if not exists energy_system text,
  add column if not exists digestibility_system text,
  add column if not exists source_locator text,
  add column if not exists coa_document_ref text,
  add column if not exists reviewer text,
  add column if not exists approved_at timestamptz;

-- Research/reference tables are read-only to authenticated clients.
do $$
declare t text;
begin
  foreach t in array array[
    'ingredient_variants',
    'ingredient_research_sources',
    'ingredient_observations',
    'ingredient_qc_analyte_definitions',
    'ingredient_study_diet_formulations',
    'ingredient_study_diet_nutrients',
    'ingredient_study_diet_validation',
    'ingredient_study_premix_specs',
    'ingredient_study_qc_evidence',
    'ingredient_study_design_context',
    'ingredient_study_sample_registry',
    'ingredient_study_source_issues',
    'ingredient_study_energy_quarantine'
  ] loop
    execute format('alter table public.%I enable row level security', t);
    execute format('drop policy if exists %I on public.%I', 'read_' || t, t);
    execute format('create policy %I on public.%I for select to authenticated using (true)', 'read_' || t, t);
  end loop;
end $$;

commit;

-- Import order:
-- 1) ingredient_master.csv -> ingredient_catalog (id, name, variant='BASE', ingredient_class)
-- 2) ingredient_variants.csv -> ingredient_variants
-- 3) source_registry.csv -> ingredient_research_sources
-- 4) nutrient_observations.csv -> ingredient_observations
-- 5) QC definitions and study benchmark CSVs -> matching ingredient_* tables
-- 6) real lot COA records -> existing ingredient_lots / ingredient_assays
-- Do not load study/prior observations into ingredient_assays.
