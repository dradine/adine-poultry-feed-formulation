import asyncio
from uuid import UUID

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from adineh import database
from adineh.main import app
from adineh.security import TenantPrincipal, require_tenant_context


TENANT = "00000000-0000-0000-0000-000000000001"
ACTOR = "00000000-0000-0000-0000-000000000010"
SITE = "00000000-0000-0000-0000-000000000020"
LOT = "00000000-0000-0000-0000-000000000030"
RESERVATION = "00000000-0000-0000-0000-000000000040"
OPERATION = "00000000-0000-0000-0000-000000000050"


def _principal():
    return TenantPrincipal(
        user_id=ACTOR,
        tenant_id=TENANT,
        role="owner",
        auth_mode="supabase_jwt",
    )


@pytest.fixture
def client():
    app.dependency_overrides[require_tenant_context] = _principal
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.pop(require_tenant_context, None)


def test_create_site_uses_live_inventory_sites_rpc(client, monkeypatch):
    captured = {}

    async def fake_rpc(name, args):
        captured.update(name=name, args=args)
        return {"site_id": SITE, "tenant_id": TENANT, "status": "active"}

    monkeypatch.setattr(database, "_rpc", fake_rpc)
    response = client.post("/v1/inventory/sites", json={
        "site_code": "MAIN_01",
        "site_name": "Main Feed Mill",
        "operation_id": OPERATION,
        "timezone": "Asia/Tehran",
    })
    assert response.status_code == 200, response.text
    assert captured["name"] == "adineh_create_inventory_site"
    assert captured["args"]["p_operation_id"] == OPERATION
    assert captured["args"]["p_timezone"] == "Asia/Tehran"


def test_inventory_movement_uses_live_rpc_argument_names_and_values(client, monkeypatch):
    captured = {}

    async def fake_rpc(name, args):
        captured.update(name=name, args=args)
        return {"movement_id": "00000000-0000-0000-0000-000000000060"}

    monkeypatch.setattr(database, "_rpc", fake_rpc)
    response = client.post("/v1/inventory/movements", json={
        "site_id": SITE,
        "lot_id": LOT,
        "operation_id": OPERATION,
        "movement_type": "RECEIPT",
        "quantity_kg": 250.0,
    })
    assert response.status_code == 200, response.text
    assert captured["name"] == "adineh_record_inventory_movement"
    assert captured["args"]["p_movement_type"] == "receipt"
    assert "p_notes" in captured["args"]
    assert "p_metadata" not in captured["args"]


def test_inventory_movement_refuses_to_drop_structured_metadata(monkeypatch):
    async def invoke():
        await database.record_inventory_movement(
            tenant_id=TENANT,
            actor_user_id=ACTOR,
            site_id=SITE,
            lot_id=LOT,
            movement_type="RECEIPT",
            quantity_kg=10,
            operation_id=OPERATION,
            metadata={"source": "scale"},
        )

    with pytest.raises(HTTPException) as error:
        asyncio.run(invoke())
    assert error.value.status_code == 422


def test_release_and_consume_use_reservation_id_contract(client, monkeypatch):
    seen = []

    async def fake_rpc(name, args):
        seen.append((name, args))
        if name == "adineh_release_inventory_reservation":
            return {"reservation_id": RESERVATION, "status": "released"}
        return {
            "reservation": {"reservation_id": RESERVATION, "status": "consumed"},
            "movement": {"movement_id": "00000000-0000-0000-0000-000000000070"},
        }

    monkeypatch.setattr(database, "_rpc", fake_rpc)
    released = client.post("/v1/inventory/reservations/release", json={
        "reservation_id": RESERVATION, "operation_id": OPERATION,
    })
    consumed = client.post("/v1/inventory/reservations/consume", json={
        "reservation_id": RESERVATION,
        "consume_operation_id": "00000000-0000-0000-0000-000000000051",
    })
    assert released.status_code == 200, released.text
    assert consumed.status_code == 200, consumed.text
    assert seen[0][1]["p_reservation_id"] == RESERVATION
    assert seen[1][1]["p_reservation_id"] == RESERVATION
    assert seen[1][1]["p_operation_id"] == "00000000-0000-0000-0000-000000000051"


def test_atomic_fefo_is_explicitly_blocked_until_live_rpc_is_deployed():
    async def invoke():
        await database.reserve_inventory_fefo(
            tenant_id=TENANT,
            actor_user_id=ACTOR,
            site_id=SITE,
            ingredient_id="MAIZE_GRAIN",
            variant_id=None,
            quantity_kg=25,
            operation_id=OPERATION,
        )

    with pytest.raises(HTTPException) as error:
        asyncio.run(invoke())
    assert error.value.status_code == 409
    assert error.value.detail["code"] == "VARIANT_ID_REQUIRED"
    assert error.value.detail["production_eligible"] is False



def test_fefo_route_requires_explicit_variant_and_forwards_batch_contract(client, monkeypatch):
    from adineh import main

    seen = {}

    async def fake_reserve(**kwargs):
        seen.update(kwargs)
        return {
            "status": "RESERVED",
            "batch": {"batch_id": "00000000-0000-0000-0000-000000000080"},
            "allocations": [{"reservation_id": "00000000-0000-0000-0000-000000000081", "quantity_kg": 12.5}],
            "allocation_count": 1,
            "idempotent_replay": False,
            "production_eligible": False,
        }

    monkeypatch.setattr(main, "reserve_inventory_fefo", fake_reserve)
    missing = client.post("/v1/inventory/reservations/fefo", json={
        "site_id": SITE,
        "ingredient_id": "MAIZE_GRAIN",
        "operation_id": OPERATION,
        "quantity_kg": 12.5,
    })
    assert missing.status_code == 409
    assert missing.json()["detail"]["code"] == "VARIANT_ID_REQUIRED"

    variant = "00000000-0000-0000-0000-000000000082"
    response = client.post("/v1/inventory/reservations/fefo", json={
        "site_id": SITE,
        "ingredient_id": "MAIZE_GRAIN",
        "variant_id": variant,
        "operation_id": OPERATION,
        "quantity_kg": 12.5,
        "reference_type": "production_batch",
    })
    assert response.status_code == 200, response.text
    assert seen["variant_id"] == variant
    assert seen["ingredient_id"] == "MAIZE_GRAIN"
    assert seen["reference_type"] == "production_batch"
    assert seen["quantity_kg"] == 12.5
