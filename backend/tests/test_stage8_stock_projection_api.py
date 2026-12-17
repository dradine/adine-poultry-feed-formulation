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
    def __init__(self, payload, status_code=200, text=""):
        self._payload = payload
        self.status_code = status_code
        self.text = text

    def json(self):
        return self._payload


class FakeClient:
    def __init__(self, payloads, calls):
        self.payloads = payloads
        self.calls = calls

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return False

    async def get(self, url, *, params, headers):
        table = url.rsplit("/", 1)[-1]
        self.calls.append((table, params, headers))
        result = self.payloads.get(table, [])
        if isinstance(result, FakeResponse):
            return result
        return FakeResponse(result)


def _payloads(*, variants=None, lots=None, movements=None, reservations=None):
    today = date.today()
    return {
        "inventory_sites": [{
            "site_id": SITE, "tenant_id": TENANT, "status": "active",
            "timezone": "UTC", "deleted_at": None,
        }],
        "ingredient_variants": variants if variants is not None else [{
            "variant_id": VARIANT, "tenant_id": TENANT,
            "ingredient_id": "MAIZE_GRAIN", "approval_status": "approved",
            "is_active": True,
        }],
        "ingredient_lots": lots if lots is not None else [
            {
                "lot_id": LOT_A, "tenant_id": TENANT, "ingredient_id": "MAIZE_GRAIN",
                "lot_code": "A", "status": "verified", "coa_review_status": "approved",
                "received_date": (today - timedelta(days=2)).isoformat(),
                "expiry_date": (today + timedelta(days=30)).isoformat(),
                "variant_id": VARIANT, "deleted_at": None,
            },
            {
                "lot_id": LOT_B, "tenant_id": TENANT, "ingredient_id": "MAIZE_GRAIN",
                "lot_code": "B", "status": "verified", "coa_review_status": "approved",
                "received_date": (today - timedelta(days=1)).isoformat(),
                "expiry_date": (today + timedelta(days=60)).isoformat(),
                "variant_id": VARIANT, "deleted_at": None,
            },
        ],
        "inventory_movements": movements if movements is not None else [
            {"movement_id": "88888888-8888-4888-8888-888888888881", "tenant_id": TENANT, "site_id": SITE, "lot_id": LOT_A, "movement_type": "receipt", "quantity_kg": 8},
            {"movement_id": "88888888-8888-4888-8888-888888888882", "tenant_id": TENANT, "site_id": SITE, "lot_id": LOT_B, "movement_type": "receipt", "quantity_kg": 8},
        ],
        "inventory_reservations": reservations if reservations is not None else [
            {"reservation_id": "99999999-9999-4999-8999-999999999991", "tenant_id": TENANT, "site_id": SITE, "lot_id": LOT_A, "quantity_kg": 2, "status": "reserved", "expires_at": None},
        ],
    }


def _patch_client(monkeypatch, payloads):
    calls = []
    monkeypatch.setattr(database, "_admin_config", lambda: ("https://db.example", "service-key"))
    monkeypatch.setattr(database.httpx, "AsyncClient", lambda **_kwargs: FakeClient(payloads, calls))
    return calls


def test_stock_snapshot_aggregates_ledger_and_active_reservations(monkeypatch):
    calls = _patch_client(monkeypatch, _payloads())
    result = asyncio.run(database.fetch_inventory_stock_snapshot(
        tenant_id=TENANT, site_id=SITE, ingredient_ids=["MAIZE_GRAIN"],
    ))

    record = result["records"]["MAIZE_GRAIN"]
    assert result["status"] == "STOCK_SNAPSHOT_VERIFIED"
    assert record["variant_id"] == VARIANT
    assert record["stock_kg"] == 14.0  # 16 kg receipts less 2 kg active reservation
    assert [row["lot_id"] for row in record["lot_balances"]] == [LOT_A, LOT_B]
    assert record["lot_balances"][0]["quantity_kg"] == 6.0
    assert record["snapshot_verified"] is True
    assert len(record["snapshot_hash"]) == 64
    assert result["purchase_recommendations_eligible"] is False
    assert result["production_eligible"] is False
    assert [call[0] for call in calls] == [
        "inventory_sites", "ingredient_variants", "ingredient_lots",
        "inventory_movements", "inventory_reservations",
    ]
    assert all(call[2]["apikey"] == "service-key" for call in calls)


def test_stock_snapshot_requires_explicit_choice_when_multiple_approved_variants(monkeypatch):
    payloads = _payloads(variants=[
        {"variant_id": VARIANT, "tenant_id": TENANT, "ingredient_id": "MAIZE_GRAIN", "approval_status": "approved", "is_active": True},
        {"variant_id": VARIANT_2, "tenant_id": TENANT, "ingredient_id": "MAIZE_GRAIN", "approval_status": "approved", "is_active": True},
    ])
    _patch_client(monkeypatch, payloads)

    with pytest.raises(HTTPException) as error:
        asyncio.run(database.fetch_inventory_stock_snapshot(
            tenant_id=TENANT, site_id=SITE, ingredient_ids=["MAIZE_GRAIN"],
        ))
    assert error.value.status_code == 409
    assert error.value.detail["code"] == "VARIANT_SELECTION_REQUIRED"


def test_stock_snapshot_accepts_explicit_approved_variant(monkeypatch):
    payloads = _payloads(variants=[
        {"variant_id": VARIANT, "tenant_id": TENANT, "ingredient_id": "MAIZE_GRAIN", "approval_status": "approved", "is_active": True},
        {"variant_id": VARIANT_2, "tenant_id": TENANT, "ingredient_id": "MAIZE_GRAIN", "approval_status": "approved", "is_active": True},
    ])
    _patch_client(monkeypatch, payloads)
    result = asyncio.run(database.fetch_inventory_stock_snapshot(
        tenant_id=TENANT, site_id=SITE, ingredient_ids=["MAIZE_GRAIN"],
        variant_ids={"MAIZE_GRAIN": VARIANT},
    ))
    assert result["records"]["MAIZE_GRAIN"]["variant_id"] == VARIANT


def test_stock_snapshot_rejects_reservations_exceeding_physical_balance(monkeypatch):
    payloads = _payloads(reservations=[
        {"reservation_id": "99999999-9999-4999-8999-999999999991", "tenant_id": TENANT, "site_id": SITE, "lot_id": LOT_A, "quantity_kg": 9, "status": "reserved", "expires_at": None},
    ])
    _patch_client(monkeypatch, payloads)
    with pytest.raises(HTTPException) as error:
        asyncio.run(database.fetch_inventory_stock_snapshot(
            tenant_id=TENANT, site_id=SITE, ingredient_ids=["MAIZE_GRAIN"],
        ))
    assert error.value.status_code == 409
    assert error.value.detail["code"] == "INVENTORY_LEDGER_INCONSISTENT"


def test_stock_snapshot_rejects_missing_lot_date_evidence(monkeypatch):
    lots = _payloads()["ingredient_lots"]
    lots[0]["expiry_date"] = None
    _patch_client(monkeypatch, _payloads(lots=lots))
    with pytest.raises(HTTPException) as error:
        asyncio.run(database.fetch_inventory_stock_snapshot(
            tenant_id=TENANT, site_id=SITE, ingredient_ids=["MAIZE_GRAIN"],
        ))
    assert error.value.status_code == 409
    assert error.value.detail["code"] == "LOT_DATE_EVIDENCE_REQUIRED"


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
    assert captured["variant_ids"] == {"MAIZE_GRAIN": VARIANT}
    assert result["projection_mode"] == "VERIFIED_STOCK_COVERAGE_ONLY"
    assert result["projections"]["MAIZE_GRAIN"]["daily_consumption_kg"] == 600.0
    assert result["projections"]["MAIZE_GRAIN"]["days_of_cover"] == 2.0
    assert result["projections"]["MAIZE_GRAIN"]["projected_stockout_day"] == 2
    assert result["projections"]["SOYBEAN_MEAL"]["days_of_cover"] == 2.0
    assert result["projections"]["MAIZE_GRAIN"]["purchase_recommendation_kg"] is None
    assert result["purchase_recommendations_eligible"] is False
    assert result["production_eligible"] is False
