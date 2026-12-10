"""Independent post-solver validator; recomputes mass/nutrient balance without solver internals."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping
import math


@dataclass(frozen=True)
class ValidationReport:
    passed: bool
    errors: tuple[str, ...]
    mass_fraction: float
    nutrient_totals: Mapping[str, float]


def validate_formula(
    inclusions: Mapping[str, float],
    ingredient_nutrients: Mapping[str, Mapping[str, float]],
    constraints: Mapping[str, tuple[float | None, float | None]],
    tol: float = 1e-8,
    inclusion_bounds: Mapping[str, tuple[float, float]] | None = None,
    ratio_constraints: tuple[tuple[str, str, float, float], ...] = (),
    nutrient_metadata: Mapping[str, Mapping[str, object]] | None = None,
    constraint_metadata: Mapping[str, object] | None = None,
    require_metadata: bool = True,
    ratio_metadata: Mapping[str, Mapping[str, object]] | None = None,
) -> ValidationReport:
    errors: list[str] = []
    if not inclusions:
        errors.append("empty formula")
    if isinstance(tol, bool) or not isinstance(tol, (int, float)) or not math.isfinite(tol) or tol < 0:
        errors.append("tolerance must be finite and >=0")
        tol = 0.0
    if set(inclusions) != set(ingredient_nutrients):
        errors.append("ingredient key mismatch")
    for k, v in inclusions.items():
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0:
            errors.append(f"{k}: invalid inclusion")
    total = sum(v for v in inclusions.values() if isinstance(v, (int, float)) and math.isfinite(v))
    if abs(total - 1.0) > tol:
        errors.append(f"mass balance {total} != 1")

    for ing, bounds in (inclusion_bounds or {}).items():
        if ing not in inclusions:
            errors.append(f"{ing}: inclusion bound references missing ingredient")
            continue
        if len(bounds) != 2:
            errors.append(f"{ing}: inclusion bounds must contain min and max")
            continue
        lo, hi = bounds
        if (
            isinstance(lo, bool) or isinstance(hi, bool)
            or not math.isfinite(lo) or not math.isfinite(hi)
            or not 0 <= lo <= hi <= 1
        ):
            errors.append(f"{ing}: invalid inclusion bounds")
        elif inclusions[ing] < lo - tol or inclusions[ing] > hi + tol:
            errors.append(f"{ing}: inclusion {inclusions[ing]} outside [{lo},{hi}]")

    totals: dict[str, float] = {}
    if not constraints and not ratio_constraints:
        errors.append('at least one nutrient or ratio constraint is required')
    nutrients_to_compute = set(constraints)
    for rc in ratio_constraints:
        if len(rc) in (4, 5):
            nutrients_to_compute.update((rc[0], rc[1]))
    for nutrient in sorted(nutrients_to_compute): 
        has_constraint = nutrient in constraints
        limits = constraints.get(nutrient, (None, None))
        if has_constraint and (not isinstance(limits, (tuple, list)) or len(limits) != 2):
            errors.append(f"{nutrient}: constraint must be (minimum, maximum)")
            continue
        lo, hi = limits
        if has_constraint and lo is None and hi is None:
            errors.append(f"{nutrient}: at least one constraint bound is required")
            continue
        for label, value in (("minimum", lo), ("maximum", hi)):
            if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0):
                errors.append(f"{nutrient}: invalid {label}")
        if lo is not None and hi is not None and (math.isfinite(lo) and math.isfinite(hi)) and lo > hi:
            errors.append(f"{nutrient}: minimum exceeds maximum")

        if require_metadata and has_constraint:
            if nutrient_metadata is None or constraint_metadata is None:
                errors.append(f"{nutrient}: nutrient metadata is required")
            elif nutrient not in constraint_metadata:
                errors.append(f"{nutrient}: target metadata missing")
        target_meta = None if constraint_metadata is None else constraint_metadata.get(nutrient)

        total_n = 0.0
        for ing, frac in inclusions.items():
            profile = ingredient_nutrients.get(ing)
            if profile is None or nutrient not in profile:
                errors.append(f"missing {nutrient} for {ing}")
                continue
            v = profile[nutrient]
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0:
                errors.append(f"invalid {nutrient} for {ing}")
                continue
            if require_metadata and nutrient_metadata is not None:
                ing_meta = nutrient_metadata.get(ing, {}).get(nutrient)
                if ing_meta is None:
                    errors.append(f"{ing}: metadata missing for {nutrient}")
                elif target_meta is not None:
                    key = lambda m: (getattr(m, "unit", None), getattr(m, "basis", None), getattr(m, "system_id", None))
                    if key(ing_meta) != key(target_meta):
                        errors.append(f"{ing}/{nutrient}: unit/basis/system mismatch")
            total_n += frac * v
        totals[nutrient] = total_n
        if lo is not None and math.isfinite(lo) and total_n + tol < lo:
            errors.append(f"{nutrient}: {total_n} below {lo}")
        if hi is not None and math.isfinite(hi) and total_n - tol > hi:
            errors.append(f"{nutrient}: {total_n} above {hi}")

    if require_metadata and ratio_constraints and nutrient_metadata is None:
        errors.append('ratio nutrient metadata is required')
    for rc in ratio_constraints:
        if len(rc) not in (4, 5):
            errors.append("ratio constraint must contain numerator, denominator, minimum ratio, denominator minimum and optional maximum ratio")
            continue
        numerator, denominator, min_ratio, denominator_min = rc[:4]
        max_ratio = rc[4] if len(rc) == 5 else None
        if (
            isinstance(min_ratio, bool) or not isinstance(min_ratio, (int, float)) or not math.isfinite(min_ratio) or min_ratio < 0
            or isinstance(denominator_min, bool) or not isinstance(denominator_min, (int, float)) or not math.isfinite(denominator_min) or denominator_min <= 0
            or (max_ratio is not None and (isinstance(max_ratio, bool) or not isinstance(max_ratio, (int, float)) or not math.isfinite(max_ratio) or max_ratio < min_ratio))
        ):
            errors.append(f"ratio {numerator}/{denominator}: invalid ratio bounds")
            continue
        den = totals.get(denominator)
        num = totals.get(numerator)
        if den is None or num is None:
            errors.append(f"ratio {numerator}/{denominator}: missing nutrient total")
        elif den <= denominator_min:
            errors.append(f"ratio {numerator}/{denominator}: denominator not positive/above epsilon")
        else:
            observed_ratio = num / den
            if observed_ratio + tol < min_ratio:
                errors.append(f"ratio {numerator}/{denominator}: {observed_ratio} below {min_ratio}")
            if max_ratio is not None and observed_ratio - tol > max_ratio:
                errors.append(f"ratio {numerator}/{denominator}: {observed_ratio} above {max_ratio}")
        if require_metadata and nutrient_metadata is not None:
            expected = (ratio_metadata or {}).get(f"{numerator}/{denominator}")
            for ing in inclusions:
                profile = nutrient_metadata.get(ing, {})
                nmeta, dmeta = profile.get(numerator), profile.get(denominator)
                if nmeta is None or dmeta is None:
                    errors.append(f"{ing}: ratio metadata missing for {numerator}/{denominator}")
                elif expected:
                    n_expected = expected.get("numerator", {})
                    d_expected = expected.get("denominator", {})
                    if (getattr(nmeta, "unit", None), getattr(nmeta, "basis", None), getattr(nmeta, "system_id", None)) != (n_expected.get("unit"), n_expected.get("basis"), n_expected.get("system_id")):
                        errors.append(f"{ing}: ratio numerator unit/basis/system mismatch")
                    if (getattr(dmeta, "unit", None), getattr(dmeta, "basis", None), getattr(dmeta, "system_id", None)) != (d_expected.get("unit"), d_expected.get("basis"), d_expected.get("system_id")):
                        errors.append(f"{ing}: ratio denominator unit/basis/system mismatch")
                elif (
                    getattr(nmeta, "unit", None), getattr(nmeta, "basis", None), getattr(nmeta, "system_id", None)
                ) != (
                    getattr(dmeta, "unit", None), getattr(dmeta, "basis", None), getattr(dmeta, "system_id", None)
                ):
                    errors.append(f"{ing}: ratio numerator/denominator unit/basis/system mismatch")

    return ValidationReport(not errors, tuple(errors), total, totals)


def validate_rounded_batch(
    inclusions: Mapping[str, float],
    batch_kg: float,
    scale_increment_kg: float,
    tolerance_fraction: float = 0.001,
    *,
    ingredient_nutrients: Mapping[str, Mapping[str, float]] | None = None,
    nutrient_constraints: Mapping[str, tuple[float | None, float | None]] | None = None,
    ratio_constraints: tuple[tuple, ...] = (),
    inclusion_bounds: Mapping[str, tuple[float, float]] | None = None,
    micro_dose_min_kg: Mapping[str, float] | None = None,
) -> dict:
    """Quantize a batch on the plant scale grid and, when supplied, preserve every
    nutrient/ratio/inclusion constraint using an integer optimization repair.

    Without nutrient profiles this is deliberately reported as MASS_ONLY: it is
    not a nutritional release check. With nutrient profiles, no constraint is
    relaxed and a missing MILP solver fails closed.
    """
    if not isinstance(inclusions, Mapping) or not inclusions:
        raise ValueError("inclusions cannot be empty")
    numeric = (batch_kg, scale_increment_kg, tolerance_fraction)
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in numeric):
        raise ValueError("batch, scale increment and tolerance must be finite numbers")
    if batch_kg <= 0 or scale_increment_kg <= 0 or tolerance_fraction < 0:
        raise ValueError("batch and scale increment must be positive; tolerance must be non-negative")
    if any(not isinstance(k, str) or not k.strip() or isinstance(v, bool)
           or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0
           for k, v in inclusions.items()):
        raise ValueError("all inclusion fractions must be finite and >=0")
    total_fraction = sum(inclusions.values())
    if not math.isclose(total_fraction, 1.0, rel_tol=0.0, abs_tol=1e-8):
        raise ValueError(f"input formula mass fraction must equal 1.0; got {total_fraction}")

    ids = list(inclusions)
    n = len(ids)
    raw_units = {k: inclusions[k] * batch_kg / scale_increment_kg for k in ids}
    target_units = int(round(batch_kg / scale_increment_kg))
    target_batch = target_units * scale_increment_kg
    mass_error = abs(target_batch - batch_kg) / batch_kg
    if mass_error > tolerance_fraction:
        raise ValueError("requested batch cannot be represented on the selected scale grid within mass tolerance")

    nutrient_aware = ingredient_nutrients is not None or nutrient_constraints is not None
    if nutrient_aware:
        if ingredient_nutrients is None or nutrient_constraints is None or not nutrient_constraints:
            raise ValueError("nutrient-aware rounding requires ingredient nutrient profiles and non-empty nutrient constraints")
        if set(ingredient_nutrients) != set(ids):
            raise ValueError("ingredient nutrient profile keys must exactly match formula ingredients")
        for nutrient, limits in nutrient_constraints.items():
            if not isinstance(limits, (tuple, list)) or len(limits) != 2:
                raise ValueError(f"{nutrient}: nutrient constraint must be (minimum, maximum)")
            lo, hi = limits
            if lo is None and hi is None:
                raise ValueError(f"{nutrient}: at least one nutrient bound is required")
            if (lo is not None and (isinstance(lo, bool) or not isinstance(lo, (int, float)) or not math.isfinite(lo))) or \
               (hi is not None and (isinstance(hi, bool) or not isinstance(hi, (int, float)) or not math.isfinite(hi))):
                raise ValueError(f"{nutrient}: nutrient bounds must be finite numbers or None")
            if lo is not None and hi is not None and lo > hi:
                raise ValueError(f"{nutrient}: minimum exceeds maximum")
            for ing in ids:
                profile = ingredient_nutrients[ing]
                if nutrient not in profile:
                    raise ValueError(f"{ing}: missing nutrient {nutrient}")
                value = profile[nutrient]
                if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
                    raise ValueError(f"{ing}/{nutrient}: nutrient value must be finite and >=0")
        for ing, bounds in (inclusion_bounds or {}).items():
            if ing not in inclusions or len(bounds) != 2:
                raise ValueError(f"{ing}: invalid inclusion bound reference")
            lo, hi = bounds
            if any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) for x in (lo, hi)) or not 0 <= lo <= hi <= 1:
                raise ValueError(f"{ing}: invalid inclusion bounds")
        micro_dose_min_kg = dict(micro_dose_min_kg or {})
        for ing, minimum in micro_dose_min_kg.items():
            if ing not in inclusions or isinstance(minimum, bool) or not isinstance(minimum, (int, float)) or not math.isfinite(minimum) or minimum < 0:
                raise ValueError(f"{ing}: invalid micro-dose minimum")

        # Integer variables are scale increments per ingredient; continuous
        # auxiliaries linearize weighted absolute deviation from the LP solution.
        try:
            import numpy as np
            from scipy.optimize import Bounds, LinearConstraint, milp
        except Exception as exc:
            raise RuntimeError("scipy.optimize.milp and numpy are required for nutrient-aware batch rounding") from exc

        rows, lower, upper = [], [], []
        mass_row = [1.0] * n + [0.0] * n
        rows.append(mass_row); lower.append(float(target_units)); upper.append(float(target_units))
        for j, ing in enumerate(ids):
            row = [0.0] * (2 * n); row[j] = 1.0; row[n + j] = -1.0
            rows.append(row); lower.append(-np.inf); upper.append(raw_units[ing])
            row = [0.0] * (2 * n); row[j] = -1.0; row[n + j] = -1.0
            rows.append(row); lower.append(-np.inf); upper.append(-raw_units[ing])

        scale_fraction = scale_increment_kg / batch_kg
        for nutrient, (lo, hi) in nutrient_constraints.items():
            row = [ingredient_nutrients[ing][nutrient] * scale_fraction for ing in ids] + [0.0] * n
            rows.append(row); lower.append(-np.inf if lo is None else float(lo)); upper.append(np.inf if hi is None else float(hi))

        for rc in ratio_constraints:
            if len(rc) not in (4, 5):
                raise ValueError("ratio constraint must be (numerator, denominator, minimum, denominator_minimum[, maximum])")
            numerator, denominator, min_ratio, denominator_min = rc[:4]
            max_ratio = rc[4] if len(rc) == 5 else None
            if numerator not in nutrient_constraints and numerator not in {x for p in ingredient_nutrients.values() for x in p}:
                raise ValueError(f"ratio numerator {numerator} missing")
            if denominator not in nutrient_constraints and denominator not in {x for p in ingredient_nutrients.values() for x in p}:
                raise ValueError(f"ratio denominator {denominator} missing")
            for ing in ids:
                if numerator not in ingredient_nutrients[ing] or denominator not in ingredient_nutrients[ing]:
                    raise ValueError(f"{ing}: ratio nutrient profile missing")
            if (isinstance(min_ratio, bool) or not isinstance(min_ratio, (int, float)) or not math.isfinite(min_ratio) or min_ratio < 0
                or isinstance(denominator_min, bool) or not isinstance(denominator_min, (int, float)) or not math.isfinite(denominator_min) or denominator_min <= 0
                or (max_ratio is not None and (isinstance(max_ratio, bool) or not isinstance(max_ratio, (int, float)) or not math.isfinite(max_ratio) or max_ratio < min_ratio))):
                raise ValueError("invalid ratio constraint bounds")
            den_row = [ingredient_nutrients[ing][denominator] * scale_fraction for ing in ids] + [0.0] * n
            num_row = [ingredient_nutrients[ing][numerator] * scale_fraction for ing in ids] + [0.0] * n
            row = [a - min_ratio * b for a, b in zip(num_row, den_row)]
            rows.append(row); lower.append(0.0); upper.append(np.inf)
            rows.append(den_row); lower.append(float(denominator_min)); upper.append(np.inf)
            if max_ratio is not None:
                row = [max_ratio * b - a for a, b in zip(num_row, den_row)]
                rows.append(row); lower.append(0.0); upper.append(np.inf)

        variable_lower, variable_upper = [], []
        for ing in ids:
            lo, hi = (inclusion_bounds or {}).get(ing, (0.0, 1.0))
            if inclusions[ing] > 0:
                lo = max(lo, scale_increment_kg / batch_kg, micro_dose_min_kg.get(ing, 0.0) / batch_kg)
            variable_lower.append(math.ceil(lo * batch_kg / scale_increment_kg - 1e-12))
            variable_upper.append(math.floor(hi * batch_kg / scale_increment_kg + 1e-12))
        variable_lower += [0.0] * n
        variable_upper += [np.inf] * n
        weights = [1.0 / max(raw_units[ing], 1.0) for ing in ids] + [0.0] * n
        integrality = [1] * n + [0] * n
        result = milp(
            c=np.asarray(weights, dtype=float),
            integrality=np.asarray(integrality, dtype=int),
            bounds=Bounds(np.asarray(variable_lower), np.asarray(variable_upper)),
            constraints=LinearConstraint(np.asarray(rows, dtype=float), np.asarray(lower), np.asarray(upper)),
            options={"presolve": True},
        )
        if not result.success or result.x is None:
            return {
                "amounts_kg": {}, "actual_batch_kg": 0.0, "requested_batch_kg": batch_kg,
                "relative_mass_error": math.inf, "passed": False,
                "validation_scope": "NUTRIENT_AND_MASS", "rounding_method": "integer_milp_repair",
                "errors": [f"no feasible scale-grid formulation preserves all hard constraints: {result.message}"],
            }
        units = {ing: int(round(result.x[i])) for i, ing in enumerate(ids)}
        method = "integer_milp_nutrient_aware"
    else:
        units = {k: math.floor(raw_units[k]) for k in ids}
        remaining = target_units - sum(units.values())
        remainders = sorted(((raw_units[k] - units[k], k) for k in ids), key=lambda x: (-x[0], x[1]))
        if remaining > 0:
            for i in range(remaining):
                units[remainders[i % len(remainders)][1]] += 1
        elif remaining < 0:
            for _, k in sorted(remainders, key=lambda x: (x[0], x[1])):
                while remaining < 0 and units[k] > 0:
                    units[k] -= 1
                    remaining += 1
        method = "largest_remainder_mass_only"

    amounts = {k: units[k] * scale_increment_kg for k in ids}
    actual = sum(amounts.values())
    error = abs(actual - batch_kg) / batch_kg
    fractions = {k: amounts[k] / batch_kg for k in ids}
    nutrient_totals = {}
    ratio_values = {}
    errors = []
    if nutrient_aware:
        for nutrient, (lo, hi) in nutrient_constraints.items():
            total = sum(fractions[ing] * ingredient_nutrients[ing][nutrient] for ing in ids)
            nutrient_totals[nutrient] = total
            if lo is not None and total < lo - 1e-9:
                errors.append(f"{nutrient}: rounded total {total} below {lo}")
            if hi is not None and total > hi + 1e-9:
                errors.append(f"{nutrient}: rounded total {total} above {hi}")
        for rc in ratio_constraints:
            numerator, denominator, min_ratio, denominator_min = rc[:4]
            num = sum(fractions[ing] * ingredient_nutrients[ing][numerator] for ing in ids)
            den = sum(fractions[ing] * ingredient_nutrients[ing][denominator] for ing in ids)
            ratio = num / den if den > denominator_min else math.nan
            ratio_values[f"{numerator}/{denominator}"] = ratio
            if not math.isfinite(ratio) or ratio < min_ratio - 1e-9 or (len(rc) == 5 and ratio > rc[4] + 1e-9):
                errors.append(f"{numerator}/{denominator}: rounded ratio outside hard limits")
        for ing, (lo, hi) in (inclusion_bounds or {}).items():
            if fractions[ing] < lo - 1e-9 or fractions[ing] > hi + 1e-9:
                errors.append(f"{ing}: rounded inclusion outside [{lo},{hi}]")
        for ing, minimum in (micro_dose_min_kg or {}).items():
            if amounts[ing] > 0 and amounts[ing] < minimum - 1e-9:
                errors.append(f"{ing}: rounded dose below minimum {minimum} kg")
            if inclusions[ing] > 0 and amounts[ing] == 0:
                errors.append(f"{ing}: positive inclusion rounded to zero")
    if error > tolerance_fraction:
        errors.append("rounded batch mass error exceeds tolerance")
    impacts = {}
    for ing in ids:
        delta = fractions[ing] - inclusions[ing]
        impacts[ing] = {
            "delta_fraction": delta,
            "delta_percentage_points": delta * 100.0,
            "relative_dose_change_pct": (delta / inclusions[ing] * 100.0) if inclusions[ing] > 0 else None,
        }
    return {
        "amounts_kg": amounts, "actual_batch_kg": actual, "requested_batch_kg": batch_kg,
        "relative_mass_error": error, "passed": not errors,
        "validation_scope": "NUTRIENT_AND_MASS" if nutrient_aware else "MASS_ONLY",
        "rounding_method": method, "nutrient_totals": nutrient_totals,
        "ratio_values": ratio_values, "rounding_impact": impacts, "errors": errors,
    }
