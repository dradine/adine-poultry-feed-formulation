from __future__ import annotations

from adineh_v163.formulation import Ingredient, NutrientMeta, RatioConstraint
from adineh_v163.infeasibility import diagnose_infeasibility, solve_least_cost_with_diagnostics
from adineh_v163.validator import validate_formula


def ingredient(iid: str, numerator: float, denominator: float) -> Ingredient:
    return Ingredient(
        ingredient_id=iid,
        cost_per_kg=100.0,
        nutrients_per_kg={"N": numerator, "E": denominator},
        matrix_status="MANUAL_SCENARIO",
        nutrient_metadata={
            "N": NutrientMeta(unit="g/kg", basis="as_fed", system_id="total"),
            "E": NutrientMeta(unit="kcal/kg", basis="as_fed", system_id="ME"),
        },
        cost_currency="IRR",
    )


def test_ratio_only_diagnostic_accepts_scaled_feasible_ratio_band():
    ingredients = [ingredient("a", 8.5, 10.0), ingredient("b", 9.0, 10.0)]
    ratio = RatioConstraint(
        numerator_nutrient_id="N",
        denominator_nutrient_id="E",
        minimum_ratio=800.0,
        maximum_ratio=900.0,
        ratio_scale=1000.0,
        numerator_unit="g/kg",
        denominator_unit="kcal/kg",
        numerator_basis="as_fed",
        denominator_basis="as_fed",
        numerator_system_id="total",
        denominator_system_id="ME",
        denominator_minimum=1.0,
    )

    result = diagnose_infeasibility(ingredients, [], ratio_constraints=[ratio])

    assert result["status"] == "NO_NUMERIC_CONFLICT_FOUND"
    assert result["candidate_relaxations"] == []
    assert result["automatic_relaxation"] is False
    assert result["production_eligible"] is False


def test_ratio_maximum_conflict_is_reported_by_ratio_only_solver_diagnostic():
    ingredients = [ingredient("a", 5.0, 10.0), ingredient("b", 5.0, 10.0)]
    ratio = RatioConstraint(
        numerator_nutrient_id="N",
        denominator_nutrient_id="E",
        minimum_ratio=0.0,
        maximum_ratio=400.0,
        ratio_scale=1000.0,
        numerator_unit="g/kg",
        denominator_unit="kcal/kg",
        numerator_basis="as_fed",
        denominator_basis="as_fed",
        numerator_system_id="total",
        denominator_system_id="ME",
        denominator_minimum=1.0,
    )

    result = solve_least_cost_with_diagnostics(
        ingredients,
        [],
        ratio_constraints=[ratio],
        run_mode="SCENARIO",
    )

    assert result["status"] == "INFEASIBLE_WITH_DIAGNOSIS"
    assert result["automatic_relaxation"] is False
    assert result["diagnostics"]["status"] == "CONFLICTS_IDENTIFIED"
    assert any(
        item["kind"] == "RATIO_MAXIMUM"
        and item["id"] == "N/E"
        and item["review_required"] is True
        for item in result["diagnostics"]["candidate_relaxations"]
    )



def test_v163_independent_validator_enforces_scaled_ratio_upper_bound():
    ingredients = [ingredient("a", 9.5, 10.0)]
    item = ingredients[0]
    report = validate_formula(
        {"a": 1.0},
        {"a": dict(item.nutrients_per_kg)},
        {},
        inclusion_bounds={"a": (0.0, 1.0)},
        ratio_constraints=(("N", "E", 0.8, 1.0, 0.9),),
        nutrient_metadata={"a": dict(item.nutrient_metadata)},
        require_metadata=True,
        ratio_metadata={
            "N/E": {
                "numerator": {"unit": "g/kg", "basis": "as_fed", "system_id": "total"},
                "denominator": {"unit": "kcal/kg", "basis": "as_fed", "system_id": "ME"},
            }
        },
    )

    assert report.passed is False
    assert any("above 0.9" in error for error in report.errors)
