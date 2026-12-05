
update public.source_versions sv set sha256=encode(digest(convert_to(
 (select coalesce(jsonb_agg(to_jsonb(x) order by x.ingredient_id,x.profile_code,x.nutrient_id),'[]'::jsonb)::text
  from (select p.ingredient_id,p.profile_code,p.display_name,p.notes,v.nutrient_id,v.mean_value,v.sd,v.min_value,v.max_value,v.unit,v.basis,v.sample_count,v.source_locator
   from public.ingredient_reference_profiles p join public.ingredient_reference_values v using(profile_id)
   where p.source_version_id=sv.source_version_id) x)
 ||
 (select coalesce(jsonb_agg(to_jsonb(a) order by a.ingredient_id,a.profile_code,a.digestibility_system),'[]'::jsonb)::text
  from (select ingredient_id,profile_code,digestibility_system,minimum_pct,minimum_amino_acid_id,maximum_pct,maximum_amino_acid_id,age_day,strain_profile_id,sex_basis,sample_size,replicate_count,method,notes
   from public.ingredient_digestibility_summaries where source_version_id=sv.source_version_id) a)
 ,'UTF8'),'sha256'),'hex')
where sv.version_label='Table 2 normalized ingredient composition extract';
update public.source_versions sv set sha256=encode(digest(convert_to(
 (select coalesce(jsonb_agg(to_jsonb(x) order by x.ingredient_id,x.profile_code,x.nutrient_id),'[]'::jsonb)::text
  from (select p.ingredient_id,p.profile_code,p.display_name,p.notes,v.nutrient_id,v.mean_value,v.sd,v.min_value,v.max_value,v.unit,v.basis,v.sample_count,v.source_locator
   from public.ingredient_reference_profiles p join public.ingredient_reference_values v using(profile_id)
   where p.source_version_id=sv.source_version_id) x)
 ,'UTF8'),'sha256'),'hex')
where sv.version_label='Table 1 normalized extract, HFSM/LFSM proximate values';
