"""Deterministic interval-robust least-cost formulation (no probability claims)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Mapping, Sequence
import math

from .formulation import Ingredient, NutrientConstraint, RatioConstraint


@dataclass(frozen=True)
class NutrientInterval:
    ingredient_id: str
    nutrient_id: str
    lower_per_kg: float
    upper_per_kg: float
    unit: str
    basis: str
    system_id: str
    scope_type: str = "INGREDIENT"
    interval_semantics: str = "HARD_BOUNDS"
    method: str = ""
    replicate_n: int = 1
    sample_date: date | None = None
    source_id: str = ""
    source_locator: str = ""
    status: str = "SCENARIO"
    approved_by: str | None = None
    approved_date: date | None = None
    variant_id: str | None = None
    lot_id: str | None = None

    def validate(self) -> None:
        if not self.ingredient_id or not self.nutrient_id:
            raise ValueError("interval ingredient_id and nutrient_id are required")
        for name, value in (("lower_per_kg", self.lower_per_kg), ("upper_per_kg", self.upper_per_kg)):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
                raise ValueError(f"{name} must be finite and >=0")
        if self.lower_per_kg > self.upper_per_kg:
            raise ValueError("interval lower bound cannot exceed upper bound")
        if not all(isinstance(x, str) and x.strip() for x in (self.unit, self.basis, self.system_id, self.method, self.source_id, self.source_locator)):
            raise ValueError("interval unit, basis, system, method and source provenance are required")
        if self.scope_type not in {"INGREDIENT", "VARIANT", "LOT"}:
            raise ValueError("unsupported interval scope_type")
        if self.interval_semantics not in {"HARD_BOUNDS", "MIN_MAX_OBSERVED"}:
            raise ValueError("deterministic robust LP accepts only HARD_BOUNDS or MIN_MAX_OBSERVED semantics")
        if isinstance(self.replicate_n, bool) or not isinstance(self.replicate_n, int) or self.replicate_n < 1:
            raise ValueError("replicate_n must be a positive integer")
        if self.sample_date is not None and type(self.sample_date) is not date:
            raise ValueError("sample_date must be a date, not datetime")
        if self.status not in {"SCENARIO", "PENDING_REVIEW", "APPROVED", "REJECTED"}:
            raise ValueError("unsupported interval status")
        if self.status == "APPROVED" and (not self.approved_by or type(self.approved_date) is not date):
            raise ValueError("approved intervals require reviewer and approval date")


def solve_interval_robust(
    ingredients: Sequence[Ingredient],
    constraints: Sequence[NutrientConstraint],
    intervals: Mapping[tuple[str, str], NutrientInterval],
    *,
    ratio_constraints: Sequence[RatioConstraint] = (),
    run_mode: str = "SCENARIO",
    as_of_date: date | None = None,
    max_sample_age_days: int | None = None,
    max_cost_per_kg: float | None = None,
) -> dict:
    """Solve against adverse nutrient bounds: lower for minima, upper for maxima.

    For ratio lower bounds, numerator uses its lower interval and denominator its upper
    interval. This is a deterministic box-uncertainty model, not a stochastic model.
    """
    if run_mode not in {"SCENARIO", "OPERATIONAL"}:
        raise ValueError("run_mode must be SCENARIO or OPERATIONAL")
    if isinstance(ingredients, (str, bytes)) or isinstance(constraints, (str, bytes)):
        raise ValueError("ingredients and constraints must be sequences")
    if not isinstance(intervals, Mapping):
        raise ValueError("intervals must be a mapping keyed by (ingredient_id, nutrient_id)")
    if not ingredients or not constraints:
        raise ValueError("ingredients and nutrient constraints are required")
    as_of_date = as_of_date or date.today()
    if type(as_of_date) is not date:
        raise ValueError("as_of_date must be a date, not datetime")
    if max_sample_age_days is not None and (isinstance(max_sample_age_days, bool) or not isinstance(max_sample_age_days, int) or max_sample_age_days < 0):
        raise ValueError("max_sample_age_days must be a non-negative integer")
    if run_mode == "OPERATIONAL" and max_sample_age_days is None:
        raise ValueError("OPERATIONAL robust formulation requires explicit max_sample_age_days")
    ids = [i.ingredient_id for i in ingredients]
    if len(ids) != len(set(ids)):
        raise ValueError("ingredient IDs must be unique")
    if len({c.nutrient_id for c in constraints}) != len(constraints):
        raise ValueError("at most one constraint per nutrient_id is allowed")
    if len({(k[0], k[1]) for k in intervals}) != len(intervals):
        raise ValueError("duplicate interval keys")
    if max_cost_per_kg is not None and (isinstance(max_cost_per_kg, bool) or not isinstance(max_cost_per_kg, (int, float)) or not math.isfinite(max_cost_per_kg) or max_cost_per_kg < 0):
        raise ValueError("max_cost_per_kg must be finite and >=0")

    currencies = {i.cost_currency for i in ingredients}
    if len(currencies) != 1 or any(not isinstance(value, str) or not value.strip() for value in currencies):
        raise ValueError("all ingredient costs must use one explicit non-empty currency")
    for ing in ingredients:
        if isinstance(ing.cost_per_kg, bool) or not isinstance(ing.cost_per_kg, (int, float)) or not math.isfinite(ing.cost_per_kg) or ing.cost_per_kg <= 0:
            raise ValueError(f"{ing.ingredient_id}: cost must be finite and strictly positive")
        bounds = (ing.min_inclusion, ing.max_inclusion)
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in bounds) or not 0 <= ing.min_inclusion <= ing.max_inclusion <= 1:
            raise ValueError(f"{ing.ingredient_id}: invalid inclusion bounds")

    needed = {(ing.ingredient_id, c.nutrient_id) for ing in ingredients for c in constraints}
    needed |= {(ing.ingredient_id, n) for ing in ingredients for r in ratio_constraints
               for n in (r.numerator_nutrient_id, r.denominator_nutrient_id)}
    missing = needed - set(intervals)
    if missing:
        raise ValueError(f"missing nutrient intervals: {sorted(missing)}")
    selected = {}
    warnings = []
    for key in needed:
        interval = intervals[key]
        if not isinstance(interval, NutrientInterval) or (interval.ingredient_id, interval.nutrient_id) != key:
            raise ValueError(f"invalid interval record identity for {key}")
        interval.validate()
        ing = next(i for i in ingredients if i.ingredient_id == key[0])
        if run_mode == "OPERATIONAL":
            if ing.matrix_status != "APPROVED_LOT_ASSAY" or ing.evidence_class != "APPROVED_SAME_LOT_ASSAY" or ing.source_id != "LAB_COA":
                raise ValueError(f"{key}: OPERATIONAL robust formulation requires an approved same-lot ingredient matrix")
            if interval.interval_semantics != "HARD_BOUNDS":
                raise ValueError(f"{key}: OPERATIONAL robust formulation requires validated HARD_BOUNDS intervals")
            if interval.status != "APPROVED" or interval.source_id != "LAB_COA":
                raise ValueError(f"{key}: OPERATIONAL interval requires approved same-lot lab COA")
            if interval.scope_type != "LOT" or not ing.lot_id or interval.lot_id != ing.lot_id:
                raise ValueError(f"{key}: OPERATIONAL interval must match exact ingredient lot")
            if not ing.variant_id or interval.variant_id != ing.variant_id:
                raise ValueError(f"{key}: OPERATIONAL interval must match exact ingredient variant")
            if interval.replicate_n < 2 or interval.sample_date is None:
                raise ValueError(f"{key}: OPERATIONAL interval requires sample date and at least two replicates")
            if (as_of_date - interval.sample_date).days > max_sample_age_days:
                raise ValueError(f"{key}: interval exceeds max_sample_age_days")
            if interval.approved_date > as_of_date:
                raise ValueError(f"{key}: interval approval date is after as_of_date")
            if interval.sample_date > as_of_date:
                raise ValueError(f"{key}: sample date is after as_of_date")
        elif interval.status != "APPROVED":
            warnings.append(f"{key[0]}/{key[1]}:INTERVAL_NOT_APPROVED_SCENARIO_ONLY")
        if interval.interval_semantics == "MIN_MAX_OBSERVED":
            warnings.append(f"{key[0]}/{key[1]}:OBSERVED_RANGE_IS_NOT_A_HARD_GUARANTEE")
        selected[key] = interval

    for c in constraints:
        if not isinstance(c, NutrientConstraint):
            raise ValueError("constraints must contain NutrientConstraint records")
        if not c.unit or not c.basis or not c.system_id:
            raise ValueError(f"{c.nutrient_id}: unit, basis and system_id are required")
        if c.minimum_per_kg is None and c.maximum_per_kg is None:
            raise ValueError(f"{c.nutrient_id}: at least one nutrient bound is required")
        if c.minimum_per_kg is not None and (isinstance(c.minimum_per_kg, bool) or not isinstance(c.minimum_per_kg, (int, float)) or not math.isfinite(c.minimum_per_kg) or c.minimum_per_kg < 0):
            raise ValueError(f"{c.nutrient_id}: minimum must be finite and >=0")
        if c.maximum_per_kg is not None and (isinstance(c.maximum_per_kg, bool) or not isinstance(c.maximum_per_kg, (int, float)) or not math.isfinite(c.maximum_per_kg) or c.maximum_per_kg < 0):
            raise ValueError(f"{c.nutrient_id}: maximum must be finite and >=0")
        if c.minimum_per_kg is not None and c.maximum_per_kg is not None and c.minimum_per_kg > c.maximum_per_kg:
            raise ValueError(f"{c.nutrient_id}: minimum exceeds maximum")
        for ing in ingredients:
            iv = selected[(ing.ingredient_id, c.nutrient_id)]
            if (iv.unit, iv.basis, iv.system_id) != (c.unit, c.basis, c.system_id):
                raise ValueError(f"{ing.ingredient_id}/{c.nutrient_id}: interval unit/basis/system mismatch")
    ratio_ids = set()
    for r in ratio_constraints:
        if not isinstance(r, RatioConstraint) or not r.numerator_nutrient_id or not r.denominator_nutrient_id:
            raise ValueError("ratio_constraints must contain valid RatioConstraint records")
        ratio_id = (r.numerator_nutrient_id, r.denominator_nutrient_id)
        if ratio_id in ratio_ids:
            raise ValueError(f"duplicate ratio constraint: {ratio_id}")
        ratio_ids.add(ratio_id)
        if (
            isinstance(r.minimum_ratio, bool) or not isinstance(r.minimum_ratio, (int, float))
            or not math.isfinite(r.minimum_ratio) or r.minimum_ratio < 0
            or isinstance(r.denominator_minimum, bool) or not isinstance(r.denominator_minimum, (int, float))
            or not math.isfinite(r.denominator_minimum) or r.denominator_minimum <= 0
            or isinstance(r.ratio_scale, bool) or not isinstance(r.ratio_scale, (int, float))
            or not math.isfinite(r.ratio_scale) or r.ratio_scale <= 0
            or (r.maximum_ratio is not None and (
                isinstance(r.maximum_ratio, bool) or not isinstance(r.maximum_ratio, (int, float))
                or not math.isfinite(r.maximum_ratio) or r.maximum_ratio < r.minimum_ratio
            ))
        ):
            raise ValueError("ratio bounds, positive scale and denominator minimum must be finite and valid")
        explicit = (
            r.numerator_unit, r.denominator_unit, r.numerator_basis,
            r.denominator_basis, r.numerator_system_id, r.denominator_system_id,
        )
        has_explicit = any(value is not None for value in explicit)
        if has_explicit and not all(isinstance(value, str) and value.strip() for value in explicit):
            raise ValueError("ratio metadata must provide both units, both bases and both nutrient systems")
        for ing in ingredients:
            n = selected[(ing.ingredient_id, r.numerator_nutrient_id)]
            d = selected[(ing.ingredient_id, r.denominator_nutrient_id)]
            if has_explicit:
                expected_n = (r.numerator_unit, r.numerator_basis, r.numerator_system_id)
                expected_d = (r.denominator_unit, r.denominator_basis, r.denominator_system_id)
                if (n.unit, n.basis, n.system_id) != expected_n:
                    raise ValueError(f"{ing.ingredient_id}: ratio numerator interval unit/basis/system mismatch")
                if (d.unit, d.basis, d.system_id) != expected_d:
                    raise ValueError(f"{ing.ingredient_id}: ratio denominator interval unit/basis/system mismatch")
            elif (n.unit, n.basis, n.system_id) != (d.unit, d.basis, d.system_id):
                raise ValueError(f"{ing.ingredient_id}: ratio interval units differ without explicit ratio metadata")

    try:
        from scipy.optimize import linprog
    except Exception as exc:
        raise RuntimeError("scipy is required for robust LP") from exc
    A_ub, b_ub, labels = [], [], []
    A_eq, b_eq = [[1.0] * len(ingredients)], [1.0]
    for c in constraints:
        lower = [selected[(i.ingredient_id, c.nutrient_id)].lower_per_kg for i in ingredients]
        upper = [selected[(i.ingredient_id, c.nutrient_id)].upper_per_kg for i in ingredients]
        if c.minimum_per_kg is not None:
            A_ub.append([-v for v in lower]); b_ub.append(-c.minimum_per_kg)
            labels.append(f"{c.nutrient_id}:MINIMUM_USING_LOWER_BOUND")
        if c.maximum_per_kg is not None:
            A_ub.append(upper); b_ub.append(c.maximum_per_kg)
            labels.append(f"{c.nutrient_id}:MAXIMUM_USING_UPPER_BOUND")
    if max_cost_per_kg is not None:
        A_ub.append([float(i.cost_per_kg) for i in ingredients]); b_ub.append(float(max_cost_per_kg))
        labels.append("COST_CAP")
    for r in ratio_constraints:
        num_low = [selected[(i.ingredient_id, r.numerator_nutrient_id)].lower_per_kg for i in ingredients]
        num_high = [selected[(i.ingredient_id, r.numerator_nutrient_id)].upper_per_kg for i in ingredients]
        den_high = [selected[(i.ingredient_id, r.denominator_nutrient_id)].upper_per_kg for i in ingredients]
        den_low = [selected[(i.ingredient_id, r.denominator_nutrient_id)].lower_per_kg for i in ingredients]
        minimum_linear = r.minimum_ratio / r.ratio_scale
        A_ub.append([-n + minimum_linear * d for n, d in zip(num_low, den_high)])
        b_ub.append(0.0); labels.append(f"{r.numerator_nutrient_id}/{r.denominator_nutrient_id}:ROBUST_RATIO_MINIMUM")
        if r.maximum_ratio is not None:
            maximum_linear = r.maximum_ratio / r.ratio_scale
            A_ub.append([n - maximum_linear * d for n, d in zip(num_high, den_low)])
            b_ub.append(0.0); labels.append(f"{r.numerator_nutrient_id}/{r.denominator_nutrient_id}:ROBUST_RATIO_MAXIMUM")
        A_ub.append([-d for d in den_low]); b_ub.append(-r.denominator_minimum)
        labels.append(f"{r.denominator_nutrient_id}:ROBUST_DENOMINATOR_MINIMUM")

    res = linprog(
        [float(i.cost_per_kg) for i in ingredients],
        A_ub=A_ub or None, b_ub=b_ub or None,
        A_eq=A_eq, b_eq=b_eq,
        bounds=[(i.min_inclusion, i.max_inclusion) for i in ingredients],
        method="highs",
    )
    if not res.success:
        return {"status": "ROBUST_INFEASIBLE" if res.status == 2 else "ROBUST_SOLVER_ERROR",
                "message": res.message, "constraint_rows": labels,
                "production_eligible": False, "probability_statement": None}
    fractions = {i.ingredient_id: float(v) for i, v in zip(ingredients, res.x)}
    robust_supply = {}
    errors = []
    for c in constraints:
        low = sum(fractions[i.ingredient_id] * selected[(i.ingredient_id, c.nutrient_id)].lower_per_kg for i in ingredients)
        high = sum(fractions[i.ingredient_id] * selected[(i.ingredient_id, c.nutrient_id)].upper_per_kg for i in ingredients)
        robust_supply[c.nutrient_id] = {"lower_supply": low, "upper_supply": high,
                                        "minimum": c.minimum_per_kg, "maximum": c.maximum_per_kg,
                                        "unit": c.unit, "basis": c.basis, "system_id": c.system_id}
        if c.minimum_per_kg is not None and low < c.minimum_per_kg - 1e-8:
            errors.append(f"{c.nutrient_id}: robust lower supply below minimum")
        if c.maximum_per_kg is not None and high > c.maximum_per_kg + 1e-8:
            errors.append(f"{c.nutrient_id}: robust upper supply above maximum")
    robust_ratios = {}
    for r in ratio_constraints:
        num_low = sum(fractions[i.ingredient_id] * selected[(i.ingredient_id, r.numerator_nutrient_id)].lower_per_kg for i in ingredients)
        num_high = sum(fractions[i.ingredient_id] * selected[(i.ingredient_id, r.numerator_nutrient_id)].upper_per_kg for i in ingredients)
        den_high = sum(fractions[i.ingredient_id] * selected[(i.ingredient_id, r.denominator_nutrient_id)].upper_per_kg for i in ingredients)
        den_low = sum(fractions[i.ingredient_id] * selected[(i.ingredient_id, r.denominator_nutrient_id)].lower_per_kg for i in ingredients)
        worst_lower = (num_low / den_high) * r.ratio_scale if den_high > 0 else math.nan
        worst_upper = (num_high / den_low) * r.ratio_scale if den_low > 0 else math.inf
        robust_ratios[f"{r.numerator_nutrient_id}/{r.denominator_nutrient_id}"] = {
            "worst_case_ratio": worst_lower,
            "worst_case_lower_ratio": worst_lower,
            "worst_case_upper_ratio": worst_upper,
            "minimum_ratio": r.minimum_ratio,
            "maximum_ratio": r.maximum_ratio,
            "ratio_scale": r.ratio_scale,
            "worst_case_denominator_lower": den_low,
        }
        if (
            not math.isfinite(worst_lower) or worst_lower < r.minimum_ratio - 1e-8
            or (r.maximum_ratio is not None and (not math.isfinite(worst_upper) or worst_upper > r.maximum_ratio + 1e-8))
            or den_low < r.denominator_minimum - 1e-8
        ):
            errors.append(f"{r.numerator_nutrient_id}/{r.denominator_nutrient_id}: robust ratio failed")
    robust_cost = sum(fractions[i.ingredient_id] * float(i.cost_per_kg) for i in ingredients)
    if max_cost_per_kg is not None and robust_cost > max_cost_per_kg + 1e-8:
        errors.append("cost: robust formulation exceeds max_cost_per_kg")
    return {
        "status": "ROBUST_VALIDATED" if not errors and run_mode == "OPERATIONAL" else (
            "ROBUST_SCENARIO_VALIDATED" if not errors else "ROBUST_VALIDATION_FAILED"),
        "inclusion_fraction": fractions,
        "inclusion_percent": {k: v * 100 for k, v in fractions.items()},
        "cost_per_kg": robust_cost,
        "cost_currency": next(iter(currencies)),
        "robust_nutrient_supply": robust_supply,
        "robust_ratio_values": robust_ratios,
        "validation_errors": errors,
        "interval_provenance": {
            f"{k[0]}::{k[1]}": {"source_id": v.source_id, "source_locator": v.source_locator,
                                  "method": v.method, "semantics": v.interval_semantics,
                                  "scope_type": v.scope_type, "lot_id": v.lot_id,
                                  "variant_id": v.variant_id,
                                  "sample_date": None if v.sample_date is None else v.sample_date.isoformat(),
                                  "replicate_n": v.replicate_n, "approved_by": v.approved_by,
                                  "approved_date": None if v.approved_date is None else v.approved_date.isoformat()}
            for k, v in selected.items()
        },
        "warnings": sorted(set(warnings)),
        "method": "DETERMINISTIC_BOX_INTERVAL_ROBUST_LP",
        "probability_statement": None,
        "production_eligible": False,
    }
