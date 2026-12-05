
create table if not exists public.ingredient_digestibility_summaries(
 summary_id uuid primary key default gen_random_uuid(),
 ingredient_id text not null references public.ingredient_catalog(ingredient_id) on delete restrict,
 profile_code text not null,
 digestibility_system text not null check(digestibility_system in ('AID','SID')),
 minimum_pct numeric not null check(minimum_pct between 0 and 100),
 minimum_amino_acid_id text not null references public.nutrient_definitions(nutrient_id),
 maximum_pct numeric not null check(maximum_pct between 0 and 100),
 maximum_amino_acid_id text not null references public.nutrient_definitions(nutrient_id),
 age_day integer not null check(age_day>=0),
 strain_profile_id text not null,
 sex_basis text not null,
 source_version_id uuid not null references public.source_versions(source_version_id) on delete restrict,
 sample_size integer,
 replicate_count integer,
 method text not null,
 notes text not null,
 check(minimum_pct<=maximum_pct),
 unique(ingredient_id,profile_code,digestibility_system,source_version_id)
);
alter table public.ingredient_digestibility_summaries enable row level security;
revoke all on table public.ingredient_digestibility_summaries from anon,authenticated;
grant select on table public.ingredient_digestibility_summaries to service_role;
drop policy if exists ingredient_digestibility_summaries_service_read on public.ingredient_digestibility_summaries;
create policy ingredient_digestibility_summaries_service_read on public.ingredient_digestibility_summaries for select to service_role using(true);
create index if not exists ingredient_digestibility_summaries_lookup_idx on public.ingredient_digestibility_summaries(ingredient_id,digestibility_system,age_day);

insert into public.nutrient_definitions(nutrient_id,canonical_name,unit_dimension,description,is_active) values
('AA_SID_RANGE_MIN','Minimum SID AA digestibility in ingredient study','ratio','Lowest SID amino-acid digestibility observed among the amino acids in a single trial; not a per-amino-acid coefficient.',true),
('AA_SID_RANGE_MAX','Maximum SID AA digestibility in ingredient study','ratio','Highest SID amino-acid digestibility observed among the amino acids in a single trial; not a per-amino-acid coefficient.',true)
on conflict(nutrient_id) do update set canonical_name=excluded.canonical_name,unit_dimension=excluded.unit_dimension,description=excluded.description,is_active=true;

insert into public.ingredient_digestibility_summaries
(ingredient_id,profile_code,digestibility_system,minimum_pct,minimum_amino_acid_id,maximum_pct,maximum_amino_acid_id,age_day,strain_profile_id,sex_basis,source_version_id,sample_size,replicate_count,method,notes)
select v.ingredient_id,v.profile_code,'SID',v.min_pct,v.min_aa,v.max_pct,v.max_aa,21,'ROSS_308','male',
sv.source_version_id,448,8,'Standardized ileal digestibility; basal endogenous amino acid losses corrected; 21-day-old Ross 308 males',
v.notes
from (values
('SOYBEAN_MEAL_48','SBM_DEHULLED_ROSS308_DAY21_2026',75.7,'AA_CYS_TOTAL',89.4,'AA_ARG_TOTAL','Dehulled soybean meal; abstract reports the lowest SID AA as cystine and highest as arginine.'),
('FERMENTED_SOYBEAN_MEAL','FSBM_ROSS308_DAY21_2026',54.5,'AA_CYS_TOTAL',83.3,'AA_LYS_TOTAL','Fermented soybean meal; abstract reports the lowest SID AA as cystine and highest as lysine.'),
('RAPESEED_MEAL','RAPESEED_MEAL_ROSS308_DAY21_2026',69.5,'AA_PRO_TOTAL',84.3,'AA_MET_TOTAL','Rapeseed meal; abstract reports the lowest SID AA as proline and highest as methionine.'),
('COPRA_MEAL','COPRA_MEAL_ROSS308_DAY21_2026',53.6,'AA_CYS_TOTAL',80.3,'AA_VAL_TOTAL','Copra meal; abstract reports the lowest SID AA as cystine and highest as valine.'),
('PALM_KERNEL_MEAL','PALM_KERNEL_MEAL_ROSS308_DAY21_2026',40.9,'AA_HIS_TOTAL',82.1,'AA_MET_TOTAL','Palm kernel meal; abstract reports the lowest SID AA as histidine and highest as methionine.'),
('CORN_DDGS','CORN_DDGS_ROSS308_DAY21_2026',59.9,'AA_ASP_TOTAL',85.4,'AA_MET_TOTAL','Corn DDGS; abstract reports the lowest SID AA as aspartic acid and highest as methionine.'),
('FISH_MEAL','FISH_MEAL_ROSS308_DAY21_2026',77.2,'AA_CYS_TOTAL',98.7,'AA_LYS_TOTAL','Fish meal; abstract reports the lowest SID AA as cystine and highest as lysine.')
) as v(ingredient_id,profile_code,min_pct,min_aa,max_pct,max_aa,notes)
join public.source_documents d on d.source_id='CHO_2026_SID_PROTEIN_SOURCES'
join public.source_versions sv on sv.source_document_id=d.source_document_id and sv.version_label='Table 2 normalized ingredient composition extract'
on conflict(ingredient_id,profile_code,digestibility_system,source_version_id) do update set minimum_pct=excluded.minimum_pct,minimum_amino_acid_id=excluded.minimum_amino_acid_id,maximum_pct=excluded.maximum_pct,maximum_amino_acid_id=excluded.maximum_amino_acid_id,notes=excluded.notes;
