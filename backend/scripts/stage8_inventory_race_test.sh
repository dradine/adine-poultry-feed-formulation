#!/usr/bin/env bash
set -euo pipefail

DB_URL="${1:-${DB_URL:-}}"
if [[ -z "${DB_URL}" ]]; then
  echo "DB_URL is required (use the local Supabase DB_URL)." >&2
  exit 2
fi

psql "${DB_URL}" -v ON_ERROR_STOP=1 <<'SQL'
INSERT INTO auth.users (id,aud,role,email,encrypted_password,email_confirmed_at,raw_app_meta_data,raw_user_meta_data,created_at,updated_at)
VALUES
 ('10000000-0000-4000-8000-000000000101','authenticated','authenticated','stage8-race-owner@example.test','',now(),'{}'::jsonb,'{}'::jsonb,now(),now()),
 ('10000000-0000-4000-8000-000000000102','authenticated','authenticated','stage8-race-reviewer@example.test','',now(),'{}'::jsonb,'{}'::jsonb,now(),now());

INSERT INTO public.tenants(tenant_id,tenant_name)
VALUES ('20000000-0000-4000-8000-000000000101','Stage 8 independent-session race fixture');

INSERT INTO public.tenant_memberships(tenant_id,user_id,role,is_active)
VALUES
 ('20000000-0000-4000-8000-000000000101','10000000-0000-4000-8000-000000000101','owner',true),
 ('20000000-0000-4000-8000-000000000101','10000000-0000-4000-8000-000000000102','nutritionist',true);

INSERT INTO public.ingredient_catalog(ingredient_id,canonical_name,ingredient_group,is_active)
VALUES ('STAGE8_RACE_TEST_ING','Stage 8 race test ingredient','test',true);

SELECT public.adineh_create_inventory_site(
 '20000000-0000-4000-8000-000000000101','10000000-0000-4000-8000-000000000101',
 'RACE_TEST','Stage 8 race test store','30000000-0000-4000-8000-000000000101','UTC'
);

SELECT site_id AS race_site_id
FROM public.inventory_sites
WHERE tenant_id='20000000-0000-4000-8000-000000000101' AND site_code='RACE_TEST'
\\gset

SELECT public.adineh_create_ingredient_variant(
 '20000000-0000-4000-8000-000000000101','10000000-0000-4000-8000-000000000101',
 '30000000-0000-4000-8000-000000000102','STAGE8_RACE_TEST_ING','RACE_STD','Stage 8 race test variant',
 '{"dry_matter_pct":88.0}'::jsonb,
 '{"source_id":"stage8-race-fixture","source_version":"1","source_hash":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","locator":"fixture/race","evidence_class":"laboratory","license_status":"unknown"}'::jsonb
);

SELECT variant_id AS race_variant_id
FROM public.ingredient_variants
WHERE tenant_id='20000000-0000-4000-8000-000000000101'
  AND ingredient_id='STAGE8_RACE_TEST_ING' AND variant_code='RACE_STD'
\gset

SELECT public.adineh_update_ingredient_variant_draft(
 '20000000-0000-4000-8000-000000000101','10000000-0000-4000-8000-000000000101',
 :'race_variant_id','30000000-0000-4000-8000-000000000103',
 'Stage 8 race test variant v2','{"dry_matter_pct":88.5}'::jsonb,
 '{"source_id":"stage8-race-fixture","source_version":"2","source_hash":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","locator":"fixture/race-v2","evidence_class":"laboratory","license_status":"unknown"}'::jsonb
);

SELECT public.adineh_assign_ingredient_variant_reviewer(
 '20000000-0000-4000-8000-000000000101','10000000-0000-4000-8000-000000000101',
 :'race_variant_id','10000000-0000-4000-8000-000000000102',
 '30000000-0000-4000-8000-000000000104','Independent race-fixture review.'
);

SELECT public.adineh_review_ingredient_variant(
 '20000000-0000-4000-8000-000000000101','10000000-0000-4000-8000-000000000102',
 :'race_variant_id','30000000-0000-4000-8000-000000000105',
 'approve','Independent reviewer approved race fixture.'
);

INSERT INTO public.ingredient_lots(lot_id,tenant_id,ingredient_id,lot_code,status,coa_review_status,received_date,expiry_date)
VALUES ('40000000-0000-4000-8000-000000000101','20000000-0000-4000-8000-000000000101',
 'STAGE8_RACE_TEST_ING','RACE-LOT-01','unverified','not_submitted',current_date,current_date+30);

SELECT public.adineh_attach_coa_metadata(
 '20000000-0000-4000-8000-000000000101','10000000-0000-4000-8000-000000000101',
 '40000000-0000-4000-8000-000000000101',
 '20000000-0000-4000-8000-000000000101/40000000-0000-4000-8000-000000000101/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa_race.pdf',
 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa','race.pdf','application/pdf'
);
SELECT public.adineh_review_lot_coa('20000000-0000-4000-8000-000000000101','10000000-0000-4000-8000-000000000101','40000000-0000-4000-8000-000000000101','approved','Race fixture COA reviewed.');
SELECT public.adineh_review_ingredient_lot('20000000-0000-4000-8000-000000000101','10000000-0000-4000-8000-000000000101','40000000-0000-4000-8000-000000000101','verified','Race fixture lot verified.');
SELECT public.adineh_bind_ingredient_lot_variant(
 '20000000-0000-4000-8000-000000000101','10000000-0000-4000-8000-000000000101',
 '40000000-0000-4000-8000-000000000101',:'race_variant_id',
 '30000000-0000-4000-8000-000000000106',
 '{"source_id":"stage8-race-coa","source_version":"1","source_hash":"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc","locator":"coa/race","evidence_class":"COA","license_status":"unknown"}'::jsonb
);
SELECT public.adineh_record_inventory_movement(
 '20000000-0000-4000-8000-000000000101','10000000-0000-4000-8000-000000000101',
  :'race_site_id','40000000-0000-4000-8000-000000000101',
 'receipt',10,'30000000-0000-4000-8000-000000000107','race_test',null,'10 kg race fixture receipt',now()
);
SQL

SITE_ID="$(psql "${DB_URL}" -Atq -v ON_ERROR_STOP=1 -c "SELECT site_id FROM public.inventory_sites WHERE tenant_id='20000000-0000-4000-8000-000000000101' AND site_code='RACE_TEST'")"
VARIANT_ID="$(psql "${DB_URL}" -Atq -v ON_ERROR_STOP=1 -c "SELECT variant_id FROM public.ingredient_variants WHERE tenant_id='20000000-0000-4000-8000-000000000101' AND ingredient_id='STAGE8_RACE_TEST_ING' AND variant_code='RACE_STD'")"
if [[ -z "${SITE_ID}" || -z "${VARIANT_ID}" ]]; then
  echo "Race fixture variant was not created." >&2
  exit 1
fi

RESERVE_1="30000000-0000-4000-8000-000000000108"
RESERVE_2="30000000-0000-4000-8000-000000000109"
RESERVE_SQL_1="SELECT pg_sleep(0.5); SELECT public.adineh_reserve_inventory_fefo_batch('20000000-0000-4000-8000-000000000101','10000000-0000-4000-8000-000000000101','${SITE_ID}','STAGE8_RACE_TEST_ING','${VARIANT_ID}',7,'${RESERVE_1}','race_test',NULL,NULL);"
RESERVE_SQL_2="SELECT pg_sleep(0.5); SELECT public.adineh_reserve_inventory_fefo_batch('20000000-0000-4000-8000-000000000101','10000000-0000-4000-8000-000000000101','${SITE_ID}','STAGE8_RACE_TEST_ING','${VARIANT_ID}',7,'${RESERVE_2}','race_test',NULL,NULL);"

set +e
psql "${DB_URL}" -v ON_ERROR_STOP=1 -v VERBOSITY=verbose -c "${RESERVE_SQL_1}" >/tmp/stage8-reserve-1.log 2>&1 &
PID_1=$!
psql "${DB_URL}" -v ON_ERROR_STOP=1 -v VERBOSITY=verbose -c "${RESERVE_SQL_2}" >/tmp/stage8-reserve-2.log 2>&1 &
PID_2=$!
wait "${PID_1}"; RC_1=$?
wait "${PID_2}"; RC_2=$?
set -e

if ! { [[ "${RC_1}" -eq 0 && "${RC_2}" -ne 0 ]] || [[ "${RC_1}" -ne 0 && "${RC_2}" -eq 0 ]]; }; then
  cat /tmp/stage8-reserve-1.log /tmp/stage8-reserve-2.log
  echo "Expected exactly one successful reservation race contender." >&2
  exit 1
fi
if [[ "${RC_1}" -ne 0 ]]; then
  grep -q "Insufficient approved, received and unexpired stock for FEFO batch" /tmp/stage8-reserve-1.log
else
  grep -q "Insufficient approved, received and unexpired stock for FEFO batch" /tmp/stage8-reserve-2.log
fi

BATCH_ID="$(psql "${DB_URL}" -Atq -v ON_ERROR_STOP=1 -c "SELECT batch_id FROM public.inventory_reservation_batches WHERE tenant_id='20000000-0000-4000-8000-000000000101' AND operation_id IN ('${RESERVE_1}','${RESERVE_2}')")"
if [[ -z "${BATCH_ID}" ]]; then
  echo "No successful reservation batch was persisted." >&2
  exit 1
fi
RESERVED_OK="$(psql "${DB_URL}" -Atq -v ON_ERROR_STOP=1 -c "SELECT coalesce(sum(quantity_kg),0)=7::numeric FROM public.inventory_reservations WHERE batch_id='${BATCH_ID}' AND status='reserved'")"
if [[ "${RESERVED_OK}" != "t" ]]; then
  echo "Race over-reserved stock; expected exactly 7 kg." >&2
  exit 1
fi

CONSUME_1="30000000-0000-4000-8000-000000000110"
CONSUME_2="30000000-0000-4000-8000-000000000111"
CONSUME_SQL_1="SELECT pg_sleep(0.5); SELECT public.adineh_transition_inventory_reservation_batch('20000000-0000-4000-8000-000000000101','10000000-0000-4000-8000-000000000101','${BATCH_ID}','${CONSUME_1}','consume',now());"
CONSUME_SQL_2="SELECT pg_sleep(0.5); SELECT public.adineh_transition_inventory_reservation_batch('20000000-0000-4000-8000-000000000101','10000000-0000-4000-8000-000000000101','${BATCH_ID}','${CONSUME_2}','consume',now());"

set +e
psql "${DB_URL}" -v ON_ERROR_STOP=1 -v VERBOSITY=verbose -c "${CONSUME_SQL_1}" >/tmp/stage8-consume-1.log 2>&1 &
PID_1=$!
psql "${DB_URL}" -v ON_ERROR_STOP=1 -v VERBOSITY=verbose -c "${CONSUME_SQL_2}" >/tmp/stage8-consume-2.log 2>&1 &
PID_2=$!
wait "${PID_1}"; RC_1=$?
wait "${PID_2}"; RC_2=$?
set -e

if ! { [[ "${RC_1}" -eq 0 && "${RC_2}" -ne 0 ]] || [[ "${RC_1}" -ne 0 && "${RC_2}" -eq 0 ]]; }; then
  cat /tmp/stage8-consume-1.log /tmp/stage8-consume-2.log
  echo "Expected exactly one successful consume race contender." >&2
  exit 1
fi
if [[ "${RC_1}" -ne 0 ]]; then
  grep -q "Inventory reservation batch is not wholly active" /tmp/stage8-consume-1.log
else
  grep -q "Inventory reservation batch is not wholly active" /tmp/stage8-consume-2.log
fi

CONSUMED_RESERVATIONS="$(psql "${DB_URL}" -Atq -v ON_ERROR_STOP=1 -c "SELECT count(*) FROM public.inventory_reservations WHERE batch_id='${BATCH_ID}' AND status='consumed'")"
CONSUMPTION_MOVEMENTS="$(psql "${DB_URL}" -Atq -v ON_ERROR_STOP=1 -c "SELECT count(*) FROM public.inventory_movements WHERE tenant_id='20000000-0000-4000-8000-000000000101' AND movement_type='consumption' AND lot_id='40000000-0000-4000-8000-000000000101'")"
if [[ "${CONSUMED_RESERVATIONS}" != "1" || "${CONSUMPTION_MOVEMENTS}" != "1" ]]; then
  echo "Concurrent consume did not reconcile exactly once: reservations=${CONSUMED_RESERVATIONS}, movements=${CONSUMPTION_MOVEMENTS}." >&2
  exit 1
fi

echo "Stage 8 independent-session race test passed: one 7 kg reservation and one consumption movement under concurrent contenders."
