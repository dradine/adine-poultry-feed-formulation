
update public.ingredient_reference_profiles set source_version_id=(
 select sv.source_version_id from public.source_versions sv join public.source_documents d using(source_document_id)
 where d.source_id='INRAE_CIRAD_AFZ_FEEDTABLES' and sv.version_label='2026-12-05 broiler AMEn and poultry SID normalized extract'
)
where profile_code in ('FISH_MEAL_70CP','SBM_46_GLOBAL')
and source_version_id in (
 select sv.source_version_id from public.source_versions sv join public.source_documents d using(source_document_id)
 where d.source_id='INRAE_CIRAD_AFZ_FEEDTABLES' and sv.version_label='2026-12-05 metadata/extract snapshot'
);
update public.source_versions sv set hash_scope='source_metadata'
from public.source_documents d
where d.source_document_id=sv.source_document_id and d.source_id='INRAE_CIRAD_AFZ_FEEDTABLES'
and sv.version_label='2026-12-05 metadata/extract snapshot';
update public.source_versions sv set sha256=encode(digest(convert_to(
 (select coalesce(jsonb_agg(to_jsonb(x) order by x.ingredient_id,x.profile_code,x.nutrient_id),'[]'::jsonb)::text
  from (select p.ingredient_id,p.profile_code,p.display_name,p.notes,v.nutrient_id,v.mean_value,v.sd,v.min_value,v.max_value,v.unit,v.basis,v.sample_count,v.source_locator
   from public.ingredient_reference_profiles p join public.ingredient_reference_values v using(profile_id)
   where p.source_version_id=sv.source_version_id) x)
 ||
 (select coalesce(jsonb_agg(to_jsonb(a) order by a.ingredient_id,a.profile_code,a.amino_acid_id),'[]'::jsonb)::text
  from (select ingredient_id,profile_code,amino_acid_id,digestibility_system,digestible_content_g_kg,digestibility_pct,range_min_pct,range_max_pct,sample_count,source_locator
   from public.ingredient_aa_digestibility where source_version_id=sv.source_version_id) a)
 ,'UTF8'),'sha256'),'hex')
where sv.version_label='2026-12-05 broiler AMEn and poultry SID normalized extract';
