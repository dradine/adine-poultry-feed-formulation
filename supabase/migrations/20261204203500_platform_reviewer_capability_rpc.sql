-- Service-role-only capability check so the UI can hide global source review controls from ordinary workspace owners.
create or replace function public.adineh_is_platform_source_reviewer(p_actor_user_id uuid)
returns boolean
language sql stable security invoker
set search_path=pg_catalog
as $$
  select private.adineh_actor_is_platform_source_reviewer(p_actor_user_id);
$$;
revoke all on function public.adineh_is_platform_source_reviewer(uuid) from public,anon,authenticated;
grant execute on function public.adineh_is_platform_source_reviewer(uuid) to service_role;
