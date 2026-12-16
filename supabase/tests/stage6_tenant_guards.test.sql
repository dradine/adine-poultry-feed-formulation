BEGIN;

CREATE EXTENSION IF NOT EXISTS pgtap WITH SCHEMA extensions;
SELECT plan(8);

-- A non-member must be rejected by the database trigger before sync_operations
-- can reach its tenant/user foreign keys.
SELECT throws_ok(
  $$INSERT INTO public.sync_operations (
      tenant_id, operation_id, actor_user_id, entity_type, entity_id,
      action, base_version, payload, status
    ) VALUES (
      'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
      'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb',
      'cccccccc-cccc-4ccc-8ccc-cccccccccccc',
      'ration_draft',
      'dddddddd-dddd-4ddd-8ddd-dddddddddddd',
      'upsert', 0, '{}'::jsonb, 'received'
    )$$,
  '42501',
  'Sync actor is not an active member of this tenant',
  'sync writes reject an actor without active tenant membership'
);

-- The persistence RPC must reject a non-member before engine lookup or inserts.
SELECT throws_ok(
  $$SELECT public.adineh_persist_engine_run(
      'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
      'cccccccc-cccc-4ccc-8ccc-cccccccccccc',
      'missing-engine', '0.0.0',
      repeat('a',64), repeat('b',64),
      '{}'::jsonb, '{}'::jsonb, '[]'::jsonb, '{}'::jsonb,
      'analysis', NULL, NULL, NULL
    )$$,
  '42501',
  'Engine actor is not an active member of this tenant',
  'engine persistence rejects a non-member actor'
);

-- Synthetic memberships avoid creating auth.users/tenant fixtures; all rows
-- are transaction-scoped and rolled back after the assertions.
SET LOCAL session_replication_role = replica;
INSERT INTO public.tenant_memberships (tenant_id, user_id, role, is_active)
VALUES
  ('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa','eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee','lab_technician',TRUE),
  ('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa','ffffffff-ffff-4fff-8fff-ffffffffffff','lab_technician',FALSE),
  ('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa','dddddddd-dddd-4ddd-8ddd-dddddddddddd','lab_technician',TRUE);

-- Seed one previously applied operation while bypassing only fixture FKs and
-- the insert trigger; the behavior under test is the guarded replay RPC.
INSERT INTO public.sync_operations (
  tenant_id, operation_id, actor_user_id, entity_type, entity_id,
  action, base_version, payload, status, response_payload, processed_at
) VALUES (
  'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
  '99999999-9999-4999-8999-999999999999',
  'eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee',
  'ration_draft',
  '88888888-8888-4888-8888-888888888888',
  'upsert', 0, '{}'::jsonb, 'applied',
  '{"operation_id":"99999999-9999-4999-8999-999999999999","status":"applied"}'::jsonb,
  now()
);
SET LOCAL session_replication_role = origin;

-- Lab technicians may submit analysis runs, but cannot persist formulation candidates.
SELECT throws_ok(
  $$SELECT public.adineh_persist_engine_run(
      'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
      'eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee',
      'missing-engine', '0.0.0',
      repeat('a',64), repeat('b',64),
      '{}'::jsonb, '{}'::jsonb, '[]'::jsonb, '{}'::jsonb,
      'candidate_only', NULL, NULL, NULL
    )$$,
  '42501',
  'Only owners and nutritionists may persist formulation candidates',
  'lab technician cannot persist a formulation candidate'
);

-- The same active lab technician may persist an analysis result; execution
-- proceeds to the missing-engine release gate rather than failing role checks.
SELECT throws_ok(
  $$SELECT public.adineh_persist_engine_run(
      'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
      'eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee',
      'missing-engine', '0.0.0',
      repeat('a',64), repeat('b',64),
      '{}'::jsonb, '{}'::jsonb, '[]'::jsonb, '{}'::jsonb,
      'analysis', NULL, NULL, NULL
    )$$,
  '55000',
  'Engine version has not passed CI release gate',
  'active lab technician analysis is allowed through the role gate'
);

-- Revoked/inactive membership must be checked before an idempotency lookup.
SELECT throws_ok(
  $$SELECT public.adineh_apply_sync_batch_guarded(
      'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
      'ffffffff-ffff-4fff-8fff-ffffffffffff',
      '[{"operation_id":"99999999-9999-4999-8999-999999999999","entity_id":"88888888-8888-4888-8888-888888888888","entity_type":"ration_draft","action":"upsert","base_version":0,"payload":{}}]'::jsonb
    )$$,
  '42501',
  'Sync actor is not an active member of this tenant',
  'inactive member cannot replay a previously applied operation'
);

-- Inactive membership must also block engine persistence.
SELECT throws_ok(
  $$SELECT public.adineh_persist_engine_run(
      'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
      'ffffffff-ffff-4fff-8fff-ffffffffffff',
      'missing-engine', '0.0.0',
      repeat('a',64), repeat('b',64),
      '{}'::jsonb, '{}'::jsonb, '[]'::jsonb, '{}'::jsonb,
      'analysis', NULL, NULL, NULL
    )$$,
  '42501',
  'Engine actor is not an active member of this tenant',
  'inactive tenant membership is rejected for engine persistence'
);

-- A legitimate replay by the original active actor returns the stored response.
SELECT is(
  public.adineh_apply_sync_batch_guarded(
    'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
    'eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee',
    '[{"operation_id":"99999999-9999-4999-8999-999999999999","entity_id":"88888888-8888-4888-8888-888888888888","entity_type":"ration_draft","action":"upsert","base_version":0,"payload":{}}]'::jsonb
  ) -> 0 ->> 'status',
  'applied',
  'same active actor receives the original stored response on duplicate replay'
);

-- A different active tenant member cannot claim another actor's idempotency key.
SELECT throws_ok(
  $$SELECT public.adineh_apply_sync_batch_guarded(
      'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
      'dddddddd-dddd-4ddd-8ddd-dddddddddddd',
      '[{"operation_id":"99999999-9999-4999-8999-999999999999","entity_id":"88888888-8888-4888-8888-888888888888","entity_type":"ration_draft","action":"upsert","base_version":0,"payload":{}}]'::jsonb
    )$$,
  '42501',
  'Idempotency key already belongs to another actor',
  'another active tenant member cannot replay an operation owned by a different actor'
);

SELECT * FROM finish();
ROLLBACK;
