"""Multi-parameter what-if analysis with full LP re-optimization per scenario.

All edited scenarios are exploratory and remain non-production. The module never
silently relaxes a nutrient or ratio constraint.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Mapping, Sequence
import math

from .formulation import Ingredient, NutrientConstraint, RatioConstraint, solve_least_cost


def _finite_nonnegative(value, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise ValueError(f"{label} must be finite and >=0")
    return float(value)


def run_multi_parametric_scenarios(
    ingredients: Sequence[Ingredient],
    constraints: Sequence[NutrientConstraint],
    scenarios: Sequence[Mapping],
    *,
    ratio_constraints: Sequence[RatioConstraint] = (),
    baseline_result=None,
) -> dict:
    """Run 2- or 3-variable and arbitrary explicit what-if cases.

    Each scenario may set:
      - ingredient_price_overrides: ingredient_id -> price/kg
      - nutrient_bound_overrides: nutrient_id -> {minimum_per_kg, maximum_per_kg}
      - ingredient_bound_overrides: ingredient_id -> {min_inclusion, max_inclusion}
      - remove_ingredient_ids / add_ingredients
      - max_cost_per_kg

    All prices are in the same currency already used by the base ingredient set.
    Changes are isolated to the scenario copy; the source formula is not mutated.
    """
    if not ingredients or not constraints:
        raise ValueError("ingredients and constraints are required")
    if not isinstance(scenarios, Sequence) or isinstance(scenarios, (str, bytes, Mapping)) or not scenarios:
        raise ValueError("scenarios must be a non-empty sequence of scenario mappings")
    base_ids = [i.ingredient_id for i in ingredients]
    if len(base_ids) != len(set(base_ids)):
        raise ValueError("base ingredient IDs must be unique")
    base_constraint_ids = [c.nutrient_id for c in constraints]
    if len(base_constraint_ids) != len(set(base_constraint_ids)):
        raise ValueError("base nutrient constraint IDs must be unique")

    if baseline_result is None:
        baseline_result = solve_least_cost(
            list(ingredients), list(constraints),
            ratio_constraints=list(ratio_constraints), run_mode="SCENARIO",
            objective_name="BASELINE_FOR_MULTI_PARAMETRIC_ANALYSIS",
        )
    baseline_ok = baseline_result.status in {"OPTIMAL", "OPTIMAL_SCENARIO"}
    baseline_inclusions = dict(baseline_result.inclusion_fraction) if baseline_ok else {}

    results = []
    seen_scenario_ids = set()
    for index, scenario in enumerate(scenarios):
        if not isinstance(scenario, Mapping):
            raise ValueError(f"scenario {index} must be a mapping")
        allowed_scenario_keys = {
            "scenario_id", "ingredient_price_overrides", "nutrient_bound_overrides",
            "ingredient_bound_overrides", "remove_ingredient_ids", "add_ingredients",
            "max_cost_per_kg",
        }
        unknown_scenario_keys = set(scenario) - allowed_scenario_keys
        if unknown_scenario_keys:
            raise ValueError(f"scenario {index}: unsupported keys {sorted(unknown_scenario_keys)}")
        scenario_id = scenario.get("scenario_id", f"SCENARIO_{index+1:03d}")
        if not isinstance(scenario_id, str) or not scenario_id.strip() or scenario_id in seen_scenario_ids:
            raise ValueError("scenario IDs must be non-empty and unique")
        seen_scenario_ids.add(scenario_id)

        working = {i.ingredient_id: i for i in ingredients}
        remove_ids = scenario.get("remove_ingredient_ids") or ()
        if not isinstance(remove_ids, Sequence) or isinstance(remove_ids, (str, bytes)) or any(not isinstance(x, str) or not x for x in remove_ids):
            raise ValueError(f"{scenario_id}: remove_ingredient_ids must contain non-empty IDs")
        if set(remove_ids) - set(working):
            raise ValueError(f"{scenario_id}: unknown ingredient IDs in remove list")
        for ingredient_id in remove_ids:
            working.pop(ingredient_id)

        add_ingredients = scenario.get("add_ingredients") or ()
        if not isinstance(add_ingredients, Sequence) or isinstance(add_ingredients, (str, bytes)) or any(not isinstance(i, Ingredient) for i in add_ingredients):
            raise ValueError(f"{scenario_id}: add_ingredients must contain Ingredient objects")
        for ingredient in add_ingredients:
            if ingredient.ingredient_id in working:
                raise ValueError(f"{scenario_id}: added ingredient ID already exists: {ingredient.ingredient_id}")
            working[ingredient.ingredient_id] = ingredient

        price_overrides = scenario.get("ingredient_price_overrides") or {}
        bound_overrides = scenario.get("ingredient_bound_overrides") or {}
        nutrient_overrides = scenario.get("nutrient_bound_overrides") or {}
        for name, value in (("ingredient_price_overrides", price_overrides),
                            ("ingredient_bound_overrides", bound_overrides),
                            ("nutrient_bound_overrides", nutrient_overrides)):
            if not isinstance(value, Mapping):
                raise ValueError(f"{scenario_id}: {name} must be a mapping")

        for ingredient_id, price in price_overrides.items():
            if ingredient_id not in working:
                raise ValueError(f"{scenario_id}: price override references unknown ingredient {ingredient_id}")
            price = _finite_nonnegative(price, f"{scenario_id}/{ingredient_id}/price")
            working[ingredient_id] = replace(working[ingredient_id], cost_per_kg=price)

        for ingredient_id, bounds in bound_overrides.items():
            if ingredient_id not in working or not isinstance(bounds, Mapping):
                raise ValueError(f"{scenario_id}: invalid inclusion-bound override for {ingredient_id}")
            unknown = set(bounds) - {"min_inclusion", "max_inclusion"}
            if unknown or not bounds:
                raise ValueError(f"{scenario_id}/{ingredient_id}: unsupported/empty bound override")
            old = working[ingredient_id]
            lo = bounds.get("min_inclusion", old.min_inclusion)
            hi = bounds.get("max_inclusion", old.max_inclusion)
            if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in (lo, hi)) or not 0 <= lo <= hi <= 1:
                raise ValueError(f"{scenario_id}/{ingredient_id}: bounds must satisfy 0<=min<=max<=1")
            working[ingredient_id] = replace(old, min_inclusion=float(lo), max_inclusion=float(hi))

        current_constraints = {c.nutrient_id: c for c in constraints}
        for nutrient_id, bounds in nutrient_overrides.items():
            if nutrient_id not in current_constraints or not isinstance(bounds, Mapping):
                raise ValueError(f"{scenario_id}: invalid nutrient-bound override for {nutrient_id}")
            unknown = set(bounds) - {"minimum_per_kg", "maximum_per_kg"}
            if unknown or not bounds:
                raise ValueError(f"{scenario_id}/{nutrient_id}: unsupported/empty nutrient-bound override")
            old = current_constraints[nutrient_id]
            lo = bounds.get("minimum_per_kg", old.minimum_per_kg)
            hi = bounds.get("maximum_per_kg", old.maximum_per_kg)
            for value, label in ((lo, "minimum_per_kg"), (hi, "maximum_per_kg")):
                if value is not None:
                    _finite_nonnegative(value, f"{scenario_id}/{nutrient_id}/{label}")
            if lo is not None and hi is not None and lo > hi:
                raise ValueError(f"{scenario_id}/{nutrient_id}: minimum exceeds maximum")
            current_constraints[nutrient_id] = replace(old, minimum_per_kg=lo, maximum_per_kg=hi)

        max_cost = scenario.get("max_cost_per_kg")
        if max_cost is not None:
            max_cost = _finite_nonnegative(max_cost, f"{scenario_id}/max_cost_per_kg")
        scenario_ingredients = list(working.values())
        scenario_constraints = list(current_constraints.values())
        solved = solve_least_cost(
            scenario_ingredients, scenario_constraints,
            ratio_constraints=list(ratio_constraints), run_mode="SCENARIO",
            max_cost_per_kg=max_cost,
            objective_name=f"MULTIPARAMETRIC_{scenario_id}",
        )
        inclusion = dict(solved.inclusion_fraction)
        delta = {
            ingredient_id: inclusion.get(ingredient_id, 0.0) - baseline_inclusions.get(ingredient_id, 0.0)
            for ingredient_id in sorted(set(inclusion) | set(baseline_inclusions))
        } if baseline_ok and solved.status in {"OPTIMAL", "OPTIMAL_SCENARIO"} else {}
        results.append({
            "scenario_id": scenario_id,
            "status": solved.status,
            "cost_per_kg": solved.objective_cost_per_kg,
            "cost_currency": solved.cost_currency,
            "inclusion_fraction": inclusion,
            "inclusion_percent": {k: v * 100 for k, v in inclusion.items()},
            "ingredient_inclusion_delta_vs_baseline": delta,
            "nutrient_totals": dict(solved.nutrient_totals or {}),
            "ratio_values": dict(solved.ratio_values or {}),
            "sensitivity_report": solved.sensitivity_report,
            "solver_message": solved.message,
            "applied_changes": {
                "ingredient_price_overrides": dict(price_overrides),
                "ingredient_bound_overrides": dict(bound_overrides),
                "nutrient_bound_overrides": dict(nutrient_overrides),
                "removed_ingredient_ids": list(remove_ids),
                "added_ingredient_ids": [i.ingredient_id for i in add_ingredients],
                "max_cost_per_kg": max_cost,
            },
            "production_eligible": False,
        })

    feasible = [r for r in results if r["status"] in {"OPTIMAL", "OPTIMAL_SCENARIO"}]
    return {
        "status": "MULTI_PARAMETRIC_COMPLETE" if len(feasible) == len(results) else
                  ("MULTI_PARAMETRIC_PARTIAL" if feasible else "MULTI_PARAMETRIC_NO_FEASIBLE_CASES"),
        "baseline_status": baseline_result.status,
        "baseline_cost_per_kg": baseline_result.objective_cost_per_kg,
        "baseline_inclusion_fraction": baseline_inclusions,
        "results": results,
        "feasible_case_count": len(feasible),
        "scenario_count": len(results),
        "method": "FULL_LP_REOPTIMIZATION_PER_EXPLICIT_SCENARIO",
        "warnings": ["Every case is an isolated what-if scenario; source ingredients and constraints are not mutated.",
                     "All cases remain SCENARIO even when their data originated from approved operational snapshots.",
                     "Constraint relaxations are not inferred or automatically applied."],
        "production_eligible": False,
    }
