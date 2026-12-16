begin;

select plan(26);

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


select has_column('public','inventory_movements','ingredient_id','inventory movements preserve canonical ingredient identity');
select has_column('public','inventory_reservations','ingredient_id','inventory reservations preserve canonical ingredient identity');

select ok(
  exists (select 1 from pg_constraint where conrelid='public.inventory_movements'::regclass
    and conname='inventory_movements_tenant_site_fk' and contype='f'),
  'inventory movement site reference is tenant-composite'
);
select ok(
  exists (select 1 from pg_constraint where conrelid='public.inventory_reservations'::regclass
    and conname='inventory_reservations_tenant_lot_fk' and contype='f'),
  'inventory reservation lot reference is tenant-composite'
);
select ok(to_regclass('public.ingredient_lots_fefo_idx') is not null,
  'FEFO lot index exists');
select ok(to_regclass('public.inventory_movements_tenant_operation_idx') is not null,
  'inventory movement idempotency lookup index exists');

select ok(
  exists (select 1 from pg_policies where schemaname='public' and tablename='feed_mill_sites'
    and policyname='feed_mill_sites_read' and coalesce(qual,'') like '%adineh_is_tenant_member%'),
  'feed mill site read policy is tenant-membership scoped'
);
select ok(
  exists (select 1 from pg_policies where schemaname='public' and tablename='inventory_movements'
    and policyname='inventory_movements_read' and coalesce(qual,'') like '%adineh_is_tenant_member%'),
  'inventory movement read policy is tenant-membership scoped'
);
select ok(
  exists (select 1 from pg_policies where schemaname='public' and tablename='inventory_reservations'
    and policyname='inventory_reservations_read' and coalesce(qual,'') like '%adineh_is_tenant_member%'),
  'inventory reservation read policy is tenant-membership scoped'
);

select ok(
  not has_table_privilege('authenticated','public.inventory_movements','INSERT'),
  'authenticated cannot insert inventory movements directly'
);
select ok(
  not has_table_privilege('authenticated','public.inventory_reservations','UPDATE'),
  'authenticated cannot update reservations directly'
);
select ok(
  exists (select 1 from pg_trigger where tgrelid='public.inventory_movements'::regclass
    and tgname='inventory_movements_append_only' and not tgisinternal),
  'inventory movement ledger has append-only mutation guard'
);
select ok(
  exists (select 1 from pg_proc where oid='public.adineh_reserve_inventory_fefo(uuid,uuid,uuid,text,numeric,uuid,date)'::regprocedure
    and prosecdef and coalesce(array_to_string(proconfig,','),'') like '%search_path=pg_catalog%'),
  'FEFO reservation RPC is security-definer with fixed search path'
);
select ok(
  exists (select 1 from pg_proc where oid='public.adineh_consume_inventory_reservation(uuid,uuid,uuid,uuid,uuid)'::regprocedure
    and prosecdef and coalesce(array_to_string(proconfig,','),'') like '%search_path=pg_catalog%'),
  'reservation consumption RPC is security-definer with fixed search path'
);

select * from finish();
rollback;
