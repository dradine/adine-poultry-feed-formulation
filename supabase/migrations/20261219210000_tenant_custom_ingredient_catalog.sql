-- Tenant-owned ingredient identities. These never modify the global scientific catalog.
create table if not exists public.tenant_ingredients (
  tenant_ingredient_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references public.tenants(tenant_id) on delete restrict,
  ingredient_code text not null,
  canonical_name text not null check (length(btrim(canonical_name)) > 0),
  ingredient_group text not null check (ingredient_group in (
    'base_ingredients','minerals','amino_acids','concentrates','premixes','additives','other'
  )),
  grade text,
  manufacturer text,
  sku text,
  aliases text[] not null default '{}',
  nutrient_profile jsonb not null default '{}'::jsonb,
  scientific_status text not null default 'nutrient_profile_missing'
    check (scientific_status in ('nutrient_profile_missing','awaiting_review','research_only','restricted')),
  record_version integer not null default 1 check (record_version > 0),
  created_by uuid not null default auth.uid() references auth.users(id) on delete restrict,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  archived_at timestamptz,
  unique (tenant_id, tenant_ingredient_id),
  unique (tenant_id, ingredient_code)
);

create index if not exists tenant_ingredients_tenant_active_name_idx
  on public.tenant_ingredients (tenant_id, lower(canonical_name))
  where archived_at is null;

create table if not exists public.tenant_ingredient_revisions (
  revision_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null,
  tenant_ingredient_id uuid not null,
  record_version integer not null,
  change_kind text not null check (change_kind in ('created','updated','archived','restored')),
  snapshot jsonb not null,
  changed_by uuid not null default auth.uid() references auth.users(id) on delete restrict,
  changed_at timestamptz not null default now(),
  foreign key (tenant_id, tenant_ingredient_id)
    references public.tenant_ingredients(tenant_id, tenant_ingredient_id) on delete restrict,
  unique (tenant_id, tenant_ingredient_id, record_version)
);

create or replace function private.capture_tenant_ingredient_revision()
returns trigger
language plpgsql
security definer
set search_path = pg_catalog, public
as $$
declare
  next_version integer;
  kind text;
begin
  if tg_op = 'INSERT' then
    next_version := 1;
    kind := 'created';
  else
    next_version := old.record_version + 1;
    if old.archived_at is null and new.archived_at is not null then
      kind := 'archived';
    elsif old.archived_at is not null and new.archived_at is null then
      kind := 'restored';
    else
      kind := 'updated';
    end if;
    new.record_version := next_version;
    new.updated_at := now();
  end if;
  insert into public.tenant_ingredient_revisions (
    tenant_id, tenant_ingredient_id, record_version, change_kind, snapshot, changed_by
  ) values (
    new.tenant_id, new.tenant_ingredient_id, next_version, kind, to_jsonb(new), auth.uid()
  );
  return new;
end;
$$;

drop trigger if exists tenant_ingredient_revision_capture on public.tenant_ingredients;
create trigger tenant_ingredient_revision_capture
  before insert or update on public.tenant_ingredients
  for each row execute function private.capture_tenant_ingredient_revision();

alter table public.tenant_ingredients enable row level security;
alter table public.tenant_ingredients force row level security;
alter table public.tenant_ingredient_revisions enable row level security;
alter table public.tenant_ingredient_revisions force row level security;

drop policy if exists tenant_ingredients_member_read on public.tenant_ingredients;
create policy tenant_ingredients_member_read on public.tenant_ingredients
  for select to authenticated using (private.adineh_is_tenant_member(tenant_id));

drop policy if exists tenant_ingredients_author_write on public.tenant_ingredients;
create policy tenant_ingredients_author_write on public.tenant_ingredients
  for insert to authenticated
  with check (
    created_by = auth.uid()
    and private.adineh_has_tenant_role(tenant_id, array['owner','nutritionist','farm_manager'])
  );

drop policy if exists tenant_ingredients_author_update on public.tenant_ingredients;
create policy tenant_ingredients_author_update on public.tenant_ingredients
  for update to authenticated
  using (private.adineh_has_tenant_role(tenant_id, array['owner','nutritionist','farm_manager']))
  with check (private.adineh_has_tenant_role(tenant_id, array['owner','nutritionist','farm_manager']));

drop policy if exists tenant_ingredient_revisions_member_read on public.tenant_ingredient_revisions;
create policy tenant_ingredient_revisions_member_read on public.tenant_ingredient_revisions
  for select to authenticated using (private.adineh_is_tenant_member(tenant_id));

revoke all on public.tenant_ingredients, public.tenant_ingredient_revisions from anon, authenticated;
grant select, insert, update on public.tenant_ingredients to authenticated;
grant select on public.tenant_ingredient_revisions to authenticated;
grant all on public.tenant_ingredients, public.tenant_ingredient_revisions to service_role;
