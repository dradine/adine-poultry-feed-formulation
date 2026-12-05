from __future__ import annotations

from fastapi.testclient import TestClient

import adineh.main as main_module
from adineh.main import app
from adineh.security import TenantPrincipal, require_tenant_context
from adineh.engine_v1_1_adapter import V11AdapterError


LOT_ID = "00000000-0000-0000-0000-000000000001"


def _principal(role="owner", tenant_id="tenant-1"):
    return TenantPrincipal(
        user_id="00000000-0000-0000-0000-000000000010",
        tenant_id=tenant_id,
        role=role,
        auth_mode="supabase_jwt",
    )


def test_v1_1_lot_matrix_preview_requires_verified_workspace():
    response = TestClient(app).get(
        f"/v1/research/v1-1/lot-matrix-preview?lot_id={LOT_ID}&strain_product_id=ARIAN_BROILER"
    )
    assert response.status_code == 401


def test_v1_1_lot_matrix_preview_is_restricted_to_owner_and_nutritionist(monkeypatch):
    monkeypatch.setitem(app.dependency_overrides, require_tenant_context, lambda: _principal("viewer"))
    response = TestClient(app).get(
        f"/v1/research/v1-1/lot-matrix-preview?lot_id={LOT_ID}&strain_product_id=ARIAN_BROILER"
    )
    assert response.status_code == 403


def test_v1_1_lot_matrix_preview_is_tenant_scoped_and_never_production(monkeypatch):
    async def fake_snapshot(*, tenant_id, lot_id):
        assert tenant_id == "tenant-1"
        assert lot_id == LOT_ID
        return {
            "lot": {"lot_id": lot_id},
            "analyses": [],
            "cost_per_kg": 1000,
            "cost_currency": "IRR",
            "price": {
                "price_id": "price-1", "valid_from": "2026-01-01T00:00:00Z",
                "valid_until": None, "price_source": "supplier_quote",
            },
        }

    def fake_builder(lot, analyses, **kwargs):
        assert kwargs["tenant_id"] == "tenant-1"
        assert kwargs["strain_product_id"] == "ARIAN_BROILER"
        return {
            "status": "APPROVED_LOT_MATRIX",
            "preview_only": True,
            "operational_use_allowed": False,
            "production_eligible": False,
            "optimizer_connected": False,
        }

    monkeypatch.setitem(app.dependency_overrides, require_tenant_context, lambda: _principal())
    monkeypatch.setattr(main_module, "fetch_v1_1_lot_matrix_snapshot", fake_snapshot)
    monkeypatch.setattr(main_module, "build_v1_1_lot_matrix_preview", fake_builder)
    response = TestClient(app).get(
        f"/v1/research/v1-1/lot-matrix-preview?lot_id={LOT_ID}&strain_product_id=ARIAN_BROILER"
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["preview_only"] is True
    assert payload["production_eligible"] is False
    assert payload["optimizer_connected"] is False
    assert payload["policy_evaluation"] == "NOT_PERFORMED"
    assert payload["price"]["price_id"] == "price-1"


def test_v1_1_lot_matrix_preview_maps_adapter_failures_to_safe_http_errors(monkeypatch):
    async def fake_snapshot(**_kwargs):
        return {
            "lot": {}, "analyses": [], "cost_per_kg": 1, "cost_currency": "IRR",
            "price": {},
        }

    def fake_builder(*_args, **_kwargs):
        raise V11AdapterError("BLOCKED_UNSUPPORTED_STRAIN", "No exact strain profile.")

    monkeypatch.setitem(app.dependency_overrides, require_tenant_context, lambda: _principal())
    monkeypatch.setattr(main_module, "fetch_v1_1_lot_matrix_snapshot", fake_snapshot)
    monkeypatch.setattr(main_module, "build_v1_1_lot_matrix_preview", fake_builder)
    response = TestClient(app).get(
        f"/v1/research/v1-1/lot-matrix-preview?lot_id={LOT_ID}&strain_product_id=NOT_REAL"
    )
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "BLOCKED_UNSUPPORTED_STRAIN"
