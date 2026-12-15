-- Stage 6: security catalog regression tests.
-- Run with: supabase test db
-- These assertions are read-only apart from pgTAP extension/test bookkeeping.
BEGIN;
CREATE EXTENSION IF NOT EXISTS pgtap WITH SCHEMA extensions;
SELECT no_plan();

-- Every exposed or tenant-bearing application table must retain RLS.
SELECT ok(
  to_regclass(format('public.%I', t.table_name)) IS NOT NULL
  AND (SELECT c.relrowsecurity FROM pg_class c WHERE c.oid = to_regclass(format('public.%I', t.table_name))),
  format('RLS enabled on public.%I', t.table_name)
)
FROM unnest(ARRAY[
  'tenants','tenant_memberships','source_documents','source_versions',
  'nutrient_definitions','strain_profiles','strain_profile_versions',
  'requirement_profiles','requirement_values','ingredient_catalog',
  'ingredient_lots','ingredient_analyses','model_registry','model_parameters',
  'engine_versions','flocks','flock_observations','feed_mill_constraints',
  'engine_runs','formula_candidates','formula_lines','audit_events',
  'sync_operations','ration_drafts'
]) AS t(table_name);

-- The service-only persistence functions must remain SECURITY INVOKER.
SELECT ok(
  coalesce((
    SELECT NOT p.prosecdef
    FROM pg_proc p
    WHERE p.oid = to_regprocedure(
      'public.adineh_persist_engine_run(uuid,uuid,text,text,text,text,jsonb,jsonb,jsonb,jsonb,text,text,text,jsonb)'
    )
  ), false),
  'engine persistence RPC exists and is SECURITY INVOKER'
);

SELECT ok(
  coalesce((
    SELECT NOT p.prosecdef
    FROM pg_proc p
    WHERE p.oid = to_regprocedure('public.adineh_apply_sync_batch_guarded(uuid,uuid,jsonb)')
  ), false),
  'guarded sync RPC exists and is SECURITY INVOKER'
);

-- Browser roles must not execute privileged persistence RPCs; backend role must.
SELECT ok(
  NOT has_function_privilege(
    'anon',
    'public.adineh_persist_engine_run(uuid,uuid,text,text,text,text,jsonb,jsonb,jsonb,jsonb,text,text,text,jsonb)',
    'EXECUTE'
  ),
  'anon cannot execute engine persistence RPC'
);
SELECT ok(
  NOT has_function_privilege(
    'authenticated',
    'public.adineh_persist_engine_run(uuid,uuid,text,text,text,text,jsonb,jsonb,jsonb,jsonb,text,text,text,jsonb)',
    'EXECUTE'
  ),
  'authenticated cannot execute engine persistence RPC directly'
);
SELECT ok(
  has_function_privilege(
    'service_role',
    'public.adineh_persist_engine_run(uuid,uuid,text,text,text,text,jsonb,jsonb,jsonb,jsonb,text,text,text,jsonb)',
    'EXECUTE'
  ),
  'service_role can execute engine persistence RPC'
);
SELECT ok(
  NOT has_function_privilege('authenticated',
    'public.adineh_apply_sync_batch_guarded(uuid,uuid,jsonb)', 'EXECUTE'),
  'authenticated cannot execute guarded sync RPC directly'
);
SELECT ok(
  has_function_privilege('service_role',
    'public.adineh_apply_sync_batch_guarded(uuid,uuid,jsonb)', 'EXECUTE'),
  'service_role can execute guarded sync RPC'
);

-- The membership guard must be attached and enabled on sync_operations.
SELECT ok(
  EXISTS (
    SELECT 1
    FROM pg_trigger tr
    JOIN pg_class c ON c.oid = tr.tgrelid
    WHERE c.oid = 'public.sync_operations'::regclass
      AND tr.tgname = 'sync_operations_actor_membership_guard'
      AND NOT tr.tgisinternal
      AND tr.tgenabled IN ('O','A')
  ),
  'sync actor membership trigger exists and is enabled'
);

-- Sensitive tenant-owned tables must not silently lose all row policies.
SELECT ok(
  EXISTS (SELECT 1 FROM pg_policies p
          WHERE p.schemaname='public' AND p.tablename=t.table_name),
  format('tenant policy exists for public.%I', t.table_name)
)
FROM unnest(ARRAY[
  'tenants','tenant_memberships','ingredient_lots','ingredient_analyses',
  'flocks','flock_observations','feed_mill_constraints','engine_runs',
  'formula_candidates','formula_lines','audit_events','sync_operations',
  'ration_drafts'
]) AS t(table_name);

SELECT * FROM finish();
ROLLBACK;
