"""Reference-only exact-formula comparison against native Indian River 2022 tables.

This module deliberately does not convert breeder specifications into LP constraints.
It compares the entered formula with source references, preserves unknowns, and never
claims production eligibility.
"""
from __future__ import annotations

import math
from typing import Any, Mapping, Sequence

from adineh_v163 import indian_river


# Source nutrient code -> canonical ingredient-analysis ID and exact analytical system.
# Available phosphorus is deliberately distinct from generic/other available-P systems.
SOURCE_NUTRIENT_MAP: dict[str, tuple[str, str, str, str | None]] = {
    "AMEn": ("AMEn", "not_applicable", "AMEn", "kcal/kg"),
    "SID_LYS": ("LYSINE", "SID", None, "%"),
    "SID_MET_CYS": ("MET_CYS", "SID", None, "%"),
    "SID_MET": ("METHIONINE", "SID", None, "%"),
    "SID_THR": ("THREONINE", "SID", None, "%"),
    "SID_VAL": ("VALINE", "SID", None, "%"),
    "SID_ILE": ("ISOLEUCINE", "SID", None, "%"),
    "SID_ARG": ("ARGININE", "SID", None, "%"),
    "SID_TRP": ("TRYPTOPHAN", "SID", None, "%"),
    "SID_LEU": ("LEUCINE", "SID", None, "%"),
    "CRUDE_PROTEIN": ("CRUDE_PROTEIN", "not_applicable", None, "%"),
    "TOTAL_CALCIUM": ("CALCIUM_TOTAL", "total", None, "%"),
    "AVAILABLE_PHOSPHORUS_CLASSICAL": ("AVAILABLE_P_BROILER", "available_classical", None, "%"),
    "MAGNESIUM": ("MAGNESIUM", "total", None, "%"),
    "SODIUM": ("SODIUM", "total", None, "%"),
    "CHLORIDE": ("CHLORIDE", "total", None, "%"),
    "POTASSIUM": ("POTASSIUM", "total", None, "%"),
}


def _as_finite_number(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, str):
        if not value.strip():
            return None
        try:
            number = float(value)
        except ValueError:
            return None
    elif isinstance(value, (int, float)):
        number = float(value)
    else:
        return None
    return number if math.isfinite(number) and number >= 0 else None


def _convert_unit(value: float, source_unit: str, ingredient_unit: str) -> float | None:
    if source_unit == ingredient_unit:
        return value
    if source_unit == "%" and ingredient_unit == "g/kg":
        return value / 10.0
    if source_unit == "g/kg" and ingredient_unit == "%":
        return value * 10.0
    return None


def analyze_indian_river_reference_formula(
    *,
    inclusions: Mapping[str, float],
    ingredients: Sequence[Mapping[str, Any]],
    target_market_weight_kg: float,
    age_day: int,
    profile_code: str | None = None,
    profile_kind: str = "standard_corn_wheat_soy",
    starter_extension_end_day: int | None = None,
) -> dict[str, Any]:
    """Compare a manually entered, mass-balanced formula to the native IR reference.

    Ingredient matrices are treated as supplied, unverified analysis inputs. No lot,
    price, source approval, solver, optimization, or production decision is inferred.
    """
    if not isinstance(inclusions, Mapping) or not inclusions:
        raise ValueError("FORMULA_INGREDIENT_SET_EMPTY")
    by_id = {str(item.get("ingredient_id", "")): item for item in ingredients}
    if len(by_id) != len(ingredients) or "" in by_id or set(by_id) != set(inclusions):
        raise ValueError("FORMULA_INGREDIENT_SET_MISMATCH")
    fractions: dict[str, float] = {}
    for ingredient_id, raw in inclusions.items():
        if isinstance(raw, bool) or not isinstance(raw, (int, float)) or not math.isfinite(float(raw)) or not 0 <= float(raw) <= 1:
            raise ValueError(f"INVALID_FORMULA_INCLUSION:{ingredient_id}")
        fractions[str(ingredient_id)] = float(raw)
    mass_balance = sum(fractions.values())
    if not math.isclose(mass_balance, 1.0, rel_tol=0.0, abs_tol=1e-8):
        raise ValueError("FORMULA_MASS_BALANCE_INVALID")

    selected_profile = indian_river.resolve_profile(
        target_market_weight_kg, profile_code=profile_code, profile_kind=profile_kind
    )
    gate = indian_river.release_guard(
        selected_profile, target_market_weight_kg, age_day,
        starter_extension_end_day=starter_extension_end_day,
    )
    phase = gate["phase"]
    source_phase = "STARTER" if phase["phase"] == "STARTER_EXTENDED" else phase["phase"]
    rows = indian_river.nutrient_rows(selected_profile, source_phase)
    ratio_rows = indian_river.ideal_aa_ratio_rows(selected_profile, age_day)
    nutrient_results: list[dict[str, Any]] = []

    for source_row in rows:
        code = source_row["nutrient_code"]
        semantics = source_row["constraint_semantics"]
        reference = _as_finite_number(source_row.get("value"))
        lower = _as_finite_number(source_row.get("min_value"))
        upper = _as_finite_number(source_row.get("max_value"))
        base = {
            "nutrient_id": code,
            "nutrient_name_en": source_row.get("nutrient_name_en"),
            "nutrient_name_fa": source_row.get("nutrient_name_fa"),
            "unit": source_row.get("unit"),
            "source_value": reference,
            "reference_value": reference,
            "source_minimum": lower,
            "source_maximum": upper,
            "lower": lower if semantics == "RANGE" else None,
            "upper": upper if semantics == "RANGE" else None,
            "constraint_semantics": semantics,
            "source_id": source_row.get("source_id"),
            "source_version": "2022",
            "source_table": source_row.get("source_table"),
            "source_page": source_row.get("source_page_printed"),
            "record_status": source_row.get("record_status"),
            "basis": source_row.get("basis"),
            "supply": None,
            "delta_to_reference": None,
            "missing_ingredients": [],
            "interpretation": "Reference comparison only; not an approved hard constraint or production decision.",
        }

        if semantics == "ADDED_AMOUNT":
            nutrient_results.append({**base, "status": "ADDED_AMOUNT_REFERENCE_ONLY",
                "interpretation": "Added amount per kg complete feed; cannot be inferred from total ingredient nutrient concentrations."})
            continue
        if str(source_row.get("record_status", "")).startswith("SOURCE_CONFLICT"):
            nutrient_results.append({**base, "status": "SOURCE_CONFLICT",
                "interpretation": "Source conversion conflict is preserved; no adequacy comparison is made."})
            continue
        mapping = SOURCE_NUTRIENT_MAP.get(code)
        if mapping is None:
            nutrient_results.append({**base, "status": "SOURCE_SYSTEM_MAPPING_NOT_AVAILABLE"})
            continue

        ingredient_nutrient_id, expected_digestibility, expected_energy, expected_unit = mapping
        expected_unit = expected_unit or str(source_row.get("unit", ""))
        subtotal = 0.0
        missing: list[str] = []
        for ingredient_id, fraction in fractions.items():
            if fraction <= 1e-12:
                continue
            nutrient = (by_id[ingredient_id].get("nutrients") or {}).get(ingredient_nutrient_id)
            if not isinstance(nutrient, Mapping):
                missing.append(ingredient_id)
                continue
            value = _as_finite_number(nutrient.get("value"))
            if value is None or nutrient.get("basis") != "as_fed":
                missing.append(ingredient_id)
                continue
            if nutrient.get("digestibility_system") != expected_digestibility:
                missing.append(ingredient_id)
                continue
            if nutrient.get("energy_system") != expected_energy:
                missing.append(ingredient_id)
                continue
            converted = _convert_unit(value, str(nutrient.get("unit", "")), expected_unit)
            if converted is None:
                missing.append(ingredient_id)
                continue
            subtotal += fraction * converted

        if missing:
            nutrient_results.append({**base, "status": "MISSING_INPUT_DATA",
                "missing_ingredients": sorted(missing),
                "known_subtotal": subtotal,
                "interpretation": "At least one included ingredient lacks a compatible value, unit, basis or nutrient system; total supply remains unknown."})
            continue

        base["supply"] = subtotal
        if reference is not None:
            delta = subtotal - reference
            base["delta_to_reference"] = delta
        else:
            delta = None

        if semantics == "RANGE" and lower is not None and upper is not None:
            status = "BELOW_RANGE" if subtotal < lower - 1e-8 else "ABOVE_RANGE" if subtotal > upper + 1e-8 else "WITHIN_RANGE"
            base["margin_to_lower"] = subtotal - lower
            base["margin_to_upper"] = upper - subtotal
            interpretation = "Comparison with the published source range; it is not an independently approved farm or mill constraint."
        elif semantics == "GUIDANCE_NOT_REQUIREMENT":
            status = "GUIDANCE_BELOW" if delta is not None and delta < -1e-8 else "GUIDANCE_ABOVE" if delta is not None and delta > 1e-8 else "GUIDANCE_AT_REFERENCE"
            interpretation = "The breeder labels this as guidance, not a requirement; it must not be reported as a deficiency."
        elif semantics in {"TARGET_REFERENCE", "SPECIFICATION_REFERENCE"}:
            status = "BELOW_REFERENCE" if delta is not None and delta < -1e-8 else "ABOVE_REFERENCE" if delta is not None and delta > 1e-8 else "AT_REFERENCE"
            interpretation = "Distance from the published specification/reference only; the source does not automatically define a hard minimum."
        else:
            status = "REFERENCE_ONLY"
            interpretation = "Source semantics require a separate approved interpretation policy."
        nutrient_results.append({**base, "status": status, "supply": subtotal,
            "delta_to_reference": delta, "interpretation": interpretation})

    source_id = "IR_NUTR_2022_AP" if profile_kind == "all_plant_protein_based" else "IR_NUTR_2022_STD"
    ingredient_breakdown = {}
    for ingredient_id, fraction in fractions.items():
        ingredient = by_id[ingredient_id]
        contributions = {}
        for nutrient_id, record in (ingredient.get("nutrients") or {}).items():
            value = _as_finite_number(record.get("value")) if isinstance(record, Mapping) else None
            if value is not None and isinstance(record, Mapping) and record.get("basis") == "as_fed":
                contributions[str(nutrient_id)] = fraction * value
        ingredient_breakdown[ingredient_id] = {
            "inclusion_fraction": fraction,
            "inclusion_percent": fraction * 100.0,
            "amount_kg_per_tonne": fraction * 1000.0,
            "nutrient_contribution": contributions,
            "known_nutrient_ids": sorted(contributions),
        }
    source_url = (
        "https://aviagen.com/assets/Tech_Center/LIR_Broiler/IR-PlantProteinBasedBroilerNutritionSpecifications2022-EN.pdf"
        if profile_kind == "all_plant_protein_based" else
        "https://aviagen.com/assets/Tech_Center/LIR_Broiler/IR-BroilerNutritionSpecifications2022-EN.pdf"
    )
    return {
        "status": "ANALYSIS_ONLY_NO_FORMULA_CHANGE",
        "analysis_mode": "INDIAN_RIVER_REFERENCE_COMPARISON",
        "strain_profile_id": "INDIAN_RIVER",
        "sex_basis": "as_hatched",
        "profile_code": selected_profile,
        "profile_kind": profile_kind,
        "age_day": age_day,
        "target_market_weight_kg": target_market_weight_kg,
        "phase": phase,
        "source_phase_code": source_phase,
        "mass_balance": mass_balance,
        "inclusions": dict(fractions),
        "nutrients": nutrient_results,
        "ingredient_breakdown": ingredient_breakdown,
        "ideal_aa_ratio_reference": ratio_rows,
        "release_gate": gate,
        "source": {
            "source_id": source_id,
            "source_version": "2022",
            "source_hash": "0f33bf7eaf07863e7ff1ca72a34577a0bf71f3573371010c9cddb33e1c400910",
            "hash_scope": "normalized_extract",
            "source_locator": source_url,
            "supporting_guidance_version": "2025",
        },
        "cost_per_kg_as_fed": None,
        "cost_status": "UNAVAILABLE_NOT_REQUESTED",
        "currency": None,
        "production_eligible": False,
        "solver_eligible": False,
        "preview_only": True,
        "formula_changed": False,
        "optimization_performed": False,
        "partial_data_only": any(row["status"] in {"MISSING_INPUT_DATA", "SOURCE_SYSTEM_MAPPING_NOT_AVAILABLE", "SOURCE_CONFLICT"} for row in nutrient_results),
        "warnings": [
            "مقایسه فقط با جدول عددی Indian River نسخه ۲۰۲۲ انجام شده است؛ مکمل ۲۰۲۵ راهنمای تفسیری است، نه جدول عددی جایگزین.",
            "مشخصات تغذیه‌ای این منابع بر مبنای As-hatched است؛ تفکیک عددی نر/ماده از این جدول استنتاج نمی‌شود.",
            "مقادیر مواد اولیه ورودی کاربر هستند و این مسیر آنالیز lot، COA یا تأیید آزمایشگاهی را احراز نمی‌کند.",
            "مقادیر TARGET_REFERENCE و SPECIFICATION_REFERENCE به‌صورت خودکار حداقل قطعی نیستند؛ CRUDE_PROTEIN در منبع راهنمایی است، نه الزام.",
            "ADDED_AMOUNT به معنی مقدار افزوده‌شده در هر کیلو خوراک کامل است و از غلظت کل مواد اولیه استنتاج نمی‌شود.",
            "این گزارش فرمول را تغییر نمی‌دهد، بهینه‌سازی انجام نمی‌دهد و مجوز ساخت/تولید صادر نمی‌کند.",
            *[f"گیت بازبینی منبع: {issue}" for issue in gate.get("issues", [])],
        ],
    }
