"""User-supplied quadratic biological response surface for scenario optimization.

This is an auditable response-surface extension inspired by UFFDA's historical BQP
concept; it is NOT a reproduction of the original BQP model. No biological coefficients
are bundled. Every coefficient, domain and population scope must be supplied with
provenance. Multi-start SLSQP finds local candidates; global optimality is not guaranteed.
"""
from __future__ import annotations

from dataclasses import dataclass
from random import Random
from typing import Mapping, Sequence
import math

from .formulation import (
    Ingredient, NutrientConstraint, NutrientMeta, RatioConstraint, solve_least_cost,
)
from .validator import validate_formula


@dataclass(frozen=True)
class QuadraticResponseModel:
    model_id: str
    response_name: str
    output_unit: str
    intercept: float
    linear_coefficients: Mapping[str, float]
    quadratic_coefficients: Mapping[str, float]
    source_nutrient_metadata: Mapping[str, NutrientMeta]
    intake_metadata: Mapping[str, NutrientMeta]
    valid_intake_ranges: Mapping[str, tuple[float, float]]
    source_id: str
    source_version: str
    source_locator: str
    method_id: str
    population_scope: str
    model_status: str = "RESEARCH_ONLY"

    def validate(self) -> None:
        required_text = (
            self.model_id, self.response_name, self.output_unit, self.source_id,
            self.source_version, self.source_locator, self.method_id, self.population_scope,
        )
        if not all(isinstance(x, str) and x.strip() for x in required_text):
            raise ValueError("quadratic response model identity, units, scope and provenance are required")
        if self.model_status not in {"RESEARCH_ONLY", "LOCALLY_CALIBRATED", "LOCALLY_VALIDATED"}:
            raise ValueError("model_status must be RESEARCH_ONLY, LOCALLY_CALIBRATED or LOCALLY_VALIDATED")
        if isinstance(self.intercept, bool) or not isinstance(self.intercept, (int, float)) or not math.isfinite(self.intercept):
            raise ValueError("response intercept must be finite")
        variables = set(self.linear_coefficients)
        if not variables or set(self.source_nutrient_metadata) != variables or set(self.intake_metadata) != variables or set(self.valid_intake_ranges) != variables:
            raise ValueError("linear coefficients, source metadata, intake metadata and valid ranges must have identical non-empty keys")
        for nutrient_id, coefficient in self.linear_coefficients.items():
            if not isinstance(nutrient_id, str) or not nutrient_id:
                raise ValueError("response variable IDs must be non-empty strings")
            if isinstance(coefficient, bool) or not isinstance(coefficient, (int, float)) or not math.isfinite(coefficient):
                raise ValueError(f"{nutrient_id}: linear coefficient must be finite")
            if not isinstance(self.source_nutrient_metadata[nutrient_id], NutrientMeta):
                raise ValueError(f"{nutrient_id}: source nutrient metadata must be NutrientMeta")
            if not isinstance(self.intake_metadata[nutrient_id], NutrientMeta):
                raise ValueError(f"{nutrient_id}: intake metadata must be NutrientMeta")
            source_meta = self.source_nutrient_metadata[nutrient_id]
            intake_meta = self.intake_metadata[nutrient_id]
            source_meta.validate()
            intake_meta.validate()
            if source_meta.system_id != intake_meta.system_id:
                raise ValueError(f"{nutrient_id}: source and intake nutrient systems must match")
            if intake_meta.basis != "daily-intake":
                raise ValueError(f"{nutrient_id}: intake metadata basis must be daily-intake")
            bounds = self.valid_intake_ranges[nutrient_id]
            if not isinstance(bounds, (tuple, list)) or len(bounds) != 2:
                raise ValueError(f"{nutrient_id}: valid intake range must be (min,max)")
            lo, hi = bounds
            if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in bounds) or lo < 0 or hi <= lo:
                raise ValueError(f"{nutrient_id}: valid intake range must satisfy 0<=min<max")
        for key, coefficient in self.quadratic_coefficients.items():
            if not isinstance(key, str) or key.count("|") != 1:
                raise ValueError("quadratic coefficient keys must be canonical 'NUTRIENT_A|NUTRIENT_B' pairs")
            left, right = key.split("|")
            if left not in variables or right not in variables or left > right:
                raise ValueError(f"{key}: quadratic pair must use known variables in lexical canonical order")
            if isinstance(coefficient, bool) or not isinstance(coefficient, (int, float)) or not math.isfinite(coefficient):
                raise ValueError(f"{key}: quadratic coefficient must be finite")


def evaluate_quadratic_response(
    model: QuadraticResponseModel,
    nutrient_intake_per_bird_day: Mapping[str, float],
    intake_metadata: Mapping[str, NutrientMeta],
) -> dict:
    model.validate()
    variables = set(model.linear_coefficients)
    if not isinstance(nutrient_intake_per_bird_day, Mapping) or set(nutrient_intake_per_bird_day) != variables:
        raise ValueError("nutrient intake values must cover the exact response-model variables")
    if not isinstance(intake_metadata, Mapping) or set(intake_metadata) != variables:
        raise ValueError("intake metadata must cover the exact response-model variables")
    values = {}
    out_of_domain = []
    contributions = {}
    response = float(model.intercept)
    for nutrient_id in sorted(variables):
        actual_meta = intake_metadata[nutrient_id]
        if not isinstance(actual_meta, NutrientMeta) or actual_meta != model.intake_metadata[nutrient_id]:
            raise ValueError(f"{nutrient_id}: response intake unit/basis/system mismatch")
        value = nutrient_intake_per_bird_day[nutrient_id]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise ValueError(f"{nutrient_id}: intake must be finite and >=0")
        value = float(value)
        values[nutrient_id] = value
        lo, hi = model.valid_intake_ranges[nutrient_id]
        if value < lo or value > hi:
            out_of_domain.append(nutrient_id)
        contribution = float(model.linear_coefficients[nutrient_id]) * value
        contributions[f"LINEAR::{nutrient_id}"] = contribution
        response += contribution
    for key, coefficient in model.quadratic_coefficients.items():
        left, right = key.split("|")
        contribution = float(coefficient) * values[left] * values[right]
        contributions[f"QUADRATIC::{key}"] = contribution
        response += contribution
    return {
        "status": "OUT_OF_DOMAIN" if out_of_domain else "RESPONSE_EVALUATED",
        "model_id": model.model_id,
        "response_name": model.response_name,
        "predicted_response": response,
        "output_unit": model.output_unit,
        "nutrient_intake_per_bird_day": values,
        "contributions": contributions,
        "out_of_domain_variables": out_of_domain,
        "model_provenance": {
            "source_id": model.source_id, "source_version": model.source_version,
            "source_locator": model.source_locator, "method_id": model.method_id,
            "population_scope": model.population_scope, "model_status": model.model_status,
        },
        "warnings": ["User-supplied quadratic response model; no biological coefficients are bundled.",
                     "Prediction is valid only within the model's declared population scope and input domain."],
        "production_eligible": False,
    }


def optimize_quadratic_response_scenario(
    ingredients: Sequence[Ingredient],
    constraints: Sequence[NutrientConstraint],
    model: QuadraticResponseModel,
    *,
    feed_intake_kg_bird_day: float,
    max_feed_budget_per_bird_day: float,
    ratio_constraints: Sequence[RatioConstraint] = (),
    multistarts: int = 8,
    seed: int = 2026,
    max_iterations: int = 500,
) -> dict:
    """Maximize a user-supplied quadratic response subject to feed formulation constraints.

    All results are SCENARIO-only. The response surface is evaluated on nutrient intake
    per bird per day = diet concentration per kg * fixed user-supplied feed intake.
    """
    model.validate()
    if not ingredients or not constraints:
        raise ValueError("ingredients and nutrient constraints are required")
    if isinstance(feed_intake_kg_bird_day, bool) or not isinstance(feed_intake_kg_bird_day, (int, float)) or not math.isfinite(feed_intake_kg_bird_day) or feed_intake_kg_bird_day <= 0:
        raise ValueError("feed_intake_kg_bird_day must be finite and >0")
    if isinstance(max_feed_budget_per_bird_day, bool) or not isinstance(max_feed_budget_per_bird_day, (int, float)) or not math.isfinite(max_feed_budget_per_bird_day) or max_feed_budget_per_bird_day <= 0:
        raise ValueError("max_feed_budget_per_bird_day must be finite and >0")
    if isinstance(multistarts, bool) or not isinstance(multistarts, int) or not 1 <= multistarts <= 50:
        raise ValueError("multistarts must be an integer in [1,50]")
    if isinstance(max_iterations, bool) or not isinstance(max_iterations, int) or not 10 <= max_iterations <= 5000:
        raise ValueError("max_iterations must be an integer in [10,5000]")

    ids = [i.ingredient_id for i in ingredients]
    if len(ids) != len(set(ids)):
        raise ValueError("ingredient IDs must be unique")
    variables = set(model.linear_coefficients)
    for ing in ingredients:
        for nutrient_id in variables:
            if nutrient_id not in ing.nutrients_per_kg or nutrient_id not in (ing.nutrient_metadata or {}):
                raise ValueError(f"{ing.ingredient_id}: response nutrient {nutrient_id} is missing")
            if ing.nutrient_metadata[nutrient_id] != model.source_nutrient_metadata[nutrient_id]:
                raise ValueError(f"{ing.ingredient_id}/{nutrient_id}: source unit/basis/system differs from response model")
    currencies = {i.cost_currency for i in ingredients}
    if len(currencies) != 1:
        raise ValueError("all ingredient costs must use one currency")

    budget_cap_per_kg = float(max_feed_budget_per_bird_day) / float(feed_intake_kg_bird_day)
    baseline = solve_least_cost(
        list(ingredients), list(constraints), ratio_constraints=list(ratio_constraints),
        run_mode="SCENARIO", max_cost_per_kg=budget_cap_per_kg,
        objective_name="QUADRATIC_RESPONSE_FEASIBLE_START",
    )
    if baseline.status not in {"OPTIMAL", "OPTIMAL_SCENARIO"}:
        return {
            "status": "NO_FEASIBLE_START_UNDER_FEED_BUDGET",
            "baseline_status": baseline.status,
            "feed_budget_per_bird_day": float(max_feed_budget_per_bird_day),
            "budget_cap_per_kg": budget_cap_per_kg,
            "production_eligible": False,
        }

    try:
        from scipy.optimize import minimize
    except Exception as exc:
        raise RuntimeError("scipy is required for quadratic response optimization") from exc

    ingredient_index = {ingredient_id: idx for idx, ingredient_id in enumerate(ids)}
    matrix = {
        nutrient_id: [float(i.nutrients_per_kg[nutrient_id]) for i in ingredients]
        for nutrient_id in variables
    }
    costs = [float(i.cost_per_kg) for i in ingredients]
    starts = [dict(baseline.inclusion_fraction)]
    rng = Random(seed)
    for _ in range(multistarts - 1):
        objective_coefficients = {ingredient_id: rng.random() for ingredient_id in ids}
        candidate = solve_least_cost(
            list(ingredients), list(constraints), ratio_constraints=list(ratio_constraints),
            run_mode="SCENARIO", max_cost_per_kg=budget_cap_per_kg,
            objective_coefficients=objective_coefficients,
            objective_name="QUADRATIC_RESPONSE_ALTERNATE_FEASIBLE_START",
        )
        if candidate.status in {"OPTIMAL", "OPTIMAL_SCENARIO"}:
            vector = dict(candidate.inclusion_fraction)
            if vector not in starts:
                starts.append(vector)

    def intake_values(x):
        return {
            nutrient_id: float(feed_intake_kg_bird_day) * sum(
                x[j] * matrix[nutrient_id][j] for j in range(len(ingredients))
            )
            for nutrient_id in variables
        }

    def response(x):
        return evaluate_quadratic_response(model, intake_values(x), model.intake_metadata)["predicted_response"]

    scipy_constraints = [{"type": "eq", "fun": lambda x: sum(x) - 1.0}]
    for constraint in constraints:
        vals = matrix.get(constraint.nutrient_id)
        if vals is None:
            vals = [float(i.nutrients_per_kg[constraint.nutrient_id]) for i in ingredients]
        if constraint.minimum_per_kg is not None:
            scipy_constraints.append({
                "type": "ineq",
                "fun": lambda x, vals=vals, bound=constraint.minimum_per_kg:
                    sum(x[j] * vals[j] for j in range(len(ingredients))) - bound,
            })
        if constraint.maximum_per_kg is not None:
            scipy_constraints.append({
                "type": "ineq",
                "fun": lambda x, vals=vals, bound=constraint.maximum_per_kg:
                    bound - sum(x[j] * vals[j] for j in range(len(ingredients))),
            })
    for ratio in ratio_constraints:
        num = [float(i.nutrients_per_kg[ratio.numerator_nutrient_id]) for i in ingredients]
        den = [float(i.nutrients_per_kg[ratio.denominator_nutrient_id]) for i in ingredients]
        scipy_constraints.append({
            "type": "ineq",
            "fun": lambda x, num=num, den=den, r=ratio.minimum_ratio:
                sum(x[j] * num[j] for j in range(len(ingredients))) -
                r * sum(x[j] * den[j] for j in range(len(ingredients))),
        })
        scipy_constraints.append({
            "type": "ineq",
            "fun": lambda x, den=den, floor=ratio.denominator_minimum:
                sum(x[j] * den[j] for j in range(len(ingredients))) - floor,
        })
    scipy_constraints.append({
        "type": "ineq",
        "fun": lambda x: float(max_feed_budget_per_bird_day) -
            float(feed_intake_kg_bird_day) * sum(x[j] * costs[j] for j in range(len(ingredients))),
    })
    for nutrient_id, (lo, hi) in model.valid_intake_ranges.items():
        vals = matrix[nutrient_id]
        scipy_constraints.append({
            "type": "ineq",
            "fun": lambda x, vals=vals, lo=lo:
                float(feed_intake_kg_bird_day) * sum(x[j] * vals[j] for j in range(len(ingredients))) - lo,
        })
        scipy_constraints.append({
            "type": "ineq",
            "fun": lambda x, vals=vals, hi=hi:
                hi - float(feed_intake_kg_bird_day) * sum(x[j] * vals[j] for j in range(len(ingredients))),
        })

    bounds = [(float(i.min_inclusion), float(i.max_inclusion)) for i in ingredients]
    attempts = []
    feasible = []
    for start_index, start_map in enumerate(starts):
        x0 = [float(start_map[i]) for i in ids]
        result = minimize(
            lambda x: -response(x), x0, method="SLSQP", bounds=bounds,
            constraints=scipy_constraints,
            options={"maxiter": max_iterations, "ftol": 1e-9, "disp": False},
        )
        row = {
            "start_index": start_index,
            "solver_success": bool(result.success),
            "solver_message": str(result.message),
            "iterations": int(getattr(result, "nit", 0)),
        }
        if result.success and all(math.isfinite(float(x)) for x in result.x):
            inclusion = {ingredient_id: float(result.x[j]) for j, ingredient_id in enumerate(ids)}
            nutrient_totals = {
                c.nutrient_id: sum(inclusion[i.ingredient_id] * i.nutrients_per_kg[c.nutrient_id] for i in ingredients)
                for c in constraints
            }
            metadata = {i.ingredient_id: dict(i.nutrient_metadata or {}) for i in ingredients}
            constraint_map = {
                c.nutrient_id: (c.minimum_per_kg, c.maximum_per_kg) for c in constraints
            }
            independent = validate_formula(
                inclusion,
                {i.ingredient_id: dict(i.nutrients_per_kg) for i in ingredients},
                constraint_map,
                inclusion_bounds={i.ingredient_id: (i.min_inclusion, i.max_inclusion) for i in ingredients},
                ratio_constraints=tuple((r.numerator_nutrient_id, r.denominator_nutrient_id,
                                         r.minimum_ratio, r.denominator_minimum) for r in ratio_constraints),
                nutrient_metadata=metadata,
                constraint_metadata={c.nutrient_id: c for c in constraints},
                require_metadata=True,
            )
            cost_per_kg = sum(inclusion[i.ingredient_id] * i.cost_per_kg for i in ingredients)
            feed_cost_per_bird = cost_per_kg * float(feed_intake_kg_bird_day)
            response_eval = evaluate_quadratic_response(model, intake_values(result.x), model.intake_metadata)
            row.update({
                "inclusion_fraction": inclusion,
                "cost_per_kg": cost_per_kg,
                "feed_cost_per_bird_day": feed_cost_per_bird,
                "predicted_response": response_eval["predicted_response"],
                "response_input": response_eval["nutrient_intake_per_bird_day"],
                "independent_validation_passed": independent.passed,
                "independent_validation_errors": list(independent.errors),
            })
            if independent.passed and feed_cost_per_bird <= float(max_feed_budget_per_bird_day) + 1e-7 and response_eval["status"] == "RESPONSE_EVALUATED":
                feasible.append(row)
        attempts.append(row)

    best = max(feasible, key=lambda x: x["predicted_response"]) if feasible else None
    return {
        "status": "QUADRATIC_RESPONSE_LOCAL_CANDIDATE_FOUND" if best else "NO_FEASIBLE_QUADRATIC_RESPONSE_CANDIDATE",
        "model_id": model.model_id,
        "response_name": model.response_name,
        "best_candidate": best,
        "attempts": attempts,
        "starts_generated": len(starts),
        "starts_feasible": len(feasible),
        "feed_intake_kg_bird_day": float(feed_intake_kg_bird_day),
        "max_feed_budget_per_bird_day": float(max_feed_budget_per_bird_day),
        "currency": next(iter(currencies)),
        "budget_cap_per_kg": budget_cap_per_kg,
        "optimization_method": "MULTI_START_SLSQP_LOCAL_NONLINEAR_OPTIMIZATION",
        "global_optimum_guaranteed": False,
        "model_provenance": {
            "source_id": model.source_id, "source_version": model.source_version,
            "source_locator": model.source_locator, "method_id": model.method_id,
            "population_scope": model.population_scope, "model_status": model.model_status,
        },
        "warnings": [
            "This is a user-coefficient quadratic response scenario, not a byte-for-byte recreation of UFFDA BQP.",
            "No default biological coefficients are bundled; user must supply validated response coefficients and a valid domain.",
            "Multi-start SLSQP returns local candidates; it does not prove a global optimum.",
            "Fixed feed intake is an explicit assumption; realized FI, FCR and farm performance are not predicted.",
            "All results remain SCENARIO and production_eligible=false.",
        ],
        "production_eligible": False,
    }
