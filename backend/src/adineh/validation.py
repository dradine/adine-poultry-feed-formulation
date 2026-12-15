from __future__ import annotations

"""Separately maintained post-solver validator.

This module intentionally has no dependency on the optimizer or its matrix builder.
It recomputes mass balance, ingredient bounds, nutrient/ratio supply and objective
from the validated input snapshots without importing optimizer internals.
"""

import math
import re

from .errors import InputValidationError, MissingNutrientError, MetadataMismatchError


# Must match the default denominator guard in adineh_v163.formulation.RatioConstraint.
RATIO_DENOMINATOR_MINIMUM = 1e-9


def _finite(value: float, label: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise InputValidationError(f"{label} must be finite") from exc
    if not math.isfinite(result):
        raise InputValidationError(f"{label} must be finite")
    return result


def independently_validate(candidate, ingredients, requirements, *, currency, tolerance=1e-8):
    """Independent post-solver recomputation from the original snapshots.

    This deliberately does not call the solver matrix builder, `_validate_vector`,
    or `_analyze_vector`. It recomputes mass balance, ingredient bounds, metadata,
    nutrient supply and cost from source records.
    """
    tolerance_value = _finite(tolerance, "validator tolerance")
    if tolerance_value < 0:
        raise InputValidationError("Validator tolerance must be non-negative")
    if not isinstance(candidate, dict):
        raise InputValidationError("Candidate must be an object")
    if candidate.get("currency") != currency:
        raise InputValidationError("Candidate currency mismatch")
    ingredient_ids = [item.ingredient_id for item in ingredients]
    if len(ingredient_ids) != len(set(ingredient_ids)):
        raise InputValidationError("Independent validator: ingredient identifiers must be unique")
    requirement_ids = [item.nutrient_id for item in requirements]
    if len(requirement_ids) != len(set(requirement_ids)):
        raise InputValidationError("Independent validator: requirement identifiers must be unique")
    fractions = candidate.get("inclusions")
    if not isinstance(fractions, dict):
        raise InputValidationError("Candidate inclusion vector is missing")
    by_id = {i.ingredient_id: i for i in ingredients}
    if set(fractions) != set(by_id):
        raise InputValidationError("Candidate ingredient set differs from validation snapshot")

    checked_fractions = {}
    for iid, ing in by_id.items():
        value = _finite(fractions[iid], f"candidate inclusion {iid}")
        if value < -tolerance_value or value > 1.0 + tolerance_value:
            raise InputValidationError(f"Candidate inclusion outside [0,1]: {iid}")
        minimum = _finite(ing.min_inclusion, f"minimum inclusion {iid}")
        maximum = _finite(ing.max_inclusion, f"maximum inclusion {iid}")
        if minimum < 0 or maximum > 1 or minimum > maximum:
            raise InputValidationError(f"Independent validator: invalid ingredient bounds for {iid}")
        if value < minimum - tolerance_value or value > maximum + tolerance_value:
            raise InputValidationError(f"Candidate ingredient bound violation: {iid}")
        checked_fractions[iid] = value

    total = sum(checked_fractions.values())
    if abs(total - 1.0) > tolerance_value:
        raise InputValidationError(f"Independent mass-balance failure: {total}")

    nutrient_checks = []
    for req in requirements:
        if req.lower is None and req.upper is None:
            raise InputValidationError(f"Independent validator: missing bounds for {req.nutrient_id}")
        lower = None if req.lower is None else _finite(req.lower, f"lower bound {req.nutrient_id}")
        upper = None if req.upper is None else _finite(req.upper, f"upper bound {req.nutrient_id}")
        if (lower is not None and lower < 0) or (upper is not None and upper < 0):
            raise InputValidationError(f"Independent validator: negative requirement bound for {req.nutrient_id}")
        if lower is not None and upper is not None and lower > upper:
            raise InputValidationError(f"Independent validator: inverted bounds for {req.nutrient_id}")
        if req.ratio_energy_nutrient_id:
            raw_unit = str(req.unit).strip().lower()
            normalized_unit = re.sub(r"[\s_]+", "", raw_unit)
            numerator_unit = str(req.ratio_numerator_unit or "")
            numerator_symbol = numerator_unit.split("/", 1)[0].strip().lower()
            energy_system = str(req.energy_system or "").strip().lower()
            expected_base = f"{numerator_symbol}/1000kcal" if numerator_symbol else ""
            allowed_units = {expected_base, f"{expected_base}{energy_system}"} if expected_base else set()
            if (
                not numerator_symbol
                or energy_system not in {"me", "ame", "amen", "ne"}
                or normalized_unit not in allowed_units
                or str(req.ratio_denominator_unit or "").strip().lower() != "kcal/kg"
            ):
                raise MetadataMismatchError(
                    f"Independent validator: unsupported ratio unit {req.unit!r}; "
                    "expected mass/1000kcal with an optional matching energy-system label."
                )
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
                numerator_value = _finite(rec.value, "independent ratio numerator")
                energy_value = _finite(energy.value, "independent ratio denominator")
                if numerator_value < 0 or energy_value < 0:
                    raise InputValidationError("Independent validator found negative ratio nutrient or energy")
                numerator_supply += checked_fractions[iid] * numerator_value
                denominator_supply += checked_fractions[iid] * energy_value
            else:
                expected_meta = (req.unit, req.basis, req.digestibility_system, req.energy_system)
                actual_meta = (rec.unit, rec.basis, rec.digestibility_system, rec.energy_system)
                if actual_meta != expected_meta:
                    raise MetadataMismatchError(f"Independent validator metadata mismatch for {req.nutrient_id} in {iid}")
                concentration = _finite(rec.value, f"independent nutrient {req.nutrient_id}/{iid}")
                if concentration < 0:
                    raise InputValidationError("Independent validator found negative concentration")
                supply += checked_fractions[iid] * concentration
        if req.ratio_energy_nutrient_id:
            denominator_ok = denominator_supply >= RATIO_DENOMINATOR_MINIMUM
            supply = (
                1000.0 * numerator_supply / denominator_supply
                if denominator_supply > 0
                else 0.0
            )
        else:
            denominator_ok = True
        lower_ok = lower is None or supply >= lower - tolerance_value
        upper_ok = upper is None or supply <= upper + tolerance_value
        nutrient_checks.append({
            "nutrient_id": req.nutrient_id,
            "supply": float(supply),
            "lower_ok": bool(lower_ok),
            "upper_ok": bool(upper_ok),
            "denominator_ok": bool(denominator_ok),
            "valid": bool(lower_ok and upper_ok and denominator_ok),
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
        ingredient_cost = _finite(ing.cost_per_kg, f"independent cost {iid}")
        if ingredient_cost < 0:
            raise InputValidationError("Independent validator found negative ingredient cost")
        recomputed_cost += fraction * ingredient_cost
    supplied_cost = _finite(candidate.get("cost_per_kg_as_fed"), "candidate cost")
    if supplied_cost < 0:
        raise InputValidationError("Independent validator found negative candidate cost")
    if abs(recomputed_cost - supplied_cost) > tolerance_value * max(1.0, abs(recomputed_cost)):
        raise InputValidationError("Independent cost recomputation mismatch")

    return {
        "valid": all(x["valid"] for x in nutrient_checks),
        "mass_balance": float(total),
        "recomputed_cost": float(recomputed_cost),
        "nutrients": nutrient_checks,
    }

