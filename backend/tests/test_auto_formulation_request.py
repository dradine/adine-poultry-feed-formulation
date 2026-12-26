import pytest
from pydantic import ValidationError

from adineh.schemas import AutoFormulationRequest


def test_auto_formulation_accepts_only_required_flock_inputs():
    payload = AutoFormulationRequest(
        strain_profile_id="COBB500",
        age_day=21,
        live_weight_g=850,
    )
    assert payload.strain_profile_id == "COBB500"
    assert payload.age_day == 21
    assert payload.live_weight_g == 850
    assert payload.target_price_per_kg is None
    assert payload.preferred_ingredient_ids == []
    assert payload.ingredient_price_hints_per_kg == {}


def test_price_target_and_ingredient_hints_are_optional_additions():
    payload = AutoFormulationRequest(
        strain_profile_id="COBB500",
        age_day=21,
        live_weight_g=850,
        target_price_per_kg=450000,
        preferred_ingredient_ids=["MAIZE_GRAIN"],
        ingredient_price_hints_per_kg={"MAIZE_GRAIN": 120000},
    )
    assert payload.target_price_per_kg == 450000
    assert payload.preferred_ingredient_ids == ["MAIZE_GRAIN"]
    assert payload.ingredient_price_hints_per_kg["MAIZE_GRAIN"] == 120000


@pytest.mark.parametrize("price", [0, -1, float("inf"), float("nan")])
def test_auto_formulation_rejects_invalid_optional_price_hints(price):
    with pytest.raises(ValidationError):
        AutoFormulationRequest(
            strain_profile_id="COBB500",
            age_day=21,
            live_weight_g=850,
            ingredient_price_hints_per_kg={"MAIZE_GRAIN": price},
        )


def test_preferred_ingredients_are_hints_not_required_input():
    payload = AutoFormulationRequest(
        strain_profile_id="COBB500",
        age_day=21,
        live_weight_g=850,
        preferred_ingredient_ids=["MAIZE_GRAIN"],
    )
    assert payload.preferred_ingredient_ids == ["MAIZE_GRAIN"]
    assert "ingredients" not in payload.model_dump()
    assert "requirements" not in payload.model_dump()


def test_auto_formulation_rejects_duplicate_preference_ids():
    with pytest.raises(ValidationError):
        AutoFormulationRequest(
            strain_profile_id="COBB500",
            age_day=21,
            live_weight_g=850,
            preferred_ingredient_ids=["MAIZE_GRAIN", "MAIZE_GRAIN"],
        )

def test_auto_formulation_accepts_optional_market_scope_and_digestibility():
    payload = AutoFormulationRequest(
        strain_profile_id="COBB500",
        age_day=21,
        live_weight_g=850,
        target_market_weight_g=3000,
        market_class="medium_large",
        digestibility_preference="digestible",
    )
    assert payload.target_market_weight_g == 3000
    assert payload.market_class == "medium_large"
    assert payload.digestibility_preference == "digestible"


def test_auto_formulation_api_fails_closed_when_approved_sources_and_lots_are_missing(monkeypatch):
    from fastapi.testclient import TestClient
    import adineh.main as main_module
    from adineh.main import app
    from adineh.security import TenantPrincipal, require_tenant_context

    async def no_profiles():
        return []

    async def no_pool(*, tenant_id):
        assert tenant_id == "tenant-1"
        return {
            "ingredients": [],
            "excluded_lots": [],
            "price_pool_complete": False,
            "price_currency": None,
            "candidate_lot_count": 0,
            "eligible_ingredient_count": 0,
        }

    monkeypatch.setattr(main_module, "fetch_requirement_profiles", no_profiles)
    monkeypatch.setattr(main_module, "fetch_auto_ingredient_pool", no_pool)
    app.dependency_overrides[require_tenant_context] = lambda: TenantPrincipal(
        user_id="00000000-0000-0000-0000-000000000010",
        tenant_id="tenant-1",
        role="owner",
        auth_mode="supabase_jwt",
    )
    try:
        response = TestClient(app).post(
            "/v1/rations/formulate/auto",
            json={
                "strain_profile_id": "COBB500",
                "age_day": 21,
                "live_weight_g": 850,
                "target_market_weight_g": 3000,
                "market_class": "medium_large",
            },
        )
    finally:
        app.dependency_overrides.pop(require_tenant_context, None)

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "BLOCKED"
    assert body["production_eligible"] is False
    codes = {item["code"] for item in body["blockers"]}
    assert "NO_APPROVED_STRAIN_REQUIREMENT_PROFILE" in codes
    assert "BLOCKED_INSUFFICIENT_APPROVED_INGREDIENT_POOL" in codes

