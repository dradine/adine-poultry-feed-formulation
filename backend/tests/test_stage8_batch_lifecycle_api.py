from fastapi.testclient import TestClient

from adineh import database, main
from adineh.main import app
from adineh.security import TenantPrincipal, require_tenant_context

TENANT = "00000000-0000-0000-0000-000000000001"
ACTOR = "00000000-0000-0000-0000-000000000010"
BATCH = "00000000-0000-0000-0000-000000000080"
OPERATION = "00000000-0000-0000-0000-000000000090"


def _principal():
    return TenantPrincipal(user_id=ACTOR, tenant_id=TENANT, role="owner", auth_mode="supabase_jwt")


def test_batch_transition_route_is_tenant_role_guarded_and_calls_atomic_rpc(monkeypatch):
    app.dependency_overrides[require_tenant_context] = _principal
    seen = {}

    async def fake_rpc(name, args):
        seen.update(name=name, args=args)
        return {
            "batch_id": BATCH,
            "action": "consume",
            "transitioned_count": 2,
            "idempotent_replay": False,
        }

    monkeypatch.setattr(database, "_rpc", fake_rpc)
    try:
        with TestClient(app) as client:
            response = client.post("/v1/inventory/reservation-batches/transition", json={
                "batch_id": BATCH,
                "operation_id": OPERATION,
                "action": "consume",
                "occurred_at": "2026-12-16T10:00:00+03:30",
            })
        assert response.status_code == 200, response.text
        assert seen["name"] == "adineh_transition_inventory_reservation_batch"
        assert seen["args"]["p_tenant_id"] == TENANT
        assert seen["args"]["p_actor_user_id"] == ACTOR
        assert seen["args"]["p_batch_id"] == BATCH
        assert seen["args"]["p_operation_id"] == OPERATION
        assert seen["args"]["p_action"] == "consume"
    finally:
        app.dependency_overrides.pop(require_tenant_context, None)


def test_batch_transition_rejects_release_timestamp():
    app.dependency_overrides[require_tenant_context] = _principal
    try:
        with TestClient(app) as client:
            response = client.post("/v1/inventory/reservation-batches/transition", json={
                "batch_id": BATCH,
                "operation_id": OPERATION,
                "action": "release",
                "occurred_at": "2026-12-16T10:00:00+03:30",
            })
        assert response.status_code == 422
    finally:
        app.dependency_overrides.pop(require_tenant_context, None)


def test_batch_transition_rejects_invalid_database_response(monkeypatch):
    import asyncio
    from fastapi import HTTPException

    async def fake_rpc(_name, _args):
        return {"batch_id": BATCH, "action": "consume", "transitioned_count": 0}

    monkeypatch.setattr(database, "_rpc", fake_rpc)

    async def invoke():
        await database.transition_inventory_reservation_batch(
            tenant_id=TENANT, actor_user_id=ACTOR, batch_id=BATCH,
            operation_id=OPERATION, action="consume",
        )

    import pytest
    with pytest.raises(HTTPException) as error:
        asyncio.run(invoke())
    assert error.value.status_code == 503


def test_omitted_consumption_timestamp_remains_null_for_stable_idempotency(monkeypatch):
    import asyncio

    seen = {}

    async def fake_rpc(name, args):
        seen.update(name=name, args=args)
        return {
            "batch_id": BATCH,
            "action": "consume",
            "transitioned_count": 1,
            "idempotent_replay": False,
        }

    monkeypatch.setattr(database, "_rpc", fake_rpc)

    async def invoke():
        return await database.transition_inventory_reservation_batch(
            tenant_id=TENANT, actor_user_id=ACTOR, batch_id=BATCH,
            operation_id=OPERATION, action="consume",
        )

    result = asyncio.run(invoke())
    assert result["status"] == "CONSUMED"
    assert seen["args"]["p_occurred_at"] is None
