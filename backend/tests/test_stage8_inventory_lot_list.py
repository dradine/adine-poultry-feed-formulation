import asyncio

import pytest
from fastapi import HTTPException

from adineh import database


TENANT = "11111111-1111-4111-8111-111111111111"


class FakeResponse:
    def __init__(self, *, status_code=200, payload=None, text=""):
        self.status_code = status_code
        self._payload = payload
        self.text = text

    def json(self):
        return self._payload


class FakeClient:
    def __init__(self, response, calls):
        self.response = response
        self.calls = calls

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return False

    async def get(self, url, *, params, headers):
        self.calls.append((url, params, headers))
        return self.response


def test_inventory_lot_list_is_tenant_scoped_and_stable_fefo_ordered(monkeypatch):
    calls = []
    tenant_lot = {
        "lot_id": "lot-1",
        "tenant_id": TENANT,
        "ingredient_id": "MAIZE_GRAIN",
        "lot_code": "M-001",
        "status": "verified",
        "coa_review_status": "approved",
        "received_date": "2026-12-01",
        "expiry_date": "2027-06-01",
        "variant_id": "variant-1",
        "deleted_at": None,
    }
    monkeypatch.setattr(database, "_admin_config", lambda: ("https://db.example", "sb_secret_unit_test_key"))
    monkeypatch.setattr(database.httpx, "AsyncClient", lambda **_kwargs: FakeClient(FakeResponse(payload=[tenant_lot]), calls))

    rows = asyncio.run(database.fetch_inventory_lots(
        tenant_id=TENANT, ingredient_id="MAIZE_GRAIN", limit=50
    ))

    assert rows == [tenant_lot]
    url, params, headers = calls[0]
    assert url == "https://db.example/rest/v1/ingredient_lots"
    assert params["tenant_id"] == f"eq.{TENANT}"
    assert params["ingredient_id"] == "eq.MAIZE_GRAIN"
    assert params["deleted_at"] == "is.null"
    assert params["order"] == "expiry_date.asc.nullslast,received_date.asc.nullslast,lot_id.asc"
    assert params["limit"] == "50"
    assert "variant_id" in params["select"]
    assert headers["apikey"] == "sb_secret_unit_test_key"


def test_inventory_lot_list_fails_closed_when_live_variant_migration_is_missing(monkeypatch):
    calls = []
    monkeypatch.setattr(database, "_admin_config", lambda: ("https://db.example", "sb_secret_unit_test_key"))
    monkeypatch.setattr(
        database.httpx,
        "AsyncClient",
        lambda **_kwargs: FakeClient(
            FakeResponse(status_code=400, text="column ingredient_lots.variant_id does not exist"),
            calls,
        ),
    )

    with pytest.raises(HTTPException) as exc:
        asyncio.run(database.fetch_inventory_lots(tenant_id=TENANT))

    assert exc.value.status_code == 409
    assert exc.value.detail["code"] == "LIVE_DATABASE_VARIANT_MIGRATION_REQUIRED"
    assert exc.value.detail["production_eligible"] is False


def test_inventory_lot_list_rejects_cross_tenant_response(monkeypatch):
    calls = []
    monkeypatch.setattr(database, "_admin_config", lambda: ("https://db.example", "sb_secret_unit_test_key"))
    monkeypatch.setattr(
        database.httpx,
        "AsyncClient",
        lambda **_kwargs: FakeClient(
            FakeResponse(payload=[{"lot_id": "lot-x", "tenant_id": "22222222-2222-4222-8222-222222222222"}]),
            calls,
        ),
    )

    with pytest.raises(HTTPException) as exc:
        asyncio.run(database.fetch_inventory_lots(tenant_id=TENANT))

    assert exc.value.status_code == 503
    assert "tenant scoping" in exc.value.detail.lower()


@pytest.mark.parametrize("limit", [0, -1, 501])
def test_inventory_lot_list_rejects_invalid_page_size(limit):
    with pytest.raises(HTTPException) as exc:
        asyncio.run(database.fetch_inventory_lots(tenant_id=TENANT, limit=limit))
    assert exc.value.status_code == 422


def test_inventory_lot_list_route_uses_authenticated_tenant(monkeypatch):
    from fastapi.testclient import TestClient
    from adineh import main
    from adineh.main import app
    from adineh.security import TenantPrincipal, require_tenant_context

    actor = "22222222-2222-4222-8222-222222222222"
    app.dependency_overrides[require_tenant_context] = lambda: TenantPrincipal(
        user_id=actor, tenant_id=TENANT, role="farm_manager", auth_mode="supabase_jwt"
    )
    seen = {}

    async def fake_list(**kwargs):
        seen.update(kwargs)
        return [{"lot_id": "lot-1", "tenant_id": TENANT}]

    monkeypatch.setattr(main, "fetch_inventory_lots", fake_list)
    try:
        response = TestClient(app).get("/v1/inventory/lots?ingredient_id=MAIZE_GRAIN&limit=25")
    finally:
        app.dependency_overrides.pop(require_tenant_context, None)

    assert response.status_code == 200
    assert response.json()["lots"][0]["tenant_id"] == TENANT
    assert seen == {"tenant_id": TENANT, "ingredient_id": "MAIZE_GRAIN", "limit": 25}


def test_variant_registry_list_returns_explicit_migration_gate(monkeypatch):
    calls = []
    monkeypatch.setattr(database, "_admin_config", lambda: ("https://db.example", "sb_secret_unit_test_key"))
    monkeypatch.setattr(
        database.httpx,
        "AsyncClient",
        lambda **_kwargs: FakeClient(
            FakeResponse(status_code=404, text="Could not find the table public.ingredient_variants in the schema cache"),
            calls,
        ),
    )

    with pytest.raises(HTTPException) as exc:
        asyncio.run(database.fetch_ingredient_variants(tenant_id=TENANT))

    assert exc.value.status_code == 409
    assert exc.value.detail["code"] == "LIVE_DATABASE_VARIANT_MIGRATION_REQUIRED"
    assert exc.value.detail["production_eligible"] is False
