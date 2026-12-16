begin;

select plan(42);

select has_table('public','inventory_sites','canonical inventory sites table exists');
select has_table('public','inventory_movements','inventory movement ledger exists');
select has_table('public','inventory_reservations','inventory reservations table exists');
select has_column('public','ingredient_lots','expiry_date','canonical lot expiry date exists');
select has_column('public','ingredient_lots','received_date','canonical lot received date exists');

select ok((select relrowsecurity from pg_class where oid='public.inventory_sites'::regclass),'inventory sites has RLS enabled');
select ok((select relrowsecurity from pg_class where oid='public.inventory_movements'::regclass),'inventory movements has RLS enabled');
select ok((select relrowsecurity from pg_class where oid='public.inventory_reservations'::regclass),'inventory reservations has RLS enabled');

select ok(exists(select 1 from pg_policies where schemaname='public' and tablename='inventory_sites' and policyname='inventory_sites_read' and coalesce(qual,'') like '%adineh_is_tenant_member%'),'site read policy is tenant scoped');
select ok(exists(select 1 from pg_policies where schemaname='public' and tablename='inventory_movements' and policyname='inventory_movements_read' and coalesce(qual,'') like '%adineh_is_tenant_member%'),'movement read policy is tenant scoped');
select ok(exists(select 1 from pg_policies where schemaname='public' and tablename='inventory_reservations' and policyname='inventory_reservations_read' and coalesce(qual,'') like '%adineh_is_tenant_member%'),'reservation read policy is tenant scoped');

select ok(not has_table_privilege('authenticated','public.inventory_sites','INSERT'),'authenticated cannot create inventory sites directly');
select ok(not has_table_privilege('authenticated','public.inventory_movements','INSERT'),'authenticated cannot insert stock movements directly');
select ok(not has_table_privilege('authenticated','public.inventory_reservations','UPDATE'),'authenticated cannot update reservations directly');

select ok(exists(select 1 from pg_trigger where tgrelid='public.inventory_movements'::regclass and tgname='inventory_movements_immutable' and not tgisinternal),'inventory movement ledger is immutable');
select ok(to_regclass('public.inventory_sites_tenant_code_unique') is not null,'tenant site code uniqueness index exists');
select ok(to_regclass('public.inventory_sites_tenant_operation_unique') is not null,'site operation idempotency index exists');
select ok(to_regclass('public.inventory_movements_tenant_operation_unique') is not null,'movement operation idempotency index exists');
select ok(to_regclass('public.inventory_reservations_tenant_operation_unique') is not null,'reservation operation idempotency index exists');
select ok(to_regclass('public.inventory_reservations_tenant_lot_fk_idx') is not null,'reservation lot foreign key index exists');
select ok(to_regclass('public.inventory_reservations_tenant_consumed_movement_fk_idx') is not null,'consumed movement foreign key index exists');
select ok(to_regclass('public.ingredient_lots_tenant_expiry_idx') is not null,'canonical lot expiry index exists');

select ok(exists(select 1 from pg_constraint c where c.conrelid='public.inventory_movements'::regclass and c.confrelid='public.inventory_sites'::regclass and c.contype='f' and (select array_agg(a.attname::text order by u.ord) from unnest(c.conkey) with ordinality u(attnum,ord) join pg_attribute a on a.attrelid=c.conrelid and a.attnum=u.attnum)=array['tenant_id','site_id']::text[]),'movement site FK is tenant composite');
select ok(exists(select 1 from pg_constraint c where c.conrelid='public.inventory_reservations'::regclass and c.confrelid='public.ingredient_lots'::regclass and c.contype='f' and (select array_agg(a.attname::text order by u.ord) from unnest(c.conkey) with ordinality u(attnum,ord) join pg_attribute a on a.attrelid=c.conrelid and a.attnum=u.attnum)=array['tenant_id','lot_id']::text[]),'reservation lot FK is tenant composite');

select ok(to_regprocedure('public.adineh_create_inventory_site(uuid,uuid,text,text,uuid,text)') is not null,'canonical site creation RPC exists');
select ok(to_regprocedure('public.adineh_record_inventory_movement(uuid,uuid,uuid,uuid,text,numeric,uuid,text,uuid,text,timestamptz)') is not null,'canonical inventory movement RPC exists');
select ok(to_regprocedure('public.adineh_reserve_inventory_stock(uuid,uuid,uuid,uuid,numeric,uuid,text,uuid,timestamptz)') is not null,'canonical single-lot reservation RPC exists');
select ok(to_regprocedure('public.adineh_release_inventory_reservation(uuid,uuid,uuid,uuid)') is not null,'canonical reservation release RPC exists');
select ok(to_regprocedure('public.adineh_consume_inventory_reservation(uuid,uuid,uuid,uuid,timestamptz)') is not null,'canonical reservation consumption RPC exists');
select ok(to_regprocedure('public.adineh_reserve_inventory_fefo(uuid,uuid,uuid,text,numeric,uuid,date)') is null,'multi-lot FEFO RPC is not exposed until atomic batch semantics are deployed');


select has_table('public','ingredient_variants','tenant-scoped ingredient variant registry exists');
select has_table('public','ingredient_variant_events','variant audit event ledger exists');
select has_column('public','ingredient_lots','variant_binding_provenance','lot binding evidence is persisted');
select ok(exists(select 1 from pg_constraint where conrelid='public.ingredient_lots'::regclass and conname='ingredient_lots_variant_binding_evidence_pair'),'lot variant id and provenance must be present together');
select ok(exists(select 1 from pg_trigger where tgrelid='public.ingredient_variant_events'::regclass and tgname='ingredient_variant_events_immutable' and not tgisinternal),'variant audit events have an immutable update/delete trigger');
select ok((select relrowsecurity from pg_class where oid='public.ingredient_variant_events'::regclass),'variant event ledger has RLS enabled');
select ok(exists(select 1 from pg_policies where schemaname='public' and tablename='ingredient_variant_events' and policyname='ingredient_variant_events_tenant_read' and coalesce(qual,'') like '%adineh_is_tenant_member%'),'variant event read policy is tenant scoped');
select ok(not has_table_privilege('authenticated','public.ingredient_variants','INSERT'),'authenticated cannot create variants directly');
select ok(not has_table_privilege('authenticated','public.ingredient_variant_events','INSERT'),'authenticated cannot forge variant audit events');
select ok(to_regprocedure('public.adineh_create_ingredient_variant(uuid,uuid,uuid,text,text,text,jsonb,jsonb)') is not null,'variant creation RPC exists');
select ok(to_regprocedure('public.adineh_review_ingredient_variant(uuid,uuid,uuid,uuid,text,text)') is not null,'independent variant review RPC exists');
select ok(to_regprocedure('public.adineh_bind_ingredient_lot_variant(uuid,uuid,uuid,uuid,uuid,jsonb)') is not null,'evidence-backed lot binding RPC exists');

select * from finish();
rollback;
