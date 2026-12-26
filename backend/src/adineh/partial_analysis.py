from __future__ import annotations

import math
from collections.abc import Mapping, Sequence


def analyze_manual_formula_partial(
    inclusions: Mapping[str, float],
    ingredients: Sequence[object],
    requirements: Sequence[object],
) -> dict:
    """Return a non-compliance partial report without treating absent nutrients as zero.

    Only nutrient totals supported by a compatible value for every included ingredient
    are reported as totals. Incomplete rows expose a known subtotal separately and keep
    the actual supply unknown. The formula is never normalized or optimized.
    """
    if not isinstance(inclusions, Mapping) or not inclusions:
        raise ValueError("partial analysis requires a non-empty inclusion mapping")
    if not ingredients:
        raise ValueError("partial analysis requires ingredient identities")
    fractions: dict[str, float] = {}
    for key, raw in inclusions.items():
        if not isinstance(key, str) or not key or isinstance(raw, bool) or not isinstance(raw, (int, float)):
            raise ValueError("partial analysis contains an invalid inclusion")
        value = float(raw)
        if not math.isfinite(value) or value < 0 or value > 1:
            raise ValueError(f"invalid inclusion fraction for {key}")
        fractions[key] = value
    mass_fraction = sum(fractions.values())
    if not math.isclose(mass_fraction, 1.0, rel_tol=0.0, abs_tol=1e-8):
        raise ValueError(f"manual formula must sum to exactly 1.0 kg/kg; got {mass_fraction}")
    by_id = {str(_analysis_field(item, "ingredient_id", "")): item for item in ingredients}
    if len(by_id) != len(ingredients) or set(fractions) - set(by_id):
        raise ValueError("partial analysis ingredient IDs must uniquely cover the formula")
    used = {key: value for key, value in fractions.items() if value > 1e-12}

    def compatible(item, nutrient_id, unit, basis, digestibility_system, energy_system):
        nutrient_map = _analysis_field(item, "nutrients", {}) or {}
        record = nutrient_map.get(nutrient_id)
        if record is None:
            return None
        value = _analysis_field(record, "value")
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
            return None
        if _analysis_field(record, "unit") != unit or _analysis_field(record, "basis") != basis:
            return None
        if digestibility_system is not None and _analysis_field(record, "digestibility_system") != digestibility_system:
            return None
        if energy_system is not None and _analysis_field(record, "energy_system") != energy_system:
            return None
        return float(value)

    nutrient_rows = []
    complete_totals: dict[str, float] = {}
    for requirement in requirements:
        nutrient_id = str(_analysis_field(requirement, "nutrient_id", ""))
        ratio_denominator_id = _analysis_field(requirement, "ratio_energy_nutrient_id")
        requested_values = [(nutrient_id, _analysis_field(requirement, "ratio_numerator_unit") or _analysis_field(requirement, "unit"),
                            _analysis_field(requirement, "basis"),
                            _analysis_field(requirement, "digestibility_system"),
                            None if ratio_denominator_id else _analysis_field(requirement, "energy_system"))]
        if ratio_denominator_id:
            requested_values.append((str(ratio_denominator_id),
                                     _analysis_field(requirement, "ratio_denominator_unit"),
                                     _analysis_field(requirement, "basis"),
                                     "not_applicable",
                                     _analysis_field(requirement, "energy_system")))
        subtotals = {key: 0.0 for key, *_ in requested_values}
        missing_by_ingredient: dict[str, list[str]] = {}
        for ingredient_id, fraction in used.items():
            ingredient = by_id[ingredient_id]
            for key, unit, basis, digestibility_system, energy_system in requested_values:
                value = compatible(ingredient, key, unit, basis, digestibility_system, energy_system)
                if value is None:
                    missing_by_ingredient.setdefault(ingredient_id, []).append(key)
                else:
                    subtotals[key] += fraction * value
        missing_ids = sorted(missing_by_ingredient)
        if missing_ids:
            supply = None
            status = "MISSING"
        elif ratio_denominator_id:
            denominator = subtotals[str(ratio_denominator_id)]
            supply = subtotals[nutrient_id] * 1000.0 / denominator if denominator > 0 else None
            lower = _analysis_field(requirement, "lower")
            upper = _analysis_field(requirement, "upper")
            status = "MISSING" if supply is None else "WITHIN_RANGE" if (
                (lower is None or supply >= float(lower) - 1e-8)
                and (upper is None or supply <= float(upper) + 1e-8)
            ) else "OUT_OF_RANGE"
        else:
            supply = subtotals[nutrient_id]
            lower = _analysis_field(requirement, "lower")
            upper = _analysis_field(requirement, "upper")
            status = "WITHIN_RANGE" if (
                (lower is None or supply >= float(lower) - 1e-8)
                and (upper is None or supply <= float(upper) + 1e-8)
            ) else "OUT_OF_RANGE"
        if not missing_ids and supply is not None:
            complete_totals[nutrient_id] = float(supply)
            if ratio_denominator_id:
                complete_totals[str(ratio_denominator_id)] = subtotals[str(ratio_denominator_id)]
        nutrient_rows.append({
            "nutrient_id": nutrient_id,
            "supply": None if missing_ids else supply,
            "known_subtotal": None if ratio_denominator_id else subtotals[nutrient_id],
            "known_subtotal_by_nutrient": dict(subtotals),
            "unit": _analysis_field(requirement, "unit"),
            "basis": _analysis_field(requirement, "basis"),
            "digestibility_system": _analysis_field(requirement, "digestibility_system"),
            "energy_system": _analysis_field(requirement, "energy_system"),
            "lower": _analysis_field(requirement, "lower"),
            "upper": _analysis_field(requirement, "upper"),
            "status": status,
            "missing_ingredients": missing_ids,
            "missing_ingredient_nutrients": missing_by_ingredient,
            "coverage_complete": not missing_ids,
        })

    ingredient_breakdown = {}
    for ingredient_id, fraction in used.items():
        ingredient = by_id[ingredient_id]
        nutrient_map = _analysis_field(ingredient, "nutrients", {}) or {}
        contributions = {}
        for nutrient_id, record in nutrient_map.items():
            value = _analysis_field(record, "value")
            basis = _analysis_field(record, "basis")
            if basis == "as_fed" and isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value)):
                contributions[str(nutrient_id)] = fraction * float(value)
        ingredient_breakdown[ingredient_id] = {
            "inclusion_fraction": fraction,
            "inclusion_percent": fraction * 100.0,
            "amount_kg_per_tonne": fraction * 1000.0,
            "nutrient_contribution": contributions,
            "profile_coverage": "AVAILABLE" if nutrient_map else "MISSING",
            "known_nutrient_ids": sorted(contributions),
        }
    incomplete = any(row["status"] == "MISSING" for row in nutrient_rows)
    return {
        "status": "PARTIAL_DATA_ONLY" if incomplete else "ANALYZED",
        "analysis_mode": "PARTIAL_DATA_ONLY" if incomplete else "EXACT_FORMULA_PARTIAL_ENGINE",
        "active_profile_validation": {
            "passed": False if incomplete else all(row["status"] == "WITHIN_RANGE" for row in nutrient_rows),
            "mass_fraction": mass_fraction,
            "nutrient_totals": complete_totals,
        },
        "nutrient_totals": complete_totals,
        "nutrients": nutrient_rows,
        "ingredient_breakdown": ingredient_breakdown,
        "ingredient_cost_per_kg_feed": None,
        "cost_status": "INCOMPLETE",
        "cost_currency": None,
        "production_eligible": False,
        "formula_changed": False,
        "optimization_performed": False,
        "warnings": [
            "PARTIAL_NUTRIENT_COVERAGE: مقادیر ثبت‌نشده صفر فرض نشده‌اند؛ جمع شناخته‌شده فقط زیرمجموعه داده‌های موجود است و مقدار کل/کفایت این مواد مغذی نامشخص می‌ماند."
        ] if incomplete else [],
        "method": "V1_6_3_PARTIAL_EXACT_FORMULA_ANALYSIS_NO_NORMALIZATION",
    }


def _analysis_field(item, key: str, default=None):
    if isinstance(item, Mapping):
        return item.get(key, default)
    return getattr(item, key, default)
