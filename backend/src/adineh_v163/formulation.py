"""Unit- and basis-safe least-cost LP formulation.

Operational mode accepts only approved same-lot assay matrices. Scenario mode may use
explicit manual/literature matrices, but its result is always marked non-production.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping
import math


@dataclass(frozen=True)
class NutrientMeta:
    unit: str
    basis: str
    system_id: str

    def validate(self) -> None:
        if not all(isinstance(x, str) and x.strip() for x in (self.unit, self.basis, self.system_id)):
            raise ValueError("nutrient metadata requires non-empty unit, basis and system_id")


@dataclass(frozen=True)
class Ingredient:
    ingredient_id: str
    cost_per_kg: float
    nutrients_per_kg: Mapping[str, float]
    min_inclusion: float = 0.0
    max_inclusion: float = 1.0
    matrix_status: str = "UNVERIFIED"
    nutrient_metadata: Mapping[str, NutrientMeta] | None = None
    cost_currency: str | None = None
    evidence_class: str = "LOT_ASSAY"
    source_id: str | None = None
    source_version: str | None = None
    source_locator: str | None = None
    variant_id: str | None = None
    lot_id: str | None = None
    # False means the ingredient matrix is valid but no verified active price is available.
    price_available: bool = True


@dataclass(frozen=True)
class NutrientConstraint:
    nutrient_id: str
    minimum_per_kg: float | None = None
    maximum_per_kg: float | None = None
    unit: str | None = None
    basis: str | None = None
    system_id: str | None = None


@dataclass(frozen=True)
class RatioConstraint:
    numerator_nutrient_id: str
    denominator_nutrient_id: str
    minimum_ratio: float = 0.0
    denominator_minimum: float = 1e-9
    maximum_ratio: float | None = None
    ratio_scale: float = 1.0
    numerator_unit: str | None = None
    denominator_unit: str | None = None
    numerator_basis: str | None = None
    denominator_basis: str | None = None
    numerator_system_id: str | None = None
    denominator_system_id: str | None = None


@dataclass(frozen=True)
class FormulationResult:
    status: str
    inclusion_fraction: Mapping[str, float]
    objective_cost_per_kg: float | None
    message: str
    run_mode: str = "OPERATIONAL"
    cost_currency: str | None = None
    nutrient_totals: Mapping[str, float] | None = None
    ratio_values: Mapping[str, float] | None = None
    production_eligible: bool = False
    matrix_statuses: tuple[str, ...] = ()
    # The actual feed cost remains separate from the optimization objective.
    objective_value: float | None = None
    objective_name: str = "MIN_COST"
    cost_cap_per_kg: float | None = None
    sensitivity_report: Mapping | None = None


class FormulationError(ValueError):
    pass


_OPERATIONAL_MATRIX_STATUSES = {"APPROVED_LOT_ASSAY"}
_SCENARIO_MATRIX_STATUSES = {
    "APPROVED_LOT_ASSAY", "APPROVED_MANUAL_INPUT", "MANUAL_SCENARIO",
    "LITERATURE_PRIOR", "SCENARIO_ESTIMATE",
}


def _validate_constraint(c: NutrientConstraint) -> None:
    if not c.nutrient_id:
        raise FormulationError("nutrient_id is required")
    if c.minimum_per_kg is None and c.maximum_per_kg is None:
        raise FormulationError(f"{c.nutrient_id}: at least one minimum/maximum is required")
    for name, value in (("minimum", c.minimum_per_kg), ("maximum", c.maximum_per_kg)):
        if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0):
            raise FormulationError(f"{c.nutrient_id}: {name} must be finite and >=0")
    if c.minimum_per_kg is not None and c.maximum_per_kg is not None and c.minimum_per_kg > c.maximum_per_kg:
        raise FormulationError(f"{c.nutrient_id}: minimum exceeds maximum")
    if not all(isinstance(x, str) and x.strip() for x in (c.unit, c.basis, c.system_id)):
        raise FormulationError(f"{c.nutrient_id}: unit, basis and system_id are mandatory")


def solve_least_cost(
    ingredients: list[Ingredient],
    constraints: list[NutrientConstraint],
    mass_fraction: float = 1.0,
    ratio_constraints: list[RatioConstraint] | None = None,
    run_mode: str = "OPERATIONAL",
    max_cost_per_kg: float | None = None,
    objective_coefficients: Mapping[str, float] | None = None,
    objective_name: str = "MIN_COST",
    target_cost_per_kg: float | None = None,
) -> FormulationResult:
    if run_mode not in {"OPERATIONAL", "SCENARIO"}:
        raise FormulationError("run_mode must be OPERATIONAL or SCENARIO")
    if not ingredients:
        raise FormulationError("no ingredients")
    if not isinstance(objective_name, str) or not objective_name.strip():
        raise FormulationError("objective_name must be a non-empty string")
    if target_cost_per_kg is not None and (
        isinstance(target_cost_per_kg, bool) or not isinstance(target_cost_per_kg, (int, float))
        or not math.isfinite(target_cost_per_kg) or target_cost_per_kg <= 0
    ):
        raise FormulationError("target_cost_per_kg must be finite and >0")
    if target_cost_per_kg is not None and (objective_coefficients is not None or objective_name != "MIN_TARGET_PRICE_GAP"):
        raise FormulationError("target-price objective requires objective_name MIN_TARGET_PRICE_GAP and no custom ingredient coefficients")
    if max_cost_per_kg is not None and (
        isinstance(max_cost_per_kg, bool) or not isinstance(max_cost_per_kg, (int, float))
        or not math.isfinite(max_cost_per_kg) or max_cost_per_kg < 0
    ):
        raise FormulationError("max_cost_per_kg must be finite and >=0")
    if isinstance(mass_fraction, bool) or not isinstance(mass_fraction, (int, float)) or not math.isfinite(mass_fraction) or not math.isclose(mass_fraction, 1.0, abs_tol=1e-10):
        raise FormulationError("mass fraction must be 1.0 for kg/kg formulation")
    ids = [i.ingredient_id for i in ingredients]
    if any(not isinstance(x, str) or not x.strip() for x in ids) or len(set(ids)) != len(ids):
        raise FormulationError("ingredient IDs must be non-empty and unique")
    ratio_constraints = ratio_constraints or []
    if not constraints and not ratio_constraints:
        raise FormulationError("at least one nutrient or ratio constraint is required")

    currencies = set()
    if any(not isinstance(ing.price_available, bool) for ing in ingredients):
        raise FormulationError("price_available must be an explicit boolean")
    price_flags = {ing.price_available for ing in ingredients}
    if len(price_flags) != 1:
        raise FormulationError("mixed priced and unpriced ingredient pools are not allowed; either price the complete pool or formulate without prices")
    all_prices_available = price_flags == {True}
    if not all_prices_available and (objective_coefficients is None or objective_name == "MIN_COST"):
        raise FormulationError("an unpriced formulation requires an explicit non-economic objective; MIN_COST cannot run without prices")
    if target_cost_per_kg is not None and not all_prices_available:
        raise FormulationError("target-price objective requires a complete active price set for every ingredient")
    if not all_prices_available and max_cost_per_kg is not None:
        raise FormulationError("a cost cap cannot be applied when ingredient prices are unavailable")
    for ing in ingredients:
        if ing.matrix_status not in (_OPERATIONAL_MATRIX_STATUSES if run_mode == "OPERATIONAL" else _SCENARIO_MATRIX_STATUSES):
            raise FormulationError(
                f"{ing.ingredient_id}: optimizer blocks matrix status {ing.matrix_status!r} in {run_mode} mode"
            )
        if ing.matrix_status == "APPROVED_LOT_ASSAY":
            if (
                ing.evidence_class != "APPROVED_SAME_LOT_ASSAY"
                or ing.source_id not in {"LAB_COA", "APPROVED_LOT_ANALYSIS_SET"}
                or not (isinstance(ing.source_version, str) and ing.source_version.strip())
                or not (isinstance(ing.source_locator, str) and ing.source_locator.strip())
            ):
                raise FormulationError(
                    f"{ing.ingredient_id}: APPROVED_LOT_ASSAY status lacks same-lot assay provenance"
                )
        zero_cost_entry_probe = run_mode == "SCENARIO" and objective_name.startswith("ENTRY_PRICE_")
        if (
            isinstance(ing.cost_per_kg, bool) or not isinstance(ing.cost_per_kg, (int, float))
            or not math.isfinite(ing.cost_per_kg) or ing.cost_per_kg < 0
            or (all_prices_available and ing.cost_per_kg == 0 and not zero_cost_entry_probe)
        ):
            raise FormulationError(f"{ing.ingredient_id}: invalid cost_per_kg; positive price is required except for the explicit entry-price probe")
        if all_prices_available:
            if not ing.cost_currency or not isinstance(ing.cost_currency, str):
                raise FormulationError(f"{ing.ingredient_id}: cost currency is required")
            currencies.add(ing.cost_currency)
        elif ing.cost_currency is not None or float(ing.cost_per_kg) != 0:
            raise FormulationError(f"{ing.ingredient_id}: unpriced ingredients must not carry a placeholder price or currency")
        if (
            isinstance(ing.min_inclusion, bool) or isinstance(ing.max_inclusion, bool)
            or not isinstance(ing.min_inclusion, (int, float)) or not isinstance(ing.max_inclusion, (int, float)) or not math.isfinite(ing.min_inclusion) or not math.isfinite(ing.max_inclusion)
            or not 0 <= ing.min_inclusion <= ing.max_inclusion <= 1
        ):
            raise FormulationError(f"{ing.ingredient_id}: invalid inclusion bounds")
        if ing.nutrient_metadata is None:
            raise FormulationError(f"{ing.ingredient_id}: nutrient unit/basis/system metadata is required")
        for n, v in ing.nutrients_per_kg.items():
            if not isinstance(n, str) or not n.strip() or isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0:
                raise FormulationError(f"{ing.ingredient_id}: invalid nutrient value {n!r}")
        for n, meta in ing.nutrient_metadata.items():
            if not isinstance(meta, NutrientMeta):
                raise FormulationError(f"{ing.ingredient_id}: invalid metadata object for {n}")
            try:
                meta.validate()
            except ValueError as exc:
                raise FormulationError(f"{ing.ingredient_id}/{n}: {exc}") from exc
    if all_prices_available and len(currencies) != 1:
        raise FormulationError(f"all ingredient prices must use one currency; got {sorted(currencies)}")

    actual_cost_coefficients = {i.ingredient_id: float(i.cost_per_kg) for i in ingredients}
    if target_cost_per_kg is not None:
        # Minimize absolute distance from the target price; a tiny normalized
        # cost term breaks ties toward the cheaper of equally close formulas.
        scale = max(float(target_cost_per_kg), 1.0)
        objective = [1e-9 * actual_cost_coefficients[i.ingredient_id] / scale for i in ingredients] + [1.0]
    elif objective_coefficients is None:
        objective = [actual_cost_coefficients[i.ingredient_id] for i in ingredients]
    else:
        if set(objective_coefficients) != set(ids):
            raise FormulationError("objective_coefficients must cover the exact ingredient IDs")
        objective = []
        for ing in ingredients:
            value = objective_coefficients[ing.ingredient_id]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise FormulationError(f"{ing.ingredient_id}: objective coefficient must be finite")
            objective.append(float(value))

    for c in constraints:
        _validate_constraint(c)
        for ing in ingredients:
            if c.nutrient_id not in ing.nutrients_per_kg:
                raise FormulationError(f"missing nutrient {c.nutrient_id} for {ing.ingredient_id}")
            meta = ing.nutrient_metadata.get(c.nutrient_id)
            if meta is None:
                raise FormulationError(f"missing nutrient metadata {c.nutrient_id} for {ing.ingredient_id}")
            if (meta.unit, meta.basis, meta.system_id) != (c.unit, c.basis, c.system_id):
                raise FormulationError(
                    f"{ing.ingredient_id}/{c.nutrient_id}: metadata mismatch "
                    f"{(meta.unit, meta.basis, meta.system_id)} != {(c.unit, c.basis, c.system_id)}"
                )

    for rc in ratio_constraints:
        if (
            not rc.numerator_nutrient_id or not rc.denominator_nutrient_id
            or isinstance(rc.minimum_ratio, bool) or not isinstance(rc.minimum_ratio, (int, float)) or not math.isfinite(rc.minimum_ratio) or rc.minimum_ratio < 0
            or (rc.maximum_ratio is not None and (
                isinstance(rc.maximum_ratio, bool) or not isinstance(rc.maximum_ratio, (int, float))
                or not math.isfinite(rc.maximum_ratio) or rc.maximum_ratio < 0
                or rc.minimum_ratio > rc.maximum_ratio
            ))
            or isinstance(rc.ratio_scale, bool) or not isinstance(rc.ratio_scale, (int, float)) or not math.isfinite(rc.ratio_scale) or rc.ratio_scale <= 0
            or isinstance(rc.denominator_minimum, bool) or not isinstance(rc.denominator_minimum, (int, float)) or not math.isfinite(rc.denominator_minimum)
            or rc.denominator_minimum <= 0
        ):
            raise FormulationError("ratio bounds and denominator minimum must be finite; 0 <= minimum <= maximum and denominator minimum >0")
        explicit_meta = (
            rc.numerator_unit, rc.denominator_unit, rc.numerator_basis,
            rc.denominator_basis, rc.numerator_system_id, rc.denominator_system_id,
        )
        has_explicit_meta = any(value is not None for value in explicit_meta)
        if has_explicit_meta and not all(isinstance(value, str) and value.strip() for value in explicit_meta):
            raise FormulationError("ratio metadata must provide both units, both bases and both nutrient systems")
        for ing in ingredients:
            for n in (rc.numerator_nutrient_id, rc.denominator_nutrient_id):
                if n not in ing.nutrients_per_kg or n not in ing.nutrient_metadata:
                    raise FormulationError(f"{ing.ingredient_id}: ratio nutrient or metadata missing for {n}")
            nmeta = ing.nutrient_metadata[rc.numerator_nutrient_id]
            dmeta = ing.nutrient_metadata[rc.denominator_nutrient_id]
            if has_explicit_meta:
                expected_n = (rc.numerator_unit, rc.numerator_basis, rc.numerator_system_id)
                expected_d = (rc.denominator_unit, rc.denominator_basis, rc.denominator_system_id)
                if (nmeta.unit, nmeta.basis, nmeta.system_id) != expected_n:
                    raise FormulationError(f"{ing.ingredient_id}: ratio numerator metadata mismatch")
                if (dmeta.unit, dmeta.basis, dmeta.system_id) != expected_d:
                    raise FormulationError(f"{ing.ingredient_id}: ratio denominator metadata mismatch")
            elif (nmeta.unit, nmeta.basis, nmeta.system_id) != (dmeta.unit, dmeta.basis, dmeta.system_id):
                raise FormulationError(
                    f"{ing.ingredient_id}: ratio numerator and denominator must share unit, basis and nutrient system unless explicit ratio metadata is supplied"
                )

    try:
        from scipy.optimize import linprog
    except Exception as e:
        raise RuntimeError("scipy is required for LP solver") from e

    A_ub, b_ub, ub_labels = [], [], []
    A_eq, b_eq = [[1.0] * len(ingredients)], [1.0]
    for c in constraints:
        vals = [ing.nutrients_per_kg[c.nutrient_id] for ing in ingredients]
        if c.minimum_per_kg is not None:
            A_ub.append([-v for v in vals])
            b_ub.append(-c.minimum_per_kg)
            ub_labels.append({"kind": "NUTRIENT_MINIMUM", "nutrient_id": c.nutrient_id,
                              "bound": c.minimum_per_kg, "rhs_sign": -1})
        if c.maximum_per_kg is not None:
            A_ub.append(vals)
            b_ub.append(c.maximum_per_kg)
            ub_labels.append({"kind": "NUTRIENT_MAXIMUM", "nutrient_id": c.nutrient_id,
                              "bound": c.maximum_per_kg, "rhs_sign": 1})

    if max_cost_per_kg is not None:
        A_ub.append([float(i.cost_per_kg) for i in ingredients])
        b_ub.append(float(max_cost_per_kg))
        ub_labels.append({"kind": "COST_CAP", "bound": float(max_cost_per_kg), "rhs_sign": 1})

    for ratio_index, rc in enumerate(ratio_constraints):
        num = [i.nutrients_per_kg[rc.numerator_nutrient_id] for i in ingredients]
        den = [i.nutrients_per_kg[rc.denominator_nutrient_id] for i in ingredients]
        ratio_id = f"{rc.numerator_nutrient_id}/{rc.denominator_nutrient_id}"
        # num/den >= r => -num + r*den <= 0; numerator and denominator may use distinct units.
        minimum_linear = rc.minimum_ratio / rc.ratio_scale
        A_ub.append([-n + minimum_linear * d for n, d in zip(num, den)])
        b_ub.append(0.0)
        ub_labels.append({"kind": "RATIO_MINIMUM", "ratio_id": ratio_id,
                          "minimum_ratio": rc.minimum_ratio, "ratio_scale": rc.ratio_scale, "rhs_sign": 1})
        if rc.maximum_ratio is not None:
            maximum_linear = rc.maximum_ratio / rc.ratio_scale
            A_ub.append([n - maximum_linear * d for n, d in zip(num, den)])
            b_ub.append(0.0)
            ub_labels.append({"kind": "RATIO_MAXIMUM", "ratio_id": ratio_id,
                              "maximum_ratio": rc.maximum_ratio, "ratio_scale": rc.ratio_scale, "rhs_sign": 1})
        A_ub.append([-d for d in den])
        b_ub.append(-rc.denominator_minimum)
        ub_labels.append({"kind": "RATIO_DENOMINATOR_MINIMUM", "ratio_id": ratio_id,
                          "denominator_minimum": rc.denominator_minimum, "rhs_sign": -1})

    bounds = [(i.min_inclusion, i.max_inclusion) for i in ingredients]
    if target_cost_per_kg is not None:
        price_coefficients = [float(i.cost_per_kg) for i in ingredients]
        A_ub = [row + [0.0] for row in A_ub]
        A_ub.extend([
            price_coefficients + [-1.0],
            [-value for value in price_coefficients] + [-1.0],
        ])
        b_ub.extend([float(target_cost_per_kg), -float(target_cost_per_kg)])
        ub_labels.extend([
            {"kind": "TARGET_PRICE_DEVIATION_POSITIVE", "target_price_per_kg": float(target_cost_per_kg), "rhs_sign": 1},
            {"kind": "TARGET_PRICE_DEVIATION_NEGATIVE", "target_price_per_kg": float(target_cost_per_kg), "rhs_sign": 1},
        ])
        A_eq = [row + [0.0] for row in A_eq]
        bounds.append((0.0, None))
    res = linprog(
        objective,
        A_ub=A_ub or None, b_ub=b_ub or None,
        A_eq=A_eq, b_eq=b_eq,
        bounds=bounds,
        method="highs",
    )
    if not res.success:
        return FormulationResult(
            "INFEASIBLE" if res.status == 2 else "SOLVER_ERROR",
            {}, None, res.message, run_mode, next(iter(currencies)) if currencies else None, None, None, False,
            tuple(sorted({i.matrix_status for i in ingredients})),
            objective_value=None, objective_name=objective_name,
            cost_cap_per_kg=max_cost_per_kg,
        )

    inclusions = {i.ingredient_id: float(x) for i, x in zip(ingredients, res.x[:len(ingredients)])}
    totals = {
        c.nutrient_id: sum(inclusions[i.ingredient_id] * i.nutrients_per_kg[c.nutrient_id] for i in ingredients)
        for c in constraints
    }
    ratios = {}
    for rc in ratio_constraints:
        numerator = sum(inclusions[i.ingredient_id] * i.nutrients_per_kg[rc.numerator_nutrient_id] for i in ingredients)
        denominator = sum(inclusions[i.ingredient_id] * i.nutrients_per_kg[rc.denominator_nutrient_id] for i in ingredients)
        ratios[f"{rc.numerator_nutrient_id}/{rc.denominator_nutrient_id}"] = (
            numerator / denominator * rc.ratio_scale if denominator > 0 else math.nan
        )
    status = "OPTIMAL" if run_mode == "OPERATIONAL" else "OPTIMAL_SCENARIO"
    actual_cost = (
        sum(inclusions[i.ingredient_id] * float(i.cost_per_kg) for i in ingredients)
        if all_prices_available else None
    )
    sensitivity = None
    try:
        ub_marginals = list(res.ineqlin.marginals) if A_ub else []
        ub_slacks = list(res.ineqlin.residual) if A_ub else []
        constraint_rows = []
        for label, marginal, slack in zip(ub_labels, ub_marginals, ub_slacks):
            row = dict(label)
            row["transformed_rhs_marginal"] = float(marginal)
            row["slack"] = float(slack)
            if row["kind"] == "NUTRIENT_MINIMUM":
                row["objective_sensitivity_per_unit_increase_in_minimum"] = float(-marginal)
            elif row["kind"] in {"NUTRIENT_MAXIMUM", "COST_CAP"}:
                row["objective_sensitivity_per_unit_increase_in_maximum"] = float(marginal)
            elif row["kind"] == "RATIO_DENOMINATOR_MINIMUM":
                row["objective_sensitivity_per_unit_increase_in_denominator_minimum"] = float(-marginal)
            constraint_rows.append(row)
        lower_marginals = list(res.lower.marginals)
        upper_marginals = list(res.upper.marginals)
        variable_rows = []
        for idx, ing in enumerate(ingredients):
            lower_m = float(lower_marginals[idx])
            upper_m = float(upper_marginals[idx])
            variable_rows.append({
                "ingredient_id": ing.ingredient_id,
                "objective_coefficient": float(objective[idx]),
                "lower_bound_marginal": lower_m,
                "upper_bound_marginal": upper_m,
                "reduced_cost_estimate": lower_m + upper_m,
                "inclusion_fraction": inclusions[ing.ingredient_id],
                "min_inclusion": float(ing.min_inclusion),
                "max_inclusion": float(ing.max_inclusion),
                "at_lower_bound": math.isclose(inclusions[ing.ingredient_id], float(ing.min_inclusion), abs_tol=1e-8),
                "at_upper_bound": math.isclose(inclusions[ing.ingredient_id], float(ing.max_inclusion), abs_tol=1e-8),
            })
        sensitivity = {
            "status": "AVAILABLE_LOCAL_LP_SENSITIVITY",
            "objective_name": objective_name,
            "objective_is_feed_cost": objective_coefficients is None and target_cost_per_kg is None,
            "mass_balance_equality_marginal": float(res.eqlin.marginals[0]),
            "inequality_constraints": constraint_rows,
            "ingredient_variables": variable_rows,
            "interpretation": "Local LP basis sensitivity only. Values are not global what-if predictions and may change after re-optimization, basis changes, degeneracy or integer/operational constraints.",
        }
    except Exception as exc:
        sensitivity = {"status": "UNAVAILABLE", "reason": f"sensitivity extraction failed: {type(exc).__name__}"}
    return FormulationResult(
        status, inclusions, float(actual_cost) if actual_cost is not None else None, res.message, run_mode,
        next(iter(currencies)) if currencies else None, totals, ratios, False,
        tuple(sorted({i.matrix_status for i in ingredients})),
        objective_value=float(res.fun), objective_name=objective_name,
        cost_cap_per_kg=max_cost_per_kg, sensitivity_report=sensitivity,
    )
