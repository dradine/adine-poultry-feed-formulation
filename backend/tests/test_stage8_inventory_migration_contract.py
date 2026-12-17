from pathlib import Path

from pglast import parse_sql


ROOT = Path(__file__).resolve().parents[2]
MIGRATION = ROOT / "supabase" / "migrations" / "20261217113156_stage8_inventory_ledger_fefo.sql"


def test_stage8_compatibility_migration_is_valid_postgresql_sql():
    sql = MIGRATION.read_text(encoding="utf-8")
    statements = parse_sql(sql)
    assert len(statements) == 1
    assert "stage8_canonical_inventory_schema_missing" in sql


def test_stage8_migration_does_not_create_a_parallel_inventory_schema():
    sql = MIGRATION.read_text(encoding="utf-8").lower()
    assert "public.inventory_sites" in sql
    assert "public.inventory_movements" in sql
    assert "public.inventory_reservations" in sql
    assert "received_date" in sql and "expiry_date" in sql
    assert "public.feed_mill_sites" not in sql
    assert "received_on" not in sql and "expires_on" not in sql
    assert "create table" not in sql


def test_stage8_compatibility_gate_requires_existing_canonical_rpc_contract():
    sql = MIGRATION.read_text(encoding="utf-8").lower()
    for function_name in (
        "adineh_create_inventory_site",
        "adineh_record_inventory_movement",
        "adineh_reserve_inventory_stock",
        "adineh_release_inventory_reservation",
        "adineh_consume_inventory_reservation",
    ):
        assert f"public.{function_name}" in sql
    assert "stage8_canonical_inventory_rpc_contract_missing" in sql


def test_stage8_stock_projection_uses_verified_variant_and_never_invents_procurement_settings():
    main_source = (ROOT / "backend" / "src" / "adineh" / "main.py").read_text(encoding="utf-8")
    database_source = (ROOT / "backend" / "src" / "adineh" / "database.py").read_text(encoding="utf-8")
    assert "snapshot = await fetch_inventory_stock_snapshot(" in main_source
    assert "APPROVED_VARIANT_REQUIRED" in database_source
    assert "VARIANT_SELECTION_REQUIRED" in database_source
    snapshot_source = database_source[
        database_source.index("async def fetch_inventory_stock_snapshot("):
        database_source.index("async def fetch_ingredient_variants(")
    ]
    assert '"snapshot_verified": True' in snapshot_source
    assert '"purchase_recommendations_eligible": False' in snapshot_source
    assert '"production_eligible": False' in snapshot_source
    assert "lead_time_days" not in snapshot_source
