
insert into public.nutrient_definitions(nutrient_id,canonical_name,unit_dimension,description,is_active)
values('AVAILABLE_P_BROILER','Available phosphorus for broilers','concentration','Published available-P value for poultry; not interchangeable with standardized digestible phosphorus or phytase matrix values.',true)
on conflict(nutrient_id) do update set canonical_name=excluded.canonical_name,unit_dimension=excluded.unit_dimension,description=excluded.description,is_active=true;

insert into public.ingredient_reference_values(profile_id,nutrient_id,mean_value,unit,basis,sample_count,method,source_locator,notes)
select p.profile_id,'AVAILABLE_P_BROILER',x.value,'g/kg','as_fed',null::integer,
 'INRAE-CIRAD-AFZ poultry available phosphorus database value',
 x.url,
 'Published available P value; not a digestible-P coefficient and not a replacement for validated phytase matrix or lot-specific P analysis.'
from (values
('MAIZE_GRAIN','MAIZE_GRAIN_GLOBAL',0.6,'https://www.feedtables.com/content/maize'),
('SOYBEAN_MEAL_48','SBM_48_GLOBAL',1.4,'https://www.feedtables.com/content/soybean-meal-oil-5-48-protein-oil'),
('RAPESEED_MEAL','RAPESEED_MEAL_LOW_OIL_FEEDTABLES',2.8,'https://www.feedtables.com/content/rapeseed-meal-oil-5'),
('BARLEY_GRAIN','BARLEY_GRAIN_GLOBAL',2.0,'https://www.feedtables.com/content/barley'),
('SORGHUM_GRAIN','SORGHUM_LOW_TANNIN_GLOBAL',0.7,'https://www.feedtables.com/content/sorghum')
) as x(ingredient_id,profile_code,value,url)
join public.ingredient_reference_profiles p on p.ingredient_id=x.ingredient_id and p.profile_code=x.profile_code
on conflict(profile_id,nutrient_id,basis) do update set mean_value=excluded.mean_value,unit=excluded.unit,method=excluded.method,source_locator=excluded.source_locator,notes=excluded.notes;

update public.source_versions sv set sha256=encode(digest(convert_to(
 (select coalesce(jsonb_agg(to_jsonb(x) order by x.ingredient_id,x.profile_code,x.nutrient_id),'[]'::jsonb)::text
  from (select p.ingredient_id,p.profile_code,v.nutrient_id,v.mean_value,v.sd,v.min_value,v.max_value,v.unit,v.basis,v.sample_count,v.source_locator
   from public.ingredient_reference_profiles p join public.ingredient_reference_values v using(profile_id)
   where p.source_version_id=sv.source_version_id) x)
 ||
 (select coalesce(jsonb_agg(to_jsonb(a) order by a.ingredient_id,a.profile_code,a.amino_acid_id),'[]'::jsonb)::text
  from (select ingredient_id,profile_code,amino_acid_id,digestibility_system,digestible_content_g_kg,digestibility_pct,range_min_pct,range_max_pct,sample_count,source_locator
   from public.ingredient_aa_digestibility where source_version_id=sv.source_version_id) a)
 ,'UTF8'),'sha256'),'hex')
where sv.version_label='2026-12-05 broiler AMEn and poultry SID normalized extract';
