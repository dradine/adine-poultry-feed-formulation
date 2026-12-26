create table if not exists public.tenant_ration_compositions (
  composition_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references public.tenants(tenant_id) on delete restrict,
  composition_key text not null default 'working',
  composition_name text not null default 'ترکیب فعلی',
  batch_size_kg numeric not null check (batch_size_kg > 0),
  rows jsonb not null default '[]'::jsonb check (jsonb_typeof(rows) = 'array'),
  record_version integer not null default 1 check (record_version > 0),
  created_by uuid not null default auth.uid() references auth.users(id) on delete restrict,
  updated_by uuid not null default auth.uid() references auth.users(id) on delete restrict,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (tenant_id, composition_key)
);
create or replace function private.version_tenant_ration_composition()
returns trigger language plpgsql set search_path = pg_catalog as $$
begin
  if tg_op = 'UPDATE' then
    new.record_version := old.record_version + 1;
    new.updated_at := now();
    new.updated_by := auth.uid();
  end if;
  return new;
end;
$$;
drop trigger if exists tenant_ration_composition_version on public.tenant_ration_compositions;
create trigger tenant_ration_composition_version before update on public.tenant_ration_compositions
for each row execute function private.version_tenant_ration_composition();
alter table public.tenant_ration_compositions enable row level security;
alter table public.tenant_ration_compositions force row level security;
drop policy if exists tenant_ration_compositions_member_read on public.tenant_ration_compositions;
create policy tenant_ration_compositions_member_read on public.tenant_ration_compositions
for select to authenticated using (private.adineh_is_tenant_member(tenant_id));
drop policy if exists tenant_ration_compositions_author_insert on public.tenant_ration_compositions;
create policy tenant_ration_compositions_author_insert on public.tenant_ration_compositions
for insert to authenticated with check (
  created_by = auth.uid() and updated_by = auth.uid()
  and private.adineh_has_tenant_role(tenant_id, array['owner','nutritionist','farm_manager'])
);
drop policy if exists tenant_ration_compositions_author_update on public.tenant_ration_compositions;
create policy tenant_ration_compositions_author_update on public.tenant_ration_compositions
for update to authenticated using (
  private.adineh_has_tenant_role(tenant_id, array['owner','nutritionist','farm_manager'])
) with check (
  private.adineh_has_tenant_role(tenant_id, array['owner','nutritionist','farm_manager'])
);
revoke all on public.tenant_ration_compositions from anon, authenticated;
grant select, insert, update on public.tenant_ration_compositions to authenticated;
grant all on public.tenant_ration_compositions to service_role;