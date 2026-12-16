-- Stage 8 compatibility gate for the canonical inventory ledger.
-- The connected Supabase project already has the canonical inventory schema created by
-- 20261215230402_stage8_inventory_ledger and indexed by
-- 20261215233049_stage8_inventory_fk_indexes.
-- Do not create a second, incompatible feed_mill_sites/received_on/expires_on schema.
-- Multi-lot FEFO remains disabled until its batch/idempotency model is implemented.

do $$
begin
  if to_regclass('public.inventory_sites') is null
     or to_regclass('public.inventory_movements') is null
     or to_regclass('public.inventory_reservations') is null then
    raise exception 'stage8_canonical_inventory_schema_missing';
  end if;

  if not exists (
    select 1 from information_schema.columns
    where table_schema='public' and table_name='ingredient_lots' and column_name='expiry_date'
  ) or not exists (
    select 1 from information_schema.columns
    where table_schema='public' and table_name='ingredient_lots' and column_name='received_date'
  ) then
    raise exception 'stage8_canonical_lot_date_columns_missing';
  end if;

  if to_regprocedure('public.adineh_create_inventory_site(uuid,uuid,text,text,uuid,text)') is null
     or to_regprocedure('public.adineh_record_inventory_movement(uuid,uuid,uuid,uuid,text,numeric,uuid,text,uuid,text,timestamptz)') is null
     or to_regprocedure('public.adineh_reserve_inventory_stock(uuid,uuid,uuid,uuid,numeric,uuid,text,uuid,timestamptz)') is null
     or to_regprocedure('public.adineh_release_inventory_reservation(uuid,uuid,uuid,uuid)') is null
     or to_regprocedure('public.adineh_consume_inventory_reservation(uuid,uuid,uuid,uuid,timestamptz)') is null then
    raise exception 'stage8_canonical_inventory_rpc_contract_missing';
  end if;
end;
$$;
