from __future__ import annotations

import math
import re
from typing import Any

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linprog, milp

from .errors import InputValidationError, MissingNutrientError, MetadataMismatchError
from .provenance import sha256_snapshot
from .schemas import FormulationRequest, Ingredient, NutrientRequirement, RationAnalysisRequest
from .validation import independently_validate, RATIO_DENOMINATOR_MINIMUM
from .rounding import round_inclusions_with_mass_balance


def _check_finite(value: float, label: str) -> float:
    x = float(value)
    if not math.isfinite(x):
        raise InputValidationError(f"{label} must be finite")
    return x


def _nutrient(ingredient: Ingredient, nutrient_id: str):
    rec = ingredient.nutrients.get(nutrient_id)
    if rec is None or rec.value is None:
        raise MissingNutrientError(
            f"Missing nutrient {nutrient_id} for {ingredient.ingredient_id}; unknown is not zero"
        )
    return rec


def _metadata_tuple(rec):
    return (rec.unit, rec.basis, rec.digestibility_system, rec.energy_system)


def _validate_ratio_unit(requirement: NutrientRequirement) -> None:
    raw_unit = str(requirement.unit).strip().lower()
    normalized_unit = re.sub(r"[\s_]+", "", raw_unit)
    numerator_unit = str(requirement.ratio_numerator_unit or "")
    numerator_symbol = numerator_unit.split("/", 1)[0].strip().lower()
    energy_system = str(requirement.energy_system or "").strip().lower()
    expected_base = f"{numerator_symbol}/1000kcal" if numerator_symbol else ""
    allowed = {expected_base, f"{expected_base}{energy_system}"} if expected_base else set()
    if (
        not numerator_symbol
        or energy_system not in {"me", "ame", "amen", "ne"}
        or normalized_unit not in allowed
        or str(requirement.ratio_denominator_unit or "").strip().lower() != "kcal/kg"
    ):
        raise MetadataMismatchError(
            f"Unsupported ratio unit {requirement.unit!r}; expected mass/1000kcal "
            "with an optional matching energy-system label and kcal/kg denominator."
        )


def _require_metadata_match(ingredient: Ingredient, requirement: NutrientRequirement):
    rec = _nutrient(ingredient, requirement.nutrient_id)
    if requirement.ratio_energy_nutrient_id:
        _validate_ratio_unit(requirement)
        expected_num = (requirement.ratio_numerator_unit, requirement.basis, requirement.digestibility_system, None)
        if _metadata_tuple(rec) != expected_num:
            raise MetadataMismatchError(f"Ratio numerator metadata mismatch for {requirement.nutrient_id} in {ingredient.ingredient_id}")
        energy = _nutrient(ingredient, requirement.ratio_energy_nutrient_id)
        expected_energy = (requirement.ratio_denominator_unit, requirement.basis, "not_applicable", requirement.energy_system)
        if _metadata_tuple(energy) != expected_energy:
            raise MetadataMismatchError(f"Ratio energy metadata mismatch for {requirement.ratio_energy_nutrient_id} in {ingredient.ingredient_id}")
        return rec
    expected = (requirement.unit, requirement.basis, requirement.digestibility_system, requirement.energy_system)
    if _metadata_tuple(rec) != expected:
        raise MetadataMismatchError(f"Metadata mismatch for {requirement.nutrient_id} in {ingredient.ingredient_id}: {_metadata_tuple(rec)} != {expected}")
    return rec

def _ratio_supply(fractions, ingredients, requirement):
    numerator = 0.0
    denominator = 0.0
    for ingredient in ingredients:
        rec = _require_metadata_match(ingredient, requirement)
        energy = _nutrient(ingredient, requirement.ratio_energy_nutrient_id)
        if rec.value is None or energy.value is None:
            raise MissingNutrientError("Ratio constraints require known nutrient and energy values")
        numerator += fractions[ingredient.ingredient_id] * _check_finite(rec.value, "ratio numerator")
        denominator += fractions[ingredient.ingredient_id] * _check_finite(energy.value, "ratio denominator")
    if denominator < RATIO_DENOMINATOR_MINIMUM:
        raise InputValidationError(
            f"Ratio denominator energy supply is below the engine minimum {RATIO_DENOMINATOR_MINIMUM:g}"
        )
    return 1000.0 * numerator / denominator


def _validate_catalog(ingredients: list[Ingredient], requirements: list[NutrientRequirement]):
    ids = [i.ingredient_id for i in ingredients]
    if len(ids) != len(set(ids)):
        raise InputValidationError("Ingredient IDs must be unique")
    nids = [r.nutrient_id for r in requirements]
    if len(nids) != len(set(nids)):
        raise InputValidationError("Requirement nutrient IDs must be unique")
    for req in requirements:
        for ing in ingredients:
            _require_metadata_match(ing, req)


def analyze(request: RationAnalysisRequest) -> dict:
    _validate_catalog(request.ingredients, request.requirements)
    ing_by_id = {i.ingredient_id: i for i in request.ingredients}
    unknown = set(request.inclusions) - set(ing_by_id)
    if unknown:
        raise InputValidationError(f"Unknown ingredient IDs: {sorted(unknown)}")
    if set(request.inclusions) != set(ing_by_id):
        raise InputValidationError("Inclusion vector must explicitly contain every catalog ingredient")
    fractions = {
        key: _check_finite(value, f"inclusion {key}")
        for key, value in request.inclusions.items()
    }
    if any(v < 0 or v > 1 for v in fractions.values()):
        raise InputValidationError("Inclusion fractions must be within [0,1]")
    for ingredient in request.ingredients:
        fraction = fractions[ingredient.ingredient_id]
        if fraction < ingredient.min_inclusion - 1e-8 or fraction > ingredient.max_inclusion + 1e-8:
            raise InputValidationError(
                f"Inclusion for {ingredient.ingredient_id} is outside its declared ingredient bounds "
                f"[{ingredient.min_inclusion}, {ingredient.max_inclusion}]."
            )
    mass_balance = sum(fractions.values())
    if not math.isclose(mass_balance, 1.0, rel_tol=0, abs_tol=1e-8):
        raise InputValidationError(
            f"Mass balance must equal 1.0; received {mass_balance:.12g}. Formula is not auto-corrected."
        )
    nutrient_results = []
    for req in request.requirements:
        supply = (
            _ratio_supply(fractions, request.ingredients, req)
            if req.ratio_energy_nutrient_id
            else sum(fractions[ing.ingredient_id] * _require_metadata_match(ing, req).value for ing in request.ingredients)
        )
        if req.lower is not None and supply < req.lower - 1e-8:
            status = "LOW"
        elif req.upper is not None and supply > req.upper + 1e-8:
            status = "HIGH"
        else:
            status = "WITHIN_RANGE"
        nutrient_results.append({
            "nutrient_id": req.nutrient_id,
            "supply": float(supply),
            "unit": req.unit,
            "basis": req.basis,
            "digestibility_system": req.digestibility_system,
            "energy_system": req.energy_system,
            "lower": req.lower,
            "upper": req.upper,
            "status": status,
            "evidence_class": req.provenance.evidence_class,
            "source_id": req.provenance.source_id,
            "source_version": req.provenance.source_version,
            "source_hash": req.provenance.source_hash,
            "source_locator": req.provenance.locator,
        })
    warnings = ["Source selection is enforced by the authenticated API before this calculation is executed."]
    if request.proxy_declaration:
        warnings.append(
            "ARIAN_PROXY_WARNING: Arian estimates use the declared Ross 308 proxy; "
            "these are not official Arian specifications."
        )
    return {
        "status": "ANALYSIS_ONLY_NO_FORMULA_CHANGE",
        "result_class": "analysis",
        "strain_profile_id": request.strain_profile_id,
        "profile_version": request.profile_version,
        "phase_code": request.phase_code,
        "age_day": request.age_day,
        "sex_basis": request.sex_basis,
        "target_weight_g": request.target_weight_g,
        "requirement_policy": request.requirement_policy,
        "mass_balance": mass_balance,
        "inclusions": fractions,
        "nutrients": nutrient_results,
        "warnings": warnings,
    }


def _milp_rounding_repair(
    request: FormulationRequest,
    costs: np.ndarray,
    precision: int,
) -> tuple[dict[str, float], float, dict] | None:
    """Find a nutrient-feasible integer-grid formula at the requested precision.

    This is a feasibility-preserving repair, not a relaxation: all original
    nutrient, ratio, mass-balance and ingredient inclusion bounds are encoded.
    The independent validator remains the final acceptance authority.
    """
    scale = 10 ** precision
    ingredient_count = len(request.ingredients)
    rows: list[np.ndarray] = [np.ones(ingredient_count, dtype=float)]
    lower_bounds: list[float] = [float(scale)]
    upper_bounds: list[float] = [float(scale)]

    for req in request.requirements:
        if req.ratio_energy_nutrient_id:
            numerator = np.asarray([
                _requirement_value(ing, req) for ing in request.ingredients
            ], dtype=float)
            denominator = np.asarray([
                _nutrient(ing, req.ratio_energy_nutrient_id).value
                for ing in request.ingredients
            ], dtype=float)
            if req.lower is not None:
                rows.append(-numerator + (req.lower / 1000.0) * denominator)
                lower_bounds.append(-np.inf)
                upper_bounds.append(0.0)
            if req.upper is not None:
                rows.append(numerator - (req.upper / 1000.0) * denominator)
                lower_bounds.append(-np.inf)
                upper_bounds.append(0.0)
            # Normalize the denominator floor to an O(1) row so HiGHS does not
            # treat a scientifically meaningful 1e-9 threshold as numerical noise.
            rows.append(-denominator / RATIO_DENOMINATOR_MINIMUM)
            lower_bounds.append(-np.inf)
            upper_bounds.append(-float(scale))
        else:
            coefficients = np.asarray([
                _requirement_value(ing, req) for ing in request.ingredients
            ], dtype=float)
            if req.lower is not None:
                rows.append(coefficients)
                lower_bounds.append(float(req.lower) * scale)
                upper_bounds.append(np.inf)
            if req.upper is not None:
                rows.append(coefficients)
                lower_bounds.append(-np.inf)
                upper_bounds.append(float(req.upper) * scale)

    if request.max_cost_per_kg_as_fed is not None:
        rows.append(np.asarray(costs, dtype=float))
        lower_bounds.append(-np.inf)
        upper_bounds.append(float(request.max_cost_per_kg_as_fed) * scale)

    minimum_ticks = np.asarray([
        math.ceil(ing.min_inclusion * scale - 1e-9)
        for ing in request.ingredients
    ], dtype=float)
    maximum_ticks = np.asarray([
        math.floor(ing.max_inclusion * scale + 1e-9)
        for ing in request.ingredients
    ], dtype=float)
    if np.any(minimum_ticks > maximum_ticks):
        return None

    try:
        result = milp(
            c=costs,
            integrality=np.ones(ingredient_count, dtype=int),
            bounds=Bounds(minimum_ticks, maximum_ticks),
            constraints=LinearConstraint(
                np.vstack(rows),
                np.asarray(lower_bounds, dtype=float),
                np.asarray(upper_bounds, dtype=float),
            ),
            options={"time_limit": 10.0},
        )
    except (ValueError, RuntimeError):
        return None
    if not result.success or result.x is None:
        return None

    ticks = np.rint(result.x).astype(np.int64)
    if (
        np.any(ticks < minimum_ticks)
        or np.any(ticks > maximum_ticks)
        or int(ticks.sum()) != scale
    ):
        return None
    fractions = {
        ing.ingredient_id: int(tick) / scale
        for ing, tick in zip(request.ingredients, ticks)
    }
    cost = float(sum(
        fractions[ing.ingredient_id] * ing.cost_per_kg
        for ing in request.ingredients
    ))
    candidate = {
        "currency": request.currency,
        "inclusions": fractions,
        "cost_per_kg_as_fed": cost,
    }
    validation = independently_validate(
        candidate, request.ingredients, request.requirements,
        currency=request.currency, tolerance=1e-8
    )
    validation = _attach_cost_cap_validation(validation, cost, request.max_cost_per_kg_as_fed)
    if not validation["valid"]:
        return None
    return fractions, cost, validation


def _attach_cost_cap_validation(validation: dict, cost: float, cap: float | None) -> dict:
    passed = cap is None or float(cost) <= float(cap) + 1e-8
    cap_report = {
        "configured": cap is not None,
        "limit_per_kg_as_fed": float(cap) if cap is not None else None,
        "actual_per_kg_as_fed": float(cost),
        "passed": bool(passed),
        "excess_per_kg": max(0.0, float(cost) - float(cap)) if cap is not None else 0.0,
    }
    result = dict(validation)
    result["cost_cap_validation"] = cap_report
    result["valid"] = bool(result.get("valid")) and bool(passed)
    if not passed:
        result["violations"] = list(result.get("violations", [])) + ["MAX_COST_PER_KG_AS_FED_EXCEEDED"]
    return result


def _candidate_payload(request: FormulationRequest) -> dict:
    _validate_catalog(request.ingredients, request.requirements)
    ids = [i.ingredient_id for i in request.ingredients]
    if any(i.cost_currency != request.currency or i.cost_basis != "per_kg_as_fed" for i in request.ingredients):
        raise InputValidationError("All costs must use the requested currency per kg as-fed")
    c = np.array([_check_finite(i.cost_per_kg, f"cost {i.ingredient_id}") for i in request.ingredients])
    bounds = [(i.min_inclusion, i.max_inclusion) for i in request.ingredients]
    A_ub, b_ub = [], []
    for req in request.requirements:
        if req.ratio_energy_nutrient_id:
            numerator = [_require_metadata_match(ing, req).value for ing in request.ingredients]
            denominator = [_nutrient(ing, req.ratio_energy_nutrient_id).value for ing in request.ingredients]
            if req.lower is not None:
                A_ub.append([-n + (req.lower / 1000.0) * e for n, e in zip(numerator, denominator)])
                b_ub.append(0.0)
            if req.upper is not None:
                A_ub.append([n - (req.upper / 1000.0) * e for n, e in zip(numerator, denominator)])
                b_ub.append(0.0)
            # Keep the LP and independent validator on the same inclusive
            # denominator boundary; scale the row to avoid tiny coefficients.
            A_ub.append([-e / RATIO_DENOMINATOR_MINIMUM for e in denominator])
            b_ub.append(-1.0)
        else:
            coeff = [_require_metadata_match(ing, req).value for ing in request.ingredients]
            if req.lower is not None:
                A_ub.append([-v for v in coeff])
                b_ub.append(-req.lower)
            if req.upper is not None:
                A_ub.append(coeff)
                b_ub.append(req.upper)
    if request.max_cost_per_kg_as_fed is not None:
        A_ub.append(c.tolist())
        b_ub.append(float(request.max_cost_per_kg_as_fed))
    result = linprog(
        c,
        A_ub=np.asarray(A_ub, dtype=float) if A_ub else None,
        b_ub=np.asarray(b_ub, dtype=float) if b_ub else None,
        A_eq=np.ones((1, len(ids))),
        b_eq=np.array([1.0]),
        bounds=bounds,
        method="highs",
    )
    if not result.success or result.status != 0 or result.x is None:
        return {
            "status": "NO_CANDIDATE",
            "result_class": "candidate_only",
            "solver_status": int(result.status),
            "solver_message": result.message,
            "cost_cap_per_kg_as_fed": request.max_cost_per_kg_as_fed,
            "candidate": None,
        }
    # Keep full precision until independent validation. Round only for display/output.
    fractions = {iid: float(v) for iid, v in zip(ids, result.x)}
    cost = float(sum(fractions[i.ingredient_id] * i.cost_per_kg for i in request.ingredients))
    candidate = {
        "status": "CANDIDATE_NOT_APPROVED",
        "result_class": "candidate_only",
        "strain_profile_id": request.strain_profile_id,
        "profile_version": request.profile_version,
        "phase_code": request.phase_code,
        "age_day": request.age_day,
        "sex_basis": request.sex_basis,
        "target_weight_g": request.target_weight_g,
        "requirement_policy": request.requirement_policy,
        "solver": "scipy.optimize.linprog(method=highs)",
        "currency": request.currency,
        "cost_per_kg_as_fed": cost,
        "cost_cap_per_kg_as_fed": request.max_cost_per_kg_as_fed,
        "inclusions": fractions,
        "analysis": _analyze_vector(fractions, request.ingredients, request.requirements),
    }
    validation = independently_validate(
        candidate, request.ingredients, request.requirements,
        currency=request.currency, tolerance=1e-8
    )
    # Preserve the requested precision where possible. If ordinary rounding
    # crosses a nutrient boundary, solve the integer-grid feasibility problem
    # with the original constraints before trying finer precision.
    rounded = None
    rounded_cost = None
    rounded_validation = None
    rounding_decimals_used = request.decimals
    rounding_repair_used = False
    for precision in range(request.decimals, 9):
        trial = round_inclusions_with_mass_balance(
            fractions, request.ingredients, precision
        )
        trial_cost = float(sum(
            trial[i.ingredient_id] * i.cost_per_kg for i in request.ingredients
        ))
        trial_candidate = {
            "currency": request.currency,
            "inclusions": trial,
            "cost_per_kg_as_fed": trial_cost,
        }
        trial_validation = independently_validate(
            trial_candidate, request.ingredients, request.requirements,
            currency=request.currency, tolerance=1e-8
        )
        trial_validation = _attach_cost_cap_validation(
            trial_validation, trial_cost, request.max_cost_per_kg_as_fed
        )
        rounded, rounded_cost, rounded_validation = trial, trial_cost, trial_validation
        rounding_decimals_used = precision
        if trial_validation["valid"]:
            break

        repaired = _milp_rounding_repair(request, c, precision)
        if repaired is not None:
            rounded, rounded_cost, rounded_validation = repaired
            rounded_validation = _attach_cost_cap_validation(
                rounded_validation, rounded_cost, request.max_cost_per_kg_as_fed
            )
            if rounded_validation["valid"]:
                rounding_decimals_used = precision
                rounding_repair_used = True
                break
    assert rounded is not None and rounded_validation is not None and rounded_cost is not None
    # Keep the continuous LP result for audit, but make all default analysis
    # fields describe the exact rounded formula presented to users and persisted.
    unrounded_analysis = candidate["analysis"]
    rounded_analysis = _analyze_vector(rounded, request.ingredients, request.requirements)
    unrounded_nutrient_totals = {}
    rounded_nutrient_totals = {}
    unrounded_ratio_values = {}
    rounded_ratio_values = {}
    for requirement in request.requirements:
        nutrient_id = requirement.nutrient_id
        unrounded_nutrient_totals[nutrient_id] = float(sum(
            fractions[item.ingredient_id] * _requirement_value(item, requirement)
            for item in request.ingredients
        ))
        rounded_nutrient_totals[nutrient_id] = float(sum(
            rounded[item.ingredient_id] * _requirement_value(item, requirement)
            for item in request.ingredients
        ))
        if requirement.ratio_energy_nutrient_id:
            key = f"{nutrient_id}/{requirement.ratio_energy_nutrient_id}"
            unrounded_ratio_values[key] = float(_ratio_supply(fractions, request.ingredients, requirement))
            rounded_ratio_values[key] = _safe_ratio_supply(rounded, request.ingredients, requirement)

    candidate["unrounded_analysis"] = unrounded_analysis
    candidate["analysis"] = rounded_analysis
    candidate["unrounded_nutrient_totals"] = unrounded_nutrient_totals
    candidate["nutrient_totals"] = rounded_nutrient_totals
    candidate["unrounded_ratio_values"] = unrounded_ratio_values
    candidate["ratio_values"] = rounded_ratio_values
    candidate["final_inclusions"] = rounded
    candidate["final_cost_per_kg_as_fed"] = rounded_cost
    candidate["rounded_inclusions"] = rounded
    candidate["rounded_cost_per_kg_as_fed"] = rounded_cost
    candidate["rounding_decimals_used"] = rounding_decimals_used
    candidate["rounding_repair_used"] = rounding_repair_used
    candidate["rounded_validation"] = rounded_validation
    candidate["independent_validation"] = validation
    candidate["rounding_impact"] = _rounding_impact(
        fractions, rounded, request.ingredients, request.requirements
    )
    candidate["rounding_policy"] = {
        "requested_fraction_decimals": request.decimals,
        "used_fraction_decimals": rounding_decimals_used,
        "grid_step_fraction": 10 ** (-rounding_decimals_used),
        "grid_step_percentage_points": 100 * (10 ** (-rounding_decimals_used)),
        "nutrient_tolerance_relaxed": False,
        "independent_validation_tolerance": 1e-8,
        "cost_cap_is_hard_constraint": request.max_cost_per_kg_as_fed is not None,
        "critical_rule": "No rounded candidate is accepted unless every original nutrient bound, ratio, ingredient bound, mass-balance constraint and configured cost cap passes independent validation.",
    }
    candidate["approval_required"] = True
    candidate["plant_feasibility"] = "NOT_ASSESSED"
    candidate["warnings"] = [
        "Candidate only; not approved for production or feeding.",
        "SOURCE_RESOLUTION_ENFORCED_AT_API_BOUNDARY: the standalone kernel does not query the source registry; the authenticated API validates and pins every requirement before execution.",
        "Rounded formula is independently revalidated; if rounding violates constraints, no rounded release is allowed.",
        "Feed-mill feasibility is NOT_ASSESSED until verified plant constraints are supplied.",
    ]
    if request.proxy_declaration:
        candidate["warnings"].append(
            "ARIAN_PROXY_WARNING: Arian estimates use the declared Ross 308 proxy; "
            "these are not official Arian specifications."
        )
    if not rounded_validation["valid"]:
        candidate["status"] = "CANDIDATE_REQUIRES_PRECISION_OR_REFORMULATION"
    return candidate


def _safe_ratio_supply(fractions, ingredients, requirement):
    try:
        return float(_ratio_supply(fractions, ingredients, requirement))
    except InputValidationError as exc:
        if "denominator energy supply is below the engine minimum" in str(exc):
            return None
        raise


def _analyze_vector(fractions, ingredients, requirements):
    results = []
    for req in requirements:
        supply = (
            _safe_ratio_supply(fractions, ingredients, req)
            if req.ratio_energy_nutrient_id
            else sum(fractions[i.ingredient_id] * _requirement_value(i, req) for i in ingredients)
        )
        status = (
            "INVALID_DENOMINATOR" if supply is None else
            "LOW" if req.lower is not None and supply < req.lower - 1e-8 else
            "HIGH" if req.upper is not None and supply > req.upper + 1e-8 else
            "WITHIN_RANGE"
        )
        results.append({
            "nutrient_id": req.nutrient_id, "supply": None if supply is None else float(supply),
            "unit": req.unit, "basis": req.basis,
            "digestibility_system": req.digestibility_system,
            "energy_system": req.energy_system,
            "lower": req.lower, "upper": req.upper,
            "status": status,
            "source_id": req.provenance.source_id,
            "source_version": req.provenance.source_version,
            "source_hash": req.provenance.source_hash,
            "source_locator": req.provenance.locator
        })
    return {"status": "ANALYSIS_ONLY_NO_FORMULA_CHANGE", "mass_balance": sum(fractions.values()), "nutrients": results}


def _rounding_impact(raw_fractions, rounded_fractions, ingredients, requirements):
    """Quantify actual rounding effects without widening any nutritional tolerance."""
    ingredient_rows = []
    for ingredient in ingredients:
        iid = ingredient.ingredient_id
        raw = float(raw_fractions[iid])
        rounded = float(rounded_fractions[iid])
        delta = rounded - raw
        ingredient_rows.append({
            "ingredient_id": iid,
            "raw_inclusion_fraction": raw,
            "rounded_inclusion_fraction": rounded,
            "raw_inclusion_percent": raw * 100.0,
            "rounded_inclusion_percent": rounded * 100.0,
            "delta_percentage_points": delta * 100.0,
            "relative_change_percent": (delta / raw * 100.0) if raw > 0 else None,
            "newly_introduced_by_rounding": bool(raw <= 0 and rounded > 0),
            "small_inclusion_warning": bool(
                (raw <= 0 and rounded > 0)
                or (raw > 0 and abs(delta) / raw > 0.001)
            ),
        })

    nutrient_rows = []
    for req in requirements:
        def supply_for(vector):
            if req.ratio_energy_nutrient_id:
                return _safe_ratio_supply(vector, ingredients, req)
            return float(sum(
                vector[ing.ingredient_id] * _requirement_value(ing, req)
                for ing in ingredients
            ))

        raw_supply = supply_for(raw_fractions)
        rounded_supply = supply_for(rounded_fractions)
        lower_margin = None if req.lower is None or rounded_supply is None else rounded_supply - float(req.lower)
        upper_margin = None if req.upper is None or rounded_supply is None else float(req.upper) - rounded_supply
        margins = [m for m in (lower_margin, upper_margin) if m is not None]
        nutrient_rows.append({
            "nutrient_id": req.nutrient_id,
            "unit": req.unit,
            "raw_supply": raw_supply,
            "rounded_supply": rounded_supply,
            "denominator_valid_after_rounding": rounded_supply is not None,
            "absolute_supply_change": (
                None if rounded_supply is None or raw_supply is None else rounded_supply - raw_supply
            ),
            "relative_supply_change_percent": (
                (rounded_supply - raw_supply) / abs(raw_supply) * 100.0
                if rounded_supply is not None and raw_supply is not None and abs(raw_supply) > 1e-12 else None
            ),
            "lower_margin_after_rounding": lower_margin,
            "upper_margin_after_rounding": upper_margin,
            "nearest_bound_margin_after_rounding": min(margins) if margins else None,
        })

    return {
        "method": "independent_before_after_recalculation",
        "nutrient_tolerance_relaxed": False,
        "max_absolute_ingredient_change_percentage_points": max(
            (abs(row["delta_percentage_points"]) for row in ingredient_rows),
            default=0.0,
        ),
        "max_relative_ingredient_change_percent": max(
            (abs(row["relative_change_percent"]) for row in ingredient_rows
             if row["relative_change_percent"] is not None),
            default=0.0,
        ),
        "newly_introduced_ingredient_count": sum(
            1 for row in ingredient_rows if row["newly_introduced_by_rounding"]
        ),
        "small_inclusion_warning_count": sum(
            1 for row in ingredient_rows if row["small_inclusion_warning"]
        ),
        "ingredient_changes": ingredient_rows,
        "nutrient_changes": nutrient_rows,
        "interpretation": "A small mass-balance or inclusion rounding difference is not presumed harmless. Actual nutrient and ratio supplies are recomputed; the original strict independent validator decides acceptance. Small-inclusion ingredients are highlighted because the same absolute change can be large relative to their dose.",
    }


def _requirement_value(ingredient, req):
    return _requirement_meta_value(_requirement_record(ingredient, req))


def _requirement_record(ingredient, req):
    return _requirement_match(ingredient, req)


def _requirement_match(ingredient, req):
    rec = _nutrient(ingredient, req.nutrient_id)
    if req.ratio_energy_nutrient_id:
        _validate_ratio_unit(req)
        expected_num = (req.ratio_numerator_unit, req.basis, req.digestibility_system, None)
        if _metadata_tuple(rec) != expected_num:
            raise MetadataMismatchError(f"Ratio numerator metadata mismatch for {req.nutrient_id} in {ingredient.ingredient_id}")
        energy = _nutrient(ingredient, req.ratio_energy_nutrient_id)
        expected_den = (req.ratio_denominator_unit, req.basis, "not_applicable", req.energy_system)
        if _metadata_tuple(energy) != expected_den:
            raise MetadataMismatchError(f"Ratio energy metadata mismatch for {req.ratio_energy_nutrient_id} in {ingredient.ingredient_id}")
        return rec
    if _metadata_tuple(rec) != (req.unit, req.basis, req.digestibility_system, req.energy_system):
        raise MetadataMismatchError(f"Metadata mismatch for {req.nutrient_id} in {ingredient.ingredient_id}")
    return rec


def _requirement_meta_value(rec):
    if rec.value is None:
        raise MissingNutrientError("Unknown nutrient value cannot be used in a solver")
    return rec.value




def formulate(request: FormulationRequest) -> dict:
    return _candidate_payload(request)


def request_snapshot_hash(request) -> str:
    return sha256_snapshot(request.model_dump(mode="json"))
