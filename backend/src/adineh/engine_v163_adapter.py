from __future__ import annotations

import math
import os
import re
from typing import Any

import numpy as np

from .engine import _milp_rounding_repair, _rounding_impact
from .rounding import round_inclusions_with_mass_balance
from .validation import independently_validate


class V163AdapterError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


_DIGESTIBILITY_SYSTEMS = {
    "not_applicable": "NA",
    "total": "TOTAL",
    "AID": "AID",
    "SID": "SID",
    "available_classical": "AVAILABLE_CLASSICAL",
    "available_cobb_unspecified": "AVAILABLE_COBB_UNSPECIFIED",
    "available_hubbard_unspecified": "AVAILABLE_HUBBARD_UNSPECIFIED",
    "available_unspecified": "AVAILABLE_UNSPECIFIED",
    "digestible": "DIGESTIBLE_UNSPECIFIED",
    "digestible_unspecified": "DIGESTIBLE_UNSPECIFIED",
}


def _runtime():
    try:
        from adineh_v163.formulation import (
            FormulationError,
            Ingredient as V163Ingredient,
            NutrientConstraint,
            NutrientMeta,
            RatioConstraint,
            solve_least_cost,
        )
        from adineh_v163.validator import validate_formula
    except Exception as exc:
        raise V163AdapterError(
            "V163_RUNTIME_UNAVAILABLE",
            "Adineh v1.6.3 isolated runtime is not installed or failed to import.",
        ) from exc
    return FormulationError, V163Ingredient, NutrientConstraint, NutrientMeta, RatioConstraint, solve_least_cost, validate_formula


def _basis(value: str, context: str) -> str:
    if value != "as_fed":
        raise V163AdapterError(
            "V163_UNSUPPORTED_BASIS",
            f"v1.6.3 adapter currently accepts as_fed only; {context} has basis={value!r}.",
        )
    return "as-fed"


def _system_id(digestibility_system: str, energy_system: str | None, context: str) -> str:
    if energy_system is not None:
        if digestibility_system != "not_applicable":
            raise V163AdapterError(
                "V163_AMBIGUOUS_NUTRIENT_SYSTEM",
                f"{context}: an energy system and a digestibility system cannot be collapsed into one v1.6.3 system_id.",
            )
        return energy_system
    mapped = _DIGESTIBILITY_SYSTEMS.get(digestibility_system)
    if mapped is None:
        raise V163AdapterError(
            "V163_UNSUPPORTED_DIGESTIBILITY_SYSTEM",
            f"{context}: unsupported or ambiguous digestibility system {digestibility_system!r}.",
        )
    return mapped


def _ratio_scale(requirement: Any) -> float:
    raw_unit = str(requirement.unit).strip().lower()
    # Accept only documented forms: mass/1000kcal, optionally followed by
    # the declared energy system. Spaces/underscores are presentation separators;
    # arbitrary suffixes or additional denominators are never accepted.
    unit = re.sub(r"[\s_]+", "", raw_unit)
    numerator_unit = str(requirement.ratio_numerator_unit or "")
    denominator_unit = str(requirement.ratio_denominator_unit or "")
    numerator_symbol = numerator_unit.split("/", 1)[0].strip().lower()
    declared_system = str(requirement.energy_system or "").strip().lower()
    base_unit = f"{numerator_symbol}/1000kcal" if numerator_symbol else ""
    allowed_units = {base_unit, f"{base_unit}{declared_system}"} if base_unit else set()
    if (
        not numerator_symbol
        or declared_system not in {"me", "ame", "amen", "ne"}
        or unit not in allowed_units
        or denominator_unit.strip().lower() != "kcal/kg"
    ):
        raise V163AdapterError(
            "V163_UNSUPPORTED_RATIO_UNIT",
            f"{requirement.nutrient_id}: ratio unit must be exactly mass/1000kcal with an optional matching ME/AME/AMEn/NE label; got {requirement.unit!r} with energy_system={requirement.energy_system!r}.",
        )
    return 1000.0

def _validate_active_metadata(request: Any) -> None:
    for requirement in request.requirements:
        _basis(requirement.basis, f"requirement {requirement.nutrient_id}")
        if requirement.ratio_energy_nutrient_id:
            _ratio_scale(requirement)
        else:
            _system_id(requirement.digestibility_system, requirement.energy_system, f"requirement {requirement.nutrient_id}")
        for ingredient in request.ingredients:
            record = ingredient.nutrients.get(requirement.nutrient_id)
            if record is None or record.value is None:
                raise V163AdapterError(
                    "V163_MISSING_NUTRIENT",
                    f"{ingredient.ingredient_id}: required nutrient {requirement.nutrient_id} is missing; unknown is not zero.",
                )
            if requirement.ratio_energy_nutrient_id:
                expected_num = (requirement.ratio_numerator_unit, requirement.basis, requirement.digestibility_system, None)
                actual_num = (record.unit, record.basis, record.digestibility_system, record.energy_system)
                if actual_num != expected_num:
                    raise V163AdapterError(
                        "V163_RATIO_NUMERATOR_METADATA_MISMATCH",
                        f"{ingredient.ingredient_id}: metadata mismatch for ratio numerator {requirement.nutrient_id}.",
                    )
                denominator = ingredient.nutrients.get(requirement.ratio_energy_nutrient_id)
                if denominator is None or denominator.value is None:
                    raise V163AdapterError(
                        "V163_MISSING_RATIO_DENOMINATOR",
                        f"{ingredient.ingredient_id}: energy denominator {requirement.ratio_energy_nutrient_id} is missing.",
                    )
                expected_den = (requirement.ratio_denominator_unit, requirement.basis, "not_applicable", requirement.energy_system)
                actual_den = (denominator.unit, denominator.basis, denominator.digestibility_system, denominator.energy_system)
                if actual_den != expected_den:
                    raise V163AdapterError(
                        "V163_RATIO_DENOMINATOR_METADATA_MISMATCH",
                        f"{ingredient.ingredient_id}: metadata mismatch for energy denominator {requirement.ratio_energy_nutrient_id}.",
                    )
            else:
                expected = (requirement.unit, requirement.basis, requirement.digestibility_system, requirement.energy_system)
                actual = (record.unit, record.basis, record.digestibility_system, record.energy_system)
                if actual != expected:
                    raise V163AdapterError(
                        "V163_NUTRIENT_METADATA_MISMATCH",
                        f"{ingredient.ingredient_id}: metadata mismatch for nutrient {requirement.nutrient_id}.",
                    )


def _build_ingredients(request: Any, run_mode: str, V163Ingredient: Any, NutrientMeta: Any) -> list[Any]:
    result = []
    for item in request.ingredients:
        if item.cost_currency != request.currency or item.cost_basis != "per_kg_as_fed":
            raise V163AdapterError(
                "V163_COST_BASIS_OR_CURRENCY_MISMATCH",
                f"{item.ingredient_id}: v1.6.3 requires the requested currency per kg as-fed.",
            )
        if item.cost_per_kg <= 0:
            raise V163AdapterError("V163_INVALID_PRICE", f"{item.ingredient_id}: a positive verified price is required.")

        nutrients: dict[str, float] = {}
        metadata: dict[str, Any] = {}
        for nutrient_id, record in item.nutrients.items():
            if record.value is None or record.basis != "as_fed":
                continue
            try:
                system = _system_id(record.digestibility_system, record.energy_system, f"{item.ingredient_id}/{nutrient_id}")
            except V163AdapterError:
                continue
            nutrients[nutrient_id] = float(record.value)
            metadata[nutrient_id] = NutrientMeta(
                unit=record.unit,
                basis="as-fed",
                system_id=system,
            )

        if run_mode == "OPERATIONAL":
            if (
                not item.lot_id
                or item.provenance.evidence_class != "laboratory"
                or item.provenance.source_id != "APPROVED_LOT_ANALYSIS_SET"
                or len(item.provenance.source_hash) != 64
                or not item.provenance.source_version
                or not item.provenance.locator
                or item.cost_provenance.evidence_class != "price_quote"
                or len(item.cost_provenance.source_hash) != 64
                or not item.cost_provenance.source_version
                or not item.cost_provenance.locator
            ):
                raise V163AdapterError(
                    "V163_UNVERIFIED_LOT_OR_PRICE_PROVENANCE",
                    f"{item.ingredient_id}: only server-validated same-tenant approved lot assays and an active price quote may enter operational mode.",
                )
            matrix_status = "APPROVED_LOT_ASSAY"
            evidence_class = "APPROVED_SAME_LOT_ASSAY"
        else:
            if (
                item.provenance.evidence_class != "synthetic"
                or item.cost_provenance.evidence_class != "synthetic"
                or os.getenv("APP_ENV", "development").lower() != "development"
            ):
                raise V163AdapterError(
                    "V163_SCENARIO_PROVENANCE_REQUIRED",
                    "Scenario mode is development-only and requires explicitly synthetic composition and price provenance.",
                )
            matrix_status = "MANUAL_SCENARIO"
            evidence_class = "MANUAL_EXPERT_OVERRIDE"

        result.append(V163Ingredient(
            ingredient_id=item.ingredient_id,
            cost_per_kg=float(item.cost_per_kg),
            nutrients_per_kg=nutrients,
            min_inclusion=float(item.min_inclusion),
            max_inclusion=float(item.max_inclusion),
            matrix_status=matrix_status,
            nutrient_metadata=metadata,
            cost_currency=item.cost_currency,
            evidence_class=evidence_class,
            source_id=item.provenance.source_id,
            source_version=item.provenance.source_version,
            source_locator=item.provenance.locator,
            variant_id=None,
            lot_id=str(item.lot_id) if item.lot_id else None,
        ))
    return result


def _build_constraints(request: Any, NutrientConstraint: Any, RatioConstraint: Any):
    constraints = []
    ratios = []
    seen_ratio_pairs: set[tuple[str, str]] = set()
    for requirement in request.requirements:
        basis = _basis(requirement.basis, f"requirement {requirement.nutrient_id}")
        if requirement.ratio_energy_nutrient_id:
            scale = _ratio_scale(requirement)
            pair = (requirement.nutrient_id, requirement.ratio_energy_nutrient_id)
            if pair in seen_ratio_pairs:
                raise V163AdapterError("V163_DUPLICATE_RATIO_PAIR", f"Duplicate ratio pair {pair} is not supported in a single request.")
            seen_ratio_pairs.add(pair)
            ratios.append(RatioConstraint(
                numerator_nutrient_id=requirement.nutrient_id,
                denominator_nutrient_id=requirement.ratio_energy_nutrient_id,
                minimum_ratio=float(requirement.lower or 0.0),
                maximum_ratio=float(requirement.upper) if requirement.upper is not None else None,
                denominator_minimum=1e-9,
                ratio_scale=scale,
                numerator_unit=requirement.ratio_numerator_unit,
                denominator_unit=requirement.ratio_denominator_unit,
                numerator_basis=basis,
                denominator_basis=basis,
                numerator_system_id=_system_id(requirement.digestibility_system, None, f"ratio numerator {requirement.nutrient_id}"),
                denominator_system_id=_system_id("not_applicable", requirement.energy_system, f"ratio denominator {requirement.ratio_energy_nutrient_id}"),
            ))
        else:
            constraints.append(NutrientConstraint(
                nutrient_id=requirement.nutrient_id,
                minimum_per_kg=float(requirement.lower) if requirement.lower is not None else None,
                maximum_per_kg=float(requirement.upper) if requirement.upper is not None else None,
                unit=requirement.unit,
                basis=basis,
                system_id=_system_id(requirement.digestibility_system, requirement.energy_system, f"requirement {requirement.nutrient_id}"),
            ))
    return constraints, ratios


def _v163_validate(inclusions: dict[str, float], ingredients: list[Any], constraints: list[Any], ratios: list[Any], validate_formula: Any):
    nutrient_map = {item.ingredient_id: dict(item.nutrients_per_kg) for item in ingredients}
    nutrient_metadata = {item.ingredient_id: dict(item.nutrient_metadata or {}) for item in ingredients}
    constraint_map = {item.nutrient_id: (item.minimum_per_kg, item.maximum_per_kg) for item in constraints}
    constraint_metadata = {
        item.nutrient_id: next(
            ingredient.nutrient_metadata[item.nutrient_id]
            for ingredient in ingredients
            if item.nutrient_id in ingredient.nutrient_metadata
        )
        for item in constraints
    }
    ratio_tuples = tuple((
        item.numerator_nutrient_id,
        item.denominator_nutrient_id,
        item.minimum_ratio / item.ratio_scale,
        item.denominator_minimum,
        item.maximum_ratio / item.ratio_scale if item.maximum_ratio is not None else None,
    ) for item in ratios)
    ratio_metadata = {
        f"{item.numerator_nutrient_id}/{item.denominator_nutrient_id}": {
            "numerator": {"unit": item.numerator_unit, "basis": item.numerator_basis, "system_id": item.numerator_system_id},
            "denominator": {"unit": item.denominator_unit, "basis": item.denominator_basis, "system_id": item.denominator_system_id},
        }
        for item in ratios
    }
    return validate_formula(
        inclusions,
        nutrient_map,
        constraint_map,
        inclusion_bounds={item.ingredient_id: (item.min_inclusion, item.max_inclusion) for item in ingredients},
        ratio_constraints=ratio_tuples,
        nutrient_metadata=nutrient_metadata,
        constraint_metadata=constraint_metadata,
        require_metadata=True,
        ratio_metadata=ratio_metadata,
    )


def _validation_payload(report: Any) -> dict[str, Any]:
    return {
        "valid": bool(report.passed),
        "passed": bool(report.passed),
        "errors": list(report.errors),
        "mass_fraction": float(report.mass_fraction),
        "nutrient_totals": dict(report.nutrient_totals),
    }


def _active_validation_payload(report: dict[str, Any], v163_report: Any) -> dict[str, Any]:
    return {
        "valid": bool(report.get("valid")) and bool(v163_report.passed),
        "active_engine": report,
        "v1_6_3_independent": _validation_payload(v163_report),
    }


def _attach_cost_cap_validation(validation: dict[str, Any], cost: float, cap: float | None) -> dict[str, Any]:
    numeric_inputs_valid = (
        isinstance(cost, (int, float)) and not isinstance(cost, bool) and math.isfinite(float(cost))
        and (cap is None or (isinstance(cap, (int, float)) and not isinstance(cap, bool) and math.isfinite(float(cap))))
    )
    tolerance = (
        1e-8 * max(1.0, abs(float(cost)), abs(float(cap)))
        if cap is not None and numeric_inputs_valid else 0.0
    )
    passed = numeric_inputs_valid and (
        cap is None or float(cost) <= float(cap) + tolerance
    )
    cap_report = {
        "configured": cap is not None,
        "limit_per_kg_as_fed": float(cap) if cap is not None and numeric_inputs_valid else None,
        "actual_per_kg_as_fed": float(cost) if numeric_inputs_valid else None,
        "tolerance_per_kg": tolerance,
        "passed": bool(passed),
        "excess_per_kg": max(0.0, float(cost) - float(cap)) if cap is not None and numeric_inputs_valid else None,
    }
    result = dict(validation)
    result["cost_cap_validation"] = cap_report
    result["valid"] = bool(result.get("valid")) and bool(passed)
    if not passed:
        result["errors"] = list(result.get("errors", [])) + ["MAX_COST_PER_KG_AS_FED_EXCEEDED"]
    return result


def _analysis(
    request: Any,
    result: Any,
    report: Any,
    *,
    ratio_values: dict[str, float] | None = None,
) -> list[dict[str, Any]]:
    rows = []
    totals = dict(report.nutrient_totals)
    ratios = dict(result.ratio_values or {}) if ratio_values is None else dict(ratio_values)
    for requirement in request.requirements:
        if requirement.ratio_energy_nutrient_id:
            supply = ratios.get(f"{requirement.nutrient_id}/{requirement.ratio_energy_nutrient_id}")
        else:
            supply = totals.get(requirement.nutrient_id)
        lower_ok = requirement.lower is None or (supply is not None and supply >= requirement.lower - 1e-8)
        upper_ok = requirement.upper is None or (supply is not None and supply <= requirement.upper + 1e-8)
        rows.append({
            "nutrient_id": requirement.nutrient_id,
            "supply": float(supply) if supply is not None else None,
            "unit": requirement.unit,
            "basis": requirement.basis,
            "digestibility_system": requirement.digestibility_system,
            "energy_system": requirement.energy_system,
            "lower": requirement.lower,
            "upper": requirement.upper,
            "status": "WITHIN_RANGE" if lower_ok and upper_ok else "OUT_OF_RANGE",
            "source_id": requirement.provenance.source_id,
            "source_version": requirement.provenance.source_version,
            "source_hash": requirement.provenance.source_hash,
            "source_locator": requirement.provenance.locator,
        })
    return rows


def formulate_v163_preview(request: Any) -> dict[str, Any]:
    (
        FormulationError,
        V163Ingredient,
        NutrientConstraint,
        NutrientMeta,
        RatioConstraint,
        solve_least_cost,
        validate_formula,
    ) = _runtime()
    _validate_active_metadata(request)
    run_mode = "SCENARIO" if request.requirement_policy == "synthetic" else "OPERATIONAL"
    ingredients = _build_ingredients(request, run_mode, V163Ingredient, NutrientMeta)
    constraints, ratios = _build_constraints(request, NutrientConstraint, RatioConstraint)

    try:
        result = solve_least_cost(
            ingredients,
            constraints,
            ratio_constraints=ratios,
            run_mode=run_mode,
            max_cost_per_kg=request.max_cost_per_kg_as_fed,
            objective_name="MIN_COST",
        )
    except FormulationError as exc:
        raise V163AdapterError("V163_FORMULATION_INPUT_REJECTED", str(exc)) from exc

    base = {
        "result_class": "candidate_only",
        "engine": "Adineh v1.6.3 isolated preview",
        "engine_version": "1.6.3",
        "solver": "scipy.optimize.linprog(method=highs)",
        "solver_status": result.status,
        "solver_message": result.message,
        "run_mode": run_mode,
        "currency": request.currency,
        "cost_cap_per_kg_as_fed": request.max_cost_per_kg_as_fed,
        "production_eligible": False,
        "approval_required": True,
        "plant_feasibility": "NOT_ASSESSED",
        "warnings": [
            "v1.6.3 is connected in isolated preview mode; this result is a candidate, not an approved production formula.",
            "The API resolves approved requirements, same-tenant lot assays, active prices and ingredient-use policies before calling this adapter.",
            "This adapter currently accepts as-fed nutrient basis only; dry-matter requirements are blocked rather than silently converted.",
            "Feed-mill feasibility, pellet quality, mixing uniformity and field validation are not assessed by this LP result.",
        ],
    }
    if request.strain_profile_id == "ARIAN":
        base["warnings"].append("ARIAN_PROXY_WARNING: the selected source profile is an explicitly acknowledged Ross 308 proxy, not an Arian-specific standard.")

    if result.status not in {"OPTIMAL", "OPTIMAL_SCENARIO"} or result.objective_cost_per_kg is None:
        return {**base, "status": "NO_CANDIDATE", "candidate": None, "inclusions": {}, "cost_per_kg_as_fed": None}

    fractions = {str(key): float(value) for key, value in result.inclusion_fraction.items()}
    expected_ingredient_ids = {item.ingredient_id for item in request.ingredients}
    if set(fractions) != expected_ingredient_ids:
        raise V163AdapterError(
            "V163_INCLUSION_VECTOR_MISMATCH",
            "The isolated solver returned an inclusion vector that does not match the resolved ingredient snapshot.",
        )
    if result.objective_name != "MIN_COST":
        raise V163AdapterError(
            "V163_OBJECTIVE_NAME_MISMATCH",
            "The isolated solver did not return the requested MIN_COST objective.",
        )
    if result.cost_currency != request.currency:
        raise V163AdapterError(
            "V163_COST_CURRENCY_MISMATCH",
            "The isolated solver currency does not match the resolved request currency.",
        )
    if result.cost_cap_per_kg != request.max_cost_per_kg_as_fed:
        raise V163AdapterError(
            "V163_COST_CAP_MISMATCH",
            "The isolated solver did not preserve the requested hard cost cap.",
        )
    cost = float(sum(fractions[item.ingredient_id] * item.cost_per_kg for item in request.ingredients))
    if not math.isclose(float(result.objective_cost_per_kg), cost, rel_tol=1e-8, abs_tol=1e-8):
        raise V163AdapterError(
            "V163_OBJECTIVE_COST_MISMATCH",
            "The solver-reported feed cost does not match the independently recomputed ingredient cost.",
        )
    if result.objective_value is None or not math.isclose(float(result.objective_value), cost, rel_tol=1e-8, abs_tol=1e-8):
        raise V163AdapterError(
            "V163_OBJECTIVE_VALUE_MISMATCH",
            "The MIN_COST objective value does not match the independently recomputed feed cost.",
        )
    v163_raw = _v163_validate(fractions, ingredients, constraints, ratios, validate_formula)
    raw_active = independently_validate(
        {"currency": request.currency, "inclusions": fractions, "cost_per_kg_as_fed": cost},
        request.ingredients,
        request.requirements,
        currency=request.currency,
        tolerance=1e-8,
    )
    independent_validation = _attach_cost_cap_validation(
        _active_validation_payload(raw_active, v163_raw), cost, request.max_cost_per_kg_as_fed
    )
    costs = np.asarray([item.cost_per_kg for item in request.ingredients], dtype=float)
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
            trial[item.ingredient_id] * item.cost_per_kg
            for item in request.ingredients
        ))
        trial_active = independently_validate(
            {"currency": request.currency, "inclusions": trial, "cost_per_kg_as_fed": trial_cost},
            request.ingredients,
            request.requirements,
            currency=request.currency,
            tolerance=1e-8,
        )
        trial_v163 = _v163_validate(
            trial, ingredients, constraints, ratios, validate_formula
        )
        trial_validation = _attach_cost_cap_validation(
            _active_validation_payload(trial_active, trial_v163),
            trial_cost, request.max_cost_per_kg_as_fed,
        )
        rounded, rounded_cost, rounded_validation = trial, trial_cost, trial_validation
        rounding_decimals_used = precision
        if trial_validation["valid"]:
            break

        repaired = _milp_rounding_repair(request, costs, precision)
        if repaired is not None:
            repaired_fractions, repaired_cost, repaired_active = repaired
            repaired_v163 = _v163_validate(
                repaired_fractions, ingredients, constraints, ratios, validate_formula
            )
            repaired_validation = _attach_cost_cap_validation(
                _active_validation_payload(repaired_active, repaired_v163),
                repaired_cost, request.max_cost_per_kg_as_fed,
            )
            if repaired_validation["valid"]:
                rounded = repaired_fractions
                rounded_cost = repaired_cost
                rounded_validation = repaired_validation
                rounding_decimals_used = precision
                rounding_repair_used = True
                break

    assert rounded is not None and rounded_cost is not None and rounded_validation is not None
    v163_rounded = _v163_validate(rounded, ingredients, constraints, ratios, validate_formula)
    rounded_active = independently_validate(
        {"currency": request.currency, "inclusions": rounded, "cost_per_kg_as_fed": rounded_cost},
        request.ingredients,
        request.requirements,
        currency=request.currency,
        tolerance=1e-8,
    )
    rounded_validation = _attach_cost_cap_validation(
        _active_validation_payload(rounded_active, v163_rounded),
        rounded_cost, request.max_cost_per_kg_as_fed,
    )
    rounding_impact = _rounding_impact(
        fractions, rounded, request.ingredients, request.requirements
    )
    rounded_ratio_values: dict[str, float] = {}
    for requirement in request.requirements:
        if not requirement.ratio_energy_nutrient_id:
            continue
        numerator_supply = sum(
            rounded[item.ingredient_id] * float(item.nutrients[requirement.nutrient_id].value)
            for item in request.ingredients
        )
        denominator_supply = sum(
            rounded[item.ingredient_id] * float(item.nutrients[requirement.ratio_energy_nutrient_id].value)
            for item in request.ingredients
        )
        if denominator_supply > 0:
            rounded_ratio_values[
                f"{requirement.nutrient_id}/{requirement.ratio_energy_nutrient_id}"
            ] = 1000.0 * numerator_supply / denominator_supply

    status = "CANDIDATE_NOT_APPROVED"
    if not independent_validation["valid"]:
        status = "CANDIDATE_REJECTED_BY_INDEPENDENT_VALIDATOR"
    elif not rounded_validation["valid"]:
        status = "CANDIDATE_REQUIRES_PRECISION_OR_REFORMULATION"

    return {
        **base,
        "status": status,
        "cost_per_kg_as_fed": cost,
        "solver_reported_cost_per_kg": float(result.objective_cost_per_kg),
        "solver_objective_value": float(result.objective_value),
        "solver_objective_name": result.objective_name,
        "solver_cost_currency": result.cost_currency,
        "solver_cost_cap_per_kg": result.cost_cap_per_kg,
        "inclusions": fractions,
        "unrounded_inclusions": fractions,
        "rounded_inclusions": rounded,
        "final_inclusions": rounded,
        "rounded_cost_per_kg_as_fed": rounded_cost,
        "cost_cap_per_kg_as_fed": request.max_cost_per_kg_as_fed,
        "final_cost_per_kg_as_fed": rounded_cost,
        "rounding_decimals_used": rounding_decimals_used,
        "rounding_repair_used": rounding_repair_used,
        "rounding_impact": rounding_impact,
        "rounding_policy": {
            "requested_fraction_decimals": request.decimals,
            "used_fraction_decimals": rounding_decimals_used,
            "grid_step_fraction": 10 ** (-rounding_decimals_used),
            "grid_step_percentage_points": 100 * (10 ** (-rounding_decimals_used)),
            "nutrient_tolerance_relaxed": False,
            "independent_validation_tolerance": 1e-8,
            "cost_cap_is_hard_constraint": request.max_cost_per_kg_as_fed is not None,
            "critical_rule": "No rounded candidate is accepted unless both independent validators pass every original nutrient, ratio, mass-balance, inclusion-bound and configured cost-cap constraint.",
        },
        "nutrient_totals": dict(v163_rounded.nutrient_totals),
        "ratio_values": rounded_ratio_values,
        "unrounded_nutrient_totals": dict(result.nutrient_totals or {}),
        "unrounded_ratio_values": dict(result.ratio_values or {}),
        "analysis": _analysis(
            request, result, v163_rounded, ratio_values=rounded_ratio_values
        ),
        "independent_validation": independent_validation,
        "rounded_validation": rounded_validation,
        "v163_sensitivity_report": result.sensitivity_report,
        "approval_required": True,
        "production_eligible": False,
    }
