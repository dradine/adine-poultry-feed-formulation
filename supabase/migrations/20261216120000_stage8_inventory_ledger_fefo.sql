-- Stage 8: tenant/site-scoped inventory ledger, reservations and FEFO allocation.
-- No client can write stock or reservation records directly. All writes go through
-- backend-only, transactional RPCs. Existing lots without expiry dates are not FEFO-eligible.

alter table public.ingredient_lots
  add column if not exists received_on date,
  add column if not exists expires_on date;

alter table public.ingredient_lots
  add constraint ingredient_lots_expiry_after_received
  check (expires_on is null or received_on is null or expires_on >= received_on);

create table public.feed_mill_sites (
  site_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references public.tenants(tenant_id) on delete restrict,
  site_code text not null,
  site_name text not null,
  is_active boolean not null default true,
  created_by uuid references auth.users(id) on delete restrict,
  created_at timestamptz not null default now(),
  unique (tenant_id, site_id),
  unique (tenant_id, site_code),
  check (length(trim(site_code)) between 1 and 80),
  check (length(trim(site_name)) between 1 and 160)
);

create table public.inventory_movements (
  movement_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null,
  site_id uuid not null,
  lot_id uuid not null,
  ingredient_id text not null,
  movement_type text not null check (
    movement_type in ('RECEIPT','ADJUSTMENT_IN','ADJUSTMENT_OUT','CONSUMPTION')
  ),
  quantity_kg numeric(20,6) not null check (
    quantity_kg > 0 and quantity_kg <> 'NaN'::numeric
  ),
  operation_id uuid not null,
  reference_type text,
  reference_id uuid,
  occurred_at timestamptz not null default now(),
  created_by uuid not null references auth.users(id) on delete restrict,
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  foreign key (tenant_id, site_id)
    references public.feed_mill_sites(tenant_id, site_id) on delete restrict,
  foreign key (tenant_id, lot_id)
    references public.ingredient_lots(tenant_id, lot_id) on delete restrict,
  unique (tenant_id, operation_id, lot_id, movement_type)
);

create table public.inventory_reservations (
  reservation_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null,
  site_id uuid not null,
  lot_id uuid not null,
  ingredient_id text not null,
  operation_id uuid not null,
  quantity_kg numeric(20,6) not null check (
    quantity_kg > 0 and quantity_kg <> 'NaN'::numeric
  ),
  status text not null default 'ACTIVE'
    check (status in ('ACTIVE','RELEASED','CONSUMED')),
  reserved_by uuid not null references auth.users(id) on delete restrict,
  reserved_at timestamptz not null default now(),
  released_at timestamptz,
  consumed_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  foreign key (tenant_id, site_id)
    references public.feed_mill_sites(tenant_id, site_id) on delete restrict,
  foreign key (tenant_id, lot_id)
    references public.ingredient_lots(tenant_id, lot_id) on delete restrict,
  unique (tenant_id, site_id, operation_id, ingredient_id, lot_id),
  check (
    (status = 'ACTIVE' and released_at is null and consumed_at is null)
    or (status = 'RELEASED' and released_at is not null and consumed_at is null)
    or (status = 'CONSUMED' and consumed_at is not null and released_at is null)
  )
);

create index inventory_movements_site_lot_time_idx
  on public.inventory_movements(tenant_id, site_id, lot_id, occurred_at desc);
create index inventory_movements_tenant_operation_idx
  on public.inventory_movements(tenant_id, operation_id);
create index inventory_reservations_active_site_lot_idx
  on public.inventory_reservations(tenant_id, site_id, lot_id)
  where status = 'ACTIVE';
create index inventory_reservations_operation_idx
  on public.inventory_reservations(tenant_id, site_id, operation_id, ingredient_id);
create index ingredient_lots_fefo_idx
  on public.ingredient_lots(tenant_id, ingredient_id, expires_on, received_on, created_at)
  where status = 'verified' and deleted_at is null and expires_on is not null;

alter table public.feed_mill_sites enable row level security;
alter table public.inventory_movements enable row level security;
alter table public.inventory_reservations enable row level security;

create policy feed_mill_sites_read on public.feed_mill_sites
  for select to authenticated
  using (private.adineh_is_tenant_member(tenant_id));
create policy inventory_movements_read on public.inventory_movements
  for select to authenticated
  using (private.adineh_is_tenant_member(tenant_id));
create policy inventory_reservations_read on public.inventory_reservations
  for select to authenticated
  using (private.adineh_is_tenant_member(tenant_id));

revoke all on public.feed_mill_sites, public.inventory_movements, public.inventory_reservations from anon;
revoke insert, update, delete, truncate, references, trigger
  on public.feed_mill_sites, public.inventory_movements, public.inventory_reservations
  from authenticated;
grant select on public.feed_mill_sites, public.inventory_movements, public.inventory_reservations to authenticated;
grant all privileges on public.feed_mill_sites, public.inventory_movements, public.inventory_reservations to service_role;

create or replace function private.adineh_inventory_actor_allowed(
  p_tenant_id uuid,
  p_actor_user_id uuid
) returns boolean
language sql stable security invoker
set search_path = pg_catalog, public
as $$
  select exists (
    select 1
    from public.tenant_memberships tm
    where tm.tenant_id = p_tenant_id
      and tm.user_id = p_actor_user_id
      and tm.is_active
      and tm.role in ('owner','nutritionist','farm_manager')
  );
$$;

revoke all on function private.adineh_inventory_actor_allowed(uuid, uuid) from public, anon, authenticated;
grant execute on function private.adineh_inventory_actor_allowed(uuid, uuid) to service_role;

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
  p_occurred_at timestamptz default now(),
  p_metadata jsonb default '{}'::jsonb
) returns jsonb
language plpgsql security invoker
set search_path = pg_catalog, public, private
as $$
declare
  v_lot public.ingredient_lots%rowtype;
  v_existing public.inventory_movements%rowtype;
  v_on_hand numeric(20,6);
  v_reserved numeric(20,6);
  v_available numeric(20,6);
  v_movement_id uuid;
begin
  if coalesce(auth.role(), '') <> 'service_role' then
    raise exception 'service_role_required' using errcode = '42501';
  end if;
  if not private.adineh_inventory_actor_allowed(p_tenant_id, p_actor_user_id) then
    raise exception 'inventory_actor_not_authorized' using errcode = '42501';
  end if;
  if p_movement_type not in ('RECEIPT','ADJUSTMENT_IN','ADJUSTMENT_OUT') then
    raise exception 'unsupported_inventory_movement_type' using errcode = '22023';
  end if;
  if p_quantity_kg is null or p_quantity_kg <= 0 or p_quantity_kg = 'NaN'::numeric then
    raise exception 'quantity_kg_must_be_finite_and_positive' using errcode = '22023';
  end if;
  if p_operation_id is null or p_occurred_at is null then
    raise exception 'operation_id_and_occurred_at_required' using errcode = '22023';
  end if;

  select * into v_lot
  from public.ingredient_lots
  where tenant_id = p_tenant_id and lot_id = p_lot_id
  for update;
  if not found or v_lot.status <> 'verified' or v_lot.deleted_at is not null then
    raise exception 'verified_tenant_lot_required' using errcode = '23514';
  end if;
  if p_movement_type in ('RECEIPT','ADJUSTMENT_IN')
     and (v_lot.expires_on is null or v_lot.received_on is null or v_lot.expires_on < current_date
          or v_lot.received_on > current_date or v_lot.expires_on < v_lot.received_on) then
    raise exception 'non_expired_lot_with_received_and_expiry_dates_required' using errcode = '23514';
  end if;
  if not exists (
    select 1 from public.feed_mill_sites
    where tenant_id = p_tenant_id and site_id = p_site_id and is_active
  ) then
    raise exception 'active_tenant_site_required' using errcode = '23514';
  end if;

  select * into v_existing
  from public.inventory_movements
  where tenant_id = p_tenant_id and operation_id = p_operation_id
    and lot_id = p_lot_id and movement_type = p_movement_type;
  if found then
    if v_existing.site_id <> p_site_id
       or v_existing.ingredient_id <> v_lot.ingredient_id
       or v_existing.quantity_kg <> p_quantity_kg
       or v_existing.reference_type is distinct from p_reference_type
       or v_existing.reference_id is distinct from p_reference_id then
      raise exception 'inventory_operation_idempotency_conflict' using errcode = '23505';
    end if;
    return jsonb_build_object('status','IDEMPOTENT_REPLAY','movement_id',v_existing.movement_id);
  end if;

  if p_movement_type = 'ADJUSTMENT_OUT' then
    select coalesce(sum(
      case when movement_type in ('RECEIPT','ADJUSTMENT_IN') then quantity_kg
           else -quantity_kg end
    ),0) into v_on_hand
    from public.inventory_movements
    where tenant_id = p_tenant_id and site_id = p_site_id and lot_id = p_lot_id;

    select coalesce(sum(quantity_kg),0) into v_reserved
    from public.inventory_reservations
    where tenant_id = p_tenant_id and site_id = p_site_id and lot_id = p_lot_id
      and status = 'ACTIVE';

    v_available := v_on_hand - v_reserved;
    if v_available < p_quantity_kg then
      raise exception 'adjustment_exceeds_unreserved_stock' using errcode = '23514';
    end if;
  end if;

  insert into public.inventory_movements(
    tenant_id,site_id,lot_id,ingredient_id,movement_type,quantity_kg,
    operation_id,reference_type,reference_id,occurred_at,created_by,metadata
  ) values (
    p_tenant_id,p_site_id,p_lot_id,v_lot.ingredient_id,p_movement_type,p_quantity_kg,
    p_operation_id,p_reference_type,p_reference_id,p_occurred_at,p_actor_user_id,
    coalesce(p_metadata,'{}'::jsonb)
  ) returning movement_id into v_movement_id;

  return jsonb_build_object('status','RECORDED','movement_id',v_movement_id);
end;
$$;

create or replace function public.adineh_reserve_inventory_fefo(
  p_tenant_id uuid,
  p_actor_user_id uuid,
  p_site_id uuid,
  p_ingredient_id text,
  p_quantity_kg numeric,
  p_operation_id uuid,
  p_as_of_date date default current_date
) returns jsonb
language plpgsql security invoker
set search_path = pg_catalog, public, private
as $$
declare
  v_lot record;
  v_on_hand numeric(20,6);
  v_reserved numeric(20,6);
  v_available numeric(20,6);
  v_allocate numeric(20,6);
  v_remaining numeric(20,6);
  v_existing numeric(20,6);
  v_rows jsonb;
begin
  if coalesce(auth.role(), '') <> 'service_role' then
    raise exception 'service_role_required' using errcode = '42501';
  end if;
  if not private.adineh_inventory_actor_allowed(p_tenant_id, p_actor_user_id) then
    raise exception 'inventory_actor_not_authorized' using errcode = '42501';
  end if;
  if p_quantity_kg is null or p_quantity_kg <= 0 or p_quantity_kg = 'NaN'::numeric
     or p_operation_id is null or p_as_of_date is null or p_as_of_date > current_date then
    raise exception 'invalid_reservation_request' using errcode = '22023';
  end if;
  if not exists (
    select 1 from public.feed_mill_sites
    where tenant_id = p_tenant_id and site_id = p_site_id and is_active
  ) then
    raise exception 'active_tenant_site_required' using errcode = '23514';
  end if;

  select coalesce(sum(quantity_kg),0) into v_existing
  from public.inventory_reservations
  where tenant_id = p_tenant_id and site_id = p_site_id
    and operation_id = p_operation_id and ingredient_id = p_ingredient_id;
  if v_existing > 0 then
    if v_existing <> p_quantity_kg then
      raise exception 'reservation_idempotency_conflict' using errcode = '23505';
    end if;
    select coalesce(jsonb_agg(jsonb_build_object(
      'reservation_id',reservation_id,'lot_id',lot_id,'quantity_kg',quantity_kg,
      'status',status,'expires_on',l.expires_on
    ) order by l.expires_on,l.received_on,l.created_at,l.lot_id),'[]'::jsonb)
    into v_rows
    from public.inventory_reservations r
    join public.ingredient_lots l on l.tenant_id=r.tenant_id and l.lot_id=r.lot_id
    where r.tenant_id=p_tenant_id and r.site_id=p_site_id
      and r.operation_id=p_operation_id and r.ingredient_id=p_ingredient_id;
    return jsonb_build_object('status','IDEMPOTENT_REPLAY','allocations',v_rows);
  end if;

  v_remaining := p_quantity_kg;
  for v_lot in
    select l.lot_id,l.ingredient_id,l.expires_on,l.received_on,l.created_at
    from public.ingredient_lots l
    where l.tenant_id=p_tenant_id and l.ingredient_id=p_ingredient_id
      and l.status='verified' and l.deleted_at is null
      and l.expires_on is not null and l.expires_on >= p_as_of_date
      and coalesce(l.received_on,l.created_at::date) <= p_as_of_date
    order by l.expires_on,coalesce(l.received_on,l.created_at::date),l.created_at,l.lot_id
  loop
    perform 1 from public.ingredient_lots
    where tenant_id=p_tenant_id and lot_id=v_lot.lot_id
    for update;

    select coalesce(sum(
      case when movement_type in ('RECEIPT','ADJUSTMENT_IN') then quantity_kg
           else -quantity_kg end
    ),0) into v_on_hand
    from public.inventory_movements
    where tenant_id=p_tenant_id and site_id=p_site_id and lot_id=v_lot.lot_id;

    select coalesce(sum(quantity_kg),0) into v_reserved
    from public.inventory_reservations
    where tenant_id=p_tenant_id and site_id=p_site_id and lot_id=v_lot.lot_id
      and status='ACTIVE';

    v_available := greatest(v_on_hand-v_reserved,0);
    if v_available <= 0 then
      continue;
    end if;
    v_allocate := least(v_available,v_remaining);
    insert into public.inventory_reservations(
      tenant_id,site_id,lot_id,ingredient_id,operation_id,quantity_kg,reserved_by
    ) values (
      p_tenant_id,p_site_id,v_lot.lot_id,p_ingredient_id,p_operation_id,v_allocate,p_actor_user_id
    );
    v_remaining := v_remaining-v_allocate;
    exit when v_remaining <= 0;
  end loop;

  if v_remaining > 0 then
    raise exception 'insufficient_fefo_available_stock: missing % kg',v_remaining using errcode = '23514';
  end if;

  select coalesce(jsonb_agg(jsonb_build_object(
    'reservation_id',r.reservation_id,'lot_id',r.lot_id,'quantity_kg',r.quantity_kg,
    'status',r.status,'expires_on',l.expires_on
  ) order by l.expires_on,l.received_on,l.created_at,l.lot_id),'[]'::jsonb)
  into v_rows
  from public.inventory_reservations r
  join public.ingredient_lots l on l.tenant_id=r.tenant_id and l.lot_id=r.lot_id
  where r.tenant_id=p_tenant_id and r.site_id=p_site_id
    and r.operation_id=p_operation_id and r.ingredient_id=p_ingredient_id;

  return jsonb_build_object('status','RESERVED','allocations',v_rows);
end;
$$;

create or replace function public.adineh_release_inventory_reservation(
  p_tenant_id uuid,
  p_actor_user_id uuid,
  p_site_id uuid,
  p_operation_id uuid
) returns jsonb
language plpgsql security invoker
set search_path = pg_catalog, public, private
as $$
declare
  v_consumed integer;
  v_updated integer;
begin
  if coalesce(auth.role(), '') <> 'service_role' then
    raise exception 'service_role_required' using errcode = '42501';
  end if;
  if not private.adineh_inventory_actor_allowed(p_tenant_id,p_actor_user_id) then
    raise exception 'inventory_actor_not_authorized' using errcode = '42501';
  end if;
  select count(*) into v_consumed from public.inventory_reservations
  where tenant_id=p_tenant_id and site_id=p_site_id and operation_id=p_operation_id
    and status='CONSUMED';
  if v_consumed > 0 then
    raise exception 'consumed_reservation_cannot_be_released' using errcode = '23514';
  end if;
  update public.inventory_reservations
  set status='RELEASED',released_at=now(),updated_at=now()
  where tenant_id=p_tenant_id and site_id=p_site_id and operation_id=p_operation_id
    and status='ACTIVE';
  get diagnostics v_updated = row_count;
  if v_updated = 0 and not exists (
    select 1 from public.inventory_reservations
    where tenant_id=p_tenant_id and site_id=p_site_id and operation_id=p_operation_id
      and status='RELEASED'
  ) then
    raise exception 'reservation_not_found' using errcode = 'P0002';
  end if;
  return jsonb_build_object('status',case when v_updated=0 then 'IDEMPOTENT_REPLAY' else 'RELEASED' end,
                            'released_lines',v_updated);
end;
$$;

create or replace function public.adineh_consume_inventory_reservation(
  p_tenant_id uuid,
  p_actor_user_id uuid,
  p_site_id uuid,
  p_operation_id uuid,
  p_consume_operation_id uuid
) returns jsonb
language plpgsql security invoker
set search_path = pg_catalog, public, private
as $$
declare
  v_res record;
  v_lot public.ingredient_lots%rowtype;
  v_on_hand numeric(20,6);
  v_movement_id uuid;
  v_count integer := 0;
  v_active integer := 0;
  v_consumed integer := 0;
  v_matching_consumptions integer := 0;
begin
  if coalesce(auth.role(), '') <> 'service_role' then
    raise exception 'service_role_required' using errcode = '42501';
  end if;
  if not private.adineh_inventory_actor_allowed(p_tenant_id,p_actor_user_id) then
    raise exception 'inventory_actor_not_authorized' using errcode = '42501';
  end if;
  if p_consume_operation_id is null then
    raise exception 'consume_operation_id_required' using errcode = '22023';
  end if;

  select count(*) filter (where status='ACTIVE'),
         count(*) filter (where status='CONSUMED')
  into v_active, v_consumed
  from public.inventory_reservations
  where tenant_id=p_tenant_id and site_id=p_site_id and operation_id=p_operation_id;

  if v_active > 0 and v_consumed > 0 then
    raise exception 'reservation_operation_has_mixed_terminal_and_active_lines' using errcode = '23514';
  end if;
  if v_active = 0 and v_consumed > 0 then
    select count(*) into v_matching_consumptions
    from public.inventory_reservations r
    join public.inventory_movements m
      on m.tenant_id=r.tenant_id and m.site_id=r.site_id
     and m.lot_id=r.lot_id and m.reference_id=r.reservation_id
     and m.operation_id=p_consume_operation_id
     and m.movement_type='CONSUMPTION' and m.quantity_kg=r.quantity_kg
    where r.tenant_id=p_tenant_id and r.site_id=p_site_id
      and r.operation_id=p_operation_id and r.status='CONSUMED';
    if v_matching_consumptions = v_consumed then
      return jsonb_build_object('status','IDEMPOTENT_REPLAY','consumed_lines',0);
    end if;
    raise exception 'consumption_idempotency_conflict' using errcode = '23505';
  end if;

  for v_res in
    select * from public.inventory_reservations
    where tenant_id=p_tenant_id and site_id=p_site_id and operation_id=p_operation_id
      and status='ACTIVE'
    order by lot_id
    for update
  loop
    select * into v_lot from public.ingredient_lots
    where tenant_id=p_tenant_id and lot_id=v_res.lot_id
    for update;
    if not found or v_lot.status <> 'verified' or v_lot.deleted_at is not null then
      raise exception 'reserved_lot_no_longer_verified' using errcode = '23514';
    end if;
    if v_lot.expires_on is null or v_lot.expires_on < current_date then
      raise exception 'reserved_lot_expired_before_consumption' using errcode = '23514';
    end if;

    select coalesce(sum(
      case when movement_type in ('RECEIPT','ADJUSTMENT_IN') then quantity_kg
           else -quantity_kg end
    ),0) into v_on_hand
    from public.inventory_movements
    where tenant_id=p_tenant_id and site_id=p_site_id and lot_id=v_res.lot_id;
    if v_on_hand < v_res.quantity_kg then
      raise exception 'physical_stock_below_reserved_quantity' using errcode = '23514';
    end if;

    insert into public.inventory_movements(
      tenant_id,site_id,lot_id,ingredient_id,movement_type,quantity_kg,
      operation_id,reference_type,reference_id,occurred_at,created_by,metadata
    ) values (
      p_tenant_id,p_site_id,v_res.lot_id,v_res.ingredient_id,'CONSUMPTION',
      v_res.quantity_kg,p_consume_operation_id,'INVENTORY_RESERVATION',
      v_res.reservation_id,now(),p_actor_user_id,
      jsonb_build_object('reservation_operation_id',p_operation_id)
    ) on conflict (tenant_id,operation_id,lot_id,movement_type) do nothing
    returning movement_id into v_movement_id;

    if v_movement_id is null and not exists (
      select 1 from public.inventory_movements
      where tenant_id=p_tenant_id and site_id=p_site_id
        and operation_id=p_consume_operation_id and lot_id=v_res.lot_id
        and movement_type='CONSUMPTION' and quantity_kg=v_res.quantity_kg
        and reference_id=v_res.reservation_id
    ) then
      raise exception 'consumption_idempotency_conflict' using errcode = '23505';
    end if;

    update public.inventory_reservations
    set status='CONSUMED',consumed_at=now(),updated_at=now()
    where reservation_id=v_res.reservation_id;
    v_count := v_count+1;
  end loop;

  if v_count = 0 and not exists (
    select 1 from public.inventory_reservations
    where tenant_id=p_tenant_id and site_id=p_site_id and operation_id=p_operation_id
      and status='CONSUMED'
  ) then
    raise exception 'active_reservation_not_found' using errcode = 'P0002';
  end if;
  return jsonb_build_object('status',case when v_count=0 then 'IDEMPOTENT_REPLAY' else 'CONSUMED' end,
                            'consumed_lines',v_count);
end;
$$;

revoke all on function public.adineh_record_inventory_movement(uuid,uuid,uuid,uuid,text,numeric,uuid,text,uuid,timestamptz,jsonb) from public, anon, authenticated;
revoke all on function public.adineh_reserve_inventory_fefo(uuid,uuid,uuid,text,numeric,uuid,date) from public, anon, authenticated;
revoke all on function public.adineh_release_inventory_reservation(uuid,uuid,uuid,uuid) from public, anon, authenticated;
revoke all on function public.adineh_consume_inventory_reservation(uuid,uuid,uuid,uuid,uuid) from public, anon, authenticated;
grant execute on function public.adineh_record_inventory_movement(uuid,uuid,uuid,uuid,text,numeric,uuid,text,uuid,timestamptz,jsonb) to service_role;
grant execute on function public.adineh_reserve_inventory_fefo(uuid,uuid,uuid,text,numeric,uuid,date) to service_role;
grant execute on function public.adineh_release_inventory_reservation(uuid,uuid,uuid,uuid) to service_role;
grant execute on function public.adineh_consume_inventory_reservation(uuid,uuid,uuid,uuid,uuid) to service_role;

create or replace function private.adineh_prevent_inventory_movement_mutation()
returns trigger language plpgsql security invoker
set search_path = pg_catalog, public
as $$
begin
  raise exception 'inventory_movements_are_append_only' using errcode = '55000';
end;
$$;

create trigger inventory_movements_append_only
before update or delete on public.inventory_movements
for each row execute function private.adineh_prevent_inventory_movement_mutation();

comment on table public.inventory_movements is
  'Append-only tenant/site/lot-scoped physical inventory ledger; writes are service-role RPC only.';
comment on table public.inventory_reservations is
  'Transactional FEFO lot reservations; ACTIVE rows reduce available stock until released or consumed.';
comment on column public.ingredient_lots.expires_on is
  'Required for FEFO allocation; lots without a known expiry date are excluded from operational reservations.';
