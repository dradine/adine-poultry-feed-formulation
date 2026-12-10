"""Parametric nutrient/cost ranging and energy-density least-cost sweeps."""
from __future__ import annotations

from dataclasses import replace
from typing import Sequence
import math

from .formulation import Ingredient, NutrientConstraint, RatioConstraint, solve_least_cost


def run_nutrient_requirement_sweep(
    ingredients: Sequence[Ingredient],
    constraints: Sequence[NutrientConstraint],
    nutrient_id: str,
    values: Sequence[float],
    *,
    bound_type: str = "MINIMUM",
    ratio_constraints: Sequence[RatioConstraint] = (),
    run_mode: str = "SCENARIO",
    **solver_kwargs,
) -> dict:
    """Solve a complete LP for each nutrient requirement value.

    This is a parametric least-cost curve. It is not a biological response or profit
    optimum unless locally validated growth/intake/revenue functions are supplied elsewhere.
    """
    if bound_type not in {"MINIMUM", "MAXIMUM"}:
        raise ValueError("bound_type must be MINIMUM or MAXIMUM")
    if not values:
        raise ValueError("values must be non-empty")
    if not isinstance(nutrient_id, str) or not nutrient_id:
        raise ValueError("nutrient_id is required")
    base = {c.nutrient_id: c for c in constraints}
    if nutrient_id not in base:
        raise ValueError(f"nutrient constraint not found: {nutrient_id}")
    original = base[nutrient_id]
    results = []
    for value in values:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise ValueError("sweep values must be finite and >=0")
        if bound_type == "MINIMUM":
            updated = replace(original, minimum_per_kg=float(value))
        else:
            updated = replace(original, maximum_per_kg=float(value))
        current = [updated if c.nutrient_id == nutrient_id else c for c in constraints]
        result = solve_least_cost(
            list(ingredients), current, ratio_constraints=list(ratio_constraints),
            run_mode=run_mode, objective_name=f"MIN_COST_PARAMETRIC_{nutrient_id}_{bound_type}",
            **solver_kwargs,
        )
        results.append({
            "swept_nutrient_id": nutrient_id,
            "bound_type": bound_type,
            "swept_value": float(value),
            "status": result.status,
            "cost_per_kg": result.objective_cost_per_kg,
            "cost_currency": result.cost_currency,
            "inclusion_fraction": dict(result.inclusion_fraction),
            "nutrient_totals": dict(result.nutrient_totals or {}),
            "sensitivity_report": result.sensitivity_report,
            "solver_message": result.message,
            "production_eligible": False,
        })
    feasible = [r for r in results if r["status"] in {"OPTIMAL", "OPTIMAL_SCENARIO"}]
    return {
        "status": "PARAMETRIC_SWEEP_COMPLETE" if feasible else "PARAMETRIC_SWEEP_NO_FEASIBLE_POINTS",
        "nutrient_id": nutrient_id,
        "bound_type": bound_type,
        "results": results,
        "lowest_cost_feasible_point": min(feasible, key=lambda x: x["cost_per_kg"]) if feasible else None,
        "interpretation": "Least-cost sensitivity across requested nutrient bounds only; no growth-response, FCR or profit optimum is inferred.",
        "production_eligible": False,
    }


def run_energy_density_sweep(
    ingredients: Sequence[Ingredient],
    constraints: Sequence[NutrientConstraint],
    energy_nutrient_id: str,
    energy_density_values: Sequence[float],
    **kwargs,
) -> dict:
    """Convenience wrapper for ME/AMEn/NE density ranging."""
    result = run_nutrient_requirement_sweep(
        ingredients, constraints, energy_nutrient_id, energy_density_values,
        bound_type="MINIMUM", **kwargs,
    )
    result["analysis_type"] = "ENERGY_DENSITY_LEAST_COST_SWEEP"
    result["biological_optimum_claim"] = False
    return result


def run_density_factor_sweep(
    ingredients: Sequence[Ingredient],
    constraints: Sequence[NutrientConstraint],
    density_factors: Sequence[float],
    *,
    nutrient_ids: Sequence[str] | None = None,
    ingredient_ids: Sequence[str] | None = None,
    scale_ingredient_bounds: bool = False,
    ratio_constraints: Sequence[RatioConstraint] = (),
    run_mode: str = "SCENARIO",
    **solver_kwargs,
) -> dict:
    """UFFDA-style proportional density scenarios with explicit selected bounds.

    This is an auditable factor sweep, not a byte-for-byte recreation of UFFDA's classic
    optimum-density algorithm. Diet mass remains 1 kg; no biological response is inferred.
    """
    if not density_factors:
        raise ValueError("density_factors must be non-empty")
    known_nutrients = {c.nutrient_id for c in constraints}
    known_ingredients = {i.ingredient_id for i in ingredients}
    selected_nutrients = set(nutrient_ids) if nutrient_ids is not None else known_nutrients
    selected_ingredients = set(ingredient_ids or ())
    if selected_nutrients - known_nutrients:
        raise ValueError("density factor references unknown nutrient IDs")
    if selected_ingredients - known_ingredients:
        raise ValueError("density factor references unknown ingredient IDs")
    if not isinstance(scale_ingredient_bounds, bool):
        raise ValueError("scale_ingredient_bounds must be boolean")
    if scale_ingredient_bounds and not selected_ingredients:
        raise ValueError("ingredient_ids must be explicit when scale_ingredient_bounds is true")
    results = []
    for factor in density_factors:
        if isinstance(factor, bool) or not isinstance(factor, (int, float)) or not math.isfinite(factor) or factor <= 0:
            raise ValueError("density factors must be finite and >0")
        scaled_constraints = [
            replace(c,
                    minimum_per_kg=None if c.minimum_per_kg is None or c.nutrient_id not in selected_nutrients else c.minimum_per_kg * factor,
                    maximum_per_kg=None if c.maximum_per_kg is None or c.nutrient_id not in selected_nutrients else c.maximum_per_kg * factor)
            for c in constraints
        ]
        scaled_ingredients = []
        for ing in ingredients:
            if scale_ingredient_bounds and ing.ingredient_id in selected_ingredients:
                lo, hi = ing.min_inclusion * factor, ing.max_inclusion * factor
                if hi > 1.0 + 1e-12:
                    raise ValueError(f"{ing.ingredient_id}: density factor pushes ingredient max inclusion above 100%")
                scaled_ingredients.append(replace(ing, min_inclusion=lo, max_inclusion=hi))
            else:
                scaled_ingredients.append(ing)
        solved = solve_least_cost(
            scaled_ingredients, scaled_constraints, ratio_constraints=list(ratio_constraints),
            run_mode=run_mode, objective_name=f"MIN_COST_DENSITY_FACTOR_{factor}", **solver_kwargs,
        )
        results.append({
            "density_factor": float(factor), "status": solved.status,
            "cost_per_kg": solved.objective_cost_per_kg,
            "inclusion_fraction": dict(solved.inclusion_fraction),
            "nutrient_totals": dict(solved.nutrient_totals or {}),
            "sensitivity_report": solved.sensitivity_report,
            "production_eligible": False,
        })
    feasible = [r for r in results if r["status"] in {"OPTIMAL", "OPTIMAL_SCENARIO"}]
    return {
        "status": "DENSITY_FACTOR_SWEEP_COMPLETE" if feasible else "DENSITY_FACTOR_SWEEP_NO_FEASIBLE_POINTS",
        "results": results,
        "lowest_cost_feasible_point": min(feasible, key=lambda x: x["cost_per_kg"]) if feasible else None,
        "analysis_type": "PROPORTIONAL_NUTRIENT_DENSITY_SCENARIO_SWEEP",
        "ingredient_bounds_scaled": scale_ingredient_bounds,
        "scaled_ingredient_ids": sorted(selected_ingredients) if scale_ingredient_bounds else [],
        "not_equivalent_to_classic_uffda_optimum_density": True,
        "production_eligible": False,
    }
