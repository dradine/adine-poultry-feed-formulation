begin;

select plan(12);

select has_table('public','feed_mill_sites','feed mill sites table exists');
select has_table('public','inventory_movements','inventory movement ledger exists');
select has_table('public','inventory_reservations','inventory reservations table exists');
select has_column('public','ingredient_lots','expires_on','ingredient lot expiry date exists');
select has_column('public','ingredient_lots','received_on','ingredient lot received date exists');

select ok(
  (select relrowsecurity from pg_class where oid='public.feed_mill_sites'::regclass),
  'feed mill sites has RLS enabled'
);
select ok(
  (select relrowsecurity from pg_class where oid='public.inventory_movements'::regclass),
  'inventory movements has RLS enabled'
);
select ok(
  (select relrowsecurity from pg_class where oid='public.inventory_reservations'::regclass),
  'inventory reservations has RLS enabled'
);

select ok(
  not has_function_privilege(
    'authenticated',
    'public.adineh_reserve_inventory_fefo(uuid,uuid,uuid,text,numeric,uuid,date)',
    'EXECUTE'
  ),
  'authenticated cannot call FEFO reservation RPC'
);
select ok(
  has_function_privilege(
    'service_role',
    'public.adineh_reserve_inventory_fefo(uuid,uuid,uuid,text,numeric,uuid,date)',
    'EXECUTE'
  ),
  'service_role can call FEFO reservation RPC'
);
select ok(
  not has_function_privilege(
    'authenticated',
    'public.adineh_record_inventory_movement(uuid,uuid,uuid,uuid,text,numeric,uuid,text,uuid,timestamptz,jsonb)',
    'EXECUTE'
  ),
  'authenticated cannot write stock movements through RPC'
);
select ok(
  has_function_privilege(
    'service_role',
    'public.adineh_consume_inventory_reservation(uuid,uuid,uuid,uuid,uuid)',
    'EXECUTE'
  ),
  'service_role can consume reservations'
);

select * from finish();
rollback;
