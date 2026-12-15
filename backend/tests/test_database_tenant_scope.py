from __future__ import annotations

import asyncio
from uuid import UUID

import pytest
from fastapi import HTTPException

import adineh.database as database_module
from adineh.schemas import Ingredient


TENANT_ID = "11111111-1111-4111-8111-111111111111"
LOT_ID = "22222222-2222-4222-8222-222222222222"


def supplied(ingredient_id: str, lot_id: str) -> Ingredient:
    return Ingredient.model_construct(
        ingredient_id=ingredient_id,
        lot_id=lot_id,
        min_inclusion=0.0,
        max_inclusion=1.0,
    )


def test_approved_lot_fetch_rejects_non_uuid_tenant_before_service_role_io(monkeypatch):
    def forbidden_client(**_kwargs):
        pytest.fail("database client must not be constructed for an invalid tenant")

    monkeypatch.setattr(database_module.httpx, "AsyncClient", forbidden_client)

    with pytest.raises(HTTPException) as error:
        asyncio.run(database_module.fetch_approved_lot_inputs(
            tenant_id="tenant-1",
            supplied_ingredients=[supplied("MAIZE", LOT_ID)],
        ))

    assert error.value.status_code == 400
    assert error.value.detail == {"code": "INVALID_TENANT_ID"}


def test_approved_lot_fetch_rejects_postgrest_filter_injection_in_lot_id(monkeypatch):
    def forbidden_client(**_kwargs):
        pytest.fail("database client must not be constructed for an invalid lot UUID")

    monkeypatch.setattr(database_module.httpx, "AsyncClient", forbidden_client)

    with pytest.raises(HTTPException) as error:
        asyncio.run(database_module.fetch_approved_lot_inputs(
            tenant_id=TENANT_ID,
            supplied_ingredients=[supplied("MAIZE", f"{LOT_ID}),tenant_id.eq.{TENANT_ID}")],
        ))

    assert error.value.status_code == 422
    assert error.value.detail == {"code": "BLOCKED_INVALID_LOT_ID", "ingredient_id": "MAIZE"}


def test_approved_lot_fetch_rejects_duplicate_canonical_uuid_spellings_before_io(monkeypatch):
    def forbidden_client(**_kwargs):
        pytest.fail("database client must not be constructed for duplicate canonical lot IDs")

    monkeypatch.setattr(database_module.httpx, "AsyncClient", forbidden_client)
    upper = str(UUID(LOT_ID)).upper()

    with pytest.raises(HTTPException) as error:
        asyncio.run(database_module.fetch_approved_lot_inputs(
            tenant_id=TENANT_ID,
            supplied_ingredients=[
                supplied("MAIZE", LOT_ID),
                supplied("SOY", upper),
            ],
        ))

    assert error.value.status_code == 422
    assert "unique ingredient lot" in error.value.detail
