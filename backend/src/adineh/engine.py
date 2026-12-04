from __future__ import annotations

import math
from typing import Any

import numpy as np
from scipy.optimize import linprog

from .errors import InputValidationError, MissingNutrientError, MetadataMismatchError
from .provenance import sha256_snapshot
from .schemas import FormulationRequest, Ingredient, NutrientRequirement, RationAnalysisRequest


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


def _require_metadata_match(ingredient: Ingredient, requirement: NutrientRequirement):
    rec = _nutrient(ingredient, requirement.nutrient_id)
    if requirement.ratio_energy_nutrient_id:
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
    if denominator <= 0:
        raise InputValidationError("Ratio denominator energy supply must be positive")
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
        else:
            coeff = [_require_metadata_match(ing, req).value for ing in request.ingredients]
            if req.lower is not None:
                A_ub.append([-v for v in coeff])
                b_ub.append(-req.lower)
            if req.upper is not None:
                A_ub.append(coeff)
                b_ub.append(req.upper)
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
        "inclusions": fractions,
        "analysis": _analyze_vector(fractions, request.ingredients, request.requirements),
    }
    validation = independently_validate(
        candidate, request.ingredients, request.requirements,
        currency=request.currency, tolerance=1e-8
    )
    rounded = {k: round(v, request.decimals) for k, v in fractions.items()}
    rounded_cost = float(sum(
        rounded[i.ingredient_id] * i.cost_per_kg for i in request.ingredients
    ))
    rounded_candidate = {
        "currency": request.currency,
        "inclusions": rounded,
        "cost_per_kg_as_fed": rounded_cost,
    }
    rounded_validation = independently_validate(
        rounded_candidate, request.ingredients, request.requirements,
        currency=request.currency, tolerance=1e-8
    )
    candidate["rounded_inclusions"] = rounded
    candidate["rounded_cost_per_kg_as_fed"] = rounded_cost
    candidate["rounded_validation"] = rounded_validation
    candidate["independent_validation"] = validation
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


def _analyze_vector(fractions, ingredients, requirements):
    results = []
    for req in requirements:
        supply = (_ratio_supply(fractions, ingredients, req) if req.ratio_energy_nutrient_id else sum(fractions[i.ingredient_id] * _requirement_value(i, req) for i in ingredients))
        results.append({
            "nutrient_id": req.nutrient_id, "supply": float(supply),
            "unit": req.unit, "basis": req.basis,
            "digestibility_system": req.digestibility_system,
            "energy_system": req.energy_system,
            "lower": req.lower, "upper": req.upper,
            "status": (
                "LOW" if req.lower is not None and supply < req.lower - 1e-8 else
                "HIGH" if req.upper is not None and supply > req.upper + 1e-8 else
                "WITHIN_RANGE"
            ),
            "source_id": req.provenance.source_id,
            "source_version": req.provenance.source_version,
            "source_hash": req.provenance.source_hash,
            "source_locator": req.provenance.locator
        })
    return {"status": "ANALYSIS_ONLY_NO_FORMULA_CHANGE", "mass_balance": sum(fractions.values()), "nutrients": results}


def _requirement_value(ingredient, req):
    return _requirement_meta_value(_requirement_record(ingredient, req))


def _requirement_record(ingredient, req):
    return _requirement_match(ingredient, req)


def _requirement_match(ingredient, req):
    rec = _nutrient(ingredient, req.nutrient_id)
    if req.ratio_energy_nutrient_id:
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


def independently_validate(candidate, ingredients, requirements, *, currency, tolerance=1e-8):
    """Independent post-solver recomputation from the original snapshots.

    This deliberately does not call the solver matrix builder, `_validate_vector`,
    or `_analyze_vector`. It recomputes mass balance, ingredient bounds, metadata,
    nutrient supply and cost from source records.
    """
    if candidate.get("currency") != currency:
        raise InputValidationError("Candidate currency mismatch")
    fractions = candidate.get("inclusions")
    if not isinstance(fractions, dict):
        raise InputValidationError("Candidate inclusion vector is missing")
    by_id = {i.ingredient_id: i for i in ingredients}
    if set(fractions) != set(by_id):
        raise InputValidationError("Candidate ingredient set differs from validation snapshot")

    checked_fractions = {}
    for iid, ing in by_id.items():
        value = _check_finite(fractions[iid], f"candidate inclusion {iid}")
        if value < -tolerance or value > 1.0 + tolerance:
            raise InputValidationError(f"Candidate inclusion outside [0,1]: {iid}")
        if value < ing.min_inclusion - tolerance or value > ing.max_inclusion + tolerance:
            raise InputValidationError(f"Candidate ingredient bound violation: {iid}")
        checked_fractions[iid] = value

    total = sum(checked_fractions.values())
    if abs(total - 1.0) > tolerance:
        raise InputValidationError(f"Independent mass-balance failure: {total}")

    nutrient_checks = []
    for req in requirements:
        supply = 0.0
        numerator_supply = 0.0
        denominator_supply = 0.0
        for iid, ing in by_id.items():
            rec = ing.nutrients.get(req.nutrient_id)
            if rec is None or rec.value is None:
                raise MissingNutrientError(f"Independent validator: missing {req.nutrient_id} for {iid}; unknown is not zero")
            if req.ratio_energy_nutrient_id:
                expected_num = (req.ratio_numerator_unit, req.basis, req.digestibility_system, None)
                actual_num = (rec.unit, rec.basis, rec.digestibility_system, rec.energy_system)
                if actual_num != expected_num:
                    raise MetadataMismatchError(f"Independent ratio numerator metadata mismatch for {req.nutrient_id} in {iid}")
                energy = ing.nutrients.get(req.ratio_energy_nutrient_id)
                if energy is None or energy.value is None:
                    raise MissingNutrientError(f"Independent validator: missing energy denominator for {iid}")
                expected_den = (req.ratio_denominator_unit, req.basis, "not_applicable", req.energy_system)
                actual_den = (energy.unit, energy.basis, energy.digestibility_system, energy.energy_system)
                if actual_den != expected_den:
                    raise MetadataMismatchError(f"Independent ratio energy metadata mismatch for {iid}")
                numerator_supply += checked_fractions[iid] * _check_finite(rec.value, "independent ratio numerator")
                denominator_supply += checked_fractions[iid] * _check_finite(energy.value, "independent ratio denominator")
            else:
                expected_meta = (req.unit, req.basis, req.digestibility_system, req.energy_system)
                actual_meta = (rec.unit, rec.basis, rec.digestibility_system, rec.energy_system)
                if actual_meta != expected_meta:
                    raise MetadataMismatchError(f"Independent validator metadata mismatch for {req.nutrient_id} in {iid}")
                concentration = _check_finite(rec.value, f"independent nutrient {req.nutrient_id}/{iid}")
                if concentration < 0:
                    raise InputValidationError("Independent validator found negative concentration")
                supply += checked_fractions[iid] * concentration
        if req.ratio_energy_nutrient_id:
            if denominator_supply <= 0:
                raise InputValidationError("Independent validator found non-positive ratio denominator")
            supply = 1000.0 * numerator_supply / denominator_supply
        lower_ok = req.lower is None or supply >= req.lower - tolerance
        upper_ok = req.upper is None or supply <= req.upper + tolerance
        nutrient_checks.append({
            "nutrient_id": req.nutrient_id,
            "supply": float(supply),
            "lower_ok": bool(lower_ok),
            "upper_ok": bool(upper_ok),
            "valid": bool(lower_ok and upper_ok),
            "unit": req.unit,
            "basis": req.basis,
            "source_id": req.provenance.source_id,
            "source_version": req.provenance.source_version,
            "source_hash": req.provenance.source_hash,
            "source_locator": req.provenance.locator,
        })

    recomputed_cost = 0.0
    for iid, fraction in checked_fractions.items():
        ing = by_id[iid]
        if ing.cost_currency != currency or ing.cost_basis != "per_kg_as_fed":
            raise InputValidationError("Independent validator cost metadata mismatch")
        recomputed_cost += fraction * _check_finite(ing.cost_per_kg, f"independent cost {iid}")
    supplied_cost = _check_finite(candidate.get("cost_per_kg_as_fed"), "candidate cost")
    if abs(recomputed_cost - supplied_cost) > tolerance * max(1.0, abs(recomputed_cost)):
        raise InputValidationError("Independent cost recomputation mismatch")

    return {
        "valid": all(x["valid"] for x in nutrient_checks),
        "mass_balance": float(total),
        "recomputed_cost": float(recomputed_cost),
        "nutrients": nutrient_checks,
    }


def formulate(request: FormulationRequest) -> dict:
    return _candidate_payload(request)


def request_snapshot_hash(request) -> str:
    return sha256_snapshot(request.model_dump(mode="json"))
