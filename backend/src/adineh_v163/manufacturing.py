"""Manufacturing feasibility gates for batch, scale and mixer precision."""
from __future__ import annotations

import math
from typing import Mapping
from .validator import validate_rounded_batch


def check_manufacturing(
    inclusions: dict[str, float],
    batch_kg: float,
    scale_increment_kg: float,
    min_batch_kg: float,
    max_batch_kg: float,
    micro_dose_min_kg: dict[str, float],
    measured_mixer_cv_pct: float | None,
    max_mixer_cv_pct: float | None,
    mass_tolerance_fraction: float = 0.001,
    *,
    ingredient_nutrients: Mapping[str, Mapping[str, float]] | None = None,
    nutrient_constraints: Mapping[str, tuple[float | None, float | None]] | None = None,
    ratio_constraints: tuple[tuple, ...] = (),
    inclusion_bounds: Mapping[str, tuple[float, float]] | None = None,
) -> dict:
    errors = []
    numeric = [batch_kg, scale_increment_kg, min_batch_kg, max_batch_kg, mass_tolerance_fraction]
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in numeric):
        return {"status": "BLOCKED", "errors": ["manufacturing numeric inputs must be finite"], "rounded_batch": None}
    if batch_kg <= 0 or scale_increment_kg <= 0 or min_batch_kg <= 0 or max_batch_kg < min_batch_kg:
        errors.append("invalid batch, scale increment or plant batch limits")
    if mass_tolerance_fraction < 0:
        errors.append("mass tolerance must be >=0")
    if batch_kg < min_batch_kg or batch_kg > max_batch_kg:
        errors.append("batch size outside plant limits")
    try:
        rounded = validate_rounded_batch(
            inclusions, batch_kg, scale_increment_kg, mass_tolerance_fraction,
            ingredient_nutrients=ingredient_nutrients,
            nutrient_constraints=nutrient_constraints,
            ratio_constraints=ratio_constraints,
            inclusion_bounds=inclusion_bounds,
            micro_dose_min_kg=micro_dose_min_kg,
        )
        if not rounded["passed"]:
            errors.extend(rounded.get("errors", []) or ["rounded batch validation failed"])
    except (ValueError, TypeError, RuntimeError) as exc:
        rounded = None
        errors.append(f"rounded batch validation failed: {exc}")
    for ing, minimum in micro_dose_min_kg.items():
        if isinstance(minimum, bool) or not isinstance(minimum, (int, float)) or not math.isfinite(minimum) or minimum < 0:
            errors.append(f"{ing}: micro-dose minimum must be finite and >=0")
            continue
        amount = 0.0 if rounded is None else rounded["amounts_kg"].get(ing, 0.0)
        if amount > 0 and amount < minimum:
            errors.append(f"{ing}: below micro-dosing minimum")
        if amount == 0 and inclusions.get(ing, 0.0) > 0:
            errors.append(f"{ing}: rounded to zero despite positive inclusion")
    if measured_mixer_cv_pct is None or max_mixer_cv_pct is None:
        errors.append("mixer CV or validated limit missing")
    elif (
        isinstance(measured_mixer_cv_pct, bool) or isinstance(max_mixer_cv_pct, bool)
        or not isinstance(measured_mixer_cv_pct, (int, float)) or not isinstance(max_mixer_cv_pct, (int, float))
        or not math.isfinite(measured_mixer_cv_pct) or not math.isfinite(max_mixer_cv_pct)
        or measured_mixer_cv_pct < 0 or max_mixer_cv_pct <= 0
    ):
        errors.append("mixer CV values must be finite; measured >=0 and limit >0")
    elif measured_mixer_cv_pct > max_mixer_cv_pct:
        errors.append("mixer CV exceeds validated limit")

    scope = None if rounded is None else rounded.get("validation_scope")
    status = "BLOCKED" if errors else ("PASS" if scope == "NUTRIENT_AND_MASS" else "PASS_MASS_ONLY")
    return {
        "status": status,
        "errors": errors,
        "rounded_batch": rounded,
        "production_eligible": False,
        "validation_scope": scope,
        "note": (
            "Nutrient and mass constraints were rechecked on rounded amounts; this still does not replace plant trial or mixer homogeneity validation."
            if scope == "NUTRIENT_AND_MASS" else
            "Only batch mass/scale feasibility was checked. Nutritional validation of rounded amounts is absent; this result must not be treated as a feed-formula pass."
        ),
    }
