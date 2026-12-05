-- v0.10.5: source registry loader and separate added-supplement specifications.
create table if not exists public.added_supplement_specs (
  supplement_spec_id uuid primary key default gen_random_uuid(),
  profile_version_id uuid not null references public.strain_profile_versions(profile_version_id) on delete restrict,
  source_version_id uuid not null references public.source_versions(source_version_id) on delete restrict,
  nutrient_id text not null,
  age_day_min integer,
  age_day_max integer,
  value numeric not null check (value >= 0),
  unit text not null,
  basis text not null default 'added_per_kg_feed' check (basis='added_per_kg_feed'),
  source_locator text not null,
  scope jsonb not null default '{}'::jsonb,
  approval_status text not null default 'draft',
  created_at timestamptz not null default now(),
  check (age_day_min is null or age_day_max is null or age_day_max >= age_day_min)
);
create index if not exists added_supplement_specs_profile_age_idx
  on public.added_supplement_specs(profile_version_id,nutrient_id,age_day_min);
create index if not exists added_supplement_specs_source_idx
  on public.added_supplement_specs(source_version_id);
alter table public.added_supplement_specs enable row level security;
drop policy if exists added_supplement_specs_read on public.added_supplement_specs;
create policy added_supplement_specs_read on public.added_supplement_specs for select to authenticated using (true);

create or replace function private.seed_breeder_profiles(p_data jsonb)
returns jsonb
language plpgsql
security invoker
set search_path = pg_catalog
as $$
declare
  v_doc jsonb;
  v_profile jsonb;
  v_value jsonb;
  v_supplement jsonb;
  v_source_document_id uuid;
  v_source_version_id uuid;
  v_profile_version_id uuid;
  v_requirement_profile_id uuid;
  v_hash text;
  v_count_profiles integer := 0;
  v_count_values integer := 0;
  v_count_supplements integer := 0;
  v_existing_hash text;
  v_nutrient_id text;
begin
  if jsonb_typeof(p_data->'documents') <> 'array'
     or jsonb_typeof(p_data->'profiles') <> 'array' then
    raise exception 'Seed payload requires documents and profiles arrays' using errcode='22023';
  end if;

  for v_doc in select value from jsonb_array_elements(p_data->'documents')
  loop
    select encode(extensions.digest(convert_to(jsonb_build_object(
      'profiles', coalesce((
        select jsonb_agg(p order by p->>'profile_key')
        from jsonb_array_elements(p_data->'profiles') p
        where p->>'source_id'=v_doc->>'source_id'
      ),'[]'::jsonb),
      'supplements', coalesce((
        select jsonb_agg(s order by s->>'profile_key',s->>'nutrient_id')
        from jsonb_array_elements(coalesce(p_data->'supplements','[]'::jsonb)) s
        where s->>'source_id'=v_doc->>'source_id'
      ),'[]'::jsonb)
    )::text,'UTF8'),'sha256'),'hex') into v_hash;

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
      and version_label=coalesce((
        select min(p->>'version_label')
        from jsonb_array_elements(p_data->'profiles') p
        where p->>'source_id'=v_doc->>'source_id'
      ),'unversioned')
    limit 1;

    if v_source_version_id is not null then
      if v_existing_hash <> v_hash then
        raise exception 'Source version hash mismatch for %; create a new source version instead of overwriting',
          v_doc->>'source_id' using errcode='55000';
      end if;
    else
      insert into public.source_versions(
        source_document_id,version_label,retrieved_at,sha256,locator,approval_status,hash_scope
      ) values (
        v_source_document_id,
        coalesce((select min(p->>'version_label') from jsonb_array_elements(p_data->'profiles') p where p->>'source_id'=v_doc->>'source_id'),'unversioned'),
        now(),v_hash,v_doc->>'canonical_url','draft','normalized_extract'
      ) returning source_version_id into v_source_version_id;
    end if;
  end loop;

  for v_profile in select value from jsonb_array_elements(p_data->'profiles')
  loop
    select sv.source_version_id into v_source_version_id
    from public.source_versions sv
    join public.source_documents sd on sd.source_document_id=sv.source_document_id
    where sd.source_id=v_profile->>'source_id'
      and sv.version_label=v_profile->>'version_label'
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
    where profile_version_id=v_profile_version_id
      and policy_label=v_profile->>'policy_label'
    limit 1;

    if v_requirement_profile_id is null then
      insert into public.requirement_profiles(
        profile_version_id,source_version_id,evidence_class,policy_label,approval_status,
        scope,market_weight_min_g,market_weight_max_g,market_class,priority,source_selection_note
      ) values (
        v_profile_version_id,v_source_version_id,'breeder_recommendation',
        v_profile->>'policy_label','draft',coalesce(v_profile->'scope','{}'::jsonb),
        nullif(v_profile->>'market_weight_min_g','')::numeric,
        nullif(v_profile->>'market_weight_max_g','')::numeric,
        nullif(v_profile->>'market_class',''),coalesce((v_profile->>'priority')::integer,100),
        v_profile->>'source_selection_note'
      ) returning requirement_profile_id into v_requirement_profile_id;
      v_count_profiles := v_count_profiles + 1;

      for v_value in select value from jsonb_array_elements(v_profile->'values')
      loop
        v_nutrient_id := v_value->>'nutrient_id';
        insert into public.nutrient_definitions(nutrient_id,canonical_name,unit_dimension,description)
        values (
          v_nutrient_id,
          case v_nutrient_id
            when 'ME' then 'Metabolizable energy'
            when 'AMEn' then 'Nitrogen-corrected apparent metabolizable energy'
            when 'LYSINE' then 'Lysine'
            when 'MET_CYS' then 'Methionine + cystine'
            when 'METHIONINE' then 'Methionine'
            when 'THREONINE' then 'Threonine'
            when 'VALINE' then 'Valine'
            when 'ISOLEUCINE' then 'Isoleucine'
            when 'ARGININE' then 'Arginine'
            when 'TRYPTOPHAN' then 'Tryptophan'
            when 'LEUCINE' then 'Leucine'
            when 'CRUDE_PROTEIN' then 'Crude protein'
            when 'CALCIUM_TOTAL' then 'Total calcium'
            when 'PHOSPHORUS_AVAILABLE' then 'Available phosphorus'
            when 'MAGNESIUM' then 'Magnesium'
            when 'SODIUM' then 'Sodium'
            when 'CHLORIDE' then 'Chloride'
            when 'POTASSIUM' then 'Potassium'
            when 'CHOLINE' then 'Choline'
            when 'LINOLEIC_ACID' then 'Linoleic acid'
            else v_nutrient_id
          end,
          case when v_nutrient_id in ('ME','AMEn') then 'energy' else 'concentration' end,
          'Versioned manufacturer specification; basis and digestibility system are stored on each requirement value.'
        ) on conflict (nutrient_id) do nothing;

        insert into public.requirement_values(
          requirement_profile_id,nutrient_id,age_day_min,age_day_max,
          lower_value,target_value,upper_value,unit,basis,digestibility_system,
          energy_system,source_locator,phase_code,constraint_role,
          ratio_energy_nutrient_id,ratio_numerator_unit,ratio_denominator_unit
        ) values (
          v_requirement_profile_id,v_nutrient_id,
          nullif(v_value->>'age_day_min','')::integer,nullif(v_value->>'age_day_max','')::integer,
          nullif(v_value->>'lower_value','')::numeric,nullif(v_value->>'target_value','')::numeric,
          nullif(v_value->>'upper_value','')::numeric,v_value->>'unit',v_value->>'basis',
          nullif(v_value->>'digestibility_system',''),nullif(v_value->>'energy_system',''),
          v_value->>'source_locator',v_value->>'phase_code',
          coalesce(v_value->>'constraint_role','constraint'),
          nullif(v_value->>'ratio_energy_nutrient_id',''),
          nullif(v_value->>'ratio_numerator_unit',''),
          nullif(v_value->>'ratio_denominator_unit','')
        );
        v_count_values := v_count_values + 1;
      end loop;
    end if;
  end loop;

  for v_supplement in select value from jsonb_array_elements(coalesce(p_data->'supplements','[]'::jsonb))
  loop
    select sv.source_version_id into v_source_version_id
    from public.source_versions sv
    join public.source_documents sd on sd.source_document_id=sv.source_document_id
    where sd.source_id=v_supplement->>'source_id'
      and sv.version_label=v_supplement->>'version_label'
    limit 1;
    select spv.profile_version_id into v_profile_version_id
    from public.strain_profile_versions spv
    where spv.strain_profile_id=v_supplement->>'strain_profile_id'
      and spv.source_version_id=v_source_version_id
      and spv.version_label=v_supplement->>'version_label'
    limit 1;

    insert into public.added_supplement_specs(
      profile_version_id,source_version_id,nutrient_id,age_day_min,age_day_max,
      value,unit,basis,source_locator,scope,approval_status
    ) values (
      v_profile_version_id,v_source_version_id,v_supplement->>'nutrient_id',
      nullif(v_supplement->>'age_day_min','')::integer,
      nullif(v_supplement->>'age_day_max','')::integer,
      (v_supplement->>'value')::numeric,v_supplement->>'unit',
      coalesce(v_supplement->>'basis','added_per_kg_feed'),
      v_supplement->>'source_locator',coalesce(v_supplement->'scope','{}'::jsonb),'draft'
    );
    v_count_supplements := v_count_supplements + 1;
  end loop;

  return jsonb_build_object(
    'profiles_inserted',v_count_profiles,
    'requirement_values_inserted',v_count_values,
    'added_supplement_specs_inserted',v_count_supplements,
    'status','draft_pending_expert_approval'
  );
end;
$$;
revoke all on function private.seed_breeder_profiles(jsonb) from public, anon, authenticated;
grant execute on function private.seed_breeder_profiles(jsonb) to service_role;
