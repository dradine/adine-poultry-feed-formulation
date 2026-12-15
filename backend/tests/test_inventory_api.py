from __future__ import annotations

import asyncio
from uuid import uuid4
from decimal import Decimal

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from adineh import database, main
from adineh.schemas import (
    InventoryMovementCreateRequest,
    InventoryReservationCreateRequest,
    InventorySiteCreateRequest,
)
from adineh.security import TenantPrincipal


def _principal(role="nutritionist"):
    return TenantPrincipal(
        user_id=str(uuid4()),
        tenant_id=str(uuid4()),
        role=role,
        auth_mode="supabase_jwt",
    )


def test_inventory_movement_schema_does_not_allow_unreserved_consumption():
    with pytest.raises(ValidationError):
        InventoryMovementCreateRequest(
            operation_id=uuid4(), site_id=uuid4(), lot_id=uuid4(),
            movement_type="consumption", quantity_kg=10,
        )


def test_inventory_schemas_reject_nonpositive_or_nonfinite_quantities():
    for value in (0, -1, float("nan"), float("inf"), Decimal("0.0000001"), Decimal("1000000000000")):
        with pytest.raises(ValidationError):
            InventoryMovementCreateRequest(
                operation_id=uuid4(), site_id=uuid4(), lot_id=uuid4(),
                movement_type="receipt", quantity_kg=value,
            )
        with pytest.raises(ValidationError):
            InventoryReservationCreateRequest(
                operation_id=uuid4(), site_id=uuid4(), lot_id=uuid4(),
                quantity_kg=value,
            )


def test_inventory_site_schema_enforces_site_code_and_name():
    with pytest.raises(ValidationError):
        InventorySiteCreateRequest(
            operation_id=uuid4(), site_code="bad code",
            site_name="Warehouse",
        )
    with pytest.raises(ValidationError):
        InventorySiteCreateRequest(
            operation_id=uuid4(), site_code="MAIN", site_name=" ",
        )


def test_inventory_writer_guard_requires_real_tenant_user_and_role():
    principal = _principal("viewer")
    with pytest.raises(HTTPException) as forbidden:
        main._require_inventory_writer(principal)
    assert forbidden.value.status_code == 403

    dev = TenantPrincipal(user_id=None, tenant_id=None, role="developer", auth_mode="development_api_key")
    with pytest.raises(HTTPException) as missing_actor:
        main._require_inventory_writer(dev)
    assert missing_actor.value.status_code == 403


def test_inventory_create_site_route_passes_tenant_and_actor(monkeypatch):
    principal = _principal()
    operation_id = uuid4()
    captured = {}

    async def create(**kwargs):
        captured.update(kwargs)
        return {"site_id": str(uuid4()), "site_code": kwargs["site_code"]}

    monkeypatch.setattr(main, "create_inventory_site", create)
    result = asyncio.run(main.inventory_create_site(
        InventorySiteCreateRequest(
            operation_id=operation_id, site_code="MAIN",
            site_name="Main warehouse",
        ),
        principal,
    ))
    assert result["site_code"] == "MAIN"
    assert captured["tenant_id"] == principal.tenant_id
    assert captured["actor_user_id"] == principal.user_id
    assert captured["operation_id"] == str(operation_id)


def test_inventory_rpc_maps_insufficient_stock_to_conflict(monkeypatch):
    class FakeResponse:
        status_code = 400

        @staticmethod
        def json():
            return {"code": "23514", "message": "insufficient stock"}

    class FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def post(self, *_args, **_kwargs):
            return FakeResponse()

    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "service-role-test")
    monkeypatch.setattr(database.httpx, "AsyncClient", lambda **_kwargs: FakeClient())
    with pytest.raises(HTTPException) as conflict:
        asyncio.run(database._rpc("adineh_reserve_inventory_stock", {}))
    assert conflict.value.status_code == 409
    assert conflict.value.detail["code"] == "23514"


def test_inventory_rpc_uses_service_role_and_explicit_tenant_actor(monkeypatch):
    tenant_id, actor_id, operation_id = str(uuid4()), str(uuid4()), str(uuid4())
    captured = {}

    async def rpc(name, payload):
        captured.update(name=name, payload=payload)
        return {"site_id": str(uuid4())}

    monkeypatch.setattr(database, "_rpc", rpc)
    result = asyncio.run(database.create_inventory_site(
        tenant_id=tenant_id, actor_user_id=actor_id,
        site_code="MAIN", site_name="Main warehouse",
        operation_id=operation_id,
    ))
    assert result["site_id"]
    assert captured["name"] == "adineh_create_inventory_site"
    assert captured["payload"]["p_tenant_id"] == tenant_id
    assert captured["payload"]["p_actor_user_id"] == actor_id
    assert captured["payload"]["p_operation_id"] == operation_id


def test_inventory_rpc_rejects_missing_verified_actor_before_database_call(monkeypatch):
    called = False

    async def rpc(*_args, **_kwargs):
        nonlocal called
        called = True
        return {}

    monkeypatch.setattr(database, "_rpc", rpc)
    with pytest.raises(HTTPException) as forbidden:
        asyncio.run(database.create_inventory_site(
            tenant_id=str(uuid4()), actor_user_id="",
            site_code="MAIN", site_name="Main warehouse",
            operation_id=str(uuid4()),
        ))
    assert forbidden.value.status_code == 403
    assert called is False


def test_inventory_quantity_preserves_exact_six_decimal_precision(monkeypatch):
    tenant_id, actor_id, site_id, lot_id, operation_id = [str(uuid4()) for _ in range(5)]
    captured = {}

    async def rpc(name, payload):
        captured.update(name=name, payload=payload)
        return {"movement_id": str(uuid4())}

    monkeypatch.setattr(database, "_rpc", rpc)
    result = asyncio.run(database.record_inventory_movement(
        tenant_id=tenant_id, actor_user_id=actor_id, site_id=site_id, lot_id=lot_id,
        movement_type="receipt", quantity_kg=Decimal("1.234567"),
        operation_id=operation_id,
    ))
    assert result["movement_id"]
    assert captured["payload"]["p_quantity_kg"] == "1.234567"
