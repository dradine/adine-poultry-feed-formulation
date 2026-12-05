
insert into public.nutrient_definitions(nutrient_id,canonical_name,unit_dimension,description,is_active)
values ('SUGAR','Sugar','concentration','Total sugar concentration in feed ingredients.',true)
on conflict (nutrient_id) do nothing;

insert into public.ingredient_catalog(ingredient_id,canonical_name,ingredient_group,is_active)
values ('CORN_GERM_MEAL','Corn germ meal','byproducts',false)
on conflict (ingredient_id) do nothing;

insert into public.source_documents(source_id,title,publisher,publication_year,canonical_url,license_status)
values
('EVONIK_FEED_REPORT_2025','Evonik Feed Ingredient Report 2025','Evonik',2025,'https://publications.evonik.com/de/attachment/384424?rev=4d2666447ee4df0bc5c38b5699a892d7','unknown'),
('FEEDIPEDIA_MAIZE','Feedipedia: Maize grain','Feedipedia (INRAE/CIRAD/AFZ/FAO)',2026,'https://www.feedipedia.org/node/556','research_only'),
('FEEDIPEDIA_SOY','Feedipedia: Soybean meal type 48','Feedipedia (INRAE/CIRAD/AFZ/FAO)',2026,'https://www.feedipedia.org/Node/674','research_only')
on conflict (source_id) do update set title=excluded.title,publisher=excluded.publisher,publication_year=excluded.publication_year,canonical_url=excluded.canonical_url,license_status=excluded.license_status;

insert into public.source_versions(source_document_id,version_label,sha256,locator,approval_status,hash_scope)
select d.source_document_id,'Evonik Feed Ingredient Report 2025 Tables 2-3 normalized extract (engine v1.1)',
'67b6a144bf00065646349fd4c9e3d5a919297ea617f7036f8e6414b72ce52ec6',
'PDF pp.5-6; global priors, quality indicators and unassigned digestibility coefficient extract. The source CSV notes field contained an unquoted comma and was normalized by rejoining the trailing note tokens; numeric observations unchanged. Generic digestibility coefficients were not assigned to ingredients.',
'draft','normalized_extract'
from public.source_documents d where d.source_id='EVONIK_FEED_REPORT_2025'
on conflict (source_document_id,version_label,sha256) do nothing;

insert into public.source_versions(source_document_id,version_label,sha256,locator,approval_status,hash_scope)
select d.source_document_id,'Feedipedia maize grain page snapshot (engine v1.1; metadata only)',
'e3e3b193c2b6bb4318b551d7646f83c99619b7fea1e2d450475735c577c0eb86',
'https://www.feedipedia.org/node/556#Europe; values not imported because source register restricts use to non-commercial research pending permission.',
'draft','normalized_extract'
from public.source_documents d where d.source_id='FEEDIPEDIA_MAIZE'
on conflict (source_document_id,version_label,sha256) do nothing;

insert into public.source_versions(source_document_id,version_label,sha256,locator,approval_status,hash_scope)
select d.source_document_id,'Feedipedia soybean meal page snapshot (engine v1.1; metadata only)',
'dd5cdf0101e9806c7e223004d521979f56590f826ad8f557c667adf1349a0670',
'https://www.feedipedia.org/Node/674; values not imported because source register restricts use to non-commercial research pending permission.',
'draft','normalized_extract'
from public.source_documents d where d.source_id='FEEDIPEDIA_SOY'
on conflict (source_document_id,version_label,sha256) do nothing;

insert into public.ingredient_reference_profiles
(ingredient_id,profile_code,display_name,product_form,processing,species_scope,production_scope,region_scope,basis,source_version_id,evidence_type,profile_status,observation_count,antinutritional_factors,notes)
select x.ingredient_id,x.profile_code,x.display_name,x.product_form,x.processing,'general_feed','not_species_specific','USA 2025 crop','as_reported',sv.source_version_id,
'feed_table_database_average','partial',null,'{}'::jsonb,
'Evonik 2025 reference aggregate; source values are described as as-fed standardized to 88% DM, not true lot-specific as-fed or dry-matter values. Total amino-acid content only; digestibility is separate and the accompanying generic digestibility file has no ingredient-specific system. Source file marks solver_eligible=false. License status unknown; source version draft; not automatically solver-eligible.'
from (values
('MAIZE_GRAIN','EVONIK_2025_88DM_USA_CROP','Evonik 2025 maize grain, 88% DM standardized','Maize grain, 2025 US crop','Source-reported form; standardized to 88% DM'),
('SOYBEAN_MEAL_46','EVONIK_2025_88DM_USA_CROP','Evonik 2025 soybean meal 46% CP, 88% DM standardized','Soybean meal 46% CP, 2025 US crop','Solvent-extracted soybean meal; standardized to 88% DM'),
('CORN_DDGS','EVONIK_2025_88DM_USA_CROP','Evonik 2025 DDGS, 88% DM standardized','DDGS, 2025 US crop','Distillers dried grains with solubles; standardized to 88% DM'),
('CORN_GERM_MEAL','EVONIK_2025_88DM_USA_CROP','Evonik 2025 corn germ meal, 88% DM standardized','Corn germ meal, 2025 US crop','Corn germ meal; standardized to 88% DM')
) as x(ingredient_id,profile_code,display_name,product_form,processing)
cross join lateral (select sv.source_version_id from public.source_versions sv join public.source_documents d using(source_document_id)
where d.source_id='EVONIK_FEED_REPORT_2025' and sv.version_label='Evonik Feed Ingredient Report 2025 Tables 2-3 normalized extract (engine v1.1)' limit 1) sv
on conflict (ingredient_id,profile_code) do update
set display_name=excluded.display_name,product_form=excluded.product_form,processing=excluded.processing,source_version_id=excluded.source_version_id,
evidence_type=excluded.evidence_type,profile_status='partial',notes=excluded.notes;

insert into public.ingredient_reference_values
(profile_id,nutrient_id,mean_value,sd,min_value,max_value,unit,basis,sample_count,method,source_locator,notes)
select p.profile_id,x.nutrient_id,x.mean_value,null,null,null,'%', 'as_reported',x.sample_count,
'Evonik Feed Ingredient Report 2025 Table 2; 2025 US crop aggregate; source basis standardized to 88% DM',
'Evonik Feed Ingredient Report 2025, Table 2, PDF p.5; analyte='||x.analyte,
'As-reported source value; standardized to 88% DM, not raw as-fed. Total amino-acid content, not digestible content. Source file explicitly marks solver_eligible=false; license status unknown and source version draft. Do not combine with the unassigned generic digestibility coefficients.'
from (values
('MAIZE_GRAIN','EVONIK_2025_88DM_USA_CROP','CRUDE_PROTEIN',7.39,363,'CP'),
('MAIZE_GRAIN','EVONIK_2025_88DM_USA_CROP','ETHER_EXTRACT',3.48,363,'EE'),
('MAIZE_GRAIN','EVONIK_2025_88DM_USA_CROP','STARCH',64.98,363,'Starch'),
('MAIZE_GRAIN','EVONIK_2025_88DM_USA_CROP','SUGAR',1.77,363,'Sugar'),
('MAIZE_GRAIN','EVONIK_2025_88DM_USA_CROP','ASH',1.25,363,'Ash'),
('MAIZE_GRAIN','EVONIK_2025_88DM_USA_CROP','CRUDE_FIBRE',1.82,363,'CF'),
('MAIZE_GRAIN','EVONIK_2025_88DM_USA_CROP','AA_MET_TOTAL',0.16,363,'MET'),
('MAIZE_GRAIN','EVONIK_2025_88DM_USA_CROP','AA_CYS_TOTAL',0.16,363,'CYS'),
('MAIZE_GRAIN','EVONIK_2025_88DM_USA_CROP','AA_MET_CYS_TOTAL',0.32,363,'MET_CYS'),
('MAIZE_GRAIN','EVONIK_2025_88DM_USA_CROP','AA_LYS_TOTAL',0.24,363,'LYS'),
('MAIZE_GRAIN','EVONIK_2025_88DM_USA_CROP','AA_THR_TOTAL',0.26,363,'THR'),
('MAIZE_GRAIN','EVONIK_2025_88DM_USA_CROP','AA_TRP_TOTAL',0.06,363,'TRP'),
('MAIZE_GRAIN','EVONIK_2025_88DM_USA_CROP','AA_ARG_TOTAL',0.36,363,'ARG'),
('MAIZE_GRAIN','EVONIK_2025_88DM_USA_CROP','AA_ILE_TOTAL',0.25,363,'ILE'),
('MAIZE_GRAIN','EVONIK_2025_88DM_USA_CROP','AA_LEU_TOTAL',0.84,363,'LEU'),
('MAIZE_GRAIN','EVONIK_2025_88DM_USA_CROP','AA_VAL_TOTAL',0.35,363,'VAL'),
('MAIZE_GRAIN','EVONIK_2025_88DM_USA_CROP','AA_HIS_TOTAL',0.21,363,'HIS'),
('MAIZE_GRAIN','EVONIK_2025_88DM_USA_CROP','AA_PHE_TOTAL',0.34,363,'PHE'),
('SOYBEAN_MEAL_46','EVONIK_2025_88DM_USA_CROP','CRUDE_PROTEIN',45.98,252,'CP'),
('SOYBEAN_MEAL_46','EVONIK_2025_88DM_USA_CROP','ETHER_EXTRACT',2.55,252,'EE'),
('SOYBEAN_MEAL_46','EVONIK_2025_88DM_USA_CROP','STARCH',0.52,252,'Starch'),
('SOYBEAN_MEAL_46','EVONIK_2025_88DM_USA_CROP','SUGAR',11.1,252,'Sugar'),
('SOYBEAN_MEAL_46','EVONIK_2025_88DM_USA_CROP','ASH',6.26,252,'Ash'),
('SOYBEAN_MEAL_46','EVONIK_2025_88DM_USA_CROP','CRUDE_FIBRE',4,252,'CF'),
('SOYBEAN_MEAL_46','EVONIK_2025_88DM_USA_CROP','AA_MET_TOTAL',0.61,252,'MET'),
('SOYBEAN_MEAL_46','EVONIK_2025_88DM_USA_CROP','AA_CYS_TOTAL',0.66,252,'CYS'),
('SOYBEAN_MEAL_46','EVONIK_2025_88DM_USA_CROP','AA_MET_CYS_TOTAL',1.27,252,'MET_CYS'),
('SOYBEAN_MEAL_46','EVONIK_2025_88DM_USA_CROP','AA_LYS_TOTAL',2.84,252,'LYS'),
('SOYBEAN_MEAL_46','EVONIK_2025_88DM_USA_CROP','AA_THR_TOTAL',1.78,252,'THR'),
('SOYBEAN_MEAL_46','EVONIK_2025_88DM_USA_CROP','AA_TRP_TOTAL',0.63,252,'TRP'),
('SOYBEAN_MEAL_46','EVONIK_2025_88DM_USA_CROP','AA_ARG_TOTAL',3.33,252,'ARG'),
('SOYBEAN_MEAL_46','EVONIK_2025_88DM_USA_CROP','AA_ILE_TOTAL',2.07,252,'ILE'),
('SOYBEAN_MEAL_46','EVONIK_2025_88DM_USA_CROP','AA_LEU_TOTAL',3.45,252,'LEU'),
('SOYBEAN_MEAL_46','EVONIK_2025_88DM_USA_CROP','AA_VAL_TOTAL',2.17,252,'VAL'),
('SOYBEAN_MEAL_46','EVONIK_2025_88DM_USA_CROP','AA_HIS_TOTAL',1.19,252,'HIS'),
('SOYBEAN_MEAL_46','EVONIK_2025_88DM_USA_CROP','AA_PHE_TOTAL',2.31,252,'PHE'),
('CORN_DDGS','EVONIK_2025_88DM_USA_CROP','CRUDE_PROTEIN',28.98,55,'CP'),
('CORN_DDGS','EVONIK_2025_88DM_USA_CROP','ETHER_EXTRACT',7.71,55,'EE'),
('CORN_DDGS','EVONIK_2025_88DM_USA_CROP','STARCH',4.91,55,'Starch'),
('CORN_DDGS','EVONIK_2025_88DM_USA_CROP','SUGAR',1.42,55,'Sugar'),
('CORN_DDGS','EVONIK_2025_88DM_USA_CROP','ASH',4.62,55,'Ash'),
('CORN_DDGS','EVONIK_2025_88DM_USA_CROP','CRUDE_FIBRE',7.74,55,'CF'),
('CORN_DDGS','EVONIK_2025_88DM_USA_CROP','AA_MET_TOTAL',0.54,55,'MET'),
('CORN_DDGS','EVONIK_2025_88DM_USA_CROP','AA_CYS_TOTAL',0.54,55,'CYS'),
('CORN_DDGS','EVONIK_2025_88DM_USA_CROP','AA_MET_CYS_TOTAL',1.09,55,'MET_CYS'),
('CORN_DDGS','EVONIK_2025_88DM_USA_CROP','AA_LYS_TOTAL',0.93,55,'LYS'),
('CORN_DDGS','EVONIK_2025_88DM_USA_CROP','AA_THR_TOTAL',1.08,55,'THR'),
('CORN_DDGS','EVONIK_2025_88DM_USA_CROP','AA_TRP_TOTAL',0.24,55,'TRP'),
('CORN_DDGS','EVONIK_2025_88DM_USA_CROP','AA_ARG_TOTAL',1.33,55,'ARG'),
('CORN_DDGS','EVONIK_2025_88DM_USA_CROP','AA_ILE_TOTAL',1.06,55,'ILE'),
('CORN_DDGS','EVONIK_2025_88DM_USA_CROP','AA_LEU_TOTAL',3.21,55,'LEU'),
('CORN_DDGS','EVONIK_2025_88DM_USA_CROP','AA_VAL_TOTAL',1.39,55,'VAL'),
('CORN_DDGS','EVONIK_2025_88DM_USA_CROP','AA_HIS_TOTAL',0.78,55,'HIS'),
('CORN_DDGS','EVONIK_2025_88DM_USA_CROP','AA_PHE_TOTAL',1.39,55,'PHE'),
('CORN_GERM_MEAL','EVONIK_2025_88DM_USA_CROP','CRUDE_PROTEIN',14.03,10,'CP'),
('CORN_GERM_MEAL','EVONIK_2025_88DM_USA_CROP','ETHER_EXTRACT',15.16,10,'EE'),
('CORN_GERM_MEAL','EVONIK_2025_88DM_USA_CROP','STARCH',23.65,10,'Starch'),
('CORN_GERM_MEAL','EVONIK_2025_88DM_USA_CROP','SUGAR',4.98,10,'Sugar'),
('CORN_GERM_MEAL','EVONIK_2025_88DM_USA_CROP','ASH',4.61,10,'Ash'),
('CORN_GERM_MEAL','EVONIK_2025_88DM_USA_CROP','CRUDE_FIBRE',5.74,10,'CF')
) as x(ingredient_id,profile_code,nutrient_id,mean_value,sample_count,analyte)
join public.ingredient_reference_profiles p on p.ingredient_id=x.ingredient_id and p.profile_code=x.profile_code
on conflict (profile_id,nutrient_id,basis) do update
set mean_value=excluded.mean_value,sd=excluded.sd,min_value=excluded.min_value,max_value=excluded.max_value,unit=excluded.unit,
sample_count=excluded.sample_count,method=excluded.method,source_locator=excluded.source_locator,notes=excluded.notes;

create table if not exists public.ingredient_quality_marker_reference_values (
  quality_reference_id uuid primary key default gen_random_uuid(),
  marker_id uuid not null references public.ingredient_quality_markers(marker_id) on delete cascade,
  mean_value numeric not null,
  sd numeric,
  min_value numeric,
  max_value numeric,
  unit text not null,
  basis text not null default 'as_reported' check (basis in ('as_fed','dry_matter','as_reported')),
  sample_count integer check (sample_count is null or sample_count > 0),
  geography text not null default '',
  source_version_id uuid not null references public.source_versions(source_version_id),
  source_locator text not null,
  evidence_class text not null default 'RESEARCH_ONLY',
  solver_eligible boolean not null default false,
  notes text not null default '',
  created_at timestamptz not null default now(),
  unique(marker_id,source_version_id),
  check (sd is null or sd >= 0),
  check (min_value is null or max_value is null or min_value <= max_value)
);
alter table public.ingredient_quality_marker_reference_values enable row level security;
drop policy if exists "service role manage quality marker reference values" on public.ingredient_quality_marker_reference_values;
create policy "service role manage quality marker reference values" on public.ingredient_quality_marker_reference_values
for all to service_role using (true) with check (true);

insert into public.ingredient_quality_markers
(ingredient_id,product_form,marker_code,marker_name,marker_category,unit,test_priority,recommended_method,purpose,threshold_status,source_version_id,source_locator,notes)
select x.ingredient_id,x.product_form,x.marker_code,x.marker_name,x.marker_category,x.unit,x.test_priority,x.recommended_method,x.purpose,'not_set',sv.source_version_id,
'Evonik Feed Ingredient Report 2025, Table 3, PDF p.6',
'Reference process-quality prior only; source license unknown, source version draft, and not solver-eligible. Do not compare across methods or bases without validation.'
from (values
('SOYBEAN_MEAL_46','Soybean meal 46% CP; Evonik 2025 US crop','KOH_SOLUBILITY','KOH protein solubility','processing','%','high','KOH protein solubility assay; compare only with the same method and basis','Process-quality indicator; not a direct nutrient value.'),
('SOYBEAN_MEAL_46','Soybean meal 46% CP; Evonik 2025 US crop','TRYPSIN_INHIBITOR_MG_G','Trypsin inhibitor activity (mg/g)','antinutritional','mg/g','critical','Trypsin inhibitor activity assay reported in mg/g; do not compare with TIU/mg without validated conversion','Residual trypsin-inhibitor process-quality indicator; method-specific.'),
('SOYBEAN_MEAL_46','Soybean meal 46% CP; Evonik 2025 US crop','REACTIVE_LYSINE_PERCENT','Reactive lysine (%)','amino_acid','%','high','Reactive lysine assay; confirm method and basis before comparison','Lysine damage indicator; not total or digestible lysine.'),
('SOYBEAN_MEAL_46','Soybean meal 46% CP; Evonik 2025 US crop','REACTIVE_LYSINE_RATIO','Reactive lysine / total lysine (%)','amino_acid','%','high','Reactive lysine divided by total lysine on matched sample and analytical basis','Relative lysine damage indicator; compare only on matched basis.'),
('CORN_DDGS','DDGS; Evonik 2025 US crop','KOH_SOLUBILITY','KOH protein solubility','processing','%','high','KOH protein solubility assay; compare only with the same method and basis','Process-quality indicator; not a direct nutrient value.'),
('CORN_DDGS','DDGS; Evonik 2025 US crop','REACTIVE_LYSINE_PERCENT','Reactive lysine (%)','amino_acid','%','high','Reactive lysine assay; confirm method and basis before comparison','Lysine damage indicator; not total or digestible lysine.'),
('CORN_DDGS','DDGS; Evonik 2025 US crop','REACTIVE_LYSINE_RATIO','Reactive lysine / total lysine (%)','amino_acid','%','high','Reactive lysine divided by total lysine on matched sample and analytical basis','Relative lysine damage indicator; compare only on matched basis.')
) as x(ingredient_id,product_form,marker_code,marker_name,marker_category,unit,test_priority,recommended_method,purpose)
cross join lateral (select sv.source_version_id from public.source_versions sv join public.source_documents d using(source_document_id)
where d.source_id='EVONIK_FEED_REPORT_2025' and sv.version_label='Evonik Feed Ingredient Report 2025 Tables 2-3 normalized extract (engine v1.1)' limit 1) sv
on conflict (ingredient_id,product_form,marker_code) do update
set marker_name=excluded.marker_name,marker_category=excluded.marker_category,unit=excluded.unit,test_priority=excluded.test_priority,
recommended_method=excluded.recommended_method,purpose=excluded.purpose,threshold_status='not_set',source_version_id=excluded.source_version_id,
source_locator=excluded.source_locator,notes=excluded.notes;

insert into public.ingredient_quality_marker_reference_values
(marker_id,mean_value,sd,min_value,max_value,unit,basis,sample_count,geography,source_version_id,source_locator,evidence_class,solver_eligible,notes)
select m.marker_id,x.mean_value,x.sd,x.min_value,x.max_value,x.unit,'as_reported',x.sample_count,'USA 2025 crop',sv.source_version_id,
'Evonik Feed Ingredient Report 2025, Table 3, PDF p.6; indicator='||x.marker_name,
'RESEARCH_ONLY',false,
x.notes||' Source basis as reported; method-specific; source license unknown; not a formulation nutrient and not solver-eligible.'
from (values
('SOYBEAN_MEAL_46','KOH_SOLUBILITY','Protein_solubility_KOH',81.9,2.1,77,88.3,252,'%','Quality indicator; not direct nutrient value'),
('SOYBEAN_MEAL_46','TRYPSIN_INHIBITOR_MG_G','Trypsin_inhibitor_activity',3.4,0.5,2,5.1,252,'mg/g','Heat/process quality indicator'),
('SOYBEAN_MEAL_46','REACTIVE_LYSINE_PERCENT','Reactive_lysine',2.5,0.1,2.3,2.6,252,'%','Reactive lysine should be compared with total lysine on matched basis'),
('SOYBEAN_MEAL_46','REACTIVE_LYSINE_RATIO','Reactive_lysine_to_total_lysine',88.5,0.7,86.5,90.7,252,'%','Heat damage indicator'),
('CORN_DDGS','KOH_SOLUBILITY','Protein_solubility_KOH',32.95,2.72,23,37.3,55,'%','Quality indicator'),
('CORN_DDGS','REACTIVE_LYSINE_PERCENT','Reactive_lysine',0.7,0.07,0.59,0.85,55,'%','Quality indicator'),
('CORN_DDGS','REACTIVE_LYSINE_RATIO','Reactive_lysine_to_total_lysine',77.79,4.12,69.12,84.22,55,'%','Heat damage indicator')
) as x(ingredient_id,marker_code,marker_name,mean_value,sd,min_value,max_value,sample_count,unit,notes)
join public.ingredient_quality_markers m on m.ingredient_id=x.ingredient_id
and m.marker_code=x.marker_code
and m.product_form=case when x.ingredient_id='SOYBEAN_MEAL_46' then 'Soybean meal 46% CP; Evonik 2025 US crop' else 'DDGS; Evonik 2025 US crop' end
cross join lateral (select sv.source_version_id from public.source_versions sv join public.source_documents d using(source_document_id)
where d.source_id='EVONIK_FEED_REPORT_2025' and sv.version_label='Evonik Feed Ingredient Report 2025 Tables 2-3 normalized extract (engine v1.1)' limit 1) sv
on conflict (marker_id,source_version_id) do update
set mean_value=excluded.mean_value,sd=excluded.sd,min_value=excluded.min_value,max_value=excluded.max_value,unit=excluded.unit,basis=excluded.basis,
sample_count=excluded.sample_count,geography=excluded.geography,source_locator=excluded.source_locator,evidence_class=excluded.evidence_class,
solver_eligible=false,notes=excluded.notes;
