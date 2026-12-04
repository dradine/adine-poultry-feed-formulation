revoke all on table public.ingredient_use_policies from anon, authenticated, service_role;
grant select on table public.ingredient_use_policies to service_role;
