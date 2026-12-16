begin;
select plan(20);

select has_table('public','inventory_reservation_batch_events','batch lifecycle idempotency event ledger exists');
select has_column('public','inventory_reservation_batch_events','requested_occurred_at','event binds consumption timestamp');
select ok((select relrowsecurity and relforcerowsecurity from pg_class where oid='public.inventory_reservation_batch_events'::regclass),'batch event ledger enforces RLS');
select ok(exists(select 1 from pg_policies where schemaname='public' and tablename='inventory_reservation_batch_events'
  and policyname='inventory_reservation_batch_events_tenant_read'
  and coalesce(qual,'') like '%adineh_is_tenant_member%'),'batch event reads are tenant-scoped');
select ok(not has_table_privilege('authenticated','public.inventory_reservation_batch_events','INSERT'),'authenticated cannot write batch events directly');
select ok(has_table_privilege('service_role','public.inventory_reservation_batch_events','INSERT'),'service role can persist batch events');
select ok(to_regprocedure('public.adineh_transition_inventory_reservation_batch(uuid,uuid,uuid,uuid,text,timestamptz)') is not null,'atomic batch transition RPC exists');
select ok(has_function_privilege('service_role','public.adineh_transition_inventory_reservation_batch(uuid,uuid,uuid,uuid,text,timestamptz)','EXECUTE'),'service role can execute batch transition');
select ok(not has_function_privilege('authenticated','public.adineh_transition_inventory_reservation_batch(uuid,uuid,uuid,uuid,text,timestamptz)','EXECUTE'),'authenticated cannot execute privileged batch transition');
select ok(not has_function_privilege('anon','public.adineh_transition_inventory_reservation_batch(uuid,uuid,uuid,uuid,text,timestamptz)','EXECUTE'),'anon cannot execute privileged batch transition');

select ok(position('pg_advisory_xact_lock' in lower(pg_get_functiondef(
 'public.adineh_transition_inventory_reservation_batch(uuid,uuid,uuid,uuid,text,timestamptz)'::regprocedure))) > 0,'same tenant-operation key is serialized');
select ok(position('for update' in lower(pg_get_functiondef(
 'public.adineh_transition_inventory_reservation_batch(uuid,uuid,uuid,uuid,text,timestamptz)'::regprocedure))) > 0,'batch and child reservations are row-locked');
select ok(position('perform 1' || chr(10) || '  from public.inventory_sites' in lower(pg_get_functiondef(
 'public.adineh_transition_inventory_reservation_batch(uuid,uuid,uuid,uuid,text,timestamptz)'::regprocedure)))
 < position('select * into v_batch' in lower(pg_get_functiondef(
 'public.adineh_transition_inventory_reservation_batch(uuid,uuid,uuid,uuid,text,timestamptz)'::regprocedure))),
 'batch transition locks the inventory site before locking the batch header');
select ok(
  position('order by l.expiry_date' in lower(pg_get_functiondef(
    'public.adineh_transition_inventory_reservation_batch(uuid,uuid,uuid,uuid,text,timestamptz)'::regprocedure))) > 0
  and position('l.received_date' in lower(pg_get_functiondef(
    'public.adineh_transition_inventory_reservation_batch(uuid,uuid,uuid,uuid,text,timestamptz)'::regprocedure)))
    > position('order by l.expiry_date' in lower(pg_get_functiondef(
      'public.adineh_transition_inventory_reservation_batch(uuid,uuid,uuid,uuid,text,timestamptz)'::regprocedure)))
  and position('l.lot_id' in lower(pg_get_functiondef(
    'public.adineh_transition_inventory_reservation_batch(uuid,uuid,uuid,uuid,text,timestamptz)'::regprocedure)))
    > position('l.received_date' in lower(pg_get_functiondef(
      'public.adineh_transition_inventory_reservation_batch(uuid,uuid,uuid,uuid,text,timestamptz)'::regprocedure)))
  and position('r.reservation_id' in lower(pg_get_functiondef(
    'public.adineh_transition_inventory_reservation_batch(uuid,uuid,uuid,uuid,text,timestamptz)'::regprocedure)))
    > position('l.lot_id' in lower(pg_get_functiondef(
      'public.adineh_transition_inventory_reservation_batch(uuid,uuid,uuid,uuid,text,timestamptz)'::regprocedure))),
  'batch consumption orders reservations by FEFO expiry, receipt date, lot and reservation tie-breakers');
select ok(position('status <> ''reserved''' in lower(pg_get_functiondef(
 'public.adineh_transition_inventory_reservation_batch(uuid,uuid,uuid,uuid,text,timestamptz)'::regprocedure))) > 0,'mixed or partially transitioned batches are rejected');
select ok(position('release_operation_id = gen_random_uuid()' in lower(pg_get_functiondef(
 'public.adineh_transition_inventory_reservation_batch(uuid,uuid,uuid,uuid,text,timestamptz)'::regprocedure))) > 0,'all child release records receive unique operation identifiers');
select ok(position('movement_type' in lower(pg_get_functiondef(
 'public.adineh_transition_inventory_reservation_batch(uuid,uuid,uuid,uuid,text,timestamptz)'::regprocedure))) > 0,'consumption appends immutable stock ledger movements');
select ok(position('consumed_movement_id' in lower(pg_get_functiondef(
 'public.adineh_transition_inventory_reservation_batch(uuid,uuid,uuid,uuid,text,timestamptz)'::regprocedure))) > 0,'consumption links each child reservation to its ledger movement');
select ok(position('idempotent_replay' in lower(pg_get_functiondef(
 'public.adineh_transition_inventory_reservation_batch(uuid,uuid,uuid,uuid,text,timestamptz)'::regprocedure))) > 0,'batch transition supports idempotent replay');
select ok(exists(select 1 from pg_constraint where conrelid='public.inventory_reservation_batch_events'::regclass
  and conname='inventory_reservation_batch_events_tenant_operation_unique'),'batch transition operation key is unique per tenant');

select * from finish();
rollback;