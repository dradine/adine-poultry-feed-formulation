begin;

select plan(18);

select has_table('public','ingredient_variants','tenant-scoped ingredient variant registry exists');
select has_column('public','ingredient_lots','variant_id','lots can carry an explicit variant id');
select has_table('public','inventory_reservation_batches','atomic reservation batch header exists');
select has_column('public','inventory_reservations','batch_id','child reservations are linked to a batch');

select ok(exists (
  select 1 from pg_constraint c
  where c.conrelid='public.ingredient_lots'::regclass
    and c.confrelid='public.ingredient_variants'::regclass
    and c.contype='f'
    and (select array_agg(a.attname::text order by u.ord)
         from unnest(c.conkey) with ordinality u(attnum,ord)
         join pg_attribute a on a.attrelid=c.conrelid and a.attnum=u.attnum)
        = array['tenant_id','variant_id','ingredient_id']::text[]
),'lot-to-variant FK binds tenant, variant and ingredient identity');

select ok(exists (
  select 1 from pg_constraint c
  where c.conrelid='public.inventory_reservation_batches'::regclass
    and c.confrelid='public.ingredient_variants'::regclass
    and c.contype='f'
),'reservation batch is constrained to a registered variant');

select ok(exists (
  select 1 from pg_constraint c
  where c.conrelid='public.inventory_reservations'::regclass
    and c.confrelid='public.inventory_reservation_batches'::regclass
    and c.contype='f'
),'child reservations reference their batch');

select ok((select relrowsecurity and relforcerowsecurity from pg_class where oid='public.ingredient_variants'::regclass),
  'ingredient variant registry enforces RLS');
select ok((select relrowsecurity and relforcerowsecurity from pg_class where oid='public.inventory_reservation_batches'::regclass),
  'reservation batches enforce RLS');

select ok(exists(select 1 from pg_policies where schemaname='public' and tablename='ingredient_variants'
  and policyname='ingredient_variants_tenant_read' and coalesce(qual,'') like '%adineh_is_tenant_member%'),
  'variant reads are tenant-scoped');
select ok(exists(select 1 from pg_policies where schemaname='public' and tablename='inventory_reservation_batches'
  and policyname='inventory_reservation_batches_tenant_read' and coalesce(qual,'') like '%adineh_is_tenant_member%'),
  'batch reads are tenant-scoped');

select ok(not has_table_privilege('authenticated','public.ingredient_variants','INSERT'),
  'authenticated cannot write variants directly');
select ok(not has_table_privilege('authenticated','public.inventory_reservation_batches','INSERT'),
  'authenticated cannot create reservation batches directly');

select ok(to_regprocedure('public.adineh_reserve_inventory_fefo_batch(uuid,uuid,uuid,text,uuid,numeric,uuid,text,uuid,timestamptz)') is not null,
  'atomic FEFO batch RPC exists');
select ok(has_function_privilege('service_role',
  'public.adineh_reserve_inventory_fefo_batch(uuid,uuid,uuid,text,uuid,numeric,uuid,text,uuid,timestamptz)','EXECUTE'),
  'service role can execute atomic FEFO batch RPC');
select ok(not has_function_privilege('authenticated',
  'public.adineh_reserve_inventory_fefo_batch(uuid,uuid,uuid,text,uuid,numeric,uuid,text,uuid,timestamptz)','EXECUTE'),
  'authenticated cannot execute privileged FEFO batch RPC');
select ok(not has_function_privilege('anon',
  'public.adineh_reserve_inventory_fefo_batch(uuid,uuid,uuid,text,uuid,numeric,uuid,text,uuid,timestamptz)','EXECUTE'),
  'anon cannot execute privileged FEFO batch RPC');

select ok(position('for update of l' in lower(pg_get_functiondef(
  'public.adineh_reserve_inventory_fefo_batch(uuid,uuid,uuid,text,uuid,numeric,uuid,text,uuid,timestamptz)'::regprocedure
))) > 0,'FEFO allocator locks candidate lot rows');
select ok(position('order by l.expiry_date asc nulls last' in lower(pg_get_functiondef(
  'public.adineh_reserve_inventory_fefo_batch(uuid,uuid,uuid,text,uuid,numeric,uuid,text,uuid,timestamptz)'::regprocedure
))) > 0,'FEFO allocator orders by earliest expiry then stable tie breakers');

select * from finish();
rollback;
