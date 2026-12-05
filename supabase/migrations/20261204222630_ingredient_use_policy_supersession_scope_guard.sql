create or replace function private.adineh_validate_ingredient_use_policy_supersession()
returns trigger
language plpgsql
security definer
set search_path=pg_catalog
as $$
declare
  v_previous public.ingredient_use_policies%rowtype;
begin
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
revoke all on function private.adineh_validate_ingredient_use_policy_supersession()
  from public, anon, authenticated, service_role;
drop trigger if exists ingredient_use_policy_supersession_guard on public.ingredient_use_policies;
create trigger ingredient_use_policy_supersession_guard
before insert on public.ingredient_use_policies
for each row execute function private.adineh_validate_ingredient_use_policy_supersession();
