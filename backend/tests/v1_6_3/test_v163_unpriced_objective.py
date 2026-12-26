from __future__ import annotations

import pytest

from adineh_v163.formulation import (
    FormulationError,
    Ingredient,
    NutrientConstraint,
    NutrientMeta,
    solve_least_cost,
)


def _unpriced_pool():
    meta = {"CP": NutrientMeta(unit="fraction", basis="as-fed", system_id="total")}
    common = {
        "cost_per_kg": 0.0,
        "cost_currency": None,
        "nutrient_metadata": meta,
        "matrix_status": "APPROVED_LOT_ASSAY",
        "evidence_class": "APPROVED_SAME_LOT_ASSAY",
        "source_id": "LAB_COA",
        "source_version": "assay-v1",
        "source_locator": "ingredient_analyses/test",
        "price_available": False,
    }
    return [
        Ingredient(ingredient_id="A", nutrients_per_kg={"CP": 0.10}, **common),
        Ingredient(ingredient_id="B", nutrients_per_kg={"CP": 0.30}, **common),
    ]


def test_nutrition_first_solver_builds_without_prices_and_does_not_report_fake_cost():
    result = solve_least_cost(
        _unpriced_pool(),
        [NutrientConstraint("CP", minimum_per_kg=0.20, unit="fraction", basis="as-fed", system_id="total")],
        objective_coefficients={"A": 0.0, "B": 1.0},
        objective_name="NUTRITION_FIRST_FEASIBILITY",
        run_mode="OPERATIONAL",
    )

    assert result.status == "OPTIMAL"
    assert result.inclusion_fraction["A"] == pytest.approx(0.5)
    assert result.inclusion_fraction["B"] == pytest.approx(0.5)
    assert result.nutrient_totals["CP"] == pytest.approx(0.20)
    assert result.objective_cost_per_kg is None
    assert result.cost_currency is None
    assert result.objective_name == "NUTRITION_FIRST_FEASIBILITY"
    assert result.production_eligible is False


def test_unpriced_solver_rejects_missing_objective_and_cost_cap():
    ingredients = _unpriced_pool()
    constraints = [
        NutrientConstraint("CP", minimum_per_kg=0.20, unit="fraction", basis="as-fed", system_id="total")
    ]

    with pytest.raises(FormulationError, match="explicit non-economic objective"):
        solve_least_cost(ingredients, constraints, run_mode="OPERATIONAL")

    with pytest.raises(FormulationError, match="cost cap cannot be applied"):
        solve_least_cost(
            ingredients,
            constraints,
            objective_coefficients={"A": 0.0, "B": 1.0},
            objective_name="NUTRITION_FIRST_FEASIBILITY",
            max_cost_per_kg=10.0,
            run_mode="OPERATIONAL",
        )


def test_solver_rejects_mixed_priced_and_unpriced_pools():
    ingredients = _unpriced_pool()
    ingredients[0] = Ingredient(
        ingredient_id="A",
        cost_per_kg=100.0,
        cost_currency="IRR",
        nutrients_per_kg={"CP": 0.10},
        nutrient_metadata={"CP": NutrientMeta(unit="fraction", basis="as-fed", system_id="total")},
        matrix_status="APPROVED_LOT_ASSAY",
        evidence_class="APPROVED_SAME_LOT_ASSAY",
        source_id="LAB_COA",
        source_version="assay-v1",
        source_locator="ingredient_analyses/test",
        price_available=True,
    )
    with pytest.raises(FormulationError, match="mixed priced and unpriced"):
        solve_least_cost(
            ingredients,
            [NutrientConstraint("CP", minimum_per_kg=0.20, unit="fraction", basis="as-fed", system_id="total")],
            objective_coefficients={"A": 0.0, "B": 1.0},
            objective_name="NUTRITION_FIRST_FEASIBILITY",
            run_mode="OPERATIONAL",
        )
