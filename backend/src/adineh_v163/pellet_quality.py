"""Ingredient-profile-based pellet-mill screening; not a pellet-durability predictor."""
from __future__ import annotations

from typing import Mapping
import math

_METRICS = {
    "pelletability_score": (0.0, 100.0),
    "abrasiveness_index": (0.0, None),
    "oil_pct": (0.0, 100.0),
    "moisture_pct": (0.0, 100.0),
    "crude_fiber_pct": (0.0, 100.0),
    "starch_pct": (0.0, 100.0),
}


def screen_pellet_mill_formula(
    inclusion_fraction: Mapping[str, float],
    ingredient_profiles: Mapping[str, Mapping],
    *,
    limits: Mapping[str, float] | None = None,
    required_throughput_kg_per_hour: float | None = None,
    validated_press_capacity_kg_per_hour: float | None = None,
    expected_variant_ids: Mapping[str, str] | None = None,
) -> dict:
    if not isinstance(inclusion_fraction, Mapping) or not inclusion_fraction:
        raise ValueError("inclusion_fraction must be a non-empty mapping")
    if not isinstance(ingredient_profiles, Mapping):
        raise ValueError("ingredient_profiles must be a mapping")
    limits = limits or {}
    expected_variant_ids = expected_variant_ids or {}
    if not isinstance(expected_variant_ids, Mapping):
        raise ValueError("expected_variant_ids must be a mapping")
    if set(expected_variant_ids) - set(inclusion_fraction):
        raise ValueError("expected_variant_ids contains ingredients not in the formula")
    if not isinstance(limits, Mapping):
        raise ValueError("limits must be a mapping")
    unknown_limits = set(limits) - {
        "minimum_pelletability_score", "maximum_abrasiveness_index",
        "maximum_oil_pct", "maximum_moisture_pct", "maximum_crude_fiber_pct",
        "minimum_starch_pct",
    }
    if unknown_limits:
        raise ValueError(f"unsupported pellet-mill limits: {sorted(unknown_limits)}")
    fractions = {}
    for ingredient_id, fraction in inclusion_fraction.items():
        if not isinstance(ingredient_id, str) or not ingredient_id:
            raise ValueError("ingredient IDs must be non-empty strings")
        if isinstance(fraction, bool) or not isinstance(fraction, (int, float)) or not math.isfinite(fraction) or not 0 <= fraction <= 1:
            raise ValueError(f"{ingredient_id}: inclusion must be finite and between 0 and 1")
        fractions[ingredient_id] = float(fraction)
    if not math.isclose(sum(fractions.values()), 1.0, rel_tol=0, abs_tol=1e-6):
        raise ValueError("formula inclusion fractions must sum to 1.0")

    weighted = {}
    missing = {}
    provenance = {}
    variant_mismatches = {}
    for ingredient_id, expected_variant in expected_variant_ids.items():
        profile = ingredient_profiles.get(ingredient_id)
        if not isinstance(expected_variant, str) or not expected_variant:
            raise ValueError(f"{ingredient_id}: expected variant ID must be non-empty")
        if not isinstance(profile, Mapping) or profile.get("variant_id") != expected_variant:
            variant_mismatches[ingredient_id] = {
                "expected_variant_id": expected_variant,
                "profile_variant_id": None if not isinstance(profile, Mapping) else profile.get("variant_id"),
            }
    for metric, (minimum, maximum) in _METRICS.items():
        total = 0.0
        metric_missing = []
        for ingredient_id, fraction in fractions.items():
            if fraction <= 0:
                continue
            if ingredient_id in variant_mismatches:
                metric_missing.append(ingredient_id)
                continue
            profile = ingredient_profiles.get(ingredient_id)
            if not isinstance(profile, Mapping) or metric not in profile:
                metric_missing.append(ingredient_id)
                continue
            value = profile[metric]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError(f"{ingredient_id}/{metric} must be finite")
            if value < minimum or (maximum is not None and value > maximum):
                raise ValueError(f"{ingredient_id}/{metric} outside valid range")
            total += fraction * float(value)
        if metric_missing:
            missing[metric] = metric_missing
        else:
            weighted[metric] = total
    for ingredient_id in fractions:
        if fractions[ingredient_id] <= 0:
            continue
        profile = ingredient_profiles.get(ingredient_id)
        if not isinstance(profile, Mapping):
            continue
        required = ("source_id", "source_locator", "method_version", "variant_id", "lot_id", "sample_date")
        if all(profile.get(k) for k in required):
            provenance[ingredient_id] = {k: profile[k] for k in required}
        else:
            missing.setdefault("profile_provenance", []).append(ingredient_id)

    required_throughput = None
    capacity = None
    if required_throughput_kg_per_hour is not None:
        required_throughput = float(required_throughput_kg_per_hour)
        if not math.isfinite(required_throughput) or required_throughput <= 0:
            raise ValueError("required_throughput_kg_per_hour must be finite and >0")
    if validated_press_capacity_kg_per_hour is not None:
        capacity = float(validated_press_capacity_kg_per_hour)
        if not math.isfinite(capacity) or capacity <= 0:
            raise ValueError("validated_press_capacity_kg_per_hour must be finite and >0")

    comparisons = []
    for key, limit in limits.items():
        if isinstance(limit, bool) or not isinstance(limit, (int, float)) or not math.isfinite(limit) or limit < 0:
            raise ValueError(f"{key} must be finite and >=0")
        metric = key.replace("minimum_", "").replace("maximum_", "")
        if metric not in weighted:
            comparisons.append({"limit": key, "status": "REVIEW_REQUIRED", "reason": "FORMULA_METRIC_MISSING"})
            continue
        value = weighted[metric]
        passed = value >= limit if key.startswith("minimum_") else value <= limit
        comparisons.append({"limit": key, "value": value, "limit_value": float(limit),
                            "status": "PASS" if passed else "LIMIT_EXCEEDED"})
    throughput_check = None
    if required_throughput is not None:
        if capacity is None:
            throughput_check = {"status": "REVIEW_REQUIRED", "reason": "VALIDATED_PRESS_CAPACITY_MISSING"}
        else:
            throughput_check = {
                "status": "PASS" if required_throughput <= capacity else "CAPACITY_EXCEEDED",
                "required_kg_per_hour": required_throughput,
                "validated_capacity_kg_per_hour": capacity,
            }

    failed = any(x["status"] == "LIMIT_EXCEEDED" for x in comparisons) or (
        throughput_check is not None and throughput_check["status"] == "CAPACITY_EXCEEDED"
    )
    review = bool(missing) or any(x["status"] == "REVIEW_REQUIRED" for x in comparisons) or (
        throughput_check is not None and throughput_check["status"] == "REVIEW_REQUIRED"
    )
    return {
        "status": "LIMIT_EXCEEDED" if failed else ("REVIEW_REQUIRED" if review else "MODEL_SCREEN_PASS"),
        "formula_metrics": weighted,
        "missing_metrics_or_provenance": missing,
        "variant_identity_mismatches": variant_mismatches,
        "limit_comparisons": comparisons,
        "throughput_check": throughput_check,
        "ingredient_profile_provenance": provenance,
        "method": "INCLUSION_WEIGHTED_INGREDIENT_PROFILE_SCREEN",
        "warnings": [
            "Weighted ingredient-profile indices are screening indicators, not validated predictions of pellet durability, fines, PDI or press throughput.",
            "Use site- and equipment-specific measured profiles and validate with actual pellet-mill trials.",
            "A missing metric is never imputed from a generic ingredient average.",
        ],
        "production_eligible": False,
    }
