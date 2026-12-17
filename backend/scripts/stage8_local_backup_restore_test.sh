#!/usr/bin/env bash
set -euo pipefail

DB_CONTAINER="$(docker ps --format '{{.Names}}' | grep -E '^supabase_db_' | head -n 1 || true)"
if [[ -z "${DB_CONTAINER}" ]]; then
  echo "Local Supabase PostgreSQL container was not found." >&2
  exit 2
fi

BACKUP_FILE="/tmp/adineh-stage8-local-backup.dump"
RESTORE_DB="stage8_restore_check"
cleanup() {
  docker exec "${DB_CONTAINER}" dropdb -U postgres --if-exists "${RESTORE_DB}" >/dev/null 2>&1 || true
  rm -f "${BACKUP_FILE}"
}
trap cleanup EXIT

# Snapshot application schemas plus the Auth/extension dependencies required by their policies and functions.
# Externally managed Storage/Realtime service schemas are deliberately outside this app restore drill.
docker exec "${DB_CONTAINER}" pg_dump -U postgres --format=custom --no-owner --no-acl \
  --schema=public --schema=private --schema=supabase_migrations --schema=auth \
  -d postgres > "${BACKUP_FILE}"
docker exec "${DB_CONTAINER}" createdb -U postgres "${RESTORE_DB}"
# A bare createdb initializes public by default; remove that empty schema so pg_restore can recreate it from the archive.
docker exec "${DB_CONTAINER}" psql -U postgres -d "${RESTORE_DB}" -v ON_ERROR_STOP=1 -c "DROP SCHEMA public CASCADE;"
# PostgreSQL extensions are not reliably reconstructed by a schema-filtered pg_dump.
# Reinstall the exact Supabase-local extension set needed by app constraints/functions.
docker exec "${DB_CONTAINER}" psql -U postgres -d "${RESTORE_DB}" -v ON_ERROR_STOP=1 -c \
  "CREATE SCHEMA IF NOT EXISTS extensions; CREATE EXTENSION IF NOT EXISTS btree_gist WITH SCHEMA extensions; CREATE EXTENSION IF NOT EXISTS pgcrypto WITH SCHEMA extensions; CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\" WITH SCHEMA extensions; CREATE EXTENSION IF NOT EXISTS pg_stat_statements WITH SCHEMA extensions;"
# Supabase-managed Storage is an external service schema and is not provisioned in a bare scratch database.
# Exclude only that externally managed schema; restore all application and migration objects.
# The destination is a newly created empty database; --clean would try to drop policies
# before their tables exist and is therefore incorrect for this restore drill.
docker exec -i "${DB_CONTAINER}" pg_restore -U postgres --single-transaction --exit-on-error --no-owner --no-acl --exclude-schema=storage --exclude-schema=extensions -d "${RESTORE_DB}" < "${BACKUP_FILE}"

EXPECTED="$(docker exec "${DB_CONTAINER}" psql -U postgres -d postgres -Atq -v ON_ERROR_STOP=1 -c "SELECT (SELECT count(*) FROM public.ingredient_catalog)||':'||(SELECT count(*) FROM public.requirement_values)||':'||(SELECT count(*) FROM public.added_supplement_specs)||':'||(SELECT count(*) FROM public.inventory_sites)||':'||(SELECT count(*) FROM public.inventory_movements)||':'||(SELECT count(*) FROM public.inventory_reservations)||':'||(SELECT count(*) FROM public.inventory_reservation_batches)||':'||(SELECT count(*) FROM supabase_migrations.schema_migrations)")"
RESTORED="$(docker exec "${DB_CONTAINER}" psql -U postgres -d "${RESTORE_DB}" -Atq -v ON_ERROR_STOP=1 -c "SELECT (SELECT count(*) FROM public.ingredient_catalog)||':'||(SELECT count(*) FROM public.requirement_values)||':'||(SELECT count(*) FROM public.added_supplement_specs)||':'||(SELECT count(*) FROM public.inventory_sites)||':'||(SELECT count(*) FROM public.inventory_movements)||':'||(SELECT count(*) FROM public.inventory_reservations)||':'||(SELECT count(*) FROM public.inventory_reservation_batches)||':'||(SELECT count(*) FROM supabase_migrations.schema_migrations)")"

if [[ "${EXPECTED}" != "${RESTORED}" ]]; then
  echo "Backup/restore data reconciliation failed." >&2
  echo "Expected: ${EXPECTED}" >&2
  echo "Restored: ${RESTORED}" >&2
  exit 1
fi

RPC_PRESENT="$(docker exec "${DB_CONTAINER}" psql -U postgres -d "${RESTORE_DB}" -Atq -v ON_ERROR_STOP=1 -c "SELECT to_regprocedure('public.adineh_get_inventory_stock_snapshot(uuid,uuid,uuid,text[],jsonb)') IS NOT NULL")"
if [[ "${RPC_PRESENT}" != "t" ]]; then
  echo "Atomic inventory snapshot RPC missing after restore." >&2
  exit 1
fi

echo "Stage 8 local backup/restore drill passed; reference data, inventory ledger counts and atomic snapshot RPC reconciled."
