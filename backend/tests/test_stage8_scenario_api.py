import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from adineh import main as main_module
from adineh.main import app
from adineh.security import TenantPrincipal, require_tenant_context


def _principal(role="owner"):
    return TenantPrincipal(
        user_id="00000000-0000-0000-0000-000000000010",
        tenant_id="tenant-stage8",
        role=role,
        auth_mode="supabase_jwt",
    )


def _provenance():
    return {
        "source_id": "SYNTHETIC",
        "source_version": "fixture-v1",
        "source_hash": "a" * 64,
        "locator": "tests/stage8",
        "evidence_class": "synthetic",
    }


def _formulation():
    provenance = _provenance()
    return {
        "strain_profile_id": "ROSS_308",
        "profile_version": "fixture-v1",
        "profile_provenance": provenance,
        "phase_code": "starter",
        "age_day": 14,
        "sex_basis": "as_hatched",
        "requirement_policy": "synthetic",
        "ingredients": [{
            "ingredient_id": "A",
            "canonical_name": "Ingredient A",
            "nutrients": {
                "CP": {
                    "value": 200.0,
                    "unit": "g/kg",
                    "basis": "as_fed",
                    "digestibility_system": "total",
                    "provenance": provenance,
                }
            },
            "cost_per_kg": 1.0,
            "cost_currency": "IRR",
            "cost_basis": "per_kg_as_fed",
            "min_inclusion": 0.0,
            "max_inclusion": 1.0,
            "provenance": provenance,
            "cost_provenance": provenance,
        }],
        "requirements": [{
            "nutrient_id": "CP",
            "unit": "g/kg",
            "basis": "as_fed",
            "digestibility_system": "total",
            "lower": 150.0,
            "upper": None,
            "provenance": provenance,
        }],
        "currency": "IRR",
        "decimals": 5,
    }


def test_multi_blend_scenario_api_is_tenant_scoped_and_preview_only(monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setitem(app.dependency_overrides, require_tenant_context, lambda: _principal())
    formula = _formulation()
    response = TestClient(app).post("/v1/multi-blend/scenario", json={
        "formulas": [
            {"formula_id": "starter", "batch_kg": 1000.0, "batches": 1, "formulation": formula},
            {"formula_id": "grower", "batch_kg": 1500.0, "batches": 2, "formulation": formula},
        ]
    })
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["tenant_id"] == "tenant-stage8"
    assert result["preview_only"] is True
    assert result["production_eligible"] is False
    assert result["status"] == "MULTIBLEND_SCENARIO_OPTIMAL"


def test_robust_scenario_api_uses_adverse_interval_bound_and_is_preview_only(monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setitem(app.dependency_overrides, require_tenant_context, lambda: _principal())
    response = TestClient(app).post("/v1/robust-formulation/scenario", json={
        "formulation": _formulation(),
        "intervals": [{
            "ingredient_id": "A",
            "nutrient_id": "CP",
            "lower_per_kg": 180.0,
            "upper_per_kg": 220.0,
            "unit": "g/kg",
            "basis": "as-fed",
            "system_id": "TOTAL",
            "scope_type": "INGREDIENT",
            "interval_semantics": "MIN_MAX_OBSERVED",
            "method": "test fixture",
            "replicate_n": 1,
            "source_id": "SYNTHETIC",
            "source_locator": "tests/stage8",
            "status": "SCENARIO",
        }]
    })
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["tenant_id"] == "tenant-stage8"
    assert result["preview_only"] is True
    assert result["production_eligible"] is False
    assert result["status"] == "ROBUST_SCENARIO_VALIDATED"


def test_stage8_scenario_endpoints_reject_non_operators(monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setitem(app.dependency_overrides, require_tenant_context, lambda: _principal("viewer"))
    payload = {"formulas": [
        {"formula_id": "starter", "batch_kg": 1000.0, "formulation": _formulation()},
        {"formula_id": "grower", "batch_kg": 1000.0, "formulation": _formulation()},
    ]}
    response = TestClient(app).post("/v1/multi-blend/scenario", json=payload)
    assert response.status_code == 403
    response = TestClient(app).post("/v1/robust-formulation/scenario", json={
        "formulation": _formulation(),
        "intervals": [{
            "ingredient_id": "A", "nutrient_id": "CP", "lower_per_kg": 180.0,
            "upper_per_kg": 220.0, "unit": "g/kg", "basis": "as-fed",
            "system_id": "TOTAL", "method": "test", "source_id": "SYNTHETIC",
            "source_locator": "tests/stage8",
        }],
    })
    assert response.status_code == 403


def test_scenario_endpoints_are_present_in_openapi():
    paths = app.openapi()["paths"]
    assert "/v1/multi-blend/scenario" in paths
    assert "/v1/robust-formulation/scenario" in paths



def test_scenario_endpoints_fail_closed_when_environment_is_not_explicitly_development(monkeypatch):
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.setitem(app.dependency_overrides, require_tenant_context, lambda: _principal())
    multi = TestClient(app).post("/v1/multi-blend/scenario", json={
        "formulas": [
            {"formula_id": "starter", "batch_kg": 1000.0, "formulation": _formulation()},
            {"formula_id": "grower", "batch_kg": 1000.0, "formulation": _formulation()},
        ]
    })
    robust = TestClient(app).post("/v1/robust-formulation/scenario", json={
        "formulation": _formulation(),
        "intervals": [{
            "ingredient_id": "A", "nutrient_id": "CP", "lower_per_kg": 180.0,
            "upper_per_kg": 220.0, "unit": "g/kg", "basis": "as-fed",
            "system_id": "TOTAL", "method": "test", "source_id": "SYNTHETIC",
            "source_locator": "tests/stage8",
        }],
    })
    assert multi.status_code == 403
    assert robust.status_code == 403



def test_inventory_snapshot_helper_never_returns_synthetic_variant_or_zero_procurement():
    import asyncio
    from fastapi import HTTPException
    from adineh.database import fetch_inventory_stock_snapshot

    async def invoke():
        await fetch_inventory_stock_snapshot(
            tenant_id="00000000-0000-0000-0000-000000000001",
            site_id="00000000-0000-0000-0000-000000000002",
            ingredient_ids=["MAIZE_GRAIN"],
        )

    with pytest.raises(HTTPException) as error:
        asyncio.run(invoke())
    assert error.value.status_code == 409
    assert error.value.detail["code"] == "STOCK_PROJECTION_BLOCKED"
    assert error.value.detail["production_eligible"] is False
    assert error.value.detail["purchase_recommendations_eligible"] is False



def test_stock_projection_route_propagates_fail_closed_conflict(monkeypatch):
    calls = []

    async def blocked_snapshot(*, tenant_id, site_id, ingredient_ids):
        calls.append((tenant_id, site_id, ingredient_ids))
        raise HTTPException(
            status_code=409,
            detail={
                "code": "STOCK_PROJECTION_BLOCKED",
                "production_eligible": False,
                "purchase_recommendations_eligible": False,
            },
        )

    monkeypatch.setattr(main_module, "fetch_inventory_stock_snapshot", blocked_snapshot)
    monkeypatch.setitem(app.dependency_overrides, require_tenant_context, lambda: _principal())
    response = TestClient(app).post("/v1/inventory/stock-projection", json={
        "site_id": "00000000-0000-0000-0000-000000000020",
        "formula_inclusions": {
            "starter": {"MAIZE_GRAIN": 0.6, "SOYBEAN_MEAL": 0.4},
        },
        "daily_feed_production_kg": {"starter": 1000.0},
        "horizon_days": 14,
    })

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "STOCK_PROJECTION_BLOCKED"
    assert calls == [(
        "tenant-stage8",
        "00000000-0000-0000-0000-000000000020",
        ["MAIZE_GRAIN", "SOYBEAN_MEAL"],
    )]
