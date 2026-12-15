-- Stage 8.1: tenant-scoped inventory sites, immutable stock ledger and reservations.
-- Stock is stored in kilograms. All quantity conversion happens at the API boundary.
-- Corrections are compensating movements; inventory ledger rows are never updated/deleted.

alter table public.ingredient_lots
  add column if not exists expiry_date date,
  add column if not exists received_date date;

create index if not exists ingredient_lots_tenant_expiry_idx
  on public.ingredient_lots (tenant_id, expiry_date, lot_id)
  where deleted_at is null;

create table if not exists public.inventory_sites (
  site_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references public.tenants(tenant_id) on delete restrict,
  site_code text not null check (site_code ~ '^[A-Z0-9_-]{1,32}$'),
  site_name text not null check (length(btrim(site_name)) between 2 and 120),
  timezone text not null default 'Asia/Tehran',
  status text not null default 'active' check (status in ('active', 'inactive')),
  operation_id uuid not null,
  created_by uuid,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  deleted_at timestamptz,
  record_version integer not null default 1 check (record_version > 0),
  constraint inventory_sites_tenant_site_unique unique (tenant_id, site_id),
  constraint inventory_sites_tenant_code_unique unique (tenant_id, site_code),
  constraint inventory_sites_tenant_operation_unique unique (tenant_id, operation_id)
);

create table if not exists public.inventory_movements (
  movement_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references public.tenants(tenant_id) on delete restrict,
  site_id uuid not null,
  lot_id uuid not null,
  movement_type text not null check (
    movement_type in ('receipt', 'adjustment_in', 'adjustment_out', 'consumption', 'return')
  ),
  quantity_kg numeric(18,6) not null check (quantity_kg > 0 and quantity_kg < 1000000000000),
  operation_id uuid not null,
  reference_type text,
  reference_id uuid,
  notes text check (notes is null or length(notes) <= 2000),
  metadata jsonb not null default '{}'::jsonb check (jsonb_typeof(metadata) = 'object'),
  occurred_at timestamptz not null default now(),
  created_by uuid not null,
  created_at timestamptz not null default now(),
  constraint inventory_movements_tenant_site_fk
    foreign key (tenant_id, site_id) references public.inventory_sites(tenant_id, site_id) on delete restrict,
  constraint inventory_movements_tenant_lot_fk
    foreign key (tenant_id, lot_id) references public.ingredient_lots(tenant_id, lot_id) on delete restrict,
  constraint inventory_movements_tenant_operation_unique unique (tenant_id, operation_id),
  constraint inventory_movements_tenant_movement_unique unique (tenant_id, movement_id)
);

create index if not exists inventory_movements_tenant_site_lot_time_idx
  on public.inventory_movements (tenant_id, site_id, lot_id, occurred_at, movement_id);
create index if not exists inventory_movements_tenant_lot_type_idx
  on public.inventory_movements (tenant_id, lot_id, movement_type);

create table if not exists public.inventory_reservations (
  reservation_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references public.tenants(tenant_id) on delete restrict,
  site_id uuid not null,
  lot_id uuid not null,
  quantity_kg numeric(18,6) not null check (quantity_kg > 0 and quantity_kg < 1000000000000),
  operation_id uuid not null,
  release_operation_id uuid,
  released_by uuid,
  reference_type text not null default 'manual',
  reference_id uuid,
  status text not null default 'reserved' check (status in ('reserved', 'released', 'consumed', 'expired')),
  reserved_by uuid not null,
  expires_at timestamptz,
  consumed_movement_id uuid,
  record_version integer not null default 1 check (record_version > 0),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint inventory_reservations_tenant_site_fk
    foreign key (tenant_id, site_id) references public.inventory_sites(tenant_id, site_id) on delete restrict,
  constraint inventory_reservations_tenant_lot_fk
    foreign key (tenant_id, lot_id) references public.ingredient_lots(tenant_id, lot_id) on delete restrict,
  constraint inventory_reservations_tenant_operation_unique unique (tenant_id, operation_id),
  constraint inventory_reservations_tenant_consumed_movement_fk
    foreign key (tenant_id, consumed_movement_id)
    references public.inventory_movements(tenant_id, movement_id) on delete restrict
);

create unique index if not exists inventory_reservations_release_operation_unique
  on public.inventory_reservations (tenant_id, release_operation_id)
  where release_operation_id is not null;
create index if not exists inventory_reservations_tenant_site_lot_status_idx
  on public.inventory_reservations (tenant_id, site_id, lot_id, status, expires_at);

create or replace view public.inventory_lot_balances
with (security_invoker = true)
as
with movement_totals as (
  select
    tenant_id,
    site_id,
    lot_id,
    sum(case
      when movement_type in ('receipt', 'adjustment_in', 'return') then quantity_kg
      else -quantity_kg
    end)::numeric(18,6) as on_hand_kg
  from public.inventory_movements
  group by tenant_id, site_id, lot_id
),
reservation_totals as (
  select
    tenant_id,
    site_id,
    lot_id,
    sum(quantity_kg)::numeric(18,6) as reserved_kg
  from public.inventory_reservations
  where status = 'reserved'
    and (expires_at is null or expires_at > now())
  group by tenant_id, site_id, lot_id
)
select
  s.tenant_id,
  s.site_id,
  s.site_code,
  s.site_name,
  l.lot_id,
  l.ingredient_id,
  l.lot_code,
  l.expiry_date,
  (l.status = 'verified' and l.coa_review_status = 'approved'
    and (l.expiry_date is null or l.expiry_date >= current_date)) as reservable,
  coalesce(m.on_hand_kg, 0)::numeric(18,6) as on_hand_kg,
  coalesce(r.reserved_kg, 0)::numeric(18,6) as reserved_kg,
  (coalesce(m.on_hand_kg, 0) - coalesce(r.reserved_kg, 0))::numeric(18,6) as available_kg
from public.inventory_sites s
join public.ingredient_lots l
  on l.tenant_id = s.tenant_id and l.deleted_at is null
left join movement_totals m
  on m.tenant_id = s.tenant_id and m.site_id = s.site_id and m.lot_id = l.lot_id
left join reservation_totals r
  on r.tenant_id = s.tenant_id and r.site_id = s.site_id and r.lot_id = l.lot_id
where s.deleted_at is null and s.status = 'active';

create or replace function private.adineh_actor_has_tenant_role(
  p_tenant_id uuid,
  p_actor_user_id uuid,
  p_roles text[]
)
returns boolean
language sql
stable
security definer
set search_path = pg_catalog
as $function$
  select p_tenant_id is not null
    and p_actor_user_id is not null
    and exists (
      select 1
      from public.tenant_memberships tm
      where tm.tenant_id = p_tenant_id
        and tm.user_id = p_actor_user_id
        and tm.is_active = true
        and tm.role = any(p_roles)
    );
$function$;

create or replace function private.adineh_reject_inventory_movement_mutation()
returns trigger
language plpgsql
set search_path = pg_catalog
as $function$
begin
  raise exception 'Inventory movements are immutable; append a compensating movement'
    using errcode = '55000';
end;
$function$;

drop trigger if exists inventory_movements_immutable on public.inventory_movements;
create trigger inventory_movements_immutable
before update or delete on public.inventory_movements
for each row execute function private.adineh_reject_inventory_movement_mutation();

create or replace function public.adineh_create_inventory_site(
  p_tenant_id uuid,
  p_actor_user_id uuid,
  p_site_code text,
  p_site_name text,
  p_operation_id uuid,
  p_timezone text default 'Asia/Tehran'
)
returns jsonb
language plpgsql
security definer
set search_path = pg_catalog
as $function$
declare
  v_row public.inventory_sites%rowtype;
begin
  if not private.adineh_actor_has_tenant_role(
    p_tenant_id, p_actor_user_id, array['owner','nutritionist','farm_manager']::text[]
  ) then
    raise exception 'Inventory site actor is not authorized for this tenant' using errcode = '42501';
  end if;
  if p_operation_id is null or p_site_code is null or p_site_code !~ '^[A-Z0-9_-]{1,32}$'
     or p_site_name is null or length(btrim(p_site_name)) not between 2 and 120 then
    raise exception 'Inventory site input is invalid' using errcode = '22023';
  end if;

  select * into v_row
  from public.inventory_sites
  where tenant_id = p_tenant_id and operation_id = p_operation_id
  for update;
  if found then
    if v_row.site_code = p_site_code and v_row.site_name = p_site_name
       and v_row.timezone = coalesce(nullif(p_timezone, ''), 'Asia/Tehran')
       and v_row.created_by = p_actor_user_id then
      return to_jsonb(v_row);
    end if;
    raise exception 'Inventory site idempotency key was reused with different input' using errcode = '23505';
  end if;

  insert into public.inventory_sites (
    tenant_id, site_code, site_name, timezone, operation_id, created_by
  ) values (
    p_tenant_id, p_site_code, btrim(p_site_name), coalesce(nullif(p_timezone, ''), 'Asia/Tehran'),
    p_operation_id, p_actor_user_id
  )
  returning * into v_row;
  return to_jsonb(v_row);
end;
$function$;

create or replace function public.adineh_record_inventory_movement(
  p_tenant_id uuid,
  p_actor_user_id uuid,
  p_site_id uuid,
  p_lot_id uuid,
  p_movement_type text,
  p_quantity_kg numeric,
  p_operation_id uuid,
  p_reference_type text default null,
  p_reference_id uuid default null,
  p_notes text default null,
  p_occurred_at timestamptz default now()
)
returns jsonb
language plpgsql
security definer
set search_path = pg_catalog
as $function$
declare
  v_row public.inventory_movements%rowtype;
  v_on_hand numeric(18,6);
  v_reserved numeric(18,6);
begin
  if not private.adineh_actor_has_tenant_role(
    p_tenant_id, p_actor_user_id, array['owner','nutritionist','farm_manager']::text[]
  ) then
    raise exception 'Inventory movement actor is not authorized for this tenant' using errcode = '42501';
  end if;
  if p_movement_type is null or p_movement_type not in ('receipt','adjustment_in','adjustment_out','return')
     or p_quantity_kg is null or p_quantity_kg <= 0 or p_quantity_kg >= 1000000000000
     or p_operation_id is null then
    raise exception 'Inventory movement input is invalid' using errcode = '22023';
  end if;

  select * into v_row
  from public.inventory_movements
  where tenant_id = p_tenant_id and operation_id = p_operation_id
  for update;
  if found then
    if v_row.site_id = p_site_id and v_row.lot_id = p_lot_id
       and v_row.movement_type = p_movement_type and v_row.quantity_kg = p_quantity_kg
       and v_row.reference_type is not distinct from p_reference_type
       and v_row.reference_id is not distinct from p_reference_id
       and v_row.created_by = p_actor_user_id then
      return to_jsonb(v_row);
    end if;
    raise exception 'Inventory movement idempotency key was reused with different input' using errcode = '23505';
  end if;

  perform 1 from public.inventory_sites
  where tenant_id = p_tenant_id and site_id = p_site_id
    and status = 'active' and deleted_at is null
  for update;
  if not found then
    raise exception 'Inventory site is unavailable for this tenant' using errcode = '23503';
  end if;

  perform 1 from public.ingredient_lots
  where tenant_id = p_tenant_id and lot_id = p_lot_id and deleted_at is null
  for update;
  if not found then
    raise exception 'Ingredient lot is unavailable for this tenant' using errcode = '23503';
  end if;

  if p_movement_type = 'adjustment_out' then
    select coalesce(sum(case
      when movement_type in ('receipt','adjustment_in','return') then quantity_kg
      else -quantity_kg
    end), 0)
    into v_on_hand
    from public.inventory_movements
    where tenant_id = p_tenant_id and site_id = p_site_id and lot_id = p_lot_id;

    select coalesce(sum(quantity_kg), 0)
    into v_reserved
    from public.inventory_reservations
    where tenant_id = p_tenant_id and site_id = p_site_id and lot_id = p_lot_id
      and status = 'reserved' and (expires_at is null or expires_at > now());

    if v_on_hand - v_reserved < p_quantity_kg then
      raise exception 'Adjustment would reduce free stock below zero' using errcode = '23514';
    end if;
  end if;

  insert into public.inventory_movements (
    tenant_id, site_id, lot_id, movement_type, quantity_kg, operation_id,
    reference_type, reference_id, notes, occurred_at, created_by
  ) values (
    p_tenant_id, p_site_id, p_lot_id, p_movement_type, p_quantity_kg, p_operation_id,
    p_reference_type, p_reference_id, p_notes, coalesce(p_occurred_at, now()), p_actor_user_id
  )
  returning * into v_row;
  return to_jsonb(v_row);
end;
$function$;

create or replace function public.adineh_reserve_inventory_stock(
  p_tenant_id uuid,
  p_actor_user_id uuid,
  p_site_id uuid,
  p_lot_id uuid,
  p_quantity_kg numeric,
  p_operation_id uuid,
  p_reference_type text default 'manual',
  p_reference_id uuid default null,
  p_expires_at timestamptz default null
)
returns jsonb
language plpgsql
security definer
set search_path = pg_catalog
as $function$
declare
  v_row public.inventory_reservations%rowtype;
  v_lot public.ingredient_lots%rowtype;
  v_on_hand numeric(18,6);
  v_reserved numeric(18,6);
begin
  if not private.adineh_actor_has_tenant_role(
    p_tenant_id, p_actor_user_id, array['owner','nutritionist','farm_manager']::text[]
  ) then
    raise exception 'Inventory reservation actor is not authorized for this tenant' using errcode = '42501';
  end if;
  if p_quantity_kg is null or p_quantity_kg <= 0 or p_quantity_kg >= 1000000000000
     or p_operation_id is null or (p_expires_at is not null and p_expires_at <= now()) then
    raise exception 'Inventory reservation input is invalid' using errcode = '22023';
  end if;

  select * into v_row
  from public.inventory_reservations
  where tenant_id = p_tenant_id and operation_id = p_operation_id
  for update;
  if found then
    if v_row.site_id = p_site_id and v_row.lot_id = p_lot_id and v_row.quantity_kg = p_quantity_kg
       and v_row.reference_type = coalesce(nullif(p_reference_type, ''), 'manual')
       and v_row.reference_id is not distinct from p_reference_id
       and v_row.expires_at is not distinct from p_expires_at
       and v_row.reserved_by = p_actor_user_id then
      return to_jsonb(v_row);
    end if;
    raise exception 'Inventory reservation idempotency key was reused with different input' using errcode = '23505';
  end if;

  perform 1 from public.inventory_sites
  where tenant_id = p_tenant_id and site_id = p_site_id
    and status = 'active' and deleted_at is null
  for update;
  if not found then
    raise exception 'Inventory site is unavailable for this tenant' using errcode = '23503';
  end if;

  select * into v_lot
  from public.ingredient_lots
  where tenant_id = p_tenant_id and lot_id = p_lot_id and deleted_at is null
  for update;
  if not found then
    raise exception 'Ingredient lot is unavailable for this tenant' using errcode = '23503';
  end if;
  if v_lot.status <> 'verified' or v_lot.coa_review_status <> 'approved'
     or (v_lot.expiry_date is not null and v_lot.expiry_date < current_date) then
    raise exception 'Only verified, COA-approved and non-expired lots can be reserved' using errcode = '23514';
  end if;

  select coalesce(sum(case
    when movement_type in ('receipt','adjustment_in','return') then quantity_kg
    else -quantity_kg
  end), 0)
  into v_on_hand
  from public.inventory_movements
  where tenant_id = p_tenant_id and site_id = p_site_id and lot_id = p_lot_id;

  select coalesce(sum(quantity_kg), 0)
  into v_reserved
  from public.inventory_reservations
  where tenant_id = p_tenant_id and site_id = p_site_id and lot_id = p_lot_id
    and status = 'reserved' and (expires_at is null or expires_at > now());

  if v_on_hand - v_reserved < p_quantity_kg then
    raise exception 'Insufficient available inventory for reservation' using errcode = '23514';
  end if;

  insert into public.inventory_reservations (
    tenant_id, site_id, lot_id, quantity_kg, operation_id,
    reference_type, reference_id, status, reserved_by, expires_at
  ) values (
    p_tenant_id, p_site_id, p_lot_id, p_quantity_kg, p_operation_id,
    coalesce(nullif(p_reference_type, ''), 'manual'), p_reference_id,
    'reserved', p_actor_user_id, p_expires_at
  )
  returning * into v_row;
  return to_jsonb(v_row);
end;
$function$;

create or replace function public.adineh_release_inventory_reservation(
  p_tenant_id uuid,
  p_actor_user_id uuid,
  p_reservation_id uuid,
  p_operation_id uuid
)
returns jsonb
language plpgsql
security definer
set search_path = pg_catalog
as $function$
declare
  v_row public.inventory_reservations%rowtype;
begin
  if not private.adineh_actor_has_tenant_role(
    p_tenant_id, p_actor_user_id, array['owner','nutritionist','farm_manager']::text[]
  ) then
    raise exception 'Inventory reservation actor is not authorized for this tenant' using errcode = '42501';
  end if;
  if p_operation_id is null then
    raise exception 'Release operation ID is required' using errcode = '22023';
  end if;

  select * into v_row
  from public.inventory_reservations
  where tenant_id = p_tenant_id and reservation_id = p_reservation_id
  for update;
  if not found then
    raise exception 'Inventory reservation was not found for this tenant' using errcode = 'P0002';
  end if;
  if v_row.status = 'released' and v_row.release_operation_id = p_operation_id
     and v_row.released_by = p_actor_user_id then
    return to_jsonb(v_row);
  end if;
  if v_row.status <> 'reserved' then
    raise exception 'Only active reservations can be released' using errcode = '23514';
  end if;

  update public.inventory_reservations
  set status = 'released', release_operation_id = p_operation_id,
      released_by = p_actor_user_id,
      record_version = record_version + 1, updated_at = now()
  where tenant_id = p_tenant_id and reservation_id = p_reservation_id
  returning * into v_row;
  return to_jsonb(v_row);
end;
$function$;

create or replace function public.adineh_consume_inventory_reservation(
  p_tenant_id uuid,
  p_actor_user_id uuid,
  p_reservation_id uuid,
  p_operation_id uuid,
  p_occurred_at timestamptz default now()
)
returns jsonb
language plpgsql
security definer
set search_path = pg_catalog
as $function$
declare
  v_reservation public.inventory_reservations%rowtype;
  v_movement public.inventory_movements%rowtype;
begin
  if not private.adineh_actor_has_tenant_role(
    p_tenant_id, p_actor_user_id, array['owner','nutritionist','farm_manager']::text[]
  ) then
    raise exception 'Inventory consumption actor is not authorized for this tenant' using errcode = '42501';
  end if;
  if p_operation_id is null then
    raise exception 'Consumption operation ID is required' using errcode = '22023';
  end if;

  select * into v_movement
  from public.inventory_movements
  where tenant_id = p_tenant_id and operation_id = p_operation_id
  for update;
  if found then
    if v_movement.movement_type = 'consumption'
       and v_movement.reference_type = 'reservation'
       and v_movement.reference_id = p_reservation_id
       and v_movement.created_by = p_actor_user_id then
      select * into v_reservation
      from public.inventory_reservations
      where tenant_id = p_tenant_id and reservation_id = p_reservation_id;
      return jsonb_build_object(
        'reservation', to_jsonb(v_reservation),
        'movement', to_jsonb(v_movement)
      );
    end if;
    raise exception 'Consumption idempotency key was reused with different input' using errcode = '23505';
  end if;

  select * into v_reservation
  from public.inventory_reservations
  where tenant_id = p_tenant_id and reservation_id = p_reservation_id
  for update;
  if not found then
    raise exception 'Inventory reservation was not found for this tenant' using errcode = 'P0002';
  end if;
  if v_reservation.status <> 'reserved'
     or (v_reservation.expires_at is not null and v_reservation.expires_at <= now()) then
    raise exception 'Only active non-expired reservations can be consumed' using errcode = '23514';
  end if;

  perform 1 from public.inventory_sites
  where tenant_id = p_tenant_id and site_id = v_reservation.site_id
    and status = 'active' and deleted_at is null
  for update;
  if not found then
    raise exception 'Inventory site is unavailable for this tenant' using errcode = '23503';
  end if;
  perform 1 from public.ingredient_lots
  where tenant_id = p_tenant_id and lot_id = v_reservation.lot_id and deleted_at is null
  for update;
  if not found then
    raise exception 'Ingredient lot is unavailable for this tenant' using errcode = '23503';
  end if;

  insert into public.inventory_movements (
    tenant_id, site_id, lot_id, movement_type, quantity_kg, operation_id,
    reference_type, reference_id, occurred_at, created_by
  ) values (
    p_tenant_id, v_reservation.site_id, v_reservation.lot_id, 'consumption',
    v_reservation.quantity_kg, p_operation_id, 'reservation', p_reservation_id,
    coalesce(p_occurred_at, now()), p_actor_user_id
  )
  returning * into v_movement;

  update public.inventory_reservations
  set status = 'consumed', consumed_movement_id = v_movement.movement_id,
      record_version = record_version + 1, updated_at = now()
  where tenant_id = p_tenant_id and reservation_id = p_reservation_id
  returning * into v_reservation;

  return jsonb_build_object(
    'reservation', to_jsonb(v_reservation),
    'movement', to_jsonb(v_movement)
  );
end;
$function$;

alter table public.inventory_sites enable row level security;
alter table public.inventory_movements enable row level security;
alter table public.inventory_reservations enable row level security;

drop policy if exists inventory_sites_read on public.inventory_sites;
create policy inventory_sites_read on public.inventory_sites
for select to authenticated
using (private.adineh_is_tenant_member(tenant_id));

drop policy if exists inventory_movements_read on public.inventory_movements;
create policy inventory_movements_read on public.inventory_movements
for select to authenticated
using (private.adineh_is_tenant_member(tenant_id));

drop policy if exists inventory_reservations_read on public.inventory_reservations;
create policy inventory_reservations_read on public.inventory_reservations
for select to authenticated
using (private.adineh_is_tenant_member(tenant_id));

grant select on public.inventory_sites, public.inventory_movements, public.inventory_reservations to authenticated;
grant select on public.inventory_lot_balances to authenticated, service_role;
grant all on public.inventory_sites, public.inventory_movements, public.inventory_reservations to service_role;

revoke all on function private.adineh_actor_has_tenant_role(uuid,uuid,text[]) from public, anon, authenticated;
revoke all on function private.adineh_reject_inventory_movement_mutation() from public, anon, authenticated;

revoke all on function public.adineh_create_inventory_site(uuid,uuid,text,text,uuid,text) from public, anon, authenticated;
revoke all on function public.adineh_record_inventory_movement(uuid,uuid,uuid,uuid,text,numeric,uuid,text,uuid,text,timestamptz) from public, anon, authenticated;
revoke all on function public.adineh_reserve_inventory_stock(uuid,uuid,uuid,uuid,numeric,uuid,text,uuid,timestamptz) from public, anon, authenticated;
revoke all on function public.adineh_release_inventory_reservation(uuid,uuid,uuid,uuid) from public, anon, authenticated;
revoke all on function public.adineh_consume_inventory_reservation(uuid,uuid,uuid,uuid,timestamptz) from public, anon, authenticated;

grant execute on function public.adineh_create_inventory_site(uuid,uuid,text,text,uuid,text) to service_role;
grant execute on function public.adineh_record_inventory_movement(uuid,uuid,uuid,uuid,text,numeric,uuid,text,uuid,text,timestamptz) to service_role;
grant execute on function public.adineh_reserve_inventory_stock(uuid,uuid,uuid,uuid,numeric,uuid,text,uuid,timestamptz) to service_role;
grant execute on function public.adineh_release_inventory_reservation(uuid,uuid,uuid,uuid) to service_role;
grant execute on function public.adineh_consume_inventory_reservation(uuid,uuid,uuid,uuid,timestamptz) to service_role;
