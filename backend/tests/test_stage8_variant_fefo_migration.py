from pathlib import Path

from pglast import parse_sql


ROOT = Path(__file__).resolve().parents[2]
MIGRATION = ROOT / "supabase" / "migrations" / "20261216170000_stage8_variant_registry_atomic_fefo.sql"


def test_variant_registry_and_atomic_fefo_migration_parses():
    sql = MIGRATION.read_text(encoding="utf-8")
    statements = parse_sql(sql)
    assert len(statements) >= 10


def test_variant_registry_is_tenant_scoped_and_provenance_required():
    sql = MIGRATION.read_text(encoding="utf-8").lower()
    assert "tenant_id uuid not null references public.tenants" in sql
    assert "source_provenance jsonb not null" in sql
    assert "source_provenance <> '{}'::jsonb" in sql
    assert "approval_status in ('draft','reviewed','approved','blocked','superseded')" in sql
    assert "ingredient_lots_tenant_variant_ingredient_fk" in sql


def test_migration_does_not_guess_variant_identity_or_seed_unverified_rows():
    sql = MIGRATION.read_text(encoding="utf-8").lower()
    assert "update public.ingredient_lots set variant_id" not in sql
    assert "insert into public.ingredient_variants" not in sql
    assert "ingredient_id = variant_id" not in sql


def test_fefo_batch_rpc_is_single_transaction_idempotent_and_variant_bound():
    sql = MIGRATION.read_text(encoding="utf-8").lower()
    assert "adineh_reserve_inventory_fefo_batch" in sql
    assert "inventory_reservation_batches_tenant_operation_unique" in sql
    assert "for update of l" in sql
    assert "order by l.expiry_date asc nulls last, l.received_date asc, l.lot_id asc" in sql
    assert "v_remaining > 0" in sql
    assert "raise exception 'insufficient approved, received and unexpired stock for fefo batch" in sql
    assert "idempotent_replay" in sql


def test_legacy_single_lot_reservation_also_requires_approved_variant():
    sql = MIGRATION.read_text(encoding="utf-8").lower()
    assert "only lots bound to an active, approved ingredient variant can be reserved" in sql
    assert "for share" in sql



def test_fefo_batch_serializes_same_tenant_operation_key_across_sites():
    sql = MIGRATION.read_text(encoding="utf-8").lower()
    assert "pg_advisory_xact_lock(" in sql
    assert "hashtextextended(p_tenant_id::text || ':' || p_operation_id::text, 0)" in sql
