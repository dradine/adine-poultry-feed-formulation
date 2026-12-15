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


def test_approved_lot_fetch_uses_canonical_lot_and_principal_tenant_filters(monkeypatch):
    from datetime import datetime, timezone

    calls = []
    analysis_id = "33333333-3333-4333-8333-333333333333"
    price_id = "44444444-4444-4444-8444-444444444444"
    now = datetime.now(timezone.utc).isoformat()

    class FakeResponse:
        status_code = 200

        def __init__(self, rows):
            self._rows = rows

        def json(self):
            return self._rows

        def raise_for_status(self):
            return None

    class FakeAsyncClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def get(self, url, *, params, headers):
            calls.append((url, params))
            if url.endswith("/ingredient_lots"):
                return FakeResponse([{
                    "lot_id": LOT_ID, "tenant_id": TENANT_ID, "ingredient_id": "MAIZE",
                    "status": "verified", "deleted_at": None, "coa_document_ref": None,
                    "coa_review_status": None,
                }])
            if url.endswith("/ingredient_analyses"):
                return FakeResponse([{
                    "analysis_id": analysis_id, "tenant_id": TENANT_ID, "lot_id": LOT_ID,
                    "nutrient_id": "CP", "value": 80.0, "unit": "g/kg", "basis": "as_fed",
                    "digestibility_system": "total", "energy_system": None, "method": "lab",
                    "lab_name": "Test Lab", "uncertainty": None, "sample_date": now,
                    "source_version_id": "source-v1", "review_status": "approved",
                    "reviewed_by": "reviewer", "reviewed_at": now, "superseded_at": None,
                    "created_at": now,
                }])
            if url.endswith("/ingredient_lot_prices"):
                return FakeResponse([{
                    "price_id": price_id, "tenant_id": TENANT_ID, "lot_id": LOT_ID,
                    "price_per_kg_as_fed": 1000.0, "currency": "IRR",
                    "valid_from": "2020-01-01T00:00:00Z", "valid_until": None,
                    "price_source": "test-quote", "created_at": now,
                }])
            if url.endswith("/ingredient_catalog"):
                return FakeResponse([{"ingredient_id": "MAIZE", "canonical_name": "Maize"}])
            raise AssertionError(f"Unexpected table URL: {url}")

    monkeypatch.setattr(database_module, "_admin_config", lambda: ("https://test.supabase.co", "service-key"))
    monkeypatch.setattr(database_module.httpx, "AsyncClient", lambda **_kwargs: FakeAsyncClient())
    monkeypatch.setattr(database_module, "validate_approved_lot_assay_cohort", lambda *_args, **_kwargs: None)

    result = asyncio.run(database_module.fetch_approved_lot_inputs(
        tenant_id=TENANT_ID,
        supplied_ingredients=[supplied("MAIZE", LOT_ID.upper())],
        currency="IRR",
    ))

    assert len(result) == 1
    assert result[0].lot_id == LOT_ID
    assert result[0].ingredient_id == "MAIZE"
    lot_calls = [params for url, params in calls if url.endswith("/ingredient_lots")]
    analysis_calls = [params for url, params in calls if url.endswith("/ingredient_analyses")]
    price_calls = [params for url, params in calls if url.endswith("/ingredient_lot_prices")]
    assert lot_calls[0]["tenant_id"] == f"eq.{TENANT_ID}"
    assert lot_calls[0]["lot_id"] == f"in.({LOT_ID})"
    assert analysis_calls[0]["tenant_id"] == f"eq.{TENANT_ID}"
    assert price_calls[0]["tenant_id"] == f"eq.{TENANT_ID}"


def test_sync_batch_uses_guarded_rpc(monkeypatch):
    captured = {}

    async def fake_rpc(function_name, payload):
        captured["function_name"] = function_name
        captured["payload"] = payload
        return [{"status": "applied"}]

    monkeypatch.setattr(database_module, "_rpc", fake_rpc)
    result = asyncio.run(database_module.apply_sync_batch(
        TENANT_ID,
        "33333333-3333-4333-8333-333333333333",
        [{"operation_id": "test"}],
    ))

    assert result == [{"status": "applied"}]
    assert captured["function_name"] == "adineh_apply_sync_batch_guarded"
    assert captured["payload"]["p_tenant_id"] == TENANT_ID
    assert captured["payload"]["p_actor_user_id"] == "33333333-3333-4333-8333-333333333333"
