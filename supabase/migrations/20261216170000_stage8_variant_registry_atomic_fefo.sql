-- Stage 8.2: tenant-scoped canonical ingredient variants and atomic multi-lot FEFO batches.
-- Existing lots remain unbound (variant_id NULL) until an evidence-backed mapping is reviewed.
-- This migration deliberately does not seed guessed variants or backfill ingredient_id as variant_id.

create table if not exists public.ingredient_variants (
  variant_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references public.tenants(tenant_id) on delete restrict,
  ingredient_id text not null references public.ingredient_catalog(ingredient_id) on delete restrict,
  variant_code text not null check (variant_code ~ '^[A-Z0-9][A-Z0-9._-]{0,63}$'),
  variant_name text not null check (length(btrim(variant_name)) between 2 and 160),
  specification jsonb not null default '{}'::jsonb check (jsonb_typeof(specification) = 'object'),
  source_provenance jsonb not null check (jsonb_typeof(source_provenance) = 'object' and source_provenance <> '{}'::jsonb),
  approval_status text not null default 'draft'
    check (approval_status in ('draft','reviewed','approved','blocked','superseded')),
  is_active boolean not null default true,
  created_by uuid not null,
  reviewed_by uuid,
  reviewed_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint ingredient_variants_tenant_variant_unique unique (tenant_id, variant_id),
  constraint ingredient_variants_tenant_variant_ingredient_unique unique (tenant_id, variant_id, ingredient_id),
  constraint ingredient_variants_tenant_code_unique unique (tenant_id, ingredient_id, variant_code),
  constraint ingredient_variants_review_consistency check (
    (approval_status in ('reviewed','approved') and reviewed_by is not null and reviewed_at is not null)
    or approval_status not in ('reviewed','approved')
  )
);

create index if not exists ingredient_variants_tenant_ingredient_status_idx
  on public.ingredient_variants (tenant_id, ingredient_id, approval_status, is_active, variant_code);

alter table public.ingredient_lots
  add column if not exists variant_id uuid;

do $$
begin
  if not exists (
    select 1 from pg_constraint
    where conname = 'ingredient_lots_tenant_variant_ingredient_fk'
      and conrelid = 'public.ingredient_lots'::regclass
  ) then
    alter table public.ingredient_lots
      add constraint ingredient_lots_tenant_variant_ingredient_fk
      foreign key (tenant_id, variant_id, ingredient_id)
      references public.ingredient_variants (tenant_id, variant_id, ingredient_id)
      on delete restrict;
  end if;
end;
$$;

create index if not exists ingredient_lots_tenant_variant_fefo_idx
  on public.ingredient_lots (tenant_id, variant_id, expiry_date, received_date, lot_id)
  where deleted_at is null and variant_id is not null;

alter table public.ingredient_variants enable row level security;
alter table public.ingredient_variants force row level security;
drop policy if exists ingredient_variants_tenant_read on public.ingredient_variants;
create policy ingredient_variants_tenant_read
  on public.ingredient_variants for select to authenticated
  using (private.adineh_is_tenant_member(tenant_id));

grant select on public.ingredient_variants to authenticated;
grant all on public.ingredient_variants to service_role;

create table if not exists public.inventory_reservation_batches (
  batch_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references public.tenants(tenant_id) on delete restrict,
  site_id uuid not null,
  ingredient_id text not null,
  variant_id uuid not null,
  requested_quantity_kg numeric(18,6) not null
    check (requested_quantity_kg > 0 and requested_quantity_kg < 1000000000000),
  operation_id uuid not null,
  reference_type text not null default 'manual',
  reference_id uuid,
  requested_by uuid not null,
  expires_at timestamptz,
  created_at timestamptz not null default now(),
  constraint inventory_reservation_batches_tenant_batch_unique unique (tenant_id, batch_id),
  constraint inventory_reservation_batches_tenant_operation_unique unique (tenant_id, operation_id),
  constraint inventory_reservation_batches_site_fk
    foreign key (tenant_id, site_id)
    references public.inventory_sites (tenant_id, site_id) on delete restrict,
  constraint inventory_reservation_batches_variant_fk
    foreign key (tenant_id, variant_id, ingredient_id)
    references public.ingredient_variants (tenant_id, variant_id, ingredient_id) on delete restrict
);

alter table public.inventory_reservations
  add column if not exists batch_id uuid;

do $$
begin
  if not exists (
    select 1 from pg_constraint
    where conname = 'inventory_reservations_tenant_batch_fk'
      and conrelid = 'public.inventory_reservations'::regclass
  ) then
    alter table public.inventory_reservations
      add constraint inventory_reservations_tenant_batch_fk
      foreign key (tenant_id, batch_id)
      references public.inventory_reservation_batches (tenant_id, batch_id)
      on delete restrict;
  end if;
end;
$$;

create index if not exists inventory_reservations_tenant_batch_idx
  on public.inventory_reservations (tenant_id, batch_id, status)
  where batch_id is not null;

alter table public.inventory_reservation_batches enable row level security;
alter table public.inventory_reservation_batches force row level security;
drop policy if exists inventory_reservation_batches_tenant_read on public.inventory_reservation_batches;
create policy inventory_reservation_batches_tenant_read
  on public.inventory_reservation_batches for select to authenticated
  using (private.adineh_is_tenant_member(tenant_id));

grant select on public.inventory_reservation_batches to authenticated;
grant all on public.inventory_reservation_batches to service_role;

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
  v_site public.inventory_sites%rowtype;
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

  select * into v_site from public.inventory_sites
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
     or v_lot.received_date is null
     or v_lot.received_date > (now() at time zone v_site.timezone)::date
     or (v_lot.expiry_date is not null and v_lot.expiry_date < (now() at time zone v_site.timezone)::date) then
    raise exception 'Only verified, COA-approved and non-expired lots can be reserved' using errcode = '23514';
  end if;

  if v_lot.variant_id is null then
    raise exception 'Only lots bound to an active, approved ingredient variant can be reserved'
      using errcode = '23514';
  end if;
  perform 1
  from public.ingredient_variants iv
  where iv.tenant_id = p_tenant_id
    and iv.variant_id = v_lot.variant_id
    and iv.ingredient_id = v_lot.ingredient_id
    and iv.approval_status = 'approved'
    and iv.is_active = true
  for share;
  if not found then
    raise exception 'Only lots bound to an active, approved ingredient variant can be reserved'
      using errcode = '23514';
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


create or replace function public.adineh_reserve_inventory_fefo_batch(
  p_tenant_id uuid,
  p_actor_user_id uuid,
  p_site_id uuid,
  p_ingredient_id text,
  p_variant_id uuid,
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
  v_site public.inventory_sites%rowtype;
  v_variant public.ingredient_variants%rowtype;
  v_batch public.inventory_reservation_batches%rowtype;
  v_site_date date;
  v_lot record;
  v_on_hand numeric(18,6);
  v_reserved numeric(18,6);
  v_available numeric(18,6);
  v_take numeric(18,6);
  v_remaining numeric(18,6);
  v_allocations integer := 0;
begin
  if not private.adineh_actor_has_tenant_role(
    p_tenant_id, p_actor_user_id, array['owner','nutritionist','farm_manager']::text[]
  ) then
    raise exception 'Inventory FEFO batch actor is not authorized for this tenant' using errcode = '42501';
  end if;

  if p_tenant_id is null or p_actor_user_id is null or p_site_id is null
     or p_ingredient_id is null or length(btrim(p_ingredient_id)) = 0
     or p_variant_id is null or p_operation_id is null
     or p_quantity_kg is null or p_quantity_kg <= 0
     or p_quantity_kg >= 1000000000000
     or (p_expires_at is not null and p_expires_at <= now()) then
    raise exception 'Inventory FEFO batch input is invalid' using errcode = '22023';
  end if;

  -- Serialize an idempotency key even when a caller retries against a different site.
  -- The lock is transaction-scoped and is released automatically on commit/rollback.
  perform pg_advisory_xact_lock(
    hashtextextended(p_tenant_id::text || ':' || p_operation_id::text, 0)
  );

  -- Lock order matches the live single-lot reserve/movement RPCs: site, then lot.
  -- This serializes all stock mutations for the site and prevents over-reservation.
  select * into v_site
  from public.inventory_sites
  where tenant_id = p_tenant_id and site_id = p_site_id
    and status = 'active' and deleted_at is null
  for update;
  if not found then
    raise exception 'Inventory site is unavailable for this tenant' using errcode = '23503';
  end if;
  v_site_date := (now() at time zone v_site.timezone)::date;

  select * into v_batch
  from public.inventory_reservation_batches
  where tenant_id = p_tenant_id and operation_id = p_operation_id
  for update;
  if found then
    if v_batch.site_id = p_site_id
       and v_batch.ingredient_id = p_ingredient_id
       and v_batch.variant_id = p_variant_id
       and v_batch.requested_quantity_kg = p_quantity_kg
       and v_batch.reference_type = coalesce(nullif(p_reference_type, ''), 'manual')
       and v_batch.reference_id is not distinct from p_reference_id
       and v_batch.expires_at is not distinct from p_expires_at
       and v_batch.requested_by = p_actor_user_id then
      return jsonb_build_object(
        'batch', to_jsonb(v_batch),
        'allocations', coalesce((
          select jsonb_agg(to_jsonb(r) order by r.created_at, r.reservation_id)
          from public.inventory_reservations r
          where r.tenant_id = p_tenant_id and r.batch_id = v_batch.batch_id
        ), '[]'::jsonb),
        'idempotent_replay', true
      );
    end if;
    raise exception 'Inventory FEFO batch idempotency key was reused with different input'
      using errcode = '23505';
  end if;

  select * into v_variant
  from public.ingredient_variants
  where tenant_id = p_tenant_id and variant_id = p_variant_id
    and ingredient_id = p_ingredient_id
  for share;
  if not found or v_variant.approval_status <> 'approved' or not v_variant.is_active then
    raise exception 'Only an active, approved ingredient variant can be reserved'
      using errcode = '23514';
  end if;

  insert into public.inventory_reservation_batches (
    tenant_id, site_id, ingredient_id, variant_id, requested_quantity_kg,
    operation_id, reference_type, reference_id, requested_by, expires_at
  ) values (
    p_tenant_id, p_site_id, p_ingredient_id, p_variant_id, p_quantity_kg,
    p_operation_id, coalesce(nullif(p_reference_type, ''), 'manual'),
    p_reference_id, p_actor_user_id, p_expires_at
  )
  returning * into v_batch;

  v_remaining := p_quantity_kg;

  for v_lot in
    select l.lot_id, l.expiry_date, l.received_date
    from public.ingredient_lots l
    where l.tenant_id = p_tenant_id
      and l.ingredient_id = p_ingredient_id
      and l.variant_id = p_variant_id
      and l.deleted_at is null
      and l.status = 'verified'
      and l.coa_review_status = 'approved'
      and l.received_date is not null
      and l.received_date <= v_site_date
      and (l.expiry_date is null or l.expiry_date >= v_site_date)
    order by l.expiry_date asc nulls last, l.received_date asc, l.lot_id asc
    for update of l
  loop
    select coalesce(sum(case
      when m.movement_type in ('receipt','adjustment_in','return') then m.quantity_kg
      else -m.quantity_kg
    end), 0)
    into v_on_hand
    from public.inventory_movements m
    where m.tenant_id = p_tenant_id
      and m.site_id = p_site_id
      and m.lot_id = v_lot.lot_id;

    select coalesce(sum(r.quantity_kg), 0)
    into v_reserved
    from public.inventory_reservations r
    where r.tenant_id = p_tenant_id
      and r.site_id = p_site_id
      and r.lot_id = v_lot.lot_id
      and r.status = 'reserved'
      and (r.expires_at is null or r.expires_at > now());

    v_available := greatest(v_on_hand - v_reserved, 0);
    if v_available <= 0 then
      continue;
    end if;

    v_take := least(v_remaining, v_available);
    insert into public.inventory_reservations (
      tenant_id, site_id, lot_id, quantity_kg, operation_id, batch_id,
      reference_type, reference_id, status, reserved_by, expires_at
    ) values (
      p_tenant_id, p_site_id, v_lot.lot_id, v_take, gen_random_uuid(), v_batch.batch_id,
      coalesce(nullif(p_reference_type, ''), 'manual'), p_reference_id,
      'reserved', p_actor_user_id, p_expires_at
    );
    v_allocations := v_allocations + 1;
    v_remaining := v_remaining - v_take;
    exit when v_remaining = 0;
  end loop;

  if v_remaining > 0 then
    raise exception 'Insufficient approved, received and unexpired stock for FEFO batch; shortfall kg=%', v_remaining
      using errcode = '23514';
  end if;

  return jsonb_build_object(
    'batch', to_jsonb(v_batch),
    'allocations', coalesce((
      select jsonb_agg(to_jsonb(r) order by r.created_at, r.reservation_id)
      from public.inventory_reservations r
      where r.tenant_id = p_tenant_id and r.batch_id = v_batch.batch_id
    ), '[]'::jsonb),
    'allocation_count', v_allocations,
    'idempotent_replay', false
  );
end;
$function$;

revoke all on function public.adineh_reserve_inventory_fefo_batch(
  uuid,uuid,uuid,text,uuid,numeric,uuid,text,uuid,timestamptz
) from public, anon, authenticated;
grant execute on function public.adineh_reserve_inventory_fefo_batch(
  uuid,uuid,uuid,text,uuid,numeric,uuid,text,uuid,timestamptz
) to service_role;
