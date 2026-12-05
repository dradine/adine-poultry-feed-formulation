
insert into public.nutrient_definitions(nutrient_id,canonical_name,unit_dimension,description,is_active) values
('AMEN_BROILER','Apparent metabolizable energy, nitrogen-corrected, broiler','energy','Broiler AMEn as-fed, kcal/kg. Database average; product and age effects remain.',true),
('AA_TRP_TOTAL','Tryptophan, total','concentration','Total amino acid concentration; not digestible amino acid.',true),
('AA_MET_CYS_TOTAL','Methionine plus cystine, total','concentration','Combined total sulfur amino acids; not digestible amino acid.',true),
('AA_PHE_TYR_TOTAL','Phenylalanine plus tyrosine, total','concentration','Combined aromatic amino acids; not digestible amino acid.',true)
on conflict(nutrient_id) do update set canonical_name=excluded.canonical_name,unit_dimension=excluded.unit_dimension,description=excluded.description,is_active=true;

create table if not exists public.ingredient_aa_digestibility(
 digestibility_id uuid primary key default gen_random_uuid(),
 ingredient_id text not null references public.ingredient_catalog(ingredient_id) on delete restrict,
 profile_code text not null,
 amino_acid_id text not null references public.nutrient_definitions(nutrient_id) on delete restrict,
 digestibility_system text not null check(digestibility_system in ('AID','SID','TID')),
 species_scope text not null default 'poultry',
 production_scope text not null default 'poultry_unspecified',
 digestible_content_g_kg numeric check(digestible_content_g_kg is null or digestible_content_g_kg>=0),
 digestibility_pct numeric check(digestibility_pct is null or digestibility_pct between 0 and 100),
 range_min_pct numeric check(range_min_pct is null or range_min_pct between 0 and 100),
 range_max_pct numeric check(range_max_pct is null or range_max_pct between 0 and 100),
 sample_count integer check(sample_count is null or sample_count>=0),
 source_version_id uuid not null references public.source_versions(source_version_id) on delete restrict,
 source_locator text not null,
 method text not null,
 notes text not null default '',
 created_at timestamptz not null default now(),
 check(range_min_pct is null or range_max_pct is null or range_min_pct<=range_max_pct),
 unique(ingredient_id,profile_code,amino_acid_id,digestibility_system,source_version_id)
);
alter table public.ingredient_aa_digestibility enable row level security;
revoke all on table public.ingredient_aa_digestibility from anon,authenticated;
grant select on table public.ingredient_aa_digestibility to service_role;
drop policy if exists ingredient_aa_digestibility_service_read on public.ingredient_aa_digestibility;
create policy ingredient_aa_digestibility_service_read on public.ingredient_aa_digestibility for select to service_role using(true);
create index if not exists ingredient_aa_digestibility_lookup_idx on public.ingredient_aa_digestibility(ingredient_id,profile_code,digestibility_system,amino_acid_id);

insert into public.ingredient_catalog(ingredient_id,canonical_name,ingredient_group,is_active) values
('CORN_GLUTEN_FEED','Corn gluten feed','byproducts',false),
('CORN_GLUTEN_MEAL','Corn gluten meal','protein_meals',false),
('WHEAT_MIDDLINGS','Wheat middlings','byproducts',false),
('SOYBEAN_HULLS','Soybean hulls','byproducts',false),
('BLOOD_MEAL','Blood meal','protein_meals',false),
('BLACK_SOLDIER_FLY_MEAL','Black soldier fly larvae meal','protein_meals',false),
('GROUNDNUT_MEAL','Groundnut / peanut meal','protein_meals',false),
('COTTONSEED_HULLS','Cottonseed hulls','byproducts',false)
on conflict(ingredient_id) do update set canonical_name=excluded.canonical_name,ingredient_group=excluded.ingredient_group,is_active=false;

insert into public.ingredient_reference_profiles(ingredient_id,profile_code,display_name,product_form,evidence_type,profile_status,notes)
select ingredient_id,'UNSOURCED_BASELINE',canonical_name,'catalogue item','not_yet_sourced','missing','No validated ingredient-specific reference matrix is loaded yet.'
from public.ingredient_catalog where ingredient_id in ('CORN_GLUTEN_FEED','CORN_GLUTEN_MEAL','WHEAT_MIDDLINGS','SOYBEAN_HULLS','BLOOD_MEAL','BLACK_SOLDIER_FLY_MEAL','GROUNDNUT_MEAL','COTTONSEED_HULLS')
on conflict(ingredient_id,profile_code) do nothing;

insert into public.source_versions(source_document_id,version_label,sha256,locator,approval_status,hash_scope)
select d.source_document_id,'2026-12-05 broiler AMEn and poultry SID normalized extract',
 encode(digest(convert_to('INRAE-CIRAD-AFZ broiler AMEn and poultry SID ingredient values, extracted 2026-12-05','UTF8'),'sha256'),'hex'),
 'https://www.feedtables.com/content/amen-broiler-kcal','draft','normalized_extract'
from public.source_documents d where d.source_id='INRAE_CIRAD_AFZ_FEEDTABLES'
and not exists(select 1 from public.source_versions sv where sv.source_document_id=d.source_document_id and sv.version_label='2026-12-05 broiler AMEn and poultry SID normalized extract');
