from pathlib import Path

from pglast import parse_sql


ROOT = Path(__file__).resolve().parents[2]
MIGRATION = ROOT / "supabase" / "migrations" / "20261216120000_stage8_inventory_ledger_fefo.sql"


def test_stage8_inventory_migration_is_valid_postgresql_sql():
    sql = MIGRATION.read_text(encoding="utf-8")
    statements = parse_sql(sql)
    assert len(statements) >= 30


def test_stage8_inventory_schema_is_tenant_site_and_lot_scoped():
    sql = MIGRATION.read_text(encoding="utf-8").lower()
    for required in (
        "create table public.feed_mill_sites",
        "create table public.inventory_movements",
        "create table public.inventory_reservations",
        "foreign key (tenant_id, site_id)",
        "foreign key (tenant_id, lot_id)",
        "alter table public.inventory_movements enable row level security",
        "alter table public.inventory_reservations enable row level security",
        "inventory_movements_append_only",
        "expires_on",
        "for update",
        "order by l.expires_on",
    ):
        assert required in sql


def test_stage8_inventory_writes_are_backend_rpc_only():
    sql = MIGRATION.read_text(encoding="utf-8").lower()
    for function_name in (
        "adineh_record_inventory_movement",
        "adineh_reserve_inventory_fefo",
        "adineh_release_inventory_reservation",
        "adineh_consume_inventory_reservation",
    ):
        assert f"revoke all on function public.{function_name}" in sql
        assert f"to service_role" in sql
    assert "grant insert, update, delete" not in sql
    assert "security definer" not in sql
