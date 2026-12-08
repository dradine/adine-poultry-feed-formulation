"""Break-even entry-price analysis for unused ingredients.

The threshold is estimated by repeated LP re-optimization, not by treating a local
reduced-cost value as a global price prediction.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Sequence
import math

from .formulation import Ingredient, NutrientConstraint, RatioConstraint, solve_least_cost


def analyze_ingredient_entry_prices(
    ingredients: Sequence[Ingredient],
    constraints: Sequence[NutrientConstraint],
    candidate_ingredient_ids: Sequence[str] | None = None,
    *,
    ratio_constraints: Sequence[RatioConstraint] = (),
    inclusion_tolerance: float = 1e-7,
    price_tolerance: float = 1.0,
    max_iterations: int = 40,
) -> dict:
    if not ingredients or not constraints:
        raise ValueError("ingredients and constraints are required")
    if isinstance(inclusion_tolerance, bool) or not isinstance(inclusion_tolerance, (int, float)) or not math.isfinite(inclusion_tolerance) or inclusion_tolerance <= 0:
        raise ValueError("inclusion_tolerance must be finite and >0")
    if isinstance(price_tolerance, bool) or not isinstance(price_tolerance, (int, float)) or not math.isfinite(price_tolerance) or price_tolerance <= 0:
        raise ValueError("price_tolerance must be finite and >0")
    if isinstance(max_iterations, bool) or not isinstance(max_iterations, int) or not 1 <= max_iterations <= 100:
        raise ValueError("max_iterations must be an integer in [1,100]")
    by_id = {i.ingredient_id: i for i in ingredients}
    if len(by_id) != len(ingredients):
        raise ValueError("ingredient IDs must be unique")
    candidates = list(candidate_ingredient_ids) if candidate_ingredient_ids is not None else list(by_id)
    if len(candidates) != len(set(candidates)) or set(candidates) - set(by_id):
        raise ValueError("candidate ingredient IDs must be unique and known")

    baseline = solve_least_cost(
        list(ingredients), list(constraints), ratio_constraints=list(ratio_constraints),
        run_mode="SCENARIO", objective_name="ENTRY_PRICE_BASELINE",
    )
    if baseline.status not in {"OPTIMAL", "OPTIMAL_SCENARIO"}:
        return {"status": "BASELINE_INFEASIBLE", "baseline_status": baseline.status,
                "results": [], "production_eligible": False}
    results = []
    for ingredient_id in candidates:
        ingredient = by_id[ingredient_id]
        current_price = float(ingredient.cost_per_kg)
        current_inclusion = float(baseline.inclusion_fraction.get(ingredient_id, 0.0))
        if current_inclusion > inclusion_tolerance:
            results.append({"ingredient_id": ingredient_id, "status": "ALREADY_USED",
                            "current_price_per_kg": current_price,
                            "current_inclusion_fraction": current_inclusion,
                            "entry_price_per_kg": None, "iterations": 0})
            continue
        if ingredient.max_inclusion <= ingredient.min_inclusion:
            results.append({"ingredient_id": ingredient_id, "status": "NO_FLEXIBLE_INCLUSION",
                            "current_price_per_kg": current_price, "entry_price_per_kg": None,
                            "iterations": 0})
            continue

        def solve_at(price: float):
            modified = [
                replace(i, cost_per_kg=price) if i.ingredient_id == ingredient_id else i
                for i in ingredients
            ]
            return solve_least_cost(
                modified, list(constraints), ratio_constraints=list(ratio_constraints),
                run_mode="SCENARIO", objective_name=f"ENTRY_PRICE_{ingredient_id}",
            )

        zero_result = solve_at(0.0)
        if zero_result.status not in {"OPTIMAL", "OPTIMAL_SCENARIO"}:
            results.append({"ingredient_id": ingredient_id, "status": "CANDIDATE_SOLVE_FAILED",
                            "current_price_per_kg": current_price, "entry_price_per_kg": None,
                            "solver_message": zero_result.message, "iterations": 1})
            continue
        if float(zero_result.inclusion_fraction.get(ingredient_id, 0.0)) <= inclusion_tolerance:
            results.append({"ingredient_id": ingredient_id, "status": "NOT_SELECTED_EVEN_AT_ZERO_PRICE",
                            "current_price_per_kg": current_price, "entry_price_per_kg": None,
                            "iterations": 1,
                            "note": "The ingredient does not enter the optimal LP at zero price under the current constraints; check matrix values, bounds and nutrient metadata."})
            continue

        low, high = 0.0, current_price
        iterations = 1
        while iterations < max_iterations and (high - low) > price_tolerance:
            mid = (low + high) / 2.0
            trial = solve_at(mid)
            iterations += 1
            if trial.status in {"OPTIMAL", "OPTIMAL_SCENARIO"} and float(trial.inclusion_fraction.get(ingredient_id, 0.0)) > inclusion_tolerance:
                low = mid
            else:
                high = mid
        threshold_result = solve_at(low)
        results.append({
            "ingredient_id": ingredient_id,
            "status": "ENTRY_PRICE_ESTIMATED",
            "current_price_per_kg": current_price,
            "entry_price_per_kg": low,
            "currency": ingredient.cost_currency,
            "current_inclusion_fraction": current_inclusion,
            "inclusion_at_entry_price": float(threshold_result.inclusion_fraction.get(ingredient_id, 0.0)),
            "cost_at_entry_price": threshold_result.objective_cost_per_kg,
            "iterations": iterations,
            "price_tolerance": price_tolerance,
            "method": "BINARY_SEARCH_WITH_FULL_LP_REOPTIMIZATION",
        })
    return {
        "status": "ENTRY_PRICE_ANALYSIS_COMPLETE",
        "baseline_cost_per_kg": baseline.objective_cost_per_kg,
        "baseline_inclusion_fraction": dict(baseline.inclusion_fraction),
        "results": results,
        "interpretation": "Entry price is the approximate highest price at which an unused ingredient enters the selected LP optimum, given the current matrix, bounds, ratios and all other prices. It is not a supplier quote or a global market forecast.",
        "production_eligible": False,
    }
