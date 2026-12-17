begin;
select plan(41);

select ok(
 position('order by l.expiry_date' in lower(pg_get_functiondef(
  'public.adineh_transition_inventory_reservation_batch(uuid,uuid,uuid,uuid,text,timestamptz)'::regprocedure
 ))) > 0
 and position('for update of r' in lower(pg_get_functiondef(
  'public.adineh_transition_inventory_reservation_batch(uuid,uuid,uuid,uuid,text,timestamptz)'::regprocedure
 ))) > 0,
 'batch consumption locks reservations in deterministic FEFO order');
select ok(position('iv.is_active = true' in lower(pg_get_functiondef(
 'public.adineh_transition_inventory_reservation_batch(uuid,uuid,uuid,uuid,text,timestamptz)'::regprocedure
))) > 0,'batch consumption revalidates the active ingredient variant');
select ok(position('for share of iv' in lower(pg_get_functiondef(
 'public.adineh_transition_inventory_reservation_batch(uuid,uuid,uuid,uuid,text,timestamptz)'::regprocedure
))) > 0,'batch consumption holds a shared lock on the approved variant during transition');
select ok(has_index('public','ingredient_lots','ingredient_lots_tenant_variant_ingredient_fk_idx'),
 'ingredient lot variant foreign key has a child-side covering index');
select ok(has_index('public','ingredient_variants','ingredient_variants_ingredient_id_fk_idx'),
 'ingredient variant catalogue foreign key has a child-side covering index');
select ok(has_index('public','inventory_reservation_batches','inventory_reservation_batches_tenant_site_fk_idx'),
 'reservation batch site foreign key has a child-side covering index');
select ok(has_index('public','inventory_reservation_batches','inventory_reservation_batches_tenant_variant_ingredient_fk_idx'),
 'reservation batch variant foreign key has a child-side covering index');
select ok(to_regprocedure('public.adineh_get_inventory_stock_snapshot(uuid,uuid,uuid,text[],jsonb)') is not null,
 'atomic stock snapshot RPC exists');
select ok((select p.provolatile='s' and p.prosecdef and p.proconfig @> array['search_path=pg_catalog']
 from pg_proc p where p.oid='public.adineh_get_inventory_stock_snapshot(uuid,uuid,uuid,text[],jsonb)'::regprocedure),
 'atomic stock snapshot is STABLE SECURITY DEFINER with pinned search_path');
select ok(has_function_privilege('service_role',
 'public.adineh_get_inventory_stock_snapshot(uuid,uuid,uuid,text[],jsonb)','EXECUTE'),
 'service role can execute atomic stock snapshot RPC');
select ok(not has_function_privilege('authenticated',
 'public.adineh_get_inventory_stock_snapshot(uuid,uuid,uuid,text[],jsonb)','EXECUTE'),
 'authenticated cannot execute privileged stock snapshot RPC');
select ok(not has_function_privilege('anon',
 'public.adineh_get_inventory_stock_snapshot(uuid,uuid,uuid,text[],jsonb)','EXECUTE'),
 'anon cannot execute privileged stock snapshot RPC');


-- Transaction-local fixtures: no persistent tenant, user, lot or stock data.
insert into auth.users (id,aud,role,email,encrypted_password,email_confirmed_at,raw_app_meta_data,raw_user_meta_data,created_at,updated_at)
values
 ('10000000-0000-4000-8000-000000000001','authenticated','authenticated','stage8-owner@example.test','',now(),'{}'::jsonb,'{}'::jsonb,now(),now()),
 ('10000000-0000-4000-8000-000000000002','authenticated','authenticated','stage8-reviewer@example.test','',now(),'{}'::jsonb,'{}'::jsonb,now(),now()),
 ('10000000-0000-4000-8000-000000000003','authenticated','authenticated','stage8-other-tenant@example.test','',now(),'{}'::jsonb,'{}'::jsonb,now(),now())
on conflict (id) do nothing;

insert into public.tenants(tenant_id,tenant_name)
values
 ('20000000-0000-4000-8000-000000000001','Stage 8 fixture tenant'),
 ('20000000-0000-4000-8000-000000000002','Stage 8 other tenant')
on conflict (tenant_id) do nothing;

insert into public.tenant_memberships(tenant_id,user_id,role,is_active)
values
 ('20000000-0000-4000-8000-000000000001','10000000-0000-4000-8000-000000000001','owner',true),
 ('20000000-0000-4000-8000-000000000001','10000000-0000-4000-8000-000000000002','nutritionist',true),
 ('20000000-0000-4000-8000-000000000002','10000000-0000-4000-8000-000000000003','owner',true)
on conflict (tenant_id,user_id) do update set role=excluded.role,is_active=true;

insert into public.ingredient_catalog(ingredient_id,canonical_name,ingredient_group,is_active)
values ('STAGE8_TEST_ING','Stage 8 test ingredient','test',true)
on conflict (ingredient_id) do nothing;

select set_config('test.stage8_tenant','20000000-0000-4000-8000-000000000001',true);
select set_config('test.stage8_owner','10000000-0000-4000-8000-000000000001',true);
select set_config('test.stage8_reviewer','10000000-0000-4000-8000-000000000002',true);
select set_config('test.stage8_other_user','10000000-0000-4000-8000-000000000003',true);
select set_config('test.stage8_consume_time',now()::text,true);

select public.adineh_create_inventory_site(
 current_setting('test.stage8_tenant')::uuid,current_setting('test.stage8_owner')::uuid,
 'STAGE8_TEST','Stage 8 test store','30000000-0000-4000-8000-000000000001','UTC'
);
select set_config('test.stage8_site',
 (select site_id::text from public.inventory_sites where tenant_id=current_setting('test.stage8_tenant')::uuid and site_code='STAGE8_TEST'),true);

select public.adineh_create_ingredient_variant(
 current_setting('test.stage8_tenant')::uuid,current_setting('test.stage8_owner')::uuid,
 '30000000-0000-4000-8000-000000000002','STAGE8_TEST_ING','STAGE8_STD','Stage 8 standard variant',
 '{"dry_matter_pct":88.0}'::jsonb,
 '{"source_id":"stage8-fixture","source_version":"1","source_hash":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","locator":"fixture/variant","evidence_class":"laboratory","license_status":"unknown"}'::jsonb
);
select set_config('test.stage8_variant',
 (select variant_id::text from public.ingredient_variants where tenant_id=current_setting('test.stage8_tenant')::uuid and ingredient_id='STAGE8_TEST_ING' and variant_code='STAGE8_STD'),true);

select public.adineh_update_ingredient_variant_draft(
 current_setting('test.stage8_tenant')::uuid,current_setting('test.stage8_owner')::uuid,
 current_setting('test.stage8_variant')::uuid,'30000000-0000-4000-8000-000000000003',
 'Stage 8 standard variant v2','{"dry_matter_pct":88.5}'::jsonb,
 '{"source_id":"stage8-fixture","source_version":"2","source_hash":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","locator":"fixture/variant-v2","evidence_class":"laboratory","license_status":"unknown"}'::jsonb
);
select public.adineh_assign_ingredient_variant_reviewer(
 current_setting('test.stage8_tenant')::uuid,current_setting('test.stage8_owner')::uuid,
 current_setting('test.stage8_variant')::uuid,current_setting('test.stage8_reviewer')::uuid,
 '30000000-0000-4000-8000-000000000004','Independent review assignment for Stage 8 fixture.'
);
select throws_ok(
 $$select public.adineh_review_ingredient_variant(
   current_setting('test.stage8_tenant')::uuid,current_setting('test.stage8_owner')::uuid,
   current_setting('test.stage8_variant')::uuid,'30000000-0000-4000-8000-000000000005',
   'approve','Author must not self approve this variant.')$$,
 '42501', null, 'variant author cannot self-approve');
select public.adineh_review_ingredient_variant(
 current_setting('test.stage8_tenant')::uuid,current_setting('test.stage8_reviewer')::uuid,
 current_setting('test.stage8_variant')::uuid,'30000000-0000-4000-8000-000000000006',
 'approve','Independent reviewer approved the fixture evidence.');

select is((select approval_status from public.ingredient_variants where variant_id=current_setting('test.stage8_variant')::uuid),'approved','independent reviewer approval changes variant status');
select is((select reviewer_assigned_to::text from public.ingredient_variants where variant_id=current_setting('test.stage8_variant')::uuid),current_setting('test.stage8_reviewer'),'reviewer assignment is persisted');

insert into public.ingredient_lots(lot_id,tenant_id,ingredient_id,lot_code,status,coa_review_status,received_date,expiry_date)
values
 ('40000000-0000-4000-8000-000000000001',current_setting('test.stage8_tenant')::uuid,'STAGE8_TEST_ING','STAGE8-LOT-A','unverified','not_submitted',current_date,current_date+10),
 ('40000000-0000-4000-8000-000000000002',current_setting('test.stage8_tenant')::uuid,'STAGE8_TEST_ING','STAGE8-LOT-B','unverified','not_submitted',current_date,current_date+20);

select public.adineh_attach_coa_metadata(
 current_setting('test.stage8_tenant')::uuid,current_setting('test.stage8_owner')::uuid,
 '40000000-0000-4000-8000-000000000001',
 current_setting('test.stage8_tenant')||'/40000000-0000-4000-8000-000000000001/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa_fixture-a.pdf',
 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa','fixture-a.pdf','application/pdf'
);
select public.adineh_attach_coa_metadata(
 current_setting('test.stage8_tenant')::uuid,current_setting('test.stage8_owner')::uuid,
 '40000000-0000-4000-8000-000000000002',
 current_setting('test.stage8_tenant')||'/40000000-0000-4000-8000-000000000002/bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb_fixture-b.pdf',
 'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb','fixture-b.pdf','application/pdf'
);
select public.adineh_review_lot_coa(current_setting('test.stage8_tenant')::uuid,current_setting('test.stage8_owner')::uuid,'40000000-0000-4000-8000-000000000001','approved','Fixture COA reviewed.');
select public.adineh_review_lot_coa(current_setting('test.stage8_tenant')::uuid,current_setting('test.stage8_owner')::uuid,'40000000-0000-4000-8000-000000000002','approved','Fixture COA reviewed.');
select public.adineh_review_ingredient_lot(current_setting('test.stage8_tenant')::uuid,current_setting('test.stage8_owner')::uuid,'40000000-0000-4000-8000-000000000001','verified','Fixture lot verified after COA approval.');
select public.adineh_review_ingredient_lot(current_setting('test.stage8_tenant')::uuid,current_setting('test.stage8_owner')::uuid,'40000000-0000-4000-8000-000000000002','verified','Fixture lot verified after COA approval.');

select public.adineh_bind_ingredient_lot_variant(
 current_setting('test.stage8_tenant')::uuid,current_setting('test.stage8_owner')::uuid,
 '40000000-0000-4000-8000-000000000001',current_setting('test.stage8_variant')::uuid,
 '30000000-0000-4000-8000-000000000007',
 '{"source_id":"stage8-coa-a","source_version":"1","source_hash":"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc","locator":"coa/a","evidence_class":"COA","license_status":"unknown"}'::jsonb
);
select public.adineh_bind_ingredient_lot_variant(
 current_setting('test.stage8_tenant')::uuid,current_setting('test.stage8_owner')::uuid,
 '40000000-0000-4000-8000-000000000002',current_setting('test.stage8_variant')::uuid,
 '30000000-0000-4000-8000-000000000008',
 '{"source_id":"stage8-coa-b","source_version":"1","source_hash":"dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd","locator":"coa/b","evidence_class":"COA","license_status":"unknown"}'::jsonb
);
select is((select count(*)::int from public.ingredient_lots where tenant_id=current_setting('test.stage8_tenant')::uuid and variant_id=current_setting('test.stage8_variant')::uuid and variant_binding_provenance is not null),2,'only evidence-backed verified lots are bound');

select throws_ok(
 $$select public.adineh_bind_ingredient_lot_variant(
 current_setting('test.stage8_tenant')::uuid,current_setting('test.stage8_owner')::uuid,
 '40000000-0000-4000-8000-000000000001',current_setting('test.stage8_variant')::uuid,
 '30000000-0000-4000-8000-000000000018',
 '{"source_id":"stage8-coa-rebind","source_version":"1","source_hash":"eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee","locator":"coa/rebind","evidence_class":"COA","license_status":"unknown"}'::jsonb)$$,
 '23514', null, 'a lot binding cannot be overwritten with a second evidence record');
select throws_ok(
 $$update public.ingredient_lots set variant_binding_provenance=null where lot_id='40000000-0000-4000-8000-000000000001'$$,
 '23514', null, 'database constraint forbids variant binding without evidence');
select throws_ok(
 $$update public.ingredient_variant_events set payload=payload || '{"tampered":true}'::jsonb
   where tenant_id=current_setting('test.stage8_tenant')::uuid$$,
 '55000', null, 'variant audit event ledger rejects mutation');

select public.adineh_record_inventory_movement(
 current_setting('test.stage8_tenant')::uuid,current_setting('test.stage8_owner')::uuid,
 current_setting('test.stage8_site')::uuid,'40000000-0000-4000-8000-000000000001',
 'receipt',8,'30000000-0000-4000-8000-000000000009','fixture',null,'test receipt A',now()
);
select public.adineh_record_inventory_movement(
 current_setting('test.stage8_tenant')::uuid,current_setting('test.stage8_owner')::uuid,
 current_setting('test.stage8_site')::uuid,'40000000-0000-4000-8000-000000000002',
 'receipt',8,'30000000-0000-4000-8000-000000000010','fixture',null,'test receipt B',now()
);

select public.adineh_reserve_inventory_fefo_batch(
 current_setting('test.stage8_tenant')::uuid,current_setting('test.stage8_owner')::uuid,
 current_setting('test.stage8_site')::uuid,'STAGE8_TEST_ING',current_setting('test.stage8_variant')::uuid,
 12,'30000000-0000-4000-8000-000000000011','fixture',null,null
);
select set_config('test.stage8_batch',
 (select batch_id::text from public.inventory_reservation_batches where tenant_id=current_setting('test.stage8_tenant')::uuid and operation_id='30000000-0000-4000-8000-000000000011'),true);
select set_config('test.stage8_snapshot',
 public.adineh_get_inventory_stock_snapshot(
  current_setting('test.stage8_tenant')::uuid,
  current_setting('test.stage8_owner')::uuid,
  current_setting('test.stage8_site')::uuid,
  array['STAGE8_TEST_ING'],
  jsonb_build_object('STAGE8_TEST_ING',current_setting('test.stage8_variant'))
 )::text,true);
select is((current_setting('test.stage8_snapshot')::jsonb #>> '{records,STAGE8_TEST_ING,stock_kg}')::numeric,4::numeric,
 'atomic snapshot subtracts the active FEFO reservation from physical stock');
select is(current_setting('test.stage8_snapshot')::jsonb #>> '{records,STAGE8_TEST_ING,snapshot_hash}',
 current_setting('test.stage8_snapshot')::jsonb ->> 'snapshot_hash',
 'atomic snapshot record hash matches top-level snapshot hash');
select is((current_setting('test.stage8_snapshot')::jsonb #>> '{records,STAGE8_TEST_ING,snapshot_version}')::bigint,
 (current_setting('test.stage8_snapshot')::jsonb ->> 'snapshot_version')::bigint,
 'atomic snapshot record version matches top-level snapshot version');
select is(jsonb_array_length(current_setting('test.stage8_snapshot')::jsonb #> '{records,STAGE8_TEST_ING,lot_balances}'),2,
 'atomic snapshot returns both FEFO-ordered verified lot balances');

select is((select count(*)::int from public.inventory_reservations where batch_id=current_setting('test.stage8_batch')::uuid),2,'FEFO allocates a multi-lot reservation batch');
select is((select sum(quantity_kg) from public.inventory_reservations where batch_id=current_setting('test.stage8_batch')::uuid),12::numeric,'multi-lot allocations reconcile exactly to requested quantity');
select is((select lot_id::text from public.inventory_reservations where batch_id=current_setting('test.stage8_batch')::uuid order by quantity_kg desc,lot_id limit 1),'40000000-0000-4000-8000-000000000001','FEFO selects earliest-expiring lot first');

select is((public.adineh_reserve_inventory_fefo_batch(
 current_setting('test.stage8_tenant')::uuid,current_setting('test.stage8_owner')::uuid,
 current_setting('test.stage8_site')::uuid,'STAGE8_TEST_ING',current_setting('test.stage8_variant')::uuid,
 12,'30000000-0000-4000-8000-000000000011','fixture',null,null)->>'idempotent_replay'),'true','reservation retry is idempotent');

select throws_ok(
 $$select public.adineh_reserve_inventory_fefo_batch(
 current_setting('test.stage8_tenant')::uuid,current_setting('test.stage8_owner')::uuid,
 current_setting('test.stage8_site')::uuid,'STAGE8_TEST_ING',current_setting('test.stage8_variant')::uuid,
 5,'30000000-0000-4000-8000-000000000012','fixture',null,null)$$,
 '23514', null, 'insufficient stock rejects the entire FEFO batch');
select is((select count(*)::int from public.inventory_reservation_batches where tenant_id=current_setting('test.stage8_tenant')::uuid and operation_id='30000000-0000-4000-8000-000000000012'),0,'failed reservation leaves no partial batch header');

select public.adineh_transition_inventory_reservation_batch(
 current_setting('test.stage8_tenant')::uuid,current_setting('test.stage8_owner')::uuid,
 current_setting('test.stage8_batch')::uuid,'30000000-0000-4000-8000-000000000013','release',now()
);
select is((select count(*)::int from public.inventory_reservations where batch_id=current_setting('test.stage8_batch')::uuid and status='released'),2,'release transitions every child reservation atomically');
select is((public.adineh_transition_inventory_reservation_batch(
 current_setting('test.stage8_tenant')::uuid,current_setting('test.stage8_owner')::uuid,
 current_setting('test.stage8_batch')::uuid,'30000000-0000-4000-8000-000000000013','release',now())->>'idempotent_replay'),'true','release retry is idempotent');

select public.adineh_reserve_inventory_fefo_batch(
 current_setting('test.stage8_tenant')::uuid,current_setting('test.stage8_owner')::uuid,
 current_setting('test.stage8_site')::uuid,'STAGE8_TEST_ING',current_setting('test.stage8_variant')::uuid,
 12,'30000000-0000-4000-8000-000000000014','fixture',null,null
);
select set_config('test.stage8_batch2',
 (select batch_id::text from public.inventory_reservation_batches where tenant_id=current_setting('test.stage8_tenant')::uuid and operation_id='30000000-0000-4000-8000-000000000014'),true);

update public.ingredient_variants
set is_active=false
where tenant_id=current_setting('test.stage8_tenant')::uuid
  and variant_id=current_setting('test.stage8_variant')::uuid;
select throws_ok(
 $$select public.adineh_transition_inventory_reservation_batch(
 current_setting('test.stage8_tenant')::uuid,current_setting('test.stage8_owner')::uuid,
 current_setting('test.stage8_batch2')::uuid,'30000000-0000-4000-8000-000000000019','consume',current_setting('test.stage8_consume_time')::timestamptz)$$,
 '23514', null, 'batch consumption rejects a variant that is no longer active');
select is((select count(*)::int from public.inventory_reservations where batch_id=current_setting('test.stage8_batch2')::uuid and status='reserved'),2,'inactive-variant rejection preserves every reservation');
update public.ingredient_variants
set is_active=true
where tenant_id=current_setting('test.stage8_tenant')::uuid
  and variant_id=current_setting('test.stage8_variant')::uuid;

update public.ingredient_lots set status='rejected' where lot_id='40000000-0000-4000-8000-000000000002';
select throws_ok(
 $$select public.adineh_transition_inventory_reservation_batch(
 current_setting('test.stage8_tenant')::uuid,current_setting('test.stage8_owner')::uuid,
 current_setting('test.stage8_batch2')::uuid,'30000000-0000-4000-8000-000000000015','consume',current_setting('test.stage8_consume_time')::timestamptz)$$,
 '23514', null, 'invalid child lot aborts whole batch consumption');
select is((select count(*)::int from public.inventory_movements where tenant_id=current_setting('test.stage8_tenant')::uuid and movement_type='consumption'),0,'failed consumption rolls back all ledger movements');
select is((select count(*)::int from public.inventory_reservations where batch_id=current_setting('test.stage8_batch2')::uuid and status='reserved'),2,'failed consumption leaves every child reservation active');
update public.ingredient_lots set status='verified' where lot_id='40000000-0000-4000-8000-000000000002';

select public.adineh_transition_inventory_reservation_batch(
 current_setting('test.stage8_tenant')::uuid,current_setting('test.stage8_owner')::uuid,
 current_setting('test.stage8_batch2')::uuid,'30000000-0000-4000-8000-000000000016','consume',current_setting('test.stage8_consume_time')::timestamptz
);
select is((select count(*)::int from public.inventory_reservations where batch_id=current_setting('test.stage8_batch2')::uuid and status='consumed'),2,'successful consumption transitions every child reservation');
select is((select count(*)::int from public.inventory_movements where tenant_id=current_setting('test.stage8_tenant')::uuid and movement_type='consumption'),2,'successful consumption appends one immutable ledger movement per lot');
select is((public.adineh_transition_inventory_reservation_batch(
 current_setting('test.stage8_tenant')::uuid,current_setting('test.stage8_owner')::uuid,
 current_setting('test.stage8_batch2')::uuid,'30000000-0000-4000-8000-000000000016','consume',current_setting('test.stage8_consume_time')::timestamptz)->>'idempotent_replay'),'true','consume retry is idempotent');

select throws_ok(
 $$select public.adineh_reserve_inventory_fefo_batch(
 current_setting('test.stage8_tenant')::uuid,current_setting('test.stage8_other_user')::uuid,
 current_setting('test.stage8_site')::uuid,'STAGE8_TEST_ING',current_setting('test.stage8_variant')::uuid,
 1,'30000000-0000-4000-8000-000000000017','fixture',null,null)$$,
 '42501', null, 'cross-tenant actor cannot reserve another tenant stock');
select throws_ok(
 $$select public.adineh_get_inventory_stock_snapshot(
 current_setting('test.stage8_tenant')::uuid,
 current_setting('test.stage8_other_user')::uuid,
 current_setting('test.stage8_site')::uuid,
 array['STAGE8_TEST_ING'],
 jsonb_build_object('STAGE8_TEST_ING',current_setting('test.stage8_variant')))$$,
 '42501', null, 'cross-tenant actor cannot read another tenant stock snapshot');

select * from finish();
rollback;
