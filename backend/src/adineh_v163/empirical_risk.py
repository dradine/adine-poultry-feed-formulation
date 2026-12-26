"""Empirical bootstrap risk analysis from user-supplied ingredient sample vectors.

Samples are resampled as observed; no normal distribution, SD multiplier or hidden
correlation assumption is fabricated. Nutrients within one ingredient sample row stay
together; different ingredient lots are sampled independently unless a future joint-lot
design is explicitly implemented.
"""
from __future__ import annotations

from datetime import date
from random import Random
from statistics import mean, stdev
from typing import Mapping, Sequence
import math

from .formulation import NutrientConstraint, RatioConstraint


def _percentile(sorted_values: list[float], p: float) -> float:
    if not sorted_values:
        raise ValueError("cannot calculate percentile of empty data")
    pos = (len(sorted_values) - 1) * p
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return sorted_values[lo]
    return sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (pos - lo)


def simulate_empirical_nutrient_risk(
    inclusion_fraction: Mapping[str, float],
    ingredient_sample_sets: Mapping[str, Mapping],
    constraints: Sequence[NutrientConstraint],
    *,
    ratio_constraints: Sequence[RatioConstraint] = (),
    iterations: int = 10000,
    seed: int = 2026,
    as_of_date: date | None = None,
    max_sample_age_days: int | None = None,
    require_approved_samples: bool = True,
    expected_variant_ids: Mapping[str, str] | None = None,
    expected_lot_ids: Mapping[str, str] | None = None,
) -> dict:
    if not isinstance(inclusion_fraction, Mapping) or not inclusion_fraction:
        raise ValueError("inclusion_fraction must be a non-empty mapping")
    if not isinstance(ingredient_sample_sets, Mapping):
        raise ValueError("ingredient_sample_sets must be a mapping")
    if not isinstance(constraints, Sequence) or isinstance(constraints, (str, bytes)) or not constraints:
        raise ValueError("at least one nutrient constraint is required")
    if any(not isinstance(c, NutrientConstraint) for c in constraints):
        raise ValueError("constraints must contain NutrientConstraint objects")
    if not isinstance(ratio_constraints, Sequence) or isinstance(ratio_constraints, (str, bytes)):
        raise ValueError("ratio_constraints must be a sequence")
    if any(not isinstance(r, RatioConstraint) for r in ratio_constraints):
        raise ValueError("ratio_constraints must contain RatioConstraint objects")
    for ratio in ratio_constraints:
        if (
            isinstance(ratio.minimum_ratio, bool) or not isinstance(ratio.minimum_ratio, (int, float))
            or not math.isfinite(ratio.minimum_ratio) or ratio.minimum_ratio < 0
            or isinstance(ratio.denominator_minimum, bool) or not isinstance(ratio.denominator_minimum, (int, float))
            or not math.isfinite(ratio.denominator_minimum) or ratio.denominator_minimum <= 0
        ):
            raise ValueError("ratio constraints require finite ratio >=0 and denominator_minimum >0")
    if isinstance(iterations, bool) or not isinstance(iterations, int) or not 100 <= iterations <= 1000000:
        raise ValueError("iterations must be an integer in [100, 1000000]")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer")
    if not isinstance(require_approved_samples, bool):
        raise ValueError("require_approved_samples must be boolean")
    as_of_date = as_of_date or date.today()
    if type(as_of_date) is not date:
        raise ValueError("as_of_date must be a date")
    if max_sample_age_days is not None and (
        isinstance(max_sample_age_days, bool) or not isinstance(max_sample_age_days, int)
        or max_sample_age_days < 0
    ):
        raise ValueError("max_sample_age_days must be a non-negative integer")

    fractions = {}
    for ingredient_id, fraction in inclusion_fraction.items():
        if not isinstance(ingredient_id, str) or not ingredient_id:
            raise ValueError("ingredient IDs must be non-empty strings")
        if isinstance(fraction, bool) or not isinstance(fraction, (int, float)) or not math.isfinite(fraction) or not 0 <= fraction <= 1:
            raise ValueError(f"{ingredient_id}: inclusion must be finite and in [0,1]")
        fractions[ingredient_id] = float(fraction)
    if not math.isclose(sum(fractions.values()), 1.0, rel_tol=0, abs_tol=1e-6):
        raise ValueError("formula mass balance must equal 1.0")
    used_ids = {k for k, v in fractions.items() if v > 0}
    if used_ids - set(ingredient_sample_sets):
        raise ValueError(f"missing ingredient sample sets: {sorted(used_ids-set(ingredient_sample_sets))}")

    constraint_ids = [c.nutrient_id for c in constraints]
    if len(constraint_ids) != len(set(constraint_ids)):
        raise ValueError("nutrient constraints must have unique nutrient IDs")
    expected_variant_ids = expected_variant_ids or {}
    expected_lot_ids = expected_lot_ids or {}
    if not isinstance(expected_variant_ids, Mapping) or not isinstance(expected_lot_ids, Mapping):
        raise ValueError("expected variant and lot maps must be mappings")
    if set(expected_variant_ids) - used_ids or set(expected_lot_ids) - used_ids:
        raise ValueError("expected variant/lot maps contain ingredients not used in formula")
    nutrient_ids = set(constraint_ids)
    ratio_ids = {r.numerator_nutrient_id for r in ratio_constraints} | {
        r.denominator_nutrient_id for r in ratio_constraints
    }
    needed = nutrient_ids | ratio_ids
    normalized = {}
    warnings = []
    provenance = {}
    metadata_signatures = {}
    for ingredient_id in sorted(used_ids):
        record = ingredient_sample_sets[ingredient_id]
        if not isinstance(record, Mapping):
            raise ValueError(f"{ingredient_id}: sample record must be a mapping")
        required = ("samples", "nutrient_metadata", "source_id", "source_locator",
                    "method_id", "sample_date", "variant_id", "lot_id", "status")
        missing = [k for k in required if record.get(k) in (None, "")]
        if missing:
            raise ValueError(f"{ingredient_id}: sample record missing {missing}")
        if ingredient_id in expected_variant_ids and record["variant_id"] != expected_variant_ids[ingredient_id]:
            raise ValueError(f"{ingredient_id}: sample variant does not match the formula variant")
        if ingredient_id in expected_lot_ids and record["lot_id"] != expected_lot_ids[ingredient_id]:
            raise ValueError(f"{ingredient_id}: sample lot does not match the requested lot")
        if record["status"] != "APPROVED":
            if require_approved_samples:
                raise ValueError(f"{ingredient_id}: sample record status must be APPROVED")
            warnings.append(f"{ingredient_id}:SAMPLE_STATUS_NOT_APPROVED_SCENARIO_ONLY")
        try:
            sample_date = date.fromisoformat(record["sample_date"])
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{ingredient_id}: sample_date must be ISO YYYY-MM-DD") from exc
        if sample_date > as_of_date:
            raise ValueError(f"{ingredient_id}: sample_date is after as_of_date")
        age_days = (as_of_date - sample_date).days
        if max_sample_age_days is not None and age_days > max_sample_age_days:
            warnings.append(f"{ingredient_id}:SAMPLE_EXCEEDS_MAX_AGE")
        samples = record["samples"]
        if isinstance(samples, (str, bytes)) or not isinstance(samples, Sequence) or len(samples) < 2:
            raise ValueError(f"{ingredient_id}: at least two empirical sample rows are required")
        metadata = record["nutrient_metadata"]
        if not isinstance(metadata, Mapping):
            raise ValueError(f"{ingredient_id}: nutrient_metadata must be a mapping")
        for nutrient_id in needed:
            meta = metadata.get(nutrient_id)
            if not isinstance(meta, Mapping):
                raise ValueError(f"{ingredient_id}/{nutrient_id}: nutrient metadata missing")
            constraint = next((c for c in constraints if c.nutrient_id == nutrient_id), None)
            signature = (meta.get("unit"), meta.get("basis"), meta.get("system_id"))
            if not all(isinstance(x, str) and x for x in signature):
                raise ValueError(f"{ingredient_id}/{nutrient_id}: unit/basis/system metadata is incomplete")
            if constraint is not None and signature != (constraint.unit, constraint.basis, constraint.system_id):
                raise ValueError(f"{ingredient_id}/{nutrient_id}: unit/basis/system mismatch")
            if nutrient_id in metadata_signatures and metadata_signatures[nutrient_id] != signature:
                raise ValueError(f"{ingredient_id}/{nutrient_id}: sample nutrient metadata differs across ingredients")
            metadata_signatures[nutrient_id] = signature
        rows = []
        for row_index, sample in enumerate(samples):
            if not isinstance(sample, Mapping) or needed - set(sample):
                raise ValueError(f"{ingredient_id}: sample row {row_index} is missing required nutrients")
            clean = {}
            for nutrient_id in needed:
                value = sample[nutrient_id]
                if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
                    raise ValueError(f"{ingredient_id}/{nutrient_id}: sample values must be finite and >=0")
                clean[nutrient_id] = float(value)
            rows.append(clean)
        normalized[ingredient_id] = rows
        provenance[ingredient_id] = {
            "source_id": record["source_id"], "source_locator": record["source_locator"],
            "method_id": record["method_id"], "sample_date": sample_date.isoformat(),
            "sample_age_days": age_days, "variant_id": record["variant_id"],
            "lot_id": record["lot_id"], "sample_n": len(rows), "status": record["status"],
        }

    for ratio in ratio_constraints:
        numerator_meta = metadata_signatures[ratio.numerator_nutrient_id]
        denominator_meta = metadata_signatures[ratio.denominator_nutrient_id]
        if numerator_meta != denominator_meta:
            raise ValueError("ratio numerator and denominator must share unit, basis and system")

    rng = Random(seed)
    nutrient_values = {n: [] for n in nutrient_ids}
    ratio_values = {f"{r.numerator_nutrient_id}/{r.denominator_nutrient_id}": [] for r in ratio_constraints}
    nutrient_passes = {n: 0 for n in nutrient_ids}
    nutrient_shortfall = {n: [] for n in nutrient_ids}
    ratio_passes = {k: 0 for k in ratio_values}
    all_passes = 0

    for _ in range(iterations):
        selected_rows = {i: rng.choice(normalized[i]) for i in normalized}
        totals = {
            nutrient_id: sum(fractions[i] * selected_rows[i][nutrient_id] for i in used_ids)
            for nutrient_id in nutrient_ids | ratio_ids
        }
        passed_all = True
        for constraint in constraints:
            value = totals[constraint.nutrient_id]
            passed = (
                (constraint.minimum_per_kg is None or value >= constraint.minimum_per_kg)
                and (constraint.maximum_per_kg is None or value <= constraint.maximum_per_kg)
            )
            nutrient_values[constraint.nutrient_id].append(value)
            nutrient_passes[constraint.nutrient_id] += int(passed)
            nutrient_shortfall[constraint.nutrient_id].append(
                max(0.0, (constraint.minimum_per_kg or 0.0) - value)
                + (max(0.0, value - constraint.maximum_per_kg) if constraint.maximum_per_kg is not None else 0.0)
            )
            passed_all = passed_all and passed
        for ratio in ratio_constraints:
            key = f"{ratio.numerator_nutrient_id}/{ratio.denominator_nutrient_id}"
            denominator = totals[ratio.denominator_nutrient_id]
            value = totals[ratio.numerator_nutrient_id] / denominator if denominator > 0 else math.nan
            ratio_values[key].append(value)
            passed = math.isfinite(value) and denominator >= ratio.denominator_minimum and value >= ratio.minimum_ratio
            ratio_passes[key] += int(passed)
            passed_all = passed_all and passed
        all_passes += int(passed_all)

    nutrient_report = {}
    for constraint in constraints:
        values = nutrient_values[constraint.nutrient_id]
        ordered = sorted(values)
        nutrient_report[constraint.nutrient_id] = {
            "mean": mean(values),
            "sd": stdev(values),
            "cv_percent": 100 * stdev(values) / mean(values) if mean(values) else None,
            "p05": _percentile(ordered, 0.05),
            "p50": _percentile(ordered, 0.50),
            "p95": _percentile(ordered, 0.95),
            "probability_meeting_all_bounds": nutrient_passes[constraint.nutrient_id] / iterations,
            "expected_absolute_bound_shortfall": mean(nutrient_shortfall[constraint.nutrient_id]),
            "minimum_required": constraint.minimum_per_kg,
            "maximum_allowed": constraint.maximum_per_kg,
        }
    ratio_report = {}
    for ratio in ratio_constraints:
        key = f"{ratio.numerator_nutrient_id}/{ratio.denominator_nutrient_id}"
        ordered = sorted(x for x in ratio_values[key] if math.isfinite(x))
        ratio_report[key] = {
            "mean": mean(ordered) if ordered else None,
            "p05": _percentile(ordered, 0.05) if ordered else None,
            "p50": _percentile(ordered, 0.50) if ordered else None,
            "p95": _percentile(ordered, 0.95) if ordered else None,
            "probability_meeting_minimum_ratio": ratio_passes[key] / iterations,
            "minimum_ratio": ratio.minimum_ratio,
            "denominator_minimum": ratio.denominator_minimum,
        }

    return {
        "status": "EMPIRICAL_BOOTSTRAP_RISK_ANALYSIS_COMPLETE",
        "iterations": iterations,
        "seed": seed,
        "overall_probability_all_constraints_met": all_passes / iterations,
        "nutrient_risk": nutrient_report,
        "ratio_risk": ratio_report,
        "sample_provenance": provenance,
        "sampling_method": "EMPIRICAL_ROW_BOOTSTRAP_WITHIN_INGREDIENT_AND_INDEPENDENT_INGREDIENT_DRAWS",
        "assumptions": [
            "Observed rows are resampled with replacement; no normal distribution is fitted.",
            "Nutrient correlations within each ingredient sample row are preserved.",
            "Different ingredient sample sets are drawn independently; cross-ingredient covariance is not modelled.",
            "Results apply only to the sampled ingredient lots, methods, variants and dates.",
        ],
        "warnings": warnings,
        "production_eligible": False,
    }
