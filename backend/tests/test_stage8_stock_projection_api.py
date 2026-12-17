import asyncio
from datetime import date, timedelta

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from adineh import database, main
from adineh.main import app
from adineh.security import TenantPrincipal, require_tenant_context


TENANT = "11111111-1111-4111-8111-111111111111"
ACTOR = "22222222-2222-4222-8222-222222222222"
SITE = "33333333-3333-4333-8333-333333333333"
VARIANT = "44444444-4444-4444-8444-444444444444"
VARIANT_2 = "55555555-5555-4555-8555-555555555555"
LOT_A = "66666666-6666-4666-8666-666666666666"
LOT_B = "77777777-7777-4777-8777-777777777777"


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code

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

    async def post(self, url, *, json, headers):
        self.calls.append((url, json, headers))
        return self.response


def _snapshot(*, stock=14.0, lots=None):
    today = date.today()
    lot_rows = lots if lots is not None else [
        {
            "lot_id": LOT_A, "variant_id": VARIANT, "quantity_kg": 6.0,
            "expires_on": (today + timedelta(days=30)).isoformat(),
            "received_on": (today - timedelta(days=2)).isoformat(), "status": "verified",
        },
        {
            "lot_id": LOT_B, "variant_id": VARIANT, "quantity_kg": 8.0,
            "expires_on": (today + timedelta(days=60)).isoformat(),
            "received_on": (today - timedelta(days=1)).isoformat(), "status": "verified",
        },
    ]
    return {
        "status": "STOCK_SNAPSHOT_VERIFIED",
        "tenant_id": TENANT,
        "site_id": SITE,
        "checked_date": today.isoformat(),
        "snapshot_generated_at": "2026-12-17T11:00:00+00:00",
        "snapshot_hash": "a" * 64,
        "snapshot_version": 1797505200000,
        "records": {
            "MAIZE_GRAIN": {
                "tenant_id": TENANT,
                "site_id": SITE,
                "variant_id": VARIANT,
                "stock_kg": stock,
                "checked_date": today.isoformat(),
                "availability_status": "IN_STOCK" if stock > 0 else "OUT_OF_STOCK",
                "snapshot_verified": True,
                "snapshot_hash": "a" * 64,
                "snapshot_version": 1797505200000,
                "lot_balances": lot_rows,
                "procurement_settings_status": "MISSING",
            }
        },
        "purchase_recommendations_eligible": False,
        "production_eligible": False,
        "warnings": ["PROCUREMENT_SETTINGS_REQUIRED", "APPROVED_SUPPLIER_PRICE_REQUIRED"],
    }


def _patch_rpc(monkeypatch, response):
    calls = []
    monkeypatch.setattr(database, "_admin_config", lambda: ("https://db.example", "sb_secret_unit_test_key"))
    monkeypatch.setattr(database.httpx, "AsyncClient", lambda **_kwargs: FakeClient(FakeResponse(response), calls))
    return calls


def test_stock_snapshot_uses_one_atomic_tenant_scoped_rpc(monkeypatch):
    payload = _snapshot()
    calls = _patch_rpc(monkeypatch, payload)
    result = asyncio.run(database.fetch_inventory_stock_snapshot(
        tenant_id=TENANT, actor_user_id=ACTOR, site_id=SITE,
        ingredient_ids=["MAIZE_GRAIN"], variant_ids={"MAIZE_GRAIN": VARIANT},
    ))

    assert result["status"] == "STOCK_SNAPSHOT_VERIFIED"
    assert result["records"]["MAIZE_GRAIN"]["stock_kg"] == 14.0
    assert result["records"]["MAIZE_GRAIN"]["snapshot_verified"] is True
    assert result["purchase_recommendations_eligible"] is False
    assert result["production_eligible"] is False
    url, args, headers = calls[0]
    assert url.endswith("/rest/v1/rpc/adineh_get_inventory_stock_snapshot")
    assert args == {
        "p_tenant_id": TENANT,
        "p_actor_user_id": ACTOR,
        "p_site_id": SITE,
        "p_ingredient_ids": ["MAIZE_GRAIN"],
        "p_variant_ids": {"MAIZE_GRAIN": VARIANT},
    }
    assert headers["apikey"] == "sb_secret_unit_test_key"


def test_stock_snapshot_maps_missing_or_ambiguous_variant_to_conflict(monkeypatch):
    _patch_rpc(monkeypatch, {"code": "55000", "message": "exactly one selected active approved variant"})
    # Replace the success response with the database's structured RPC error.
    class ErrorClient(FakeClient):
        async def post(self, url, *, json, headers):
            self.calls.append((url, json, headers))
            return FakeResponse({"code": "55000", "message": "exactly one selected active approved variant"}, status_code=400)

    monkeypatch.setattr(database.httpx, "AsyncClient", lambda **_kwargs: ErrorClient(None, []))
    with pytest.raises(HTTPException) as error:
        asyncio.run(database.fetch_inventory_stock_snapshot(
            tenant_id=TENANT, actor_user_id=ACTOR, site_id=SITE,
            ingredient_ids=["MAIZE_GRAIN"],
        ))
    assert error.value.status_code == 409
    assert error.value.detail["database_code"] == "55000"


def test_stock_snapshot_maps_membership_and_input_errors(monkeypatch):
    class ErrorClient(FakeClient):
        async def post(self, url, *, json, headers):
            return FakeResponse({"code": "42501", "message": "not a tenant member"}, status_code=403)

    monkeypatch.setattr(database, "_admin_config", lambda: ("https://db.example", "sb_secret_unit_test_key"))
    monkeypatch.setattr(database.httpx, "AsyncClient", lambda **_kwargs: ErrorClient(None, []))
    with pytest.raises(HTTPException) as error:
        asyncio.run(database.fetch_inventory_stock_snapshot(
            tenant_id=TENANT, actor_user_id=ACTOR, site_id=SITE,
            ingredient_ids=["MAIZE_GRAIN"],
        ))
    assert error.value.status_code == 403
    assert error.value.detail["database_code"] == "42501"


def test_stock_snapshot_rejects_non_reconciling_lot_balances(monkeypatch):
    payload = _snapshot(stock=15.0)
    _patch_rpc(monkeypatch, payload)
    with pytest.raises(HTTPException) as error:
        asyncio.run(database.fetch_inventory_stock_snapshot(
            tenant_id=TENANT, actor_user_id=ACTOR, site_id=SITE,
            ingredient_ids=["MAIZE_GRAIN"],
        ))
    assert error.value.status_code == 503
    assert "does not reconcile" in error.value.detail.lower()


def test_stock_snapshot_rejects_non_fefo_lot_order(monkeypatch):
    payload = _snapshot(lots=list(reversed(_snapshot()["records"]["MAIZE_GRAIN"]["lot_balances"])))
    _patch_rpc(monkeypatch, payload)
    with pytest.raises(HTTPException) as error:
        asyncio.run(database.fetch_inventory_stock_snapshot(
            tenant_id=TENANT, actor_user_id=ACTOR, site_id=SITE,
            ingredient_ids=["MAIZE_GRAIN"],
        ))
    assert error.value.status_code == 503
    assert "FEFO order" in error.value.detail


def test_stock_projection_route_returns_coverage_but_never_invents_purchase_settings(monkeypatch):
    principal = TenantPrincipal(user_id=ACTOR, tenant_id=TENANT, role="owner", auth_mode="supabase_jwt")
    app.dependency_overrides[require_tenant_context] = lambda: principal
    captured = {}

    async def fake_snapshot(**kwargs):
        captured.update(kwargs)
        return {
            "status": "STOCK_SNAPSHOT_VERIFIED",
            "tenant_id": TENANT,
            "site_id": SITE,
            "checked_date": date.today().isoformat(),
            "snapshot_hash": "a" * 64,
            "snapshot_version": 1,
            "records": {
                "MAIZE_GRAIN": {"variant_id": VARIANT, "stock_kg": 1200.0, "lot_balances": []},
                "SOYBEAN_MEAL": {"variant_id": VARIANT_2, "stock_kg": 800.0, "lot_balances": []},
            },
            "purchase_recommendations_eligible": False,
            "production_eligible": False,
            "warnings": ["PROCUREMENT_SETTINGS_REQUIRED"],
        }

    monkeypatch.setattr(main, "fetch_inventory_stock_snapshot", fake_snapshot)
    try:
        response = TestClient(app).post("/v1/inventory/stock-projection", json={
            "site_id": SITE,
            "formula_inclusions": {"starter": {"MAIZE_GRAIN": 0.6, "SOYBEAN_MEAL": 0.4}},
            "daily_feed_production_kg": {"starter": 1000.0},
            "horizon_days": 14,
            "variant_ids": {"MAIZE_GRAIN": VARIANT},
        })
    finally:
        app.dependency_overrides.pop(require_tenant_context, None)

    assert response.status_code == 200, response.text
    result = response.json()
    assert captured["tenant_id"] == TENANT
    assert captured["actor_user_id"] == ACTOR
    assert captured["variant_ids"] == {"MAIZE_GRAIN": VARIANT}
    assert result["projection_mode"] == "VERIFIED_STOCK_COVERAGE_ONLY"
    assert result["projections"]["MAIZE_GRAIN"]["daily_consumption_kg"] == 600.0
    assert result["projections"]["MAIZE_GRAIN"]["days_of_cover"] == 2.0
    assert result["projections"]["MAIZE_GRAIN"]["projected_stockout_day"] == 2
    assert result["projections"]["MAIZE_GRAIN"]["target_cover_stock_kg"] == 8400.0
    assert result["projections"]["MAIZE_GRAIN"]["target_cover_gap_kg"] == 7200.0
    assert result["projections"]["SOYBEAN_MEAL"]["days_of_cover"] == 2.0
    assert result["projections"]["MAIZE_GRAIN"]["purchase_recommendation_kg"] is None
    assert result["purchase_recommendations_eligible"] is False
    assert result["production_eligible"] is False
