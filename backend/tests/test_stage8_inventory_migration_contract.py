from pathlib import Path

from pglast import parse_sql


ROOT = Path(__file__).resolve().parents[2]
MIGRATION = ROOT / "supabase" / "migrations" / "20261216120000_stage8_inventory_ledger_fefo.sql"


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


def test_stage8_operational_stock_projection_fails_closed_until_lot_variant_evidence_is_verified():
    main_source = (ROOT / "backend" / "src" / "adineh" / "main.py").read_text(encoding="utf-8")
    database_source = (ROOT / "backend" / "src" / "adineh" / "database.py").read_text(encoding="utf-8")
    assert "return await fetch_inventory_stock_snapshot(" in main_source
    assert "STOCK_PROJECTION_BLOCKED" in database_source
    assert "LOT_VARIANT_BINDING_NOT_VERIFIED" not in main_source
    assert "LIVE_DATABASE_VARIANT_MIGRATIONS_NOT_APPLIED" not in main_source
    assert 'expected_variant_ids={ingredient_id: ingredient_id for ingredient_id in ingredient_ids}' not in main_source
    assert '"variant_id": ingredient_id' not in database_source
