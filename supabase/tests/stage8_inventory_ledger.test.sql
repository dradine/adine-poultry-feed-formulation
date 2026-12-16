BEGIN;

CREATE EXTENSION IF NOT EXISTS pgtap WITH SCHEMA extensions;
SELECT no_plan();

SET LOCAL session_replication_role = replica;
INSERT INTO public.tenants (tenant_id, tenant_name)
VALUES
  ('a8a80000-0000-4000-8000-000000000001', 'Stage 8 Inventory Tenant A'),
  ('b8b80000-0000-4000-8000-000000000002', 'Stage 8 Inventory Tenant B');
INSERT INTO public.tenant_memberships (tenant_id, user_id, role, is_active)
VALUES
  ('a8a80000-0000-4000-8000-000000000001','a8a80000-0000-4000-8000-000000000011','owner',TRUE),
  ('b8b80000-0000-4000-8000-000000000002','b8b80000-0000-4000-8000-000000000022','owner',TRUE);
INSERT INTO public.ingredient_catalog (ingredient_id, canonical_name, ingredient_group)
VALUES ('STAGE8_INVENTORY_FIXTURE','Stage 8 inventory fixture','test')
ON CONFLICT (ingredient_id) DO NOTHING;
SET LOCAL session_replication_role = origin;

CREATE TEMP TABLE stage8_inventory_ids (
  site_a uuid,
  site_b uuid,
  reservation_id uuid,
  receipt_movement_id uuid,
  consumption_movement_id uuid
);
INSERT INTO pg_temp.stage8_inventory_ids DEFAULT VALUES;

UPDATE pg_temp.stage8_inventory_ids
SET site_a = (public.adineh_create_inventory_site(
  'a8a80000-0000-4000-8000-000000000001',
  'a8a80000-0000-4000-8000-000000000011',
  'MAIN', 'Main warehouse A',
  'a8a80000-0000-4000-8000-000000000101'
)->>'site_id')::uuid;

UPDATE pg_temp.stage8_inventory_ids
SET site_b = (public.adineh_create_inventory_site(
  'b8b80000-0000-4000-8000-000000000002',
  'b8b80000-0000-4000-8000-000000000022',
  'MAIN', 'Main warehouse B',
  'b8b80000-0000-4000-8000-000000000202'
)->>'site_id')::uuid;

SELECT is(
  (public.adineh_create_inventory_site(
    'a8a80000-0000-4000-8000-000000000001',
    'a8a80000-0000-4000-8000-000000000011',
    'MAIN', 'Main warehouse A',
    'a8a80000-0000-4000-8000-000000000101'
  )->>'site_id')::uuid,
  (SELECT site_a FROM pg_temp.stage8_inventory_ids),
  'site creation is idempotent for the same operation and payload'
);

SELECT throws_ok(
  $$SELECT public.adineh_create_inventory_site(
    'a8a80000-0000-4000-8000-000000000001',
    'a8a80000-0000-4000-8000-000000000011',
    'DIFFERENT', 'Different warehouse',
    'a8a80000-0000-4000-8000-000000000101'
  )$$,
  '23505',
  'Inventory site idempotency key was reused with different input',
  'site idempotency key cannot be reused for a different site'
);

INSERT INTO public.ingredient_lots (
  lot_id, tenant_id, ingredient_id, lot_code, status, coa_review_status, expiry_date
)
VALUES
  ('a8a80000-0000-4000-8000-000000000031',
   'a8a80000-0000-4000-8000-000000000001','STAGE8_INVENTORY_FIXTURE','A-LOT-1','verified','approved',current_date + 60),
  ('b8b80000-0000-4000-8000-000000000032',
   'b8b80000-0000-4000-8000-000000000002','STAGE8_INVENTORY_FIXTURE','B-LOT-1','verified','approved',current_date + 60),
  ('a8a80000-0000-4000-8000-000000000033',
   'a8a80000-0000-4000-8000-000000000001','STAGE8_INVENTORY_FIXTURE','A-LOT-EXPIRED','verified','approved',current_date - 1);

SELECT lives_ok(
  $$SELECT public.adineh_record_inventory_movement(
    'a8a80000-0000-4000-8000-000000000001',
    'a8a80000-0000-4000-8000-000000000011',
    (SELECT site_a FROM pg_temp.stage8_inventory_ids),
    'a8a80000-0000-4000-8000-000000000031',
    'receipt', 100, 'a8a80000-0000-4000-8000-000000000301'
  )$$,
  'authorized tenant member can receive physical stock'
);

UPDATE pg_temp.stage8_inventory_ids
SET receipt_movement_id = (
  SELECT movement_id FROM public.inventory_movements
  WHERE tenant_id='a8a80000-0000-4000-8000-000000000001'
    AND operation_id='a8a80000-0000-4000-8000-000000000301'
);

SELECT is(
  (public.adineh_record_inventory_movement(
    'a8a80000-0000-4000-8000-000000000001',
    'a8a80000-0000-4000-8000-000000000011',
    (SELECT site_a FROM pg_temp.stage8_inventory_ids),
    'a8a80000-0000-4000-8000-000000000031',
    'receipt', 100, 'a8a80000-0000-4000-8000-000000000301'
  )->>'movement_id')::uuid,
  (SELECT receipt_movement_id FROM pg_temp.stage8_inventory_ids),
  'replaying the same receipt operation returns the original movement'
);

SELECT throws_ok(
  $$SELECT public.adineh_record_inventory_movement(
    'a8a80000-0000-4000-8000-000000000001',
    'a8a80000-0000-4000-8000-000000000011',
    (SELECT site_a FROM pg_temp.stage8_inventory_ids),
    'a8a80000-0000-4000-8000-000000000031',
    'receipt', 99, 'a8a80000-0000-4000-8000-000000000301'
  )$$,
  '23505',
  'Inventory movement idempotency key was reused with different input',
  'movement idempotency key cannot be reused with different quantity'
);

SELECT throws_ok(
  $$SELECT public.adineh_record_inventory_movement(
    'a8a80000-0000-4000-8000-000000000001',
    'b8b80000-0000-4000-8000-000000000022',
    (SELECT site_a FROM pg_temp.stage8_inventory_ids),
    'a8a80000-0000-4000-8000-000000000031',
    'receipt', 1, 'a8a80000-0000-4000-8000-000000000302'
  )$$,
  '42501',
  'Inventory movement actor is not authorized for this tenant',
  'cross-tenant actor cannot record inventory movements'
);

UPDATE pg_temp.stage8_inventory_ids
SET reservation_id = (
  public.adineh_reserve_inventory_stock(
    'a8a80000-0000-4000-8000-000000000001',
    'a8a80000-0000-4000-8000-000000000011',
    (SELECT site_a FROM pg_temp.stage8_inventory_ids),
    'a8a80000-0000-4000-8000-000000000031',
    60, 'a8a80000-0000-4000-8000-000000000401'
  )->>'reservation_id'
)::uuid;

SELECT throws_ok(
  $$SELECT public.adineh_reserve_inventory_stock(
    'a8a80000-0000-4000-8000-000000000001',
    'a8a80000-0000-4000-8000-000000000011',
    (SELECT site_a FROM pg_temp.stage8_inventory_ids),
    'a8a80000-0000-4000-8000-000000000031',
    50, 'a8a80000-0000-4000-8000-000000000402'
  )$$,
  '23514',
  'Insufficient available inventory for reservation',
  'reservations cannot exceed unreserved stock'
);

SELECT throws_ok(
  $$SELECT public.adineh_record_inventory_movement(
    'a8a80000-0000-4000-8000-000000000001',
    'a8a80000-0000-4000-8000-000000000011',
    (SELECT site_a FROM pg_temp.stage8_inventory_ids),
    'a8a80000-0000-4000-8000-000000000031',
    'adjustment_out', 50, 'a8a80000-0000-4000-8000-000000000501'
  )$$,
  '23514',
  'Adjustment would reduce free stock below zero',
  'adjustment cannot consume reserved inventory'
);

SELECT throws_ok(
  $$SELECT public.adineh_reserve_inventory_stock(
    'a8a80000-0000-4000-8000-000000000001',
    'a8a80000-0000-4000-8000-000000000011',
    (SELECT site_a FROM pg_temp.stage8_inventory_ids),
    'a8a80000-0000-4000-8000-000000000033',
    1, 'a8a80000-0000-4000-8000-000000000403'
  )$$,
  '23514',
  'Only verified, COA-approved and non-expired lots can be reserved',
  'expired lots cannot be reserved'
);

SELECT lives_ok(
  $$SELECT public.adineh_release_inventory_reservation(
    'a8a80000-0000-4000-8000-000000000001',
    'a8a80000-0000-4000-8000-000000000011',
    (SELECT reservation_id FROM pg_temp.stage8_inventory_ids),
    'a8a80000-0000-4000-8000-000000000601'
  )$$,
  'reservation can be released'
);

SELECT lives_ok(
  $stage8$SELECT public.adineh_record_inventory_movement(
    'a8a80000-0000-4000-8000-000000000001',
    'a8a80000-0000-4000-8000-000000000011',
    (SELECT site_a FROM pg_temp.stage8_inventory_ids),
    'a8a80000-0000-4000-8000-000000000031',
    'adjustment_out', 50, 'a8a80000-0000-4000-8000-000000000502'
  )$stage8$,
  'released stock can be adjusted out without reducing reserved stock'
);

SELECT is(
  (public.adineh_release_inventory_reservation(
    'a8a80000-0000-4000-8000-000000000001',
    'a8a80000-0000-4000-8000-000000000011',
    (SELECT reservation_id FROM pg_temp.stage8_inventory_ids),
    'a8a80000-0000-4000-8000-000000000601'
  )->>'status'),
  'released',
  'replaying release operation is idempotent'
);

UPDATE pg_temp.stage8_inventory_ids
SET reservation_id = (
  public.adineh_reserve_inventory_stock(
    'a8a80000-0000-4000-8000-000000000001',
    'a8a80000-0000-4000-8000-000000000011',
    (SELECT site_a FROM pg_temp.stage8_inventory_ids),
    'a8a80000-0000-4000-8000-000000000031',
    20, 'a8a80000-0000-4000-8000-000000000404'
  )->>'reservation_id'
)::uuid;

UPDATE pg_temp.stage8_inventory_ids
SET consumption_movement_id = (
  public.adineh_consume_inventory_reservation(
    'a8a80000-0000-4000-8000-000000000001',
    'a8a80000-0000-4000-8000-000000000011',
    (SELECT reservation_id FROM pg_temp.stage8_inventory_ids),
    'a8a80000-0000-4000-8000-000000000701'
  )->'movement'->>'movement_id'
)::uuid;

SELECT is(
  (public.adineh_consume_inventory_reservation(
    'a8a80000-0000-4000-8000-000000000001',
    'a8a80000-0000-4000-8000-000000000011',
    (SELECT reservation_id FROM pg_temp.stage8_inventory_ids),
    'a8a80000-0000-4000-8000-000000000701'
  )->'movement'->>'movement_id')::uuid,
  (SELECT consumption_movement_id FROM pg_temp.stage8_inventory_ids),
  'consumption replay returns the original movement and reservation snapshot'
);

SELECT is(
  (SELECT on_hand_kg FROM public.inventory_lot_balances
   WHERE tenant_id='a8a80000-0000-4000-8000-000000000001'
     AND site_id=(SELECT site_a FROM pg_temp.stage8_inventory_ids)
     AND lot_id='a8a80000-0000-4000-8000-000000000031'),
  30::numeric,
  'balance view reflects receipt less adjustment and consumed reservation'
);

SELECT is(
  (SELECT available_kg FROM public.inventory_lot_balances
   WHERE tenant_id='a8a80000-0000-4000-8000-000000000001'
     AND site_id=(SELECT site_a FROM pg_temp.stage8_inventory_ids)
     AND lot_id='a8a80000-0000-4000-8000-000000000031'),
  30::numeric,
  'available stock equals on-hand less active reservations'
);

SELECT throws_ok(
  $$UPDATE public.inventory_movements
    SET notes='attempted mutation'
    WHERE movement_id=(SELECT receipt_movement_id FROM pg_temp.stage8_inventory_ids)$$,
  '55000',
  'Inventory movements are immutable; append a compensating movement',
  'inventory ledger rows cannot be updated'
);

SELECT throws_ok(
  $$DELETE FROM public.inventory_movements
    WHERE movement_id=(SELECT receipt_movement_id FROM pg_temp.stage8_inventory_ids)$$,
  '55000',
  'Inventory movements are immutable; append a compensating movement',
  'inventory ledger rows cannot be deleted'
);

-- Tenant-scoped reads are checked through the authenticated role and real RLS.
SELECT lives_ok(
  $$SELECT public.adineh_record_inventory_movement(
    'b8b80000-0000-4000-8000-000000000002',
    'b8b80000-0000-4000-8000-000000000022',
    (SELECT site_b FROM pg_temp.stage8_inventory_ids),
    'b8b80000-0000-4000-8000-000000000032',
    'receipt', 5, 'b8b80000-0000-4000-8000-000000000801'
  )$$,
  'tenant B can record its own receipt'
);

CREATE TEMP TABLE stage8_rls_results (tenant_a_movements integer, tenant_a_sites integer, tenant_b_movements integer, tenant_b_sites integer);
GRANT UPDATE ON pg_temp.stage8_rls_results TO authenticated;
INSERT INTO pg_temp.stage8_rls_results DEFAULT VALUES;

SET LOCAL ROLE authenticated;
SELECT set_config('request.jwt.claim.sub','a8a80000-0000-4000-8000-000000000011',TRUE);
UPDATE pg_temp.stage8_rls_results
SET tenant_a_movements=(SELECT count(*)::integer FROM public.inventory_movements),
    tenant_a_sites=(SELECT count(*)::integer FROM public.inventory_sites);
SELECT set_config('request.jwt.claim.sub','b8b80000-0000-4000-8000-000000000022',TRUE);
UPDATE pg_temp.stage8_rls_results
SET tenant_b_movements=(SELECT count(*)::integer FROM public.inventory_movements),
    tenant_b_sites=(SELECT count(*)::integer FROM public.inventory_sites);
RESET ROLE;

SELECT is((SELECT tenant_a_movements FROM pg_temp.stage8_rls_results), 3,
  'tenant A reads only its own stock movements');
SELECT is((SELECT tenant_a_sites FROM pg_temp.stage8_rls_results), 1,
  'tenant A reads only its own inventory sites');
SELECT is((SELECT tenant_b_movements FROM pg_temp.stage8_rls_results), 1,
  'tenant B reads only its own stock movements');
SELECT is((SELECT tenant_b_sites FROM pg_temp.stage8_rls_results), 1,
  'tenant B reads only its own inventory sites');

SELECT ok(
  not has_function_privilege(
    'authenticated',
    'public.adineh_record_inventory_movement(uuid,uuid,uuid,uuid,text,numeric,uuid,text,uuid,text,timestamptz)',
    'EXECUTE'
  )
  and has_function_privilege(
    'service_role',
    'public.adineh_record_inventory_movement(uuid,uuid,uuid,uuid,text,numeric,uuid,text,uuid,text,timestamptz)',
    'EXECUTE'
  ),
  'inventory write RPCs are restricted to service role'
);

SELECT ok(
  (SELECT relrowsecurity FROM pg_class WHERE oid='public.inventory_movements'::regclass)
  and (SELECT relrowsecurity FROM pg_class WHERE oid='public.inventory_reservations'::regclass)
  and (SELECT relrowsecurity FROM pg_class WHERE oid='public.inventory_sites'::regclass),
  'RLS is enabled on all inventory base tables'
);

SELECT ok(
  to_regclass('public.inventory_reservations_tenant_lot_fk_idx') is not null,
  'reservation tenant/lot foreign key has a covering index'
);

SELECT ok(
  to_regclass('public.inventory_reservations_tenant_consumed_movement_fk_idx') is not null,
  'reservation tenant/consumed-movement foreign key has a covering index'
);

SELECT * FROM finish();
ROLLBACK;
