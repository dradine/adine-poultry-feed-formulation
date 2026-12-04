-- v0.10.8: NASEM 14-1/14-3 are scoped reference lookups, not universal breeder profiles.
create or replace function private.seed_nasem_profiles(p_data jsonb)
returns jsonb
language plpgsql
security invoker
set search_path = pg_catalog
as $$
declare
  v_doc jsonb;
  v_profile jsonb;
  v_value jsonb;
  v_source_document_id uuid;
  v_source_version_id uuid;
  v_profile_version_id uuid;
  v_requirement_profile_id uuid;
  v_hash text;
  v_profiles integer := 0;
  v_values integer := 0;
  v_existing_hash text;
  v_nutrient_id text;
begin
  if jsonb_typeof(p_data->'documents') <> 'array'
     or jsonb_typeof(p_data->'profiles') <> 'array' then
    raise exception 'NASEM seed payload requires documents and profiles arrays' using errcode='22023';
  end if;

  for v_doc in select value from jsonb_array_elements(p_data->'documents')
  loop
    select encode(extensions.digest(convert_to(coalesce((
      select jsonb_agg(p order by p->>'profile_key')
      from jsonb_array_elements(p_data->'profiles') p
      where p->>'source_id'=v_doc->>'source_id'
    ),'[]'::jsonb)::text,'UTF8'),'sha256'),'hex') into v_hash;

    insert into public.source_documents(source_id,title,publisher,publication_year,canonical_url,license_status)
    values (v_doc->>'source_id',v_doc->>'title',v_doc->>'publisher',
            nullif(v_doc->>'publication_year','')::integer,v_doc->>'canonical_url','unknown')
    on conflict (source_id) do update set
      title=excluded.title,publisher=excluded.publisher,
      publication_year=excluded.publication_year,canonical_url=excluded.canonical_url
    returning source_document_id into v_source_document_id;

    select source_version_id,sha256 into v_source_version_id,v_existing_hash
    from public.source_versions
    where source_document_id=v_source_document_id
      and version_label=v_doc->>'version_label'
    limit 1;

    if v_source_version_id is not null then
      if v_existing_hash <> v_hash then
        raise exception 'NASEM source hash mismatch for %; do not overwrite a pinned source version',
          v_doc->>'source_id' using errcode='55000';
      end if;
    else
      insert into public.source_versions(
        source_document_id,version_label,retrieved_at,sha256,locator,approval_status,hash_scope
      ) values (
        v_source_document_id,v_doc->>'version_label',now(),v_hash,
        v_doc->>'canonical_url','draft','normalized_extract'
      ) returning source_version_id into v_source_version_id;
    end if;
  end loop;

  for v_profile in select value from jsonb_array_elements(p_data->'profiles')
  loop
    select sv.source_version_id into v_source_version_id
    from public.source_versions sv
    join public.source_documents sd on sd.source_document_id=sv.source_document_id
    where sd.source_id=v_profile->>'source_id'
      and sv.version_label=v_profile->>'source_version_label'
    limit 1;

    select profile_version_id into v_profile_version_id
    from public.strain_profile_versions
    where strain_profile_id=v_profile->>'strain_profile_id'
      and version_label=v_profile->>'version_label'
      and source_version_id=v_source_version_id
    limit 1;

    if v_profile_version_id is null then
      insert into public.strain_profile_versions(
        strain_profile_id,source_version_id,version_label,sex_basis,start_day,end_day,
        approval_status,payload
      ) values (
        v_profile->>'strain_profile_id',v_source_version_id,v_profile->>'version_label',
        v_profile->>'sex_basis',nullif(v_profile->>'start_day','')::integer,
        nullif(v_profile->>'end_day','')::integer,'draft',
        jsonb_build_object('source_selection_note',v_profile->>'source_selection_note')
      ) returning profile_version_id into v_profile_version_id;
    end if;

    select requirement_profile_id into v_requirement_profile_id
    from public.requirement_profiles
    where profile_version_id=v_profile_version_id and policy_label=v_profile->>'policy_label'
    limit 1;

    if v_requirement_profile_id is null then
      insert into public.requirement_profiles(
        profile_version_id,source_version_id,evidence_class,policy_label,approval_status,
        scope,market_weight_min_g,market_weight_max_g,market_class,priority,source_selection_note
      ) values (
        v_profile_version_id,v_source_version_id,'NASEM_minimum',
        v_profile->>'policy_label','draft',coalesce(v_profile->'scope','{}'::jsonb),
        null,null,null,coalesce((v_profile->>'priority')::integer,100),
        v_profile->>'source_selection_note'
      ) returning requirement_profile_id into v_requirement_profile_id;
      v_profiles := v_profiles + 1;

      for v_value in select value from jsonb_array_elements(v_profile->'values')
      loop
        v_nutrient_id := v_value->>'nutrient_id';
        insert into public.nutrient_definitions(nutrient_id,canonical_name,unit_dimension,description)
        values (
          v_nutrient_id,
          case v_nutrient_id
            when 'LYSINE' then 'Lysine'
            when 'MET_CYS' then 'Methionine + cystine'
            when 'METHIONINE' then 'Methionine'
            when 'THREONINE' then 'Threonine'
            when 'VALINE' then 'Valine'
            when 'ISOLEUCINE' then 'Isoleucine'
            when 'ARGININE' then 'Arginine'
            when 'TRYPTOPHAN' then 'Tryptophan'
            when 'LEUCINE' then 'Leucine'
            when 'HISTIDINE' then 'Histidine'
            when 'PHENYLALANINE' then 'Phenylalanine'
            when 'ME_BIRD_DAY' then 'Metabolizable energy per bird per day'
            when 'FEED_INTAKE_BIRD_DAY' then 'Feed intake per bird per day'
            when 'LYSINE_MG_BIRD_DAY' then 'SID lysine per bird per day'
            when 'ME_RESEARCH_DIET' then 'Mean ME of research diet (context only)'
            else v_nutrient_id
          end,
          case when v_nutrient_id in ('ME_BIRD_DAY','ME_RESEARCH_DIET') then 'energy'
               when v_nutrient_id='FEED_INTAKE_BIRD_DAY' then 'mass'
               else 'concentration' end,
          'NASEM 2026 scoped lookup/reference value; constraint_role distinguishes usable diet concentration from contextual values.'
        ) on conflict (nutrient_id) do nothing;

        insert into public.requirement_values(
          requirement_profile_id,nutrient_id,age_day_min,age_day_max,bw_g_min,bw_g_max,
          lower_value,target_value,upper_value,unit,basis,digestibility_system,energy_system,
          source_locator,phase_code,constraint_role
        ) values (
          v_requirement_profile_id,v_nutrient_id,
          nullif(v_value->>'age_day_min','')::integer,nullif(v_value->>'age_day_max','')::integer,
          nullif(v_value->>'bw_g_min','')::numeric,nullif(v_value->>'bw_g_max','')::numeric,
          nullif(v_value->>'lower_value','')::numeric,nullif(v_value->>'target_value','')::numeric,
          nullif(v_value->>'upper_value','')::numeric,v_value->>'unit',v_value->>'basis',
          nullif(v_value->>'digestibility_system',''),nullif(v_value->>'energy_system',''),
          v_value->>'source_locator',v_value->>'phase_code',
          coalesce(v_value->>'constraint_role','constraint')
        );
        v_values := v_values + 1;
      end loop;
    end if;
  end loop;

  return jsonb_build_object('profiles_inserted',v_profiles,'requirement_values_inserted',v_values,'status','draft_pending_expert_approval');
end;
$$;
revoke all on function private.seed_nasem_profiles(jsonb) from public, anon, authenticated;
grant execute on function private.seed_nasem_profiles(jsonb) to service_role;
