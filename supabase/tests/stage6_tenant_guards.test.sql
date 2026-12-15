BEGIN;

CREATE EXTENSION IF NOT EXISTS pgtap WITH SCHEMA extensions;
SELECT plan(6);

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

-- Create synthetic membership rows without auth/tenant FK fixtures. They are
-- deleted before the test transaction completes; only the authorization
-- predicate is under test here.
SET LOCAL session_replication_role = replica;
INSERT INTO public.tenant_memberships (tenant_id, user_id, role, is_active)
VALUES
  ('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa','eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee','lab_technician',TRUE),
  ('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa','ffffffff-ffff-4fff-8fff-ffffffffffff','lab_technician',FALSE);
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

-- Idempotent replay must still re-check current membership before the
-- original RPC can return a previously stored response.
SELECT throws_ok(
  $$SELECT public.adineh_apply_sync_batch_guarded(
      'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
      'ffffffff-ffff-4fff-8fff-ffffffffffff',
      '[]'::jsonb
    )$$,
  '42501',
  'Sync actor is not an active member of this tenant',
  'sync replay rejects a revoked or inactive tenant membership before idempotency lookup'
);

-- Inactive membership is not sufficient for persistence.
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
  'inactive tenant membership is rejected'
);

DELETE FROM public.tenant_memberships
WHERE tenant_id='aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa'
  AND user_id IN (
    'eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee',
    'ffffffff-ffff-4fff-8fff-ffffffffffff'
  );

SELECT * FROM finish();
ROLLBACK;
