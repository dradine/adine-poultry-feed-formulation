
insert into public.ingredient_reference_values(profile_id,nutrient_id,mean_value,sd,min_value,max_value,unit,basis,sample_count,method,source_locator,notes)
select target.profile_id,v.nutrient_id,v.mean_value,v.sd,v.min_value,v.max_value,v.unit,v.basis,v.sample_count,v.method,v.source_locator,
 'Reclassified from generic rapeseed-meal table; this is not a verified low-glucosinolate canola/00 meal profile.'
from public.ingredient_reference_profiles old
join public.ingredient_reference_values v on v.profile_id=old.profile_id
join public.ingredient_reference_profiles target on target.ingredient_id='RAPESEED_MEAL' and target.profile_code='RAPESEED_MEAL_LOW_OIL_FEEDTABLES'
where old.ingredient_id='CANOLA_MEAL' and old.profile_code='CANOLA_00_LOW_OIL'
on conflict(profile_id,nutrient_id,basis) do update set mean_value=excluded.mean_value,sd=excluded.sd,min_value=excluded.min_value,max_value=excluded.max_value,unit=excluded.unit,sample_count=excluded.sample_count,method=excluded.method,source_locator=excluded.source_locator,notes=excluded.notes;

update public.ingredient_reference_profiles set
 display_name='Rapeseed meal, oil <5%, unspecified glucosinolate class',
 product_form='meal',processing='oil <5%; generic rapeseed meal; glucosinolate class unspecified',
 source_version_id=(select sv.source_version_id from public.source_versions sv join public.source_documents d using(source_document_id) where d.source_id='INRAE_CIRAD_AFZ_FEEDTABLES' and sv.version_label='2026-12-05 broiler AMEn and poultry SID normalized extract'),
 evidence_type='feed_table_database_average',profile_status='partial',
 notes='Generic low-oil rapeseed meal. Glucosinolate class is unspecified; do not treat as verified 00/canola meal.'
where ingredient_id='RAPESEED_MEAL' and profile_code='RAPESEED_MEAL_LOW_OIL_FEEDTABLES';

delete from public.ingredient_reference_profiles where ingredient_id='CANOLA_MEAL' and profile_code='CANOLA_00_LOW_OIL';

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
