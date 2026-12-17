#!/usr/bin/env bash
set -euo pipefail

DB_URL="${1:-${DB_URL:-}}"
if [[ -z "${DB_URL}" ]]; then
  echo "DB_URL is required (use the local Supabase DB_URL)." >&2
  exit 2
fi

BACKUP_FILE="/tmp/adineh-stage8-local-backup.dump"
RESTORE_DB="stage8_restore_check"
RESTORE_URL="${DB_URL%/*}/${RESTORE_DB}"
cleanup() {
  dropdb --if-exists --maintenance-db="${DB_URL}" "${RESTORE_DB}" >/dev/null 2>&1 || true
  rm -f "${BACKUP_FILE}"
}
trap cleanup EXIT

pg_dump --format=custom --no-owner --no-acl --file="${BACKUP_FILE}" "${DB_URL}"
createdb --maintenance-db="${DB_URL}" "${RESTORE_DB}"
pg_restore --exit-on-error --no-owner --no-acl --dbname="${RESTORE_URL}" "${BACKUP_FILE}"

EXPECTED="$(psql "${DB_URL}" -Atq -v ON_ERROR_STOP=1 -c "SELECT (SELECT count(*) FROM public.ingredient_catalog)||':'||(SELECT count(*) FROM public.requirement_values)||':'||(SELECT count(*) FROM public.added_supplement_specs)||':'||(SELECT count(*) FROM public.inventory_sites)||':'||(SELECT count(*) FROM public.inventory_movements)||':'||(SELECT count(*) FROM public.inventory_reservations)||':'||(SELECT count(*) FROM public.inventory_reservation_batches)||':'||(SELECT count(*) FROM supabase_migrations.schema_migrations)")"
RESTORED="$(psql "${RESTORE_URL}" -Atq -v ON_ERROR_STOP=1 -c "SELECT (SELECT count(*) FROM public.ingredient_catalog)||':'||(SELECT count(*) FROM public.requirement_values)||':'||(SELECT count(*) FROM public.added_supplement_specs)||':'||(SELECT count(*) FROM public.inventory_sites)||':'||(SELECT count(*) FROM public.inventory_movements)||':'||(SELECT count(*) FROM public.inventory_reservations)||':'||(SELECT count(*) FROM public.inventory_reservation_batches)||':'||(SELECT count(*) FROM supabase_migrations.schema_migrations)")"

if [[ "${EXPECTED}" != "${RESTORED}" ]]; then
  echo "Backup/restore data reconciliation failed." >&2
  echo "Expected: ${EXPECTED}" >&2
  echo "Restored: ${RESTORED}" >&2
  exit 1
fi

RPC_PRESENT="$(psql "${RESTORE_URL}" -Atq -v ON_ERROR_STOP=1 -c "SELECT to_regprocedure('public.adineh_get_inventory_stock_snapshot(uuid,uuid,uuid,text[],jsonb)') IS NOT NULL")"
if [[ "${RPC_PRESENT}" != "t" ]]; then
  echo "Atomic inventory snapshot RPC missing after restore." >&2
  exit 1
fi

echo "Stage 8 local backup/restore drill passed; reference data, inventory ledger counts and atomic snapshot RPC reconciled."
