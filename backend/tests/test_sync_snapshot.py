from __future__ import annotations

from types import SimpleNamespace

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
    assert response.json()["tenant_id"] == tenant_id
    assert captured == {"tenant_id": tenant_id}
