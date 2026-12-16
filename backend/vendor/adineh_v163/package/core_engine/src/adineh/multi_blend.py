"""Joint multi-blend LP with shared ingredient inventory/purchase capacity."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence
import math

from .formulation import Ingredient, NutrientConstraint, RatioConstraint, solve_least_cost
from .validator import validate_formula


@dataclass(frozen=True)
class BlendFormula:
    formula_id: str
    ingredient_ids: tuple[str, ...]
    constraints: tuple[NutrientConstraint, ...]
    batch_kg: float
    batches: int = 1
    ratio_constraints: tuple[RatioConstraint, ...] = ()


def solve_multi_blend(
    ingredients: Sequence[Ingredient],
    formulas: Sequence[BlendFormula],
    *,
    stock_kg: Mapping[str, float] | None = None,
    max_purchase_kg: Mapping[str, float] | None = None,
    max_cost_per_kg_by_formula: Mapping[str, float] | None = None,
    run_mode: str = "SCENARIO",
) -> dict:
    """Minimize total production cost while meeting every formula and shared stock cap."""
    if run_mode not in {"SCENARIO", "OPERATIONAL"}:
        raise ValueError("run_mode must be SCENARIO or OPERATIONAL")
    if isinstance(ingredients, (str, bytes)) or not isinstance(ingredients, Sequence):
        raise ValueError("ingredients must be a non-string sequence")
    if isinstance(formulas, (str, bytes)) or not isinstance(formulas, Sequence):
        raise ValueError("formulas must be a non-string sequence")
    if not ingredients or not formulas:
        raise ValueError("ingredients and formulas are required")
    for mapping_name, mapping in (
        ("stock_kg", stock_kg),
        ("max_purchase_kg", max_purchase_kg),
        ("max_cost_per_kg_by_formula", max_cost_per_kg_by_formula),
    ):
        if mapping is not None and not isinstance(mapping, Mapping):
            raise ValueError(f"{mapping_name} must be a mapping")
    ingredient_by_id = {i.ingredient_id: i for i in ingredients}
    if len(ingredient_by_id) != len(ingredients):
        raise ValueError("ingredient IDs must be unique")
    formula_ids = [f.formula_id for f in formulas]
    if len(formula_ids) != len(set(formula_ids)):
        raise ValueError("formula IDs must be unique")
    currencies = {i.cost_currency for i in ingredients}
    if len(currencies) != 1 or None in currencies:
        raise ValueError("all ingredient costs must use one explicit currency")

    stock_kg = dict(stock_kg or {})
    max_purchase_kg = dict(max_purchase_kg or {})
    caps = dict(max_cost_per_kg_by_formula or {})
    used_ids = set()
    variable_keys = []
    formula_candidates = {}
    for f in formulas:
        if not f.formula_id or not f.ingredient_ids or not f.constraints:
            raise ValueError("each blend formula requires ID, ingredients and nutrient constraints")
        if isinstance(f.batch_kg, bool) or not isinstance(f.batch_kg, (int, float)) or not math.isfinite(f.batch_kg) or f.batch_kg <= 0:
            raise ValueError(f"{f.formula_id}: batch_kg must be finite and >0")
        if isinstance(f.batches, bool) or not isinstance(f.batches, int) or f.batches < 1:
            raise ValueError(f"{f.formula_id}: batches must be a positive integer")
        production_kg = float(f.batch_kg) * f.batches
        if not math.isfinite(production_kg) or production_kg <= 0:
            raise ValueError(f"{f.formula_id}: total production mass must be finite and >0")
        if len(set(f.ingredient_ids)) != len(f.ingredient_ids) or set(f.ingredient_ids) - set(ingredient_by_id):
            raise ValueError(f"{f.formula_id}: ingredient IDs are duplicate or unknown")
        candidate = [ingredient_by_id[i] for i in f.ingredient_ids]
        # Reuse the primary solver's complete input/evidence/unit validation for each blend.
        solve_least_cost(candidate, list(f.constraints), ratio_constraints=list(f.ratio_constraints), run_mode=run_mode)
        formula_candidates[f.formula_id] = candidate
        variable_keys.extend((f.formula_id, i) for i in f.ingredient_ids)
        used_ids.update(f.ingredient_ids)
    if set(stock_kg) - used_ids or set(max_purchase_kg) - used_ids:
        raise ValueError("stock or purchase-cap mapping contains ingredients unused by blend formulas")
    if run_mode == "OPERATIONAL":
        # Missing keys are not unlimited capacity. Require an explicit, site-resolved
        # stock quantity and an explicit purchase cap (zero means no purchase allowed)
        # for every ingredient used by any blend.
        missing_stock = sorted(used_ids - set(stock_kg))
        missing_purchase = sorted(used_ids - set(max_purchase_kg))
        if missing_stock or missing_purchase:
            details = []
            if missing_stock:
                details.append(f"missing explicit stock_kg for {missing_stock}")
            if missing_purchase:
                details.append(f"missing explicit max_purchase_kg for {missing_purchase}")
            raise ValueError("OPERATIONAL multi-blend requires finite explicit availability for every used ingredient: " + "; ".join(details))
    for mapping_name, mapping in (("stock_kg", stock_kg), ("max_purchase_kg", max_purchase_kg)):
        for ingredient_id, value in mapping.items():
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
                raise ValueError(f"{mapping_name}/{ingredient_id} must be finite and >=0")
    if set(caps) - set(formula_ids):
        raise ValueError("max_cost_per_kg_by_formula contains unknown formula IDs")
    for formula_id, cap in caps.items():
        if isinstance(cap, bool) or not isinstance(cap, (int, float)) or not math.isfinite(cap) or cap < 0:
            raise ValueError(f"{formula_id}: cost cap must be finite and >=0")

    index = {key: n for n, key in enumerate(variable_keys)}
    n_vars = len(variable_keys)
    c_obj = [0.0] * n_vars
    A_eq, b_eq = [], []
    A_ub, b_ub, row_labels = [], [], []
    bounds = []
    for f in formulas:
        candidate = formula_candidates[f.formula_id]
        production_kg = float(f.batch_kg) * f.batches
        row = [0.0] * n_vars
        for ing in candidate:
            j = index[(f.formula_id, ing.ingredient_id)]
            row[j] = 1.0
            c_obj[j] = float(ing.cost_per_kg) * production_kg
            if not math.isfinite(c_obj[j]):
                raise ValueError(f"{ing.ingredient_id}: production-weighted cost coefficient must be finite")
            bounds.append((float(ing.min_inclusion), float(ing.max_inclusion)))
        A_eq.append(row); b_eq.append(1.0)
        for constraint in f.constraints:
            nutrient_values = [ing.nutrients_per_kg[constraint.nutrient_id] for ing in candidate]
            if constraint.minimum_per_kg is not None:
                row = [0.0] * n_vars
                for ing, value in zip(candidate, nutrient_values):
                    row[index[(f.formula_id, ing.ingredient_id)]] = -float(value)
                A_ub.append(row); b_ub.append(-float(constraint.minimum_per_kg))
                row_labels.append(f"{f.formula_id}:{constraint.nutrient_id}:MIN")
            if constraint.maximum_per_kg is not None:
                row = [0.0] * n_vars
                for ing, value in zip(candidate, nutrient_values):
                    row[index[(f.formula_id, ing.ingredient_id)]] = float(value)
                A_ub.append(row); b_ub.append(float(constraint.maximum_per_kg))
                row_labels.append(f"{f.formula_id}:{constraint.nutrient_id}:MAX")
        for ratio in f.ratio_constraints:
            minimum_linear = ratio.minimum_ratio / ratio.ratio_scale
            row = [0.0] * n_vars
            for ing in candidate:
                num = ing.nutrients_per_kg[ratio.numerator_nutrient_id]
                den = ing.nutrients_per_kg[ratio.denominator_nutrient_id]
                row[index[(f.formula_id, ing.ingredient_id)]] = -num + minimum_linear * den
            A_ub.append(row); b_ub.append(0.0)
            row_labels.append(f"{f.formula_id}:{ratio.numerator_nutrient_id}/{ratio.denominator_nutrient_id}:MIN")
            if ratio.maximum_ratio is not None:
                maximum_linear = ratio.maximum_ratio / ratio.ratio_scale
                row = [0.0] * n_vars
                for ing in candidate:
                    num = ing.nutrients_per_kg[ratio.numerator_nutrient_id]
                    den = ing.nutrients_per_kg[ratio.denominator_nutrient_id]
                    row[index[(f.formula_id, ing.ingredient_id)]] = num - maximum_linear * den
                A_ub.append(row); b_ub.append(0.0)
                row_labels.append(f"{f.formula_id}:{ratio.numerator_nutrient_id}/{ratio.denominator_nutrient_id}:MAX")
            row = [0.0] * n_vars
            for ing in candidate:
                row[index[(f.formula_id, ing.ingredient_id)]] = -ing.nutrients_per_kg[ratio.denominator_nutrient_id]
            A_ub.append(row); b_ub.append(-ratio.denominator_minimum)
            row_labels.append(f"{f.formula_id}:{ratio.denominator_nutrient_id}:DEN_MIN")
        if f.formula_id in caps:
            row = [0.0] * n_vars
            for ing in candidate:
                row[index[(f.formula_id, ing.ingredient_id)]] = float(ing.cost_per_kg)
            A_ub.append(row); b_ub.append(float(caps[f.formula_id]))
            row_labels.append(f"{f.formula_id}:COST_CAP")

    # Shared inventory: production-weighted use across every formula cannot exceed stock + cap.
    for ingredient_id in sorted(set(stock_kg) | set(max_purchase_kg)):
        row = [0.0] * n_vars
        for f in formulas:
            if ingredient_id not in f.ingredient_ids:
                continue
            production_kg = float(f.batch_kg) * f.batches
            row[index[(f.formula_id, ingredient_id)]] = production_kg
        total_available = float(stock_kg.get(ingredient_id, 0.0)) + float(max_purchase_kg.get(ingredient_id, 0.0))
        if not math.isfinite(total_available):
            raise ValueError(f"{ingredient_id}: combined stock and purchase availability must be finite")
        A_ub.append(row); b_ub.append(total_available)
        row_labels.append(f"SHARED_AVAILABILITY:{ingredient_id}")

    try:
        from scipy.optimize import linprog
    except Exception as exc:
        raise RuntimeError("scipy is required for multi-blend LP") from exc
    result = linprog(c_obj, A_ub=A_ub or None, b_ub=b_ub or None,
                     A_eq=A_eq, b_eq=b_eq, bounds=bounds, method="highs")
    if not result.success:
        return {"status": "MULTIBLEND_INFEASIBLE" if result.status == 2 else "MULTIBLEND_SOLVER_ERROR",
                "message": result.message, "constraint_rows": row_labels,
                "production_eligible": False}

    outputs = {}
    shared_usage = {i: 0.0 for i in used_ids}
    total_cost = 0.0
    for f in formulas:
        candidate = formula_candidates[f.formula_id]
        fractions = {i.ingredient_id: float(result.x[index[(f.formula_id, i.ingredient_id)]]) for i in candidate}
        nutrient_totals = {
            c.nutrient_id: sum(fractions[i.ingredient_id] * i.nutrients_per_kg[c.nutrient_id] for i in candidate)
            for c in f.constraints
        }
        prices = {i.ingredient_id: float(i.cost_per_kg) for i in candidate}
        cost_per_kg = sum(fractions[k] * prices[k] for k in fractions)
        formula_cost = cost_per_kg * float(f.batch_kg) * f.batches
        total_cost += formula_cost
        for ingredient_id, fraction in fractions.items():
            if ingredient_id in shared_usage:
                shared_usage[ingredient_id] += fraction * float(f.batch_kg) * f.batches
        matrix = {i.ingredient_id: dict(i.nutrients_per_kg) for i in candidate}
        metadata = {i.ingredient_id: dict(i.nutrient_metadata or {}) for i in candidate}
        c_map = {c.nutrient_id: (c.minimum_per_kg, c.maximum_per_kg) for c in f.constraints}
        ratio_metadata = {}
        for r in f.ratio_constraints:
            if any(value is not None for value in (
                r.numerator_unit, r.denominator_unit, r.numerator_basis,
                r.denominator_basis, r.numerator_system_id, r.denominator_system_id,
            )):
                ratio_metadata[f"{r.numerator_nutrient_id}/{r.denominator_nutrient_id}"] = {
                    "numerator": {"unit": r.numerator_unit, "basis": r.numerator_basis, "system_id": r.numerator_system_id},
                    "denominator": {"unit": r.denominator_unit, "basis": r.denominator_basis, "system_id": r.denominator_system_id},
                }
        report = validate_formula(
            fractions, matrix, c_map,
            inclusion_bounds={i.ingredient_id: (i.min_inclusion, i.max_inclusion) for i in candidate},
            ratio_constraints=tuple((
                r.numerator_nutrient_id, r.denominator_nutrient_id,
                r.minimum_ratio / r.ratio_scale, r.denominator_minimum,
                None if r.maximum_ratio is None else r.maximum_ratio / r.ratio_scale,
            ) for r in f.ratio_constraints),
            nutrient_metadata=metadata,
            constraint_metadata={c.nutrient_id: c for c in f.constraints},
            require_metadata=True,
            ratio_metadata=ratio_metadata,
        )
        outputs[f.formula_id] = {
            "inclusion_fraction": fractions,
            "inclusion_percent": {k: v * 100 for k, v in fractions.items()},
            "cost_per_kg": cost_per_kg,
            "total_production_kg": float(f.batch_kg) * f.batches,
            "total_formula_cost": formula_cost,
            "nutrient_totals": nutrient_totals,
            "independent_validation": {"passed": report.passed, "errors": list(report.errors)},
        }
    availability_usage = {}
    for ingredient_id in sorted(used_ids):
        stock_value = stock_kg.get(ingredient_id)
        purchase_value = max_purchase_kg.get(ingredient_id)
        availability_known = stock_value is not None and purchase_value is not None
        available = float(stock_value) + float(purchase_value) if availability_known else None
        used = shared_usage.get(ingredient_id, 0.0)
        availability_usage[ingredient_id] = {
            "used_kg": used,
            "stock_kg": None if stock_value is None else float(stock_value),
            "max_purchase_kg": None if purchase_value is None else float(purchase_value),
            "available_kg": available,
            "remaining_kg": None if available is None else available - used,
            "availability_known": availability_known,
            "availability_scope": "EXPLICIT_INPUT_ONLY" if availability_known else "UNBOUNDED_SCENARIO_ASSUMPTION",
        }
    validation_passed = all(v["independent_validation"]["passed"] for v in outputs.values())
    return {
        "status": ("MULTIBLEND_OPTIMAL" if run_mode == "OPERATIONAL" else "MULTIBLEND_SCENARIO_OPTIMAL") if validation_passed else "MULTIBLEND_VALIDATION_FAILED",
        "formulas": outputs,
        "shared_ingredient_usage": availability_usage,
        "total_production_cost": total_cost,
        "cost_currency": next(iter(currencies)),
        "objective": "MINIMIZE_TOTAL_COST_ACROSS_ALL_BLEND_BATCHES",
        "production_eligible": False,
        "availability_mode": "FULLY_BOUNDED" if all(v["availability_known"] for v in availability_usage.values()) else "UNBOUNDED_SCENARIO_ASSUMPTION",
        "warnings": [] if all(v["availability_known"] for v in availability_usage.values()) else [
            "At least one ingredient has no explicit stock and/or purchase cap; the result is a scenario only and is not constrained by complete shared availability."
        ],
        "policy": "Joint multi-blend solution uses explicit shared stock/purchase caps where supplied. Every formula is independently revalidated; manufacturing, lot allocation and QC release remain separate.",
    }
