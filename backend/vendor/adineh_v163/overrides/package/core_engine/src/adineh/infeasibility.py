"""Elastic-LP diagnosis for infeasible formulation specifications.

This module identifies candidate conflicts. It does not silently alter the user's targets
or release an automatically relaxed ration.
"""
from __future__ import annotations

from typing import Sequence
import math

from .formulation import Ingredient, NutrientConstraint, RatioConstraint


def diagnose_infeasibility(
    ingredients: Sequence[Ingredient],
    constraints: Sequence[NutrientConstraint],
    *,
    ratio_constraints: Sequence[RatioConstraint] = (),
    max_cost_per_kg: float | None = None,
    tolerance: float = 1e-8,
) -> dict:
    if not ingredients or (not constraints and not ratio_constraints):
        raise ValueError("ingredients and at least one nutrient or ratio constraint are required")
    if isinstance(tolerance, bool) or not isinstance(tolerance, (int, float)) or not math.isfinite(tolerance) or tolerance < 0:
        raise ValueError("tolerance must be finite and >=0")
    ids = [i.ingredient_id for i in ingredients]
    if len(ids) != len(set(ids)):
        raise ValueError("ingredient IDs must be unique")
    currencies = {i.cost_currency for i in ingredients}
    if len(currencies) != 1 or None in currencies:
        raise ValueError("all ingredient costs must use one explicit currency")
    for ing in ingredients:
        if not 0 <= ing.min_inclusion <= ing.max_inclusion <= 1:
            raise ValueError(f"{ing.ingredient_id}: invalid inclusion bounds")
        if not math.isfinite(float(ing.cost_per_kg)) or ing.cost_per_kg < 0:
            raise ValueError(f"{ing.ingredient_id}: invalid cost")
    if max_cost_per_kg is not None and (not math.isfinite(max_cost_per_kg) or max_cost_per_kg < 0):
        raise ValueError("max_cost_per_kg must be finite and >=0")

    n = len(ingredients)
    rows, labels, scales = [], [], []
    b = []
    def add_row(coeff, rhs, label, scale):
        rows.append(list(coeff)); b.append(float(rhs)); labels.append(label); scales.append(max(float(scale), 1e-9))

    # Nutrient constraints: each gets its own non-negative elastic slack.
    slack_labels = []
    for c in constraints:
        if c.minimum_per_kg is None and c.maximum_per_kg is None:
            raise ValueError(f"{c.nutrient_id}: at least one nutrient bound is required")
        values = [i.nutrients_per_kg[c.nutrient_id] for i in ingredients]
        if c.minimum_per_kg is not None:
            slack_labels.append({"kind": "NUTRIENT_MINIMUM", "id": c.nutrient_id,
                                 "suggestion": "Reduce the minimum only after nutritionist review."})
            add_row([-v for v in values], -c.minimum_per_kg,
                    f"NUTRIENT_MINIMUM:{c.nutrient_id}", max(abs(c.minimum_per_kg), 1.0))
        if c.maximum_per_kg is not None:
            slack_labels.append({"kind": "NUTRIENT_MAXIMUM", "id": c.nutrient_id,
                                 "suggestion": "Increase the maximum only after safety/specification review."})
            add_row(values, c.maximum_per_kg,
                    f"NUTRIENT_MAXIMUM:{c.nutrient_id}", max(abs(c.maximum_per_kg), 1.0))

    for r in ratio_constraints:
        if (
            not r.numerator_nutrient_id or not r.denominator_nutrient_id
            or r.numerator_nutrient_id == r.denominator_nutrient_id
            or isinstance(r.minimum_ratio, bool) or not isinstance(r.minimum_ratio, (int, float))
            or not math.isfinite(r.minimum_ratio) or r.minimum_ratio < 0
            or isinstance(r.ratio_scale, bool) or not isinstance(r.ratio_scale, (int, float))
            or not math.isfinite(r.ratio_scale) or r.ratio_scale <= 0
            or isinstance(r.denominator_minimum, bool) or not isinstance(r.denominator_minimum, (int, float))
            or not math.isfinite(r.denominator_minimum) or r.denominator_minimum <= 0
            or (r.maximum_ratio is not None and (
                isinstance(r.maximum_ratio, bool) or not isinstance(r.maximum_ratio, (int, float))
                or not math.isfinite(r.maximum_ratio) or r.maximum_ratio < r.minimum_ratio
            ))
        ):
            raise ValueError("invalid ratio bounds, scale or denominator minimum")
        if any(
            r.numerator_nutrient_id not in i.nutrients_per_kg
            or r.denominator_nutrient_id not in i.nutrients_per_kg
            for i in ingredients
        ):
            raise ValueError(f"ratio {r.numerator_nutrient_id}/{r.denominator_nutrient_id}: nutrient values are missing")
        num = [float(i.nutrients_per_kg[r.numerator_nutrient_id]) for i in ingredients]
        den = [float(i.nutrients_per_kg[r.denominator_nutrient_id]) for i in ingredients]
        ratio_id = f"{r.numerator_nutrient_id}/{r.denominator_nutrient_id}"
        minimum_linear = float(r.minimum_ratio) / float(r.ratio_scale)
        minimum_coeff = [-x + minimum_linear * y for x, y in zip(num, den)]
        slack_labels.append({"kind": "RATIO_MINIMUM", "id": ratio_id,
                             "suggestion": "Review the ratio target and denominator floor; do not remove automatically."})
        add_row(minimum_coeff, 0.0,
                f"RATIO_MINIMUM:{ratio_id}",
                max(max((abs(x) for x in minimum_coeff), default=0.0), 1e-9))
        if r.maximum_ratio is not None:
            maximum_linear = float(r.maximum_ratio) / float(r.ratio_scale)
            maximum_coeff = [x - maximum_linear * y for x, y in zip(num, den)]
            slack_labels.append({"kind": "RATIO_MAXIMUM", "id": ratio_id,
                                 "suggestion": "Review the maximum ratio target; do not widen it automatically."})
            add_row(maximum_coeff, 0.0,
                    f"RATIO_MAXIMUM:{ratio_id}",
                    max(max((abs(x) for x in maximum_coeff), default=0.0), 1e-9))
        denominator_coeff = [-x for x in den]
        slack_labels.append({"kind": "RATIO_DENOMINATOR_MINIMUM", "id": r.denominator_nutrient_id,
                             "suggestion": "Review the denominator minimum and nutrient system."})
        add_row(denominator_coeff, -float(r.denominator_minimum),
                f"RATIO_DENOMINATOR_MINIMUM:{r.denominator_nutrient_id}",
                max(max((abs(x) for x in denominator_coeff), default=0.0), float(r.denominator_minimum), 1e-9))

    if max_cost_per_kg is not None:
        slack_labels.append({"kind": "COST_CAP", "id": "COST_CAP",
                             "suggestion": "Review budget or price snapshot; do not impute zero prices."})
        add_row([float(i.cost_per_kg) for i in ingredients], max_cost_per_kg,
                "COST_CAP", max(abs(max_cost_per_kg), 1.0))

    # Ingredient bounds are also elastic in the diagnostic LP, but never changed in the source model.
    for ing in ingredients:
        if ing.min_inclusion > 0:
            slack_labels.append({"kind": "INGREDIENT_MINIMUM", "id": ing.ingredient_id,
                                 "suggestion": "Review whether this ingredient must be forced into the formula."})
            coeff = [0.0] * n; coeff[ids.index(ing.ingredient_id)] = -1.0
            add_row(coeff, -ing.min_inclusion, f"INGREDIENT_MINIMUM:{ing.ingredient_id}", max(ing.min_inclusion, 0.01))
        if ing.max_inclusion < 1:
            slack_labels.append({"kind": "INGREDIENT_MAXIMUM", "id": ing.ingredient_id,
                                 "suggestion": "Review supplier availability and inclusion cap; do not remove safety limits blindly."})
            coeff = [0.0] * n; coeff[ids.index(ing.ingredient_id)] = 1.0
            add_row(coeff, ing.max_inclusion, f"INGREDIENT_MAXIMUM:{ing.ingredient_id}", max(ing.max_inclusion, 0.01))

    m = len(rows)
    A_ub = []
    for idx, row in enumerate(rows):
        full = row + [0.0] * m
        full[n + idx] = -1.0
        A_ub.append(full)
    A_eq = [[1.0] * n + [0.0] * m]
    b_eq = [1.0]
    # Normalize slacks to relative target scale to avoid kcal/g numerical domination.
    c_obj = [0.0] * n + [1.0 / scales[j] for j in range(m)]
    bounds = [(0.0, 1.0)] * n + [(0.0, None)] * m
    try:
        from scipy.optimize import linprog
    except Exception as exc:
        raise RuntimeError("scipy is required for infeasibility diagnosis") from exc
    result = linprog(c_obj, A_ub=A_ub, b_ub=b, A_eq=A_eq, b_eq=b_eq,
                     bounds=bounds, method="highs")
    if not result.success:
        return {"status": "DIAGNOSIS_SOLVER_FAILED", "message": result.message,
                "production_eligible": False, "automatic_relaxation": False}
    proposed = []
    for j, (label, slack, scale, meta) in enumerate(zip(labels, result.x[n:], scales, slack_labels)):
        if slack > tolerance:
            proposed.append({
                **meta, "constraint_row": label,
                "estimated_absolute_relaxation": float(slack),
                "relative_relaxation": float(slack / scale),
                "review_required": True,
            })
    return {
        "status": "CONFLICTS_IDENTIFIED" if proposed else "NO_NUMERIC_CONFLICT_FOUND",
        "diagnostic_formula": {ids[i]: float(result.x[i]) for i in range(n)},
        "normalized_total_violation": float(result.fun),
        "candidate_relaxations": proposed,
        "source_constraints_modified": False,
        "automatic_relaxation": False,
        "production_eligible": False,
        "interpretation": "Elastic-LP diagnosis returns one minimum weighted-relaxation explanation. Multiple alternative conflict sets may exist; all proposed changes require human review and a versioned override event.",
    }


def solve_least_cost_with_diagnostics(
    ingredients: Sequence[Ingredient],
    constraints: Sequence[NutrientConstraint],
    *,
    ratio_constraints: Sequence[RatioConstraint] = (),
    max_cost_per_kg: float | None = None,
    run_mode: str = "SCENARIO",
    **solver_kwargs,
) -> dict:
    """Solve normally; if infeasible, attach a diagnostic elastic-LP explanation."""
    from .formulation import FormulationError, solve_least_cost
    try:
        result = solve_least_cost(
            ingredients, constraints, ratio_constraints=ratio_constraints,
            max_cost_per_kg=max_cost_per_kg, run_mode=run_mode, **solver_kwargs,
        )
        if result.status in {"OPTIMAL", "OPTIMAL_SCENARIO"}:
            return {"status": "SOLVED", "solver_result": result,
                    "diagnostics": None, "production_eligible": False}
        diagnostic = diagnose_infeasibility(
            ingredients, constraints, ratio_constraints=ratio_constraints,
            max_cost_per_kg=max_cost_per_kg,
        )
        return {"status": "INFEASIBLE_WITH_DIAGNOSIS", "solver_error": result.message,
                "solver_result": result, "diagnostics": diagnostic,
                "automatic_relaxation": False, "production_eligible": False}
    except FormulationError as exc:
        diagnostic = diagnose_infeasibility(
            ingredients, constraints, ratio_constraints=ratio_constraints,
            max_cost_per_kg=max_cost_per_kg,
        )
        return {"status": "INFEASIBLE_WITH_DIAGNOSIS", "solver_error": str(exc),
                "diagnostics": diagnostic, "automatic_relaxation": False,
                "production_eligible": False}
