from pathlib import Path

from pglast import parse_sql


ROOT = Path(__file__).resolve().parents[2]
MIGRATION = ROOT / "supabase" / "migrations" / "20261217113208_stage8_atomic_batch_lifecycle.sql"


def test_atomic_batch_lifecycle_migration_parses():
    sql = MIGRATION.read_text(encoding="utf-8")
    assert len(parse_sql(sql)) >= 10


def test_batch_lifecycle_is_atomic_idempotent_and_tenant_scoped():
    sql = MIGRATION.read_text(encoding="utf-8").lower()
    assert "inventory_reservation_batch_events_tenant_operation_unique" in sql
    assert "pg_advisory_xact_lock(" in sql
    assert "for update" in sql
    assert "status <> 'reserved'" in sql
    assert "release_operation_id = gen_random_uuid()" in sql
    assert "'consumption'" in sql
    assert "consumed_movement_id = v_movement.movement_id" in sql
    assert "idempotent_replay" in sql
    assert "p_action is null" in sql
    assert "requested_occurred_at" in sql
    assert "allocations do not reconcile to requested quantity" in sql
    assert "expired reservation cannot be consumed" in sql
    assert "currently verified, coa-approved and unexpired lots can be consumed" in sql
    assert "is not distinct from p_occurred_at" in sql


def test_batch_transition_does_not_expose_privileged_rpc_to_clients():
    sql = MIGRATION.read_text(encoding="utf-8").lower()
    assert "revoke all on function public.adineh_transition_inventory_reservation_batch" in sql
    assert "from public, anon, authenticated" in sql
    assert "to service_role" in sql


def test_variant_gate_uses_one_valid_locking_clause_for_lot_and_variant():
    migration = ROOT / "supabase" / "migrations" / "20261217113217_stage8_batch_consume_variant_gate.sql"
    sql = migration.read_text(encoding="utf-8").lower()
    assert "for update of l" in sql
    assert "for share of iv" in sql
    assert "the batch''s active approved variant" in sql
    assert "the batch's active approved variant" not in sql


def test_batch_transition_locks_site_before_batch_and_uses_deterministic_fefo_lot_order():
    sql = MIGRATION.read_text(encoding="utf-8").lower()
    site_lock = sql.index("from public.inventory_sites")
    batch_lock = sql.index("from public.inventory_reservation_batches", site_lock)
    reservation_loop = sql.index("order by l.expiry_date asc nulls last, l.received_date asc, l.lot_id asc, r.reservation_id")
    assert site_lock < batch_lock < reservation_loop
    assert "for update of r" in sql
    assert "site_id <> v_batch.site_id" in sql


def test_final_variant_gated_transition_preserves_site_first_fefo_lock_order():
    migration = ROOT / "supabase" / "migrations" / "20261217113217_stage8_batch_consume_variant_gate.sql"
    sql = migration.read_text(encoding="utf-8").lower()
    site_lock = sql.index("from public.inventory_sites")
    batch_lock = sql.index("select * into v_batch", site_lock)
    reservation_loop = sql.index(
        "order by l.expiry_date asc nulls last, l.received_date asc, l.lot_id asc, r.reservation_id"
    )
    assert site_lock < batch_lock < reservation_loop
    assert "for update of r" in sql
    assert "site_id <> v_batch.site_id" in sql
    assert "for update of l" in sql
    assert "for share of iv" in sql
