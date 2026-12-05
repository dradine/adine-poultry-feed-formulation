create or replace function private.adineh_validate_ingredient_use_policy_supersession()
returns trigger
language plpgsql
security definer
set search_path=pg_catalog
as $$
declare
  v_previous public.ingredient_use_policies%rowtype;
begin
  if exists (
    select 1
    from jsonb_array_elements_text(new.scope->'strain_profile_ids') as requested(strain_id)
    where not exists (
      select 1 from public.strain_profiles sp
      where sp.strain_profile_id=requested.strain_id
    )
  ) then
    raise exception 'Every ingredient policy strain_profile_id must exist in the canonical strain registry'
      using errcode='23503';
  end if;

  if new.supersedes_policy_id is null then
    return new;
  end if;
  select * into v_previous
  from public.ingredient_use_policies
  where policy_id=new.supersedes_policy_id
  for update;
  if not found
     or v_previous.ingredient_id<>new.ingredient_id
     or v_previous.approval_status<>'approved'
     or v_previous.scope_fingerprint<>new.scope_fingerprint then
    raise exception 'A superseded policy must be approved for the same ingredient and identical scope fingerprint'
      using errcode='23514';
  end if;
  return new;
end;
$$;
