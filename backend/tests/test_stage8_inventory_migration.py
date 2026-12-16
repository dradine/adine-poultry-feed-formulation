from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MIGRATION = ROOT / "supabase/migrations/20261215230402_stage8_inventory_ledger.sql"
SQL = MIGRATION.read_text(encoding="utf-8")
LOWER = SQL.lower()


def test_stage8_inventory_ledger_is_tenant_scoped_and_immutable():
    assert "create table if not exists public.inventory_sites" in LOWER
    assert "create table if not exists public.inventory_movements" in LOWER
    assert "create table if not exists public.inventory_reservations" in LOWER
    assert "foreign key (tenant_id, site_id)" in LOWER
    assert "foreign key (tenant_id, lot_id)" in LOWER
    assert "unique (tenant_id, operation_id)" in LOWER
    assert "before update or delete on public.inventory_movements" in LOWER
    assert "append a compensating movement" in LOWER


def test_stage8_inventory_rpcs_are_service_role_only():
    for name in (
        "adineh_create_inventory_site",
        "adineh_record_inventory_movement",
        "adineh_reserve_inventory_stock",
        "adineh_release_inventory_reservation",
        "adineh_consume_inventory_reservation",
    ):
        assert f"revoke all on function public.{name}" in LOWER
        assert f"grant execute on function public.{name}" in LOWER
    assert "to service_role" in LOWER


def test_stage8_reservations_require_verified_nonexpired_coa_approved_lots():
    assert "v_lot.status <> 'verified'" in LOWER
    assert "v_lot.coa_review_status <> 'approved'" in LOWER
    assert "v_lot.expiry_date < current_date" in LOWER
    assert "insufficient available inventory for reservation" in LOWER


def test_stage8_balance_view_uses_security_invoker_and_membership_rls():
    assert "create or replace view public.inventory_lot_balances" in LOWER
    assert "with (security_invoker = true)" in LOWER
    for table in ("inventory_sites", "inventory_movements", "inventory_reservations"):
        assert f"alter table public.{table} enable row level security" in LOWER
        assert f"create policy {table}_read" in LOWER
        assert f"private.adineh_is_tenant_member(tenant_id)" in LOWER


def test_stage8_receipts_and_adjustments_are_idempotent_and_nonnegative():
    assert "p_operation_id is null" in LOWER
    assert "idempotency key was reused with different input" in LOWER
    assert "adjustment would reduce free stock below zero" in LOWER
    assert "for update" in LOWER
    assert "unique (tenant_id, operation_id)" in LOWER


def test_stage8_inventory_reservation_foreign_keys_are_indexed():
    index_migration = ROOT / "supabase/migrations/20261215233049_stage8_inventory_fk_indexes.sql"
    index_sql = index_migration.read_text(encoding="utf-8").lower()
    assert "inventory_reservations_tenant_lot_fk_idx" in index_sql
    assert "on public.inventory_reservations (tenant_id, lot_id)" in index_sql
    assert "inventory_reservations_tenant_consumed_movement_fk_idx" in index_sql
    assert "on public.inventory_reservations (tenant_id, consumed_movement_id)" in index_sql
