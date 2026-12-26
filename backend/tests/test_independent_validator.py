from __future__ import annotations

import inspect

import pytest

from adineh.errors import InputValidationError
from adineh.schemas import Ingredient, NutrientRequirement, NutrientValue, SourceProvenance
from adineh.validation import independently_validate
import adineh.validation as validation_module


HASH = "a" * 64


def provenance(evidence: str) -> SourceProvenance:
    return SourceProvenance(
        source_id="TEST-SOURCE",
        source_version="1",
        source_hash=HASH,
        locator="fixture row",
        evidence_class=evidence,
        license_status="public_domain",
    )


def ingredient(iid: str, cp: float, me: float, cost: float) -> Ingredient:
    return Ingredient(
        ingredient_id=iid,
        canonical_name=iid,
        nutrients={
            "CP": NutrientValue(
                value=cp, unit="g/kg", basis="as_fed",
                digestibility_system="not_applicable", energy_system=None,
                provenance=provenance("synthetic"),
            ),
            "ME": NutrientValue(
                value=me, unit="kcal/kg", basis="as_fed",
                digestibility_system="not_applicable", energy_system="ME",
                provenance=provenance("synthetic"),
            ),
        },
        cost_per_kg=cost,
        cost_currency="IRR",
        cost_basis="per_kg_as_fed",
        min_inclusion=0,
        max_inclusion=1,
        provenance=provenance("synthetic"),
        cost_provenance=provenance("price_quote"),
    )


def requirement(*, ratio: bool = False) -> NutrientRequirement:
    common = dict(
        nutrient_id="CP",
        unit="g/kg" if not ratio else "g/1000kcal",
        basis="as_fed",
        digestibility_system="not_applicable",
        energy_system=None if not ratio else "ME",
        lower=150,
        upper=300,
        provenance=provenance("synthetic"),
    )
    if ratio:
        common.update(
            ratio_energy_nutrient_id="ME",
            ratio_numerator_unit="g/kg",
            ratio_denominator_unit="kcal/kg",
        )
    return NutrientRequirement(**common)


def snapshot():
    ingredients = [ingredient("corn", 80, 12500, 200), ingredient("soy", 460, 10500, 500)]
    candidate = {
        "currency": "IRR",
        "inclusions": {"corn": 0.5, "soy": 0.5},
        "cost_per_kg_as_fed": 350,
    }
    return ingredients, candidate


def test_separate_validator_recomputes_mass_nutrients_and_cost():
    ingredients, candidate = snapshot()
    result = independently_validate(candidate, ingredients, [requirement()], currency="IRR")
    assert result["valid"] is True
    assert result["mass_balance"] == pytest.approx(1.0)
    assert result["recomputed_cost"] == pytest.approx(350)
    assert result["nutrients"][0]["supply"] == pytest.approx(270)


def test_separate_validator_rejects_negative_nutrient_and_energy_values():
    ingredients, candidate = snapshot()
    ingredients[0].nutrients["CP"].value = -1
    with pytest.raises(InputValidationError, match="negative concentration"):
        independently_validate(candidate, ingredients, [requirement()], currency="IRR")

    ingredients, candidate = snapshot()
    ingredients[0].nutrients["ME"].value = -1
    with pytest.raises(InputValidationError, match="negative ratio nutrient or energy"):
        independently_validate(candidate, ingredients, [requirement(ratio=True)], currency="IRR")


def test_separate_validator_rejects_duplicate_ids_and_cost_tampering():
    ingredients, candidate = snapshot()
    ingredients[1].ingredient_id = "corn"
    with pytest.raises(InputValidationError, match="identifiers must be unique"):
        independently_validate(candidate, ingredients, [requirement()], currency="IRR")

    ingredients, candidate = snapshot()
    candidate["cost_per_kg_as_fed"] = 1
    with pytest.raises(InputValidationError, match="cost recomputation mismatch"):
        independently_validate(candidate, ingredients, [requirement()], currency="IRR")


def test_validator_module_does_not_depend_on_optimizer_implementation():
    source = inspect.getsource(validation_module)
    assert "from .engine" not in source
    assert "scipy.optimize" not in source
    assert "linprog(" not in source


def test_separate_validator_accepts_complete_unpriced_matrix_without_dummy_costs():
    from types import SimpleNamespace

    base, _ = snapshot()
    ingredients = [
        SimpleNamespace(
            ingredient_id=item.ingredient_id,
            nutrients=item.nutrients,
            min_inclusion=0.0,
            max_inclusion=1.0,
            cost_per_kg=None,
            cost_currency=None,
            cost_basis=None,
            cost_provenance=None,
        )
        for item in base
    ]
    candidate = {
        "currency": None,
        "inclusions": {"corn": 0.5, "soy": 0.5},
        "cost_per_kg_as_fed": None,
    }
    result = independently_validate(candidate, ingredients, [requirement()], currency=None)
    assert result["valid"] is True
    assert result["mass_balance"] == pytest.approx(1.0)
    assert result["recomputed_cost"] is None


def test_separate_validator_rejects_price_metadata_in_unpriced_mode():
    from types import SimpleNamespace

    base, _ = snapshot()
    ingredients = [
        SimpleNamespace(
            ingredient_id=item.ingredient_id,
            nutrients=item.nutrients,
            min_inclusion=0.0,
            max_inclusion=1.0,
            cost_per_kg=0.0 if index == 0 else None,
            cost_currency=None,
            cost_basis=None,
            cost_provenance=None,
        )
        for index, item in enumerate(base)
    ]
    candidate = {"currency": None, "inclusions": {"corn": 0.5, "soy": 0.5}, "cost_per_kg_as_fed": None}
    with pytest.raises(InputValidationError, match="contains price metadata"):
        independently_validate(candidate, ingredients, [requirement()], currency=None)
