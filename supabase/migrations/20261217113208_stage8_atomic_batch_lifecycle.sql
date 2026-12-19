-- Stage 8.3: atomic, idempotent lifecycle transitions for multi-lot reservation batches.
-- A batch is transitioned as one transaction; partial child release/consumption is forbidden.

create table if not exists public.inventory_reservation_batch_events (
  event_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references public.tenants(tenant_id) on delete restrict,
  batch_id uuid not null,
  operation_id uuid not null,
  action text not null check (action in ('release','consume')),
  actor_user_id uuid not null,
  requested_occurred_at timestamptz,
  result jsonb not null default '{}'::jsonb check (jsonb_typeof(result) = 'object'),
  created_at timestamptz not null default now(),
  constraint inventory_reservation_batch_events_tenant_operation_unique unique (tenant_id, operation_id),
  constraint inventory_reservation_batch_events_tenant_batch_fk
    foreign key (tenant_id, batch_id)
    references public.inventory_reservation_batches (tenant_id, batch_id) on delete restrict
);

create index if not exists inventory_reservation_batch_events_tenant_batch_idx
  on public.inventory_reservation_batch_events (tenant_id, batch_id, created_at);

alter table public.inventory_reservation_batch_events enable row level security;
alter table public.inventory_reservation_batch_events force row level security;
drop policy if exists inventory_reservation_batch_events_tenant_read on public.inventory_reservation_batch_events;
create policy inventory_reservation_batch_events_tenant_read
  on public.inventory_reservation_batch_events for select to authenticated
  using (private.adineh_is_tenant_member(tenant_id));
grant select on public.inventory_reservation_batch_events to authenticated;
grant all on public.inventory_reservation_batch_events to service_role;

create or replace function public.adineh_transition_inventory_reservation_batch(
  p_tenant_id uuid,
  p_actor_user_id uuid,
  p_batch_id uuid,
  p_operation_id uuid,
  p_action text,
  p_occurred_at timestamptz default now()
)
returns jsonb
language plpgsql
security definer
set search_path = pg_catalog
as $function$
declare
  v_batch public.inventory_reservation_batches%rowtype;
  v_site_id uuid;
  v_event public.inventory_reservation_batch_events%rowtype;
  v_res public.inventory_reservations%rowtype;
  v_movement public.inventory_movements%rowtype;
  v_result jsonb;
  v_count integer := 0;
  v_total numeric(18,6) := 0;
  v_done integer := 0;
begin
  if not private.adineh_actor_has_tenant_role(
    p_tenant_id, p_actor_user_id, array['owner','nutritionist','farm_manager']::text[]
  ) then
    raise exception 'Inventory batch transition actor is not authorized for this tenant' using errcode = '42501';
  end if;
  if p_tenant_id is null or p_actor_user_id is null or p_batch_id is null
     or p_operation_id is null or p_action is null or p_action not in ('release','consume') then
    raise exception 'Inventory batch transition input is invalid' using errcode = '22023';
  end if;
  if p_action = 'consume' and p_occurred_at > now() + interval '5 minutes' then
    raise exception 'Consumption timestamp cannot be in the future' using errcode = '22023';
  end if;

  perform pg_advisory_xact_lock(
    hashtextextended(p_tenant_id::text || ':' || p_operation_id::text, 0)
  );

  select * into v_event
  from public.inventory_reservation_batch_events
  where tenant_id = p_tenant_id and operation_id = p_operation_id
  for update;
  if found then
    if v_event.batch_id = p_batch_id and v_event.action = p_action
       and v_event.actor_user_id = p_actor_user_id
       and (p_action = 'release' or v_event.requested_occurred_at is not distinct from p_occurred_at) then
      return v_event.result || jsonb_build_object('idempotent_replay', true);
    end if;
    raise exception 'Inventory batch transition idempotency key was reused with different input'
      using errcode = '23505';
  end if;

  -- Discover the immutable site binding, then lock site before batch, reservations and lots.
  -- This matches the inventory mutation lock order and prevents cross-RPC deadlocks.
  select site_id into v_site_id
  from public.inventory_reservation_batches
  where tenant_id = p_tenant_id and batch_id = p_batch_id;
  if not found then
    raise exception 'Inventory reservation batch was not found for this tenant' using errcode = 'P0002';
  end if;

  perform 1
  from public.inventory_sites
  where tenant_id = p_tenant_id and site_id = v_site_id
  for update;
  if not found then
    raise exception 'Inventory site for reservation batch was not found for this tenant' using errcode = '23503';
  end if;

  select * into v_batch
  from public.inventory_reservation_batches
  where tenant_id = p_tenant_id and batch_id = p_batch_id
  for update;
  if not found then
    raise exception 'Inventory reservation batch was not found for this tenant' using errcode = 'P0002';
  end if;

  select count(*), coalesce(sum(quantity_kg), 0)::numeric(18,6)
  into v_count, v_total
  from public.inventory_reservations
  where tenant_id = p_tenant_id and batch_id = p_batch_id;
  if v_count = 0 then
    raise exception 'Inventory reservation batch has no allocations' using errcode = '23514';
  end if;
  if exists (
    select 1 from public.inventory_reservations
    where tenant_id = p_tenant_id and batch_id = p_batch_id and site_id <> v_batch.site_id
  ) then
    raise exception 'Inventory reservation batch contains an allocation from another site' using errcode = '23514';
  end if;
  if abs(v_total - v_batch.requested_quantity_kg) > 0.000001 then
    raise exception 'Inventory reservation batch allocations do not reconcile to requested quantity' using errcode = '23514';
  end if;

  if exists (
    select 1 from public.inventory_reservations
    where tenant_id = p_tenant_id and batch_id = p_batch_id and status <> 'reserved'
  ) then
    raise exception 'Inventory reservation batch is not wholly active; partial transition is forbidden'
      using errcode = '23514';
  end if;

  if p_action = 'release' then
    update public.inventory_reservations
    set status = 'released',
        release_operation_id = gen_random_uuid(),
        released_by = p_actor_user_id,
        record_version = record_version + 1,
        updated_at = now()
    where tenant_id = p_tenant_id and batch_id = p_batch_id and status = 'reserved';
    get diagnostics v_done = row_count;
  else
    for v_res in
      select r.*
      from public.inventory_reservations r
      join public.ingredient_lots l
        on l.tenant_id = r.tenant_id and l.lot_id = r.lot_id
      where r.tenant_id = p_tenant_id and r.batch_id = p_batch_id
      order by l.expiry_date asc nulls last, l.received_date asc, l.lot_id asc, r.reservation_id
      for update of r
    loop
      if v_res.expires_at is not null and v_res.expires_at <= now() then
        raise exception 'Expired reservation cannot be consumed' using errcode = '23514';
      end if;
      perform 1
      from public.ingredient_lots l
      join public.inventory_sites s
        on s.tenant_id = l.tenant_id and s.site_id = v_res.site_id
      where l.tenant_id = p_tenant_id
        and l.lot_id = v_res.lot_id
        and l.status = 'verified'
        and l.coa_review_status = 'approved'
        and l.deleted_at is null
        and (l.expiry_date is null or l.expiry_date >= (now() at time zone s.timezone)::date)
      for update of l;
      if not found then
        raise exception 'Only currently verified, COA-approved and unexpired lots can be consumed' using errcode = '23514';
      end if;

      insert into public.inventory_movements (
        tenant_id, site_id, lot_id, movement_type, quantity_kg, operation_id,
        reference_type, reference_id, occurred_at, created_by
      ) values (
        p_tenant_id, v_res.site_id, v_res.lot_id, 'consumption', v_res.quantity_kg,
        gen_random_uuid(), 'reservation', v_res.reservation_id,
        coalesce(p_occurred_at, now()), p_actor_user_id
      ) returning * into v_movement;

      update public.inventory_reservations
      set status = 'consumed',
          consumed_movement_id = v_movement.movement_id,
          record_version = record_version + 1,
          updated_at = now()
      where tenant_id = p_tenant_id and reservation_id = v_res.reservation_id
        and status = 'reserved';
      if not found then
        raise exception 'Reservation changed during atomic batch consumption' using errcode = '40001';
      end if;
      v_done := v_done + 1;
    end loop;
  end if;

  if v_done <> v_count then
    raise exception 'Inventory reservation batch transition count mismatch' using errcode = '40001';
  end if;

  v_result := jsonb_build_object(
    'batch_id', p_batch_id,
    'action', p_action,
    'transitioned_count', v_done,
    'idempotent_replay', false
  );
  insert into public.inventory_reservation_batch_events (
    tenant_id, batch_id, operation_id, action, actor_user_id, requested_occurred_at, result
  ) values (
    p_tenant_id, p_batch_id, p_operation_id, p_action, p_actor_user_id, p_occurred_at, v_result
  );
  return v_result;
end;
$function$;

revoke all on function public.adineh_transition_inventory_reservation_batch(uuid,uuid,uuid,uuid,text,timestamptz)
  from public, anon, authenticated;
grant execute on function public.adineh_transition_inventory_reservation_batch(uuid,uuid,uuid,uuid,text,timestamptz)
  to service_role;
