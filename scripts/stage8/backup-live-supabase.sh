#!/usr/bin/env bash
set -Eeuo pipefail

# Creates a private logical backup of the linked Adineh Supabase project.
# It never applies migrations, changes schema, or writes to the remote database.
# Run from the repository root after installing Supabase CLI and Docker.

readonly EXPECTED_PROJECT_REF="rizjpwmyvxvtbyzcnnvr"
readonly BACKUP_ROOT="${STAGE8_BACKUP_ROOT:-${HOME}/.local/share/adineh-stage8-backups}"
readonly TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
readonly BACKUP_DIR="${BACKUP_ROOT}/${EXPECTED_PROJECT_REF}/${TIMESTAMP}"

fail() {
  printf 'ERROR: %s\n' "$*" >&2
  exit 1
}

command -v supabase >/dev/null 2>&1 || fail "Supabase CLI is required."
command -v docker >/dev/null 2>&1 || fail "Docker is required by Supabase CLI db dump."
command -v git >/dev/null 2>&1 || fail "Git is required to verify the repository root."

repo_root="$(git rev-parse --show-toplevel 2>/dev/null)" || fail "Run this script from inside the Adineh repository."
cd "$repo_root"

# Restrict backup file permissions; the data dump may contain sensitive records.
umask 077
mkdir -p "$BACKUP_DIR"
chmod 700 "$BACKUP_DIR"

printf 'Adineh Stage 8 live database backup\n'
printf 'Expected project: %s\n' "$EXPECTED_PROJECT_REF"
printf 'Output directory: %s\n' "$BACKUP_DIR"
printf '\nThe next command links this local checkout to the expected project.\n'
printf 'Supabase CLI will prompt for the database password; do not paste it into chat or commit it.\n\n'

supabase link --project-ref "$EXPECTED_PROJECT_REF"

# Read-only migration history check before exporting.
supabase migration list --linked > "$BACKUP_DIR/migration-history.txt"

# Supabase CLI excludes managed schemas (including auth/storage) by design.
# These files capture project roles, public application schema, and public data.
supabase db dump --linked --role-only --file "$BACKUP_DIR/roles.sql"
supabase db dump --linked --file "$BACKUP_DIR/schema.sql"
supabase db dump --linked --data-only --use-copy \
  -x "storage.buckets_vectors" \
  -x "storage.vector_indexes" \
  --file "$BACKUP_DIR/data.sql"

for file in roles.sql schema.sql data.sql migration-history.txt; do
  [[ -s "$BACKUP_DIR/$file" ]] || fail "Backup output is missing or empty: $file"
done

{
  printf 'project_ref=%s\n' "$EXPECTED_PROJECT_REF"
  printf 'created_utc=%s\n' "$TIMESTAMP"
  printf 'supabase_cli_version=%s\n' "$(supabase --version)"
  printf 'scope=roles + public schema + public data; Supabase-managed auth/storage schemas are excluded by CLI"
  printf '\nSHA-256 checksums:\n'
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$BACKUP_DIR/roles.sql" "$BACKUP_DIR/schema.sql" "$BACKUP_DIR/data.sql" "$BACKUP_DIR/migration-history.txt"
  else
    shasum -a 256 "$BACKUP_DIR/roles.sql" "$BACKUP_DIR/schema.sql" "$BACKUP_DIR/data.sql" "$BACKUP_DIR/migration-history.txt"
  fi
} > "$BACKUP_DIR/MANIFEST.txt"
chmod 600 "$BACKUP_DIR"/*

printf '\nBackup export completed.\n'
printf 'Directory: %s\n' "$BACKUP_DIR"
printf 'Manifest: %s/MANIFEST.txt\n' "$BACKUP_DIR"
printf '\nIMPORTANT: This is an export, not yet a restore proof. Do not apply Stage 8 migrations to the live project until a separate restore drill succeeds.\n'
