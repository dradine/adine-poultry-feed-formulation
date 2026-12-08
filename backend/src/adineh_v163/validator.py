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
) -> dict:
    if not inclusions:
        raise ValueError("inclusions cannot be empty")
    if (
        isinstance(batch_kg, bool) or not math.isfinite(batch_kg) or batch_kg <= 0
        or isinstance(scale_increment_kg, bool) or not math.isfinite(scale_increment_kg) or scale_increment_kg <= 0
        or isinstance(tolerance_fraction, bool) or not math.isfinite(tolerance_fraction) or tolerance_fraction < 0
    ):
        raise ValueError("batch, scale increment and tolerance must be finite and positive/non-negative")
    if any(isinstance(v, bool) or not math.isfinite(v) or v < 0 for v in inclusions.values()):
        raise ValueError("all inclusion fractions must be finite and >=0")
    total_fraction = sum(inclusions.values())
    if not math.isclose(total_fraction, 1.0, rel_tol=0.0, abs_tol=1e-8):
        raise ValueError(f"input formula mass fraction must equal 1.0; got {total_fraction}")

    raw_units = {k: (v * batch_kg) / scale_increment_kg for k, v in inclusions.items()}
    units = {k: math.floor(v) for k, v in raw_units.items()}
    target_units = int(round(batch_kg / scale_increment_kg))
    remaining = target_units - sum(units.values())
    remainders = sorted(
        ((raw_units[k] - units[k], k) for k in units),
        key=lambda x: (-x[0], x[1]),
    )
    if remaining > 0:
        for i in range(remaining):
            units[remainders[i % len(remainders)][1]] += 1
    elif remaining < 0:
        for _, k in sorted(remainders, key=lambda x: (x[0], x[1])):
            while remaining < 0 and units[k] > 0:
                units[k] -= 1
                remaining += 1
    amounts = {k: units[k] * scale_increment_kg for k in units}
    actual = sum(amounts.values())
    error = abs(actual - batch_kg) / batch_kg
    return {
        "amounts_kg": amounts,
        "actual_batch_kg": actual,
        "requested_batch_kg": batch_kg,
        "relative_mass_error": error,
        "passed": error <= tolerance_fraction,
        "rounding_method": "largest_remainder_to_nearest_scale_increment",
    }
