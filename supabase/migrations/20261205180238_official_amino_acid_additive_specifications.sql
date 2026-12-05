
insert into public.source_documents(source_id,title,publisher,publication_year,canonical_url,license_status)
values
('EU_REG_2020_997_L_LYSINE_HCL','Commission Implementing Regulation (EU) 2020/997, consolidated 2025-08-05: L-lysine monohydrochloride technically pure','European Commission / Official Journal of the European Union',2020,'https://eur-lex.europa.eu/eli/reg_impl/2020/997/2025-08-05/eng','public_domain'),
('EU_REG_2026_1017_L_THR','Commission Implementing Regulation (EU) 2026/1017: L-threonine produced with E. coli CCTCC M 2024477','European Commission / Official Journal of the European Union',2026,'https://eur-lex.europa.eu/eli/reg_impl/2026/1017/oj/eng','public_domain'),
('EU_REG_2026_1014_L_TRP','Commission Implementing Regulation (EU) 2026/1014: L-tryptophan produced with E. coli CCTCC M 2024517','European Commission / Official Journal of the European Union',2026,'https://eur-lex.europa.eu/eli/reg_impl/2026/1014/oj/eng','public_domain'),
('EU_REG_2025_2183_L_VAL','Commission Implementing Regulation (EU) 2025/2183: L-valine produced with C. glutamicum KCCM 80058','European Commission / Official Journal of the European Union',2025,'https://eur-lex.europa.eu/eli/reg_impl/2025/2183/oj/eng','public_domain'),
('EU_REG_2013_0469_DL_MET_HISTORICAL','Commission Implementing Regulation (EU) No 469/2013: DL-methionine authorization (historical; expired)','European Commission / Official Journal of the European Union',2013,'https://eur-lex.europa.eu/eli/reg_impl/2013/469/oj/eng','public_domain')
on conflict (source_id) do update set title=excluded.title,publisher=excluded.publisher,publication_year=excluded.publication_year,canonical_url=excluded.canonical_url,license_status=excluded.license_status;

insert into public.source_versions(source_document_id,version_label,sha256,locator,approval_status,hash_scope)
select d.source_document_id,'EU 2020/997 consolidated 2025-08-05; Annex 3c322; technically pure L-lysine monohydrochloride',
'fdab7bacac81f0f2820091611fbf7861a0bd0761950d85c91ae635d5cdaaf6b9',
'Annex additive 3c322: minimum 78% L-lysine and maximum 1.5% moisture; technically pure solid; listed C. glutamicum production strains; authorization end 30 July 2030.',
'draft','normalized_extract'
from public.source_documents d where d.source_id='EU_REG_2020_997_L_LYSINE_HCL'
on conflict (source_document_id,version_label,sha256) do nothing;

insert into public.source_versions(source_document_id,version_label,sha256,locator,approval_status,hash_scope)
select d.source_document_id,'EU 2026/1017; Annex 3c410i; L-threonine',
'5c49767e56288e39b65fbc9a7f280fb438f8a58a69658c6c18e349511e9ae1dd',
'Annex additive 3c410i: minimum 98% L-threonine on dry-matter basis; solid; E. coli CCTCC M 2024477; authorization end 28 May 2036.',
'draft','normalized_extract'
from public.source_documents d where d.source_id='EU_REG_2026_1017_L_THR'
on conflict (source_document_id,version_label,sha256) do nothing;

insert into public.source_versions(source_document_id,version_label,sha256,locator,approval_status,hash_scope)
select d.source_document_id,'EU 2026/1014; Annex 3c443i; L-tryptophan',
'3bcdd0141dbeb269e05627e2cfcf69c95fae534611c9769a184f3c61f02c6bb3',
'Annex additive 3c443i: minimum 98% L-tryptophan on dry-matter basis; EBT maximum 10 mg/kg; solid; E. coli CCTCC M 2024517; authorization end 28 May 2036.',
'draft','normalized_extract'
from public.source_documents d where d.source_id='EU_REG_2026_1014_L_TRP'
on conflict (source_document_id,version_label,sha256) do nothing;

insert into public.source_versions(source_document_id,version_label,sha256,locator,approval_status,hash_scope)
select d.source_document_id,'EU 2025/2183; Annex 3c370; L-valine',
'a33aafc59e6c91c4ce67a6f5735c4376954a78b49a1d9efbd12e80a105707f73',
'Annex additive 3c370: minimum 98% L-valine on dry-matter basis; solid; C. glutamicum KCCM 80058; authorization end 19 November 2035.',
'draft','normalized_extract'
from public.source_documents d where d.source_id='EU_REG_2025_2183_L_VAL'
on conflict (source_document_id,version_label,sha256) do nothing;

insert into public.source_versions(source_document_id,version_label,sha256,locator,approval_status,hash_scope)
select d.source_document_id,'EU 2013/469; Annex 3c301; historical DL-methionine authorization',
'a4d8ff545d44eb2f71e6003ed73331096f685407ddeae49704d8388cdabe9edc',
'Historical Annex 3c301 stated minimum 99% methionine, but authorization period ended 12 June 2023. Registered for provenance only; no active DL-methionine profile or specification value imported.',
'draft','normalized_extract'
from public.source_documents d where d.source_id='EU_REG_2013_0469_DL_MET_HISTORICAL'
on conflict (source_document_id,version_label,sha256) do nothing;

insert into public.ingredient_reference_profiles
(ingredient_id,profile_code,display_name,product_form,processing,species_scope,production_scope,region_scope,basis,source_version_id,evidence_type,profile_status,observation_count,antinutritional_factors,notes)
select x.ingredient_id,x.profile_code,x.display_name,x.product_form,x.processing,x.species_scope,'feed_additive','EU authorization',x.basis,sv.source_version_id,
'official_specification','partial',null,'{}'::jsonb,x.notes
from (values
('L_LYSINE_HCL','EU2020_997_TECHNICALLY_PURE','EU 2020/997 L-lysine HCl, technically pure','L-lysine monohydrochloride, technically pure; C. glutamicum NRRL-B-67439 / NRRL-B-67535 / CGMCC 7.266','Fermentation-produced; solid; technically pure','all_species','as_reported','EU_REG_2020_997_L_LYSINE_HCL','EU product specification; 78% L-lysine and max 1.5% moisture. Basis is reported as additive composition; verify label and lot COA. Product/strain-specific; not an Iranian legal limit or a lot assay; solver_eligible=false.'),
('L_THR','EU2026_1017_CCTCC_M_2024477','EU 2026/1017 L-threonine specification','L-threonine, solid; E. coli CCTCC M 2024477','Fermentation-produced; solid','all_species','dry_matter','EU_REG_2026_1017_L_THR','Official EU product specification; minimum 98% on dry-matter basis. Use only if supplier label identifies the same production strain and product form; not an Iranian legal limit or lot assay; solver_eligible=false.'),
('L_TRP','EU2026_1014_CCTCC_M_2024517','EU 2026/1014 L-tryptophan specification','L-tryptophan, solid; E. coli CCTCC M 2024517','Fermentation-produced; solid','all_species','dry_matter','EU_REG_2026_1014_L_TRP','Official EU product specification; minimum 98% on dry-matter basis and EBT maximum 10 mg/kg. Use only if supplier label identifies the same production strain and product form; not an Iranian legal limit or lot assay; solver_eligible=false.'),
('L_VAL','EU2025_2183_KCCM_80058','EU 2025/2183 L-valine specification','L-valine, solid; C. glutamicum KCCM 80058','Fermentation-produced; solid','all_species','dry_matter','EU_REG_2025_2183_L_VAL','Official EU product specification; minimum 98% on dry-matter basis. Use only if supplier label identifies the same production strain and product form; not an Iranian legal limit or lot assay; solver_eligible=false.')
) as x(ingredient_id,profile_code,display_name,product_form,processing,species_scope,basis,source_id,notes)
cross join lateral (select sv.source_version_id from public.source_versions sv join public.source_documents d using(source_document_id)
where d.source_id=x.source_id limit 1) sv

on conflict (ingredient_id,profile_code) do update
set display_name=excluded.display_name,product_form=excluded.product_form,processing=excluded.processing,basis=excluded.basis,
source_version_id=excluded.source_version_id,evidence_type=excluded.evidence_type,profile_status='partial',notes=excluded.notes;

create table if not exists public.ingredient_specification_limits (
  specification_limit_id uuid primary key default gen_random_uuid(),
  ingredient_id text not null references public.ingredient_catalog(ingredient_id) on delete restrict,
  profile_id uuid not null references public.ingredient_reference_profiles(profile_id) on delete cascade,
  nutrient_id text references public.nutrient_definitions(nutrient_id) on delete restrict,
  marker_id uuid references public.ingredient_quality_markers(marker_id) on delete restrict,
  limit_type text not null check (limit_type in ('guaranteed_minimum','maximum_limit','maximum_impurity')),
  limit_value numeric not null check (limit_value >= 0),
  unit text not null,
  basis text not null check (basis in ('as_fed','dry_matter','as_reported')),
  source_version_id uuid not null references public.source_versions(source_version_id) on delete restrict,
  source_locator text not null,
  method text not null default '',
  notes text not null default '',
  solver_eligible boolean not null default false,
  created_at timestamptz not null default now(),
  check ((nutrient_id is not null) <> (marker_id is not null))
);
create unique index if not exists ingredient_specification_limits_nutrient_uq
on public.ingredient_specification_limits(profile_id,nutrient_id,limit_type) where nutrient_id is not null;
create unique index if not exists ingredient_specification_limits_marker_uq
on public.ingredient_specification_limits(profile_id,marker_id,limit_type) where marker_id is not null;
alter table public.ingredient_specification_limits enable row level security;
drop policy if exists "service role manage ingredient specification limits" on public.ingredient_specification_limits;
create policy "service role manage ingredient specification limits" on public.ingredient_specification_limits
for all to service_role using (true) with check (true);
revoke all on table public.ingredient_specification_limits from anon, authenticated;
grant select,insert,update,delete on table public.ingredient_specification_limits to service_role;

insert into public.ingredient_quality_markers
(ingredient_id,product_form,marker_code,marker_name,marker_category,unit,test_priority,recommended_method,purpose,threshold_status,source_version_id,source_locator,notes)
select x.ingredient_id,x.product_form,x.marker_code,x.marker_name,'processing',x.unit,'high',x.recommended_method,x.purpose,'not_set',sv.source_version_id,x.source_locator,
'Official product specification limit; not a lot measurement. Use only when supplier label confirms the exact product form/production strain. Not an Iranian legal limit; solver_eligible=false.'
from (values
('L_LYSINE_HCL','L-lysine monohydrochloride, technically pure; EU 2020/997; C. glutamicum NRRL-B-67439/NRRL-B-67535/CGMCC 7.266','MOISTURE_MAX','Moisture content (maximum)','%','Use the supplier validated moisture method; the regulation requires maximum 1.5% and label declaration.','Product moisture specification.','EU 2020/997 Annex 3c322'),
('L_TRP','L-tryptophan, solid; EU 2026/1014; E. coli CCTCC M 2024517','EBT_MAX','1,1′-ethylidene-bis-L-tryptophan (EBT) maximum','mg/kg','Use the official reference-laboratory method applicable to this additive; verify the supplier assay method.','Specified impurity limit for L-tryptophan.','EU 2026/1014 Annex 3c443i')
) as x(ingredient_id,product_form,marker_code,marker_name,unit,recommended_method,purpose,source_locator)
cross join lateral (select sv.source_version_id from public.source_versions sv join public.source_documents d using(source_document_id)
where d.source_id=case when x.ingredient_id='L_LYSINE_HCL' then 'EU_REG_2020_997_L_LYSINE_HCL' else 'EU_REG_2026_1014_L_TRP' end limit 1) sv
on conflict (ingredient_id,product_form,marker_code) do update
set marker_name=excluded.marker_name,unit=excluded.unit,recommended_method=excluded.recommended_method,purpose=excluded.purpose,
threshold_status='not_set',source_version_id=excluded.source_version_id,source_locator=excluded.source_locator,notes=excluded.notes;

delete from public.ingredient_specification_limits l
using public.ingredient_reference_profiles p
where l.profile_id=p.profile_id and p.profile_code in
('EU2020_997_TECHNICALLY_PURE','EU2026_1017_CCTCC_M_2024477','EU2026_1014_CCTCC_M_2024517','EU2025_2183_KCCM_80058');

insert into public.ingredient_specification_limits
(ingredient_id,profile_id,nutrient_id,marker_id,limit_type,limit_value,unit,basis,source_version_id,source_locator,method,notes,solver_eligible)
select x.ingredient_id,p.profile_id,x.nutrient_id,m.marker_id,x.limit_type,x.limit_value,x.unit,x.basis,sv.source_version_id,x.source_locator,x.method,x.notes,false
from (values
('L_LYSINE_HCL','EU2020_997_TECHNICALLY_PURE','AA_LYS_TOTAL',null,'guaranteed_minimum',78.0,'%','as_reported','EU_REG_2020_997_L_LYSINE_HCL','EU 2020/997 Annex 3c322','IEC-VIS/FLD, EN ISO 17180 for additive; see regulation for other matrices','Minimum L-lysine content in technically pure L-lysine monohydrochloride; regulation also sets maximum moisture 1.5%. Product/strain-specific; not a lot assay.',false),
('L_LYSINE_HCL','EU2020_997_TECHNICALLY_PURE',null,'MOISTURE_MAX','maximum_limit',1.5,'%','as_reported','EU_REG_2020_997_L_LYSINE_HCL','EU 2020/997 Annex 3c322','Supplier validated moisture method; follow regulatory/label method','Maximum moisture content of the specified additive; product/strain-specific.',false),
('L_THR','EU2026_1017_CCTCC_M_2024477','AA_THR_TOTAL',null,'guaranteed_minimum',98.0,'%','dry_matter','EU_REG_2026_1017_L_THR','EU 2026/1017 Annex 3c410i','IEC-VIS/FLD, EN ISO 17180 for additive','Minimum L-threonine content on dry-matter basis; product/strain-specific.',false),
('L_TRP','EU2026_1014_CCTCC_M_2024517','AA_TRP_TOTAL',null,'guaranteed_minimum',98.0,'%','dry_matter','EU_REG_2026_1014_L_TRP','EU 2026/1014 Annex 3c443i','Use analytical method specified by the regulation/reference laboratory','Minimum L-tryptophan content on dry-matter basis; product/strain-specific.',false),
('L_TRP','EU2026_1014_CCTCC_M_2024517',null,'EBT_MAX','maximum_impurity',10.0,'mg/kg','as_reported','EU_REG_2026_1014_L_TRP','EU 2026/1014 Annex 3c443i','Use official reference-laboratory method; verify supplier assay method','Maximum 1,1′-ethylidene-bis-L-tryptophan (EBT) content in the specified additive.',false),
('L_VAL','EU2025_2183_KCCM_80058','AA_VAL_TOTAL',null,'guaranteed_minimum',98.0,'%','dry_matter','EU_REG_2025_2183_L_VAL','EU 2025/2183 Annex 3c370','IEC-VIS; see regulation for additive and feed matrix methods','Minimum L-valine content on dry-matter basis; product/strain-specific.',false)
) as x(ingredient_id,profile_code,nutrient_id,marker_code,limit_type,limit_value,unit,basis,source_id,source_locator,method,notes,unused)
join public.ingredient_reference_profiles p on p.ingredient_id=x.ingredient_id and p.profile_code=x.profile_code
left join public.ingredient_quality_markers m on m.ingredient_id=x.ingredient_id and m.marker_code=x.marker_code and m.product_form=case when x.ingredient_id='L_LYSINE_HCL' then 'L-lysine monohydrochloride, technically pure; EU 2020/997; C. glutamicum NRRL-B-67439/NRRL-B-67535/CGMCC 7.266' else 'L-tryptophan, solid; EU 2026/1014; E. coli CCTCC M 2024517' end
join public.source_documents d on d.source_id=x.source_id
join public.source_versions sv on sv.source_document_id=d.source_document_id
and sv.version_label=case x.source_id
when 'EU_REG_2020_997_L_LYSINE_HCL' then 'EU 2020/997 consolidated 2025-08-05; Annex 3c322; technically pure L-lysine monohydrochloride'
when 'EU_REG_2026_1017_L_THR' then 'EU 2026/1017; Annex 3c410i; L-threonine'
when 'EU_REG_2026_1014_L_TRP' then 'EU 2026/1014; Annex 3c443i; L-tryptophan'
when 'EU_REG_2025_2183_L_VAL' then 'EU 2025/2183; Annex 3c370; L-valine'
end;
