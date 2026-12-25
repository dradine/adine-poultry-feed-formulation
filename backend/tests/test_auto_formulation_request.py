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
