
insert into public.nutrient_definitions(nutrient_id,canonical_name,unit_dimension,description,is_active) values
('DRY_MATTER','Dry matter','concentration','Reference proximate composition.',true),
('CRUDE_FIBRE','Crude fibre','concentration','Reference proximate composition.',true),
('ETHER_EXTRACT','Ether extract / crude fat','concentration','Reference proximate composition.',true),
('ASH','Ash','concentration','Reference proximate composition.',true),
('NDF','Neutral detergent fibre','concentration','Reference fibre fraction; method-dependent.',true),
('ADF','Acid detergent fibre','concentration','Reference fibre fraction; method-dependent.',true),
('LIGNIN','Lignin','concentration','Reference fibre fraction; method-dependent.',true),
('STARCH','Starch','concentration','Reference carbohydrate fraction.',true),
('PHOSPHORUS_TOTAL','Total phosphorus','concentration','Total P; not interchangeable with available or digestible phosphorus.',true),
('PHYTATE_PHOSPHORUS','Phytate phosphorus','concentration','Phytate-bound P.',true),
('POTASSIUM','Potassium','concentration','Mineral concentration.',true),
('GROSS_ENERGY','Gross energy','energy','Bomb-calorimetry energy; not AME/AMEn.',true),
('AA_ARG_TOTAL','Arginine, total','concentration','Total amino acid concentration; not digestible amino acid.',true),
('AA_HIS_TOTAL','Histidine, total','concentration','Total amino acid concentration; not digestible amino acid.',true),
('AA_ILE_TOTAL','Isoleucine, total','concentration','Total amino acid concentration; not digestible amino acid.',true),
('AA_LEU_TOTAL','Leucine, total','concentration','Total amino acid concentration; not digestible amino acid.',true),
('AA_LYS_TOTAL','Lysine, total','concentration','Total amino acid concentration; not digestible amino acid.',true),
('AA_MET_TOTAL','Methionine, total','concentration','Total amino acid concentration; not digestible amino acid.',true),
('AA_PHE_TOTAL','Phenylalanine, total','concentration','Total amino acid concentration; not digestible amino acid.',true),
('AA_THR_TOTAL','Threonine, total','concentration','Total amino acid concentration; not digestible amino acid.',true),
('AA_VAL_TOTAL','Valine, total','concentration','Total amino acid concentration; not digestible amino acid.',true),
('AA_ALA_TOTAL','Alanine, total','concentration','Total amino acid concentration; not digestible amino acid.',true),
('AA_ASP_TOTAL','Aspartic acid, total','concentration','Total amino acid concentration; not digestible amino acid.',true),
('AA_CYS_TOTAL','Cystine, total','concentration','Total amino acid concentration; not digestible amino acid.',true),
('AA_GLU_TOTAL','Glutamic acid, total','concentration','Total amino acid concentration; not digestible amino acid.',true),
('AA_GLY_TOTAL','Glycine, total','concentration','Total amino acid concentration; not digestible amino acid.',true),
('AA_PRO_TOTAL','Proline, total','concentration','Total amino acid concentration; not digestible amino acid.',true),
('AA_SER_TOTAL','Serine, total','concentration','Total amino acid concentration; not digestible amino acid.',true),
('AA_TYR_TOTAL','Tyrosine, total','concentration','Total amino acid concentration; not digestible amino acid.',true)
on conflict(nutrient_id) do update set canonical_name=excluded.canonical_name,unit_dimension=excluded.unit_dimension,description=excluded.description,is_active=true;

create table if not exists public.ingredient_reference_profiles(
 profile_id uuid primary key default gen_random_uuid(),
 ingredient_id text not null references public.ingredient_catalog(ingredient_id) on delete restrict,
 profile_code text not null,display_name text not null,product_form text not null,processing text,
 species_scope text not null default 'chicken',production_scope text not null default 'broiler',
 region_scope text not null default 'global literature database',
 basis text not null default 'as_fed' check(basis in ('as_fed','dry_matter')),
 source_version_id uuid references public.source_versions(source_version_id) on delete restrict,
 evidence_type text not null check(evidence_type in ('feed_table_database_average','peer_reviewed_trial','official_specification','calculated','not_yet_sourced')),
 profile_status text not null check(profile_status in ('partial','reviewed_reference','missing','ambiguous_variant')),
 observation_count integer check(observation_count is null or observation_count>=0),
 antinutritional_factors jsonb not null default '{}'::jsonb,notes text not null default '',
 created_at timestamptz not null default now(),unique(ingredient_id,profile_code)
);
create table if not exists public.ingredient_reference_values(
 reference_value_id uuid primary key default gen_random_uuid(),
 profile_id uuid not null references public.ingredient_reference_profiles(profile_id) on delete cascade,
 nutrient_id text not null references public.nutrient_definitions(nutrient_id) on delete restrict,
 mean_value numeric not null check(mean_value>=0),sd numeric check(sd is null or sd>=0),
 min_value numeric,max_value numeric,unit text not null,basis text not null check(basis in ('as_fed','dry_matter')),
 sample_count integer check(sample_count is null or sample_count>=0),method text,source_locator text not null,
 notes text not null default '',created_at timestamptz not null default now(),
 check(min_value is null or min_value>=0),check(max_value is null or max_value>=0),
 check(min_value is null or max_value is null or min_value<=max_value),
 unique(profile_id,nutrient_id,basis)
);
create table if not exists public.ingredient_inclusion_guidance(
 guidance_id uuid primary key default gen_random_uuid(),
 ingredient_id text not null references public.ingredient_catalog(ingredient_id) on delete restrict,
 product_form text not null,processing text,phase_code text not null,
 strain_profile_ids text[] not null default '{}',sex_basis text[] not null default '{as_hatched,male,female,mixed}',
 age_day_min integer not null default 0 check(age_day_min>=0),age_day_max integer check(age_day_max is null or age_day_max>=age_day_min),
 tested_inclusion_fraction numeric not null check(tested_inclusion_fraction between 0 and 1),
 interpretation text not null check(interpretation in ('no_major_growth_effect','performance_tradeoff','enzyme_dependent','quality_dependent','performance_decline','context_only')),
 evidence_grade text not null check(evidence_grade in ('high','moderate','limited')),
 source_version_id uuid not null references public.source_versions(source_version_id) on delete restrict,
 source_locator text not null,evidence_summary text not null,limitations text not null,created_at timestamptz not null default now(),
 unique(ingredient_id,product_form,phase_code,tested_inclusion_fraction,source_version_id)
);
alter table public.ingredient_reference_profiles enable row level security;
alter table public.ingredient_reference_values enable row level security;
alter table public.ingredient_inclusion_guidance enable row level security;
revoke all on table public.ingredient_reference_profiles,public.ingredient_reference_values,public.ingredient_inclusion_guidance from anon,authenticated;
grant select on table public.ingredient_reference_profiles,public.ingredient_reference_values,public.ingredient_inclusion_guidance to service_role;
drop policy if exists ingredient_reference_profiles_service_read on public.ingredient_reference_profiles;
drop policy if exists ingredient_reference_values_service_read on public.ingredient_reference_values;
drop policy if exists ingredient_inclusion_guidance_service_read on public.ingredient_inclusion_guidance;
create policy ingredient_reference_profiles_service_read on public.ingredient_reference_profiles for select to service_role using(true);
create policy ingredient_reference_values_service_read on public.ingredient_reference_values for select to service_role using(true);
create policy ingredient_inclusion_guidance_service_read on public.ingredient_inclusion_guidance for select to service_role using(true);
create index if not exists ingredient_reference_profiles_lookup_idx on public.ingredient_reference_profiles(ingredient_id,profile_status);
create index if not exists ingredient_reference_values_profile_idx on public.ingredient_reference_values(profile_id,nutrient_id);
create index if not exists ingredient_inclusion_guidance_lookup_idx on public.ingredient_inclusion_guidance(ingredient_id,phase_code,age_day_min,age_day_max);
