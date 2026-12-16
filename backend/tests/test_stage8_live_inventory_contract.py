import asyncio
from fastapi import HTTPException
import pytest

from adineh import database


def test_live_inventory_site_adapter_targets_verified_table_and_columns():
    source = (database.__file__ and open(database.__file__, encoding="utf-8").read())
    assert 'f"{url}/rest/v1/inventory_sites"' in source
    assert '"p_operation_id": str(UUID(operation_id))' in source
    assert '"p_actor_user_id": str(UUID(actor_user_id))' in source
    assert '/rest/v1/feed_mill_sites' not in source


def test_inventory_movement_uses_live_rpc_argument_names_and_lowercase_types(monkeypatch):
    calls = []

    async def fake_rpc(name, payload):
        calls.append((name, payload))
        return {"movement_id": "m-1"}

    monkeypatch.setattr(database, "_rpc", fake_rpc)
    result = asyncio.run(database.record_inventory_movement(
        tenant_id="11111111-1111-4111-8111-111111111111",
        actor_user_id="22222222-2222-4222-8222-222222222222",
        site_id="33333333-3333-4333-8333-333333333333",
        lot_id="44444444-4444-4444-8444-444444444444",
        movement_type="RECEIPT", quantity_kg=10,
        operation_id="55555555-5555-4555-8555-555555555555",
    ))
    assert result["status"] == "RECORDED"
    name, payload = calls[0]
    assert name == "adineh_record_inventory_movement"
    assert payload["p_movement_type"] == "receipt"
    assert payload["p_notes"] is None
    assert "p_metadata" not in payload


def test_movement_refuses_to_drop_metadata(monkeypatch):
    async def forbidden_rpc(*_args, **_kwargs):
        raise AssertionError("RPC must not be called when metadata cannot be persisted")

    monkeypatch.setattr(database, "_rpc", forbidden_rpc)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(database.record_inventory_movement(
            tenant_id="11111111-1111-4111-8111-111111111111",
            actor_user_id="22222222-2222-4222-8222-222222222222",
            site_id="33333333-3333-4333-8333-333333333333",
            lot_id="44444444-4444-4444-8444-444444444444",
            movement_type="RECEIPT", quantity_kg=10,
            operation_id="55555555-5555-4555-8555-555555555555",
            metadata={"source": "test"},
        ))
    assert exc.value.status_code == 422


def test_fefo_requires_explicit_variant_and_never_guesses_from_ingredient(monkeypatch):
    async def forbidden_rpc(*_args, **_kwargs):
        raise AssertionError("RPC must not run without an explicit variant id")

    monkeypatch.setattr(database, "_rpc", forbidden_rpc)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(database.reserve_inventory_fefo(
            tenant_id="11111111-1111-4111-8111-111111111111",
            actor_user_id="22222222-2222-4222-8222-222222222222",
            site_id="33333333-3333-4333-8333-333333333333",
            ingredient_id="MAIZE_GRAIN", variant_id=None, quantity_kg=10,
            operation_id="55555555-5555-4555-8555-555555555555",
        ))
    assert exc.value.status_code == 409
    assert exc.value.detail["code"] == "VARIANT_ID_REQUIRED"


def test_fefo_calls_atomic_batch_rpc_and_reconciles_allocations(monkeypatch):
    calls = []
    variant = "66666666-6666-4666-8666-666666666666"
    batch = "77777777-7777-4777-8777-777777777777"

    async def fake_rpc(name, payload):
        calls.append((name, payload))
        return {
            "batch": {"batch_id": batch},
            "allocations": [
                {"reservation_id": "r1", "quantity_kg": 6.0},
                {"reservation_id": "r2", "quantity_kg": 4.0},
            ],
            "allocation_count": 2,
            "idempotent_replay": False,
        }

    monkeypatch.setattr(database, "_rpc", fake_rpc)
    result = asyncio.run(database.reserve_inventory_fefo(
        tenant_id="11111111-1111-4111-8111-111111111111",
        actor_user_id="22222222-2222-4222-8222-222222222222",
        site_id="33333333-3333-4333-8333-333333333333",
        ingredient_id="MAIZE_GRAIN", variant_id=variant, quantity_kg=10,
        operation_id="55555555-5555-4555-8555-555555555555",
    ))
    assert calls[0][0] == "adineh_reserve_inventory_fefo_batch"
    assert calls[0][1]["p_variant_id"] == variant
    assert calls[0][1]["p_quantity_kg"] == 10.0
    assert result["allocation_count"] == 2
    assert sum(row["quantity_kg"] for row in result["allocations"]) == 10.0


def test_fefo_rejects_non_reconciling_rpc_response(monkeypatch):
    async def fake_rpc(_name, _payload):
        return {
            "batch": {"batch_id": "77777777-7777-4777-8777-777777777777"},
            "allocations": [{"reservation_id": "r1", "quantity_kg": 9.0}],
        }

    monkeypatch.setattr(database, "_rpc", fake_rpc)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(database.reserve_inventory_fefo(
            tenant_id="11111111-1111-4111-8111-111111111111",
            actor_user_id="22222222-2222-4222-8222-222222222222",
            site_id="33333333-3333-4333-8333-333333333333",
            ingredient_id="MAIZE_GRAIN",
            variant_id="66666666-6666-4666-8666-666666666666",
            quantity_kg=10,
            operation_id="55555555-5555-4555-8555-555555555555",
        ))
    assert exc.value.status_code == 503


def test_release_and_consume_use_live_reservation_id_contract(monkeypatch):
    calls = []

    async def fake_rpc(name, payload):
        calls.append((name, payload))
        if name.endswith("release_inventory_reservation"):
            return {"reservation_id": payload["p_reservation_id"]}
        return {"reservation": {"reservation_id": payload["p_reservation_id"]}, "movement": {"movement_id": "m-1"}}

    monkeypatch.setattr(database, "_rpc", fake_rpc)
    tenant = "11111111-1111-4111-8111-111111111111"
    actor = "22222222-2222-4222-8222-222222222222"
    reservation = "33333333-3333-4333-8333-333333333333"
    op = "44444444-4444-4444-8444-444444444444"
    asyncio.run(database.release_inventory_reservation(tenant_id=tenant, actor_user_id=actor, reservation_id=reservation, operation_id=op))
    asyncio.run(database.consume_inventory_reservation(tenant_id=tenant, actor_user_id=actor, reservation_id=reservation, consume_operation_id=op))
    assert calls[0][0] == "adineh_release_inventory_reservation"
    assert calls[0][1]["p_reservation_id"] == reservation
    assert calls[1][0] == "adineh_consume_inventory_reservation"
    assert calls[1][1]["p_reservation_id"] == reservation
    assert calls[1][1]["p_operation_id"] == op
