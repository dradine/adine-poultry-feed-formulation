"""Manufacturing/mixing sheet generation and actual weigh reconciliation."""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import Mapping, Sequence
import math

from .validator import validate_rounded_batch

_UNIT_TO_KG = {
    "kg": 1.0,
    "g": 0.001,
    "lb": 0.45359237,
    "tonne": 1000.0,
}


def _round(value: float, places: int) -> float:
    quantum = Decimal("1").scaleb(-places)
    return float(Decimal(str(value)).quantize(quantum, rounding=ROUND_HALF_UP))


def build_mixing_sheet(
    inclusion_fraction: Mapping[str, float],
    batch_kg: float,
    *,
    ingredient_metadata: Mapping[str, Mapping] | None = None,
    batch_count: int = 1,
    display_unit: str = "kg",
    decimal_places: int = 3,
    scale_increment_kg: float | None = None,
    max_rounding_error_fraction: float = 0.001,
    sort_by: str = "INCLUSION_DESC",
) -> dict:
    """Build expected weighing instructions; does not claim that a batch was produced."""
    if not isinstance(inclusion_fraction, Mapping) or not inclusion_fraction:
        raise ValueError("inclusion_fraction must be a non-empty mapping")
    if display_unit not in _UNIT_TO_KG:
        raise ValueError("display_unit must be kg, g, lb or tonne")
    if isinstance(batch_kg, bool) or not isinstance(batch_kg, (int, float)) or not math.isfinite(batch_kg) or batch_kg <= 0:
        raise ValueError("batch_kg must be finite and >0")
    if isinstance(batch_count, bool) or not isinstance(batch_count, int) or batch_count < 1:
        raise ValueError("batch_count must be a positive integer")
    if isinstance(decimal_places, bool) or not isinstance(decimal_places, int) or not 0 <= decimal_places <= 6:
        raise ValueError("decimal_places must be an integer from 0 to 6")
    if sort_by not in {"INCLUSION_DESC", "NAME_ASC"}:
        raise ValueError("sort_by must be INCLUSION_DESC or NAME_ASC")
    if isinstance(max_rounding_error_fraction, bool) or not isinstance(max_rounding_error_fraction, (int, float)) or not math.isfinite(max_rounding_error_fraction) or max_rounding_error_fraction < 0:
        raise ValueError("max_rounding_error_fraction must be finite and >=0")
    for ingredient_id, fraction in inclusion_fraction.items():
        if not isinstance(ingredient_id, str) or not ingredient_id:
            raise ValueError("ingredient IDs must be non-empty strings")
        if isinstance(fraction, bool) or not isinstance(fraction, (int, float)) or not math.isfinite(fraction) or fraction < 0:
            raise ValueError(f"invalid inclusion for {ingredient_id}")
    mass_fraction = sum(inclusion_fraction.values())
    if not math.isclose(mass_fraction, 1.0, rel_tol=0.0, abs_tol=1e-8):
        raise ValueError(f"formula mass fraction must equal 1.0; got {mass_fraction}")

    if ingredient_metadata is not None and not isinstance(ingredient_metadata, Mapping):
        raise ValueError("ingredient_metadata must be a mapping")
    metadata = ingredient_metadata or {}
    if set(metadata) - set(inclusion_fraction):
        raise ValueError("ingredient_metadata contains IDs outside the formula")
    scale_validation = None
    if scale_increment_kg is not None:
        scale_validation = validate_rounded_batch(
            inclusion_fraction, batch_kg, scale_increment_kg,
            tolerance_fraction=max_rounding_error_fraction,
        )
        rounded_kg = dict(scale_validation["amounts_kg"])
    else:
        rounded_kg = {k: _round(float(v) * batch_kg, decimal_places) for k, v in inclusion_fraction.items()}

    rows = []
    for ingredient_id, fraction in inclusion_fraction.items():
        if fraction <= 1e-12:
            continue
        meta = metadata.get(ingredient_id, {})
        exact_kg = float(fraction) * batch_kg
        exact_total_kg = exact_kg * batch_count
        rounded_batch_kg = rounded_kg[ingredient_id]
        rounded_total_kg = rounded_batch_kg * batch_count
        factor = 1.0 / _UNIT_TO_KG[display_unit]
        rows.append({
            "ingredient_id": ingredient_id,
            "ingredient_name": meta.get("name", ingredient_id),
            "inclusion_fraction": float(fraction),
            "inclusion_percent": float(fraction) * 100.0,
            "exact_amount_per_batch_kg": exact_kg,
            "rounded_amount_per_batch_kg": rounded_batch_kg,
            "amount_per_batch_display": _round(rounded_batch_kg * factor, decimal_places),
            "exact_amount_all_batches_kg": exact_total_kg,
            "rounded_amount_all_batches_kg": rounded_total_kg,
            "amount_all_batches_display": _round(rounded_total_kg * factor, decimal_places),
            "display_unit": display_unit,
            "lot_id": meta.get("lot_id"),
            "variant_id": meta.get("variant_id"),
            "supplier": meta.get("supplier"),
            "silo_or_bin": meta.get("silo_or_bin"),
            "operator_check": False,
            "actual_weighed_kg": None,
            "weighed_by": None,
            "weighed_at": None,
        })
    if sort_by == "INCLUSION_DESC":
        rows.sort(key=lambda r: (-r["inclusion_fraction"], r["ingredient_id"]))
    else:
        rows.sort(key=lambda r: (r["ingredient_name"].casefold(), r["ingredient_id"]))
    exact_total = batch_kg * batch_count
    rounded_total = sum(r["rounded_amount_all_batches_kg"] for r in rows)
    residual = rounded_total - exact_total
    return {
        "status": "MIXING_SHEET_READY",
        "batch_kg": float(batch_kg),
        "batch_count": batch_count,
        "requested_total_kg": exact_total,
        "rounded_total_kg": rounded_total,
        "rounding_residual_kg": residual,
        "rounding_error_fraction": abs(residual) / exact_total,
        "rounding_passed": abs(residual) / exact_total <= max_rounding_error_fraction,
        "scale_increment_kg": scale_increment_kg,
        "scale_validation": scale_validation,
        "display_unit": display_unit,
        "decimal_places": decimal_places,
        "items": rows,
        "warnings": [] if abs(residual) / exact_total <= max_rounding_error_fraction else ["ROUNDING_RESIDUAL_EXCEEDS_CONFIGURED_TOLERANCE"],
        "production_status": "INSTRUCTIONS_ONLY_NOT_PRODUCTION_CONFIRMATION",
        "actual_weighing_required": True,
    }


def reconcile_actual_weighing(
    mixing_sheet: Mapping,
    actual_weighed_kg: Mapping[str, float],
    *,
    tolerance_fraction: float = 0.001,
) -> dict:
    """Compare operator-entered actual weights with expected batch totals."""
    if mixing_sheet.get("status") != "MIXING_SHEET_READY":
        raise ValueError("mixing_sheet must be MIXING_SHEET_READY")
    if not isinstance(actual_weighed_kg, Mapping):
        raise ValueError("actual_weighed_kg must be a mapping")
    if isinstance(tolerance_fraction, bool) or not isinstance(tolerance_fraction, (int, float)) or not math.isfinite(tolerance_fraction) or tolerance_fraction < 0:
        raise ValueError("tolerance_fraction must be finite and >=0")
    expected = {r["ingredient_id"]: r["rounded_amount_all_batches_kg"] for r in mixing_sheet["items"]}
    if set(actual_weighed_kg) != set(expected):
        raise ValueError("actual weigh map must contain exactly the expected ingredient IDs")
    rows, passed = [], True
    for ingredient_id, target in expected.items():
        actual = actual_weighed_kg[ingredient_id]
        if isinstance(actual, bool) or not isinstance(actual, (int, float)) or not math.isfinite(actual) or actual < 0:
            raise ValueError(f"invalid actual weight for {ingredient_id}")
        delta = float(actual) - target
        relative = abs(delta) / target if target > 0 else (0.0 if actual == 0 else math.inf)
        item_passed = relative <= tolerance_fraction
        passed = passed and item_passed
        rows.append({"ingredient_id": ingredient_id, "expected_kg": target,
                     "actual_kg": float(actual), "delta_kg": delta,
                     "relative_error": relative, "passed": item_passed})
    total_expected = sum(expected.values())
    total_actual = sum(float(v) for v in actual_weighed_kg.values())
    total_relative_error = abs(total_actual - total_expected) / total_expected if total_expected else math.inf
    return {
        "status": "WEIGHING_RECONCILED_PASS" if passed and total_relative_error <= tolerance_fraction else "WEIGHING_DEVIATION",
        "items": rows,
        "expected_total_kg": total_expected,
        "actual_total_kg": total_actual,
        "total_relative_error": total_relative_error,
        "tolerance_fraction": tolerance_fraction,
        "passed": passed and total_relative_error <= tolerance_fraction,
        "production_release": False,
        "note": "Weighing reconciliation is not a substitute for mixer uniformity, sampling or finished-feed QC testing.",
    }
