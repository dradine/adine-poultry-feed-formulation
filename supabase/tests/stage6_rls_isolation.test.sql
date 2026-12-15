BEGIN;

CREATE EXTENSION IF NOT EXISTS pgtap WITH SCHEMA extensions;
SELECT plan(4);

-- Two synthetic tenants and principals. Disable FK triggers only while creating
-- membership fixtures because this database test does not create auth.users.
SET LOCAL session_replication_role = replica;
INSERT INTO public.tenants (tenant_id, tenant_name)
VALUES
  ('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', 'Stage 6 Tenant A'),
  ('bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb', 'Stage 6 Tenant B');

INSERT INTO public.tenant_memberships (tenant_id, user_id, role, is_active)
VALUES
  ('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa','eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee','owner',TRUE),
  ('bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb','ffffffff-ffff-4fff-8fff-ffffffffffff','owner',TRUE);

INSERT INTO public.ingredient_catalog (ingredient_id, canonical_name, ingredient_group)
VALUES ('STAGE6_RLS_FIXTURE','Stage 6 RLS fixture','test')
ON CONFLICT (ingredient_id) DO NOTHING;
SET LOCAL session_replication_role = origin;

INSERT INTO public.ingredient_lots (lot_id, tenant_id, ingredient_id, lot_code, status)
VALUES
  ('11111111-1111-4111-8111-111111111111',
   'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa','STAGE6_RLS_FIXTURE','TENANT-A-LOT','unverified'),
  ('22222222-2222-4222-8222-222222222222',
   'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb','STAGE6_RLS_FIXTURE','TENANT-B-LOT','unverified');

CREATE TEMP TABLE stage6_rls_results (
  tenant_a_visible integer,
  tenant_b_visible integer,
  cross_tenant_insert text
);
GRANT UPDATE ON stage6_rls_results TO authenticated;
INSERT INTO stage6_rls_results DEFAULT VALUES;

SET LOCAL ROLE authenticated;
SELECT set_config('request.jwt.claim.sub','eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee',TRUE);
UPDATE pg_temp.stage6_rls_results
SET tenant_a_visible = (SELECT count(*)::integer FROM public.ingredient_lots);

DO $$
BEGIN
  BEGIN
    INSERT INTO public.ingredient_lots
      (lot_id, tenant_id, ingredient_id, lot_code, status)
    VALUES (
      '33333333-3333-4333-8333-333333333333',
      'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb',
      'STAGE6_RLS_FIXTURE','CROSS-TENANT-INSERT','unverified'
    );
    UPDATE pg_temp.stage6_rls_results SET cross_tenant_insert='allowed';
  EXCEPTION WHEN insufficient_privilege THEN
    UPDATE pg_temp.stage6_rls_results SET cross_tenant_insert='denied';
  END;
END;
$$;

SELECT set_config('request.jwt.claim.sub','ffffffff-ffff-4fff-8fff-ffffffffffff',TRUE);
UPDATE pg_temp.stage6_rls_results
SET tenant_b_visible = (SELECT count(*)::integer FROM public.ingredient_lots);
RESET ROLE;

SELECT ok(has_table_privilege('authenticated','public.ingredient_lots','INSERT'),
  'authenticated role has INSERT privilege so cross-tenant denial is enforced by RLS');
SELECT is((SELECT tenant_a_visible FROM pg_temp.stage6_rls_results), 1,
  'tenant A principal can read only tenant A ingredient lots');
SELECT is((SELECT cross_tenant_insert FROM pg_temp.stage6_rls_results), 'denied',
  'tenant A principal cannot insert a lot into tenant B');
SELECT is((SELECT tenant_b_visible FROM pg_temp.stage6_rls_results), 1,
  'tenant B principal can read only tenant B ingredient lots');


DELETE FROM public.ingredient_lots
WHERE lot_id IN (
  '11111111-1111-4111-8111-111111111111',
  '22222222-2222-4222-8222-222222222222'
);
DELETE FROM public.tenant_memberships
WHERE tenant_id IN (
  'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
  'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb'
);
DELETE FROM public.tenants
WHERE tenant_id IN (
  'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
  'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb'
);
DELETE FROM public.ingredient_catalog WHERE ingredient_id='STAGE6_RLS_FIXTURE';

SELECT * FROM finish();
ROLLBACK;
