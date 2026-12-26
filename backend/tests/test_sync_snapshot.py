from __future__ import annotations

import asyncio
from types import SimpleNamespace

import adineh.database as database_module

from fastapi.testclient import TestClient

import adineh.main as main_module
from adineh.main import app


def test_sync_snapshot_requires_verified_tenant_and_passes_only_principal_tenant(monkeypatch):
    tenant_id = "11111111-1111-4111-8111-111111111111"
    user_id = "22222222-2222-4222-8222-222222222222"
    captured: dict[str, str] = {}

    async def fake_snapshot(*, tenant_id: str):
        captured["tenant_id"] = tenant_id
        return {
            "tenant_id": tenant_id,
            "lots": [],
            "analyses": [],
            "prices": [],
            "drafts": [],
            "catalog": [],
        }

    monkeypatch.setattr(main_module, "fetch_workspace_sync_snapshot", fake_snapshot)
    dependency = main_module.require_tenant_context
    previous = app.dependency_overrides.get(dependency)
    app.dependency_overrides[dependency] = lambda: SimpleNamespace(
        user_id=user_id, tenant_id=tenant_id, role="owner"
    )
    try:
        with TestClient(app) as client:
            response = client.get("/v1/sync/snapshot")
    finally:
        if previous is None:
            app.dependency_overrides.pop(dependency, None)
        else:
            app.dependency_overrides[dependency] = previous

    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store, private"
    assert response.json()["tenant_id"] == tenant_id
    assert captured == {"tenant_id": tenant_id}


def test_cloud_snapshot_reads_all_sync_entities_with_tenant_filters(monkeypatch):
    tenant_id = "11111111-1111-4111-8111-111111111111"
    calls = []

    class FakeResponse:
        status_code = 200

        def __init__(self, rows):
            self._rows = rows

        def json(self):
            return self._rows

    class FakeAsyncClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def get(self, url, *, params, headers):
            calls.append((url, params, headers))
            if url.endswith("/ingredient_catalog"):
                return FakeResponse([{"ingredient_id": "MAIZE_GRAIN", "canonical_name": "Maize", "ingredient_group": "grains"}])
            return FakeResponse([])

    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "sb_secret_unit_test_key")
    monkeypatch.setattr(database_module.httpx, "AsyncClient", lambda **kwargs: FakeAsyncClient())

    snapshot = asyncio.run(database_module.fetch_workspace_sync_snapshot(tenant_id=tenant_id))

    assert snapshot["tenant_id"] == tenant_id
    assert snapshot["catalog"][0]["ingredient_id"] == "MAIZE_GRAIN"
    assert snapshot["catalog"][0]["ingredient_group"] == "grains"
    catalog_call = next(call for call in calls if call[0].endswith("/ingredient_catalog"))
    assert "ingredient_group" in catalog_call[1]["select"]
    assert snapshot["lots"] == snapshot["analyses"] == snapshot["prices"] == snapshot["drafts"] == []
    tenant_calls = [call for call in calls if not call[0].endswith("/ingredient_catalog")]
    assert {call[0].rsplit("/", 1)[-1] for call in tenant_calls} == {
        "ingredient_lots", "ingredient_analyses", "ingredient_lot_prices", "ration_drafts"
    }
    assert all(call[1]["tenant_id"] == f"eq.{tenant_id}" for call in tenant_calls)
    analysis_select = next(call[1]["select"] for call in tenant_calls if call[0].endswith("/ingredient_analyses"))
    assert "record_version" not in analysis_select
