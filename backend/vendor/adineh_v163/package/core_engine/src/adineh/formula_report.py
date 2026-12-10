"""Feed specification, nutrient contribution and formula comparison reports."""
from __future__ import annotations

from typing import Mapping, Sequence
import math

from .formulation import Ingredient, NutrientConstraint, RatioConstraint
from .manual_workbench import analyze_manual_formula


def build_formula_report(
    formula_id: str,
    version: str,
    inclusion_fraction: Mapping[str, float],
    ingredients: Sequence[Ingredient],
    constraints: Sequence[NutrientConstraint],
    *,
    ratio_constraints: Sequence[RatioConstraint] = (),
    original_constraints: Sequence[NutrientConstraint] | None = None,
    prices_per_kg: Mapping[str, float] | None = None,
    batch_kg: float | None = None,
    solver_metadata: Mapping | None = None,
    ingredient_display_names: Mapping[str, str] | None = None,
) -> dict:
    if not formula_id or not version:
        raise ValueError("formula_id and version are required")
    analysis = analyze_manual_formula(
        inclusion_fraction, ingredients, constraints,
        ratio_constraints=ratio_constraints,
        prices_per_kg=prices_per_kg,
        batch_size_kg=batch_kg,
        original_constraints=original_constraints,
    )
    by_id = {i.ingredient_id: i for i in ingredients}
    if ingredient_display_names is not None and (not isinstance(ingredient_display_names, Mapping) or set(ingredient_display_names) - set(by_id)):
        raise ValueError("ingredient_display_names must map known ingredient IDs")
    ingredient_display_names = ingredient_display_names or {}
    nutrient_totals = analysis["nutrient_totals"]
    nutrient_spec = []
    for c in constraints:
        actual = nutrient_totals.get(c.nutrient_id)
        min_margin = None if c.minimum_per_kg is None else actual - c.minimum_per_kg
        max_margin = None if c.maximum_per_kg is None else c.maximum_per_kg - actual
        if (min_margin is not None and min_margin < -1e-8) or (max_margin is not None and max_margin < -1e-8):
            status = "BELOW_MINIMUM" if min_margin is not None and min_margin < -1e-8 else "ABOVE_MAXIMUM"
        else:
            status = "WITHIN_SPEC"
        percent_of_min = None
        if c.minimum_per_kg not in (None, 0):
            percent_of_min = actual / c.minimum_per_kg * 100
        nutrient_spec.append({
            "nutrient_id": c.nutrient_id,
            "actual_per_kg": actual,
            "minimum_per_kg": c.minimum_per_kg,
            "maximum_per_kg": c.maximum_per_kg,
            "minimum_margin": min_margin,
            "maximum_margin": max_margin,
            "percent_of_minimum": percent_of_min,
            "unit": c.unit, "basis": c.basis, "system_id": c.system_id,
            "status": status,
        })
    ingredient_rows = []
    for ingredient_id, row in analysis["ingredient_breakdown"].items():
        ing = by_id[ingredient_id]
        ingredient_rows.append({
            **row,
            "ingredient_id": ingredient_id,
            "ingredient_name": ingredient_display_names.get(ingredient_id, ingredient_id),
            "cost_currency": ing.cost_currency,
            "variant_id": ing.variant_id,
            "lot_id": ing.lot_id,
            "matrix_status": ing.matrix_status,
            "evidence_class": ing.evidence_class,
            "source_id": ing.source_id,
            "source_version": ing.source_version,
            "source_locator": ing.source_locator,
        })
    ingredient_rows.sort(key=lambda x: (-x["inclusion_fraction"], x["ingredient_id"]))
    ratio_rows = []
    for r in ratio_constraints:
        num = nutrient_totals[r.numerator_nutrient_id]
        den = nutrient_totals[r.denominator_nutrient_id]
        ratio = num / den if den > 0 else None
        ratio_rows.append({
            "numerator_nutrient_id": r.numerator_nutrient_id,
            "denominator_nutrient_id": r.denominator_nutrient_id,
            "actual_ratio": ratio,
            "minimum_ratio": r.minimum_ratio,
            "denominator_actual": den,
            "denominator_minimum": r.denominator_minimum,
            "status": "WITHIN_SPEC" if ratio is not None and ratio >= r.minimum_ratio - 1e-8 and den >= r.denominator_minimum - 1e-8 else "OUT_OF_SPEC",
        })
    warnings = []
    if analysis["cost_status"] != "COMPLETE":
        warnings.append("COST_INCOMPLETE_NO_ZERO_PRICE_IMPUTED")
    if not analysis["active_profile_validation"]["passed"]:
        warnings.append("FORMULA_DOES_NOT_MEET_ALL_ACTIVE_NUTRIENT_AND_INGREDIENT_SPECS")
    if any(i["matrix_status"] == "MANUAL_SCENARIO" for i in ingredient_rows):
        warnings.append("MANUAL_OR_SCENARIO_INGREDIENT_MATRIX_PRESENT")
    return {
        "status": "FORMULA_REPORT_READY",
        "formula_id": formula_id,
        "version": version,
        "formula_cost_per_kg": analysis["ingredient_cost_per_kg_feed"],
        "cost_currency": analysis["cost_currency"],
        "batch_kg": batch_kg,
        "batch_cost": analysis["batch_cost"],
        "cost_status": analysis["cost_status"],
        "ingredient_usage": ingredient_rows,
        "nutrient_specification": nutrient_spec,
        "nutrient_totals": nutrient_totals,
        "ratio_specification": ratio_rows,
        "validation": analysis["active_profile_validation"],
        "original_profile_validation": analysis["original_profile_validation"],
        "chart_data": {
            "nutrient_actual_vs_minimum": [
                {"nutrient_id": x["nutrient_id"], "actual": x["actual_per_kg"],
                 "minimum": x["minimum_per_kg"], "maximum": x["maximum_per_kg"],
                 "percent_of_minimum": x["percent_of_minimum"], "unit": x["unit"]}
                for x in nutrient_spec
            ],
            "ingredient_inclusion_percent": [
                {"ingredient_id": x["ingredient_id"], "inclusion_percent": x["inclusion_percent"]}
                for x in ingredient_rows
            ],
        },
        "solver_metadata": dict(solver_metadata or {}),
        "warnings": warnings,
        "production_eligible": False,
    }


def compare_formula_reports(reports: Sequence[Mapping]) -> dict:
    if len(reports) < 2:
        raise ValueError("at least two formula reports are required")
    ids = [r.get("formula_id") for r in reports]
    if any(not x for x in ids) or len(ids) != len(set(ids)):
        raise ValueError("formula report IDs must be present and unique")
    nutrient_ids = sorted({n["nutrient_id"] for r in reports for n in r.get("nutrient_specification", [])})
    ingredient_ids = sorted({i["ingredient_id"] for r in reports for i in r.get("ingredient_usage", [])})
    summary = []
    for report in reports:
        nmap = {n["nutrient_id"]: n for n in report.get("nutrient_specification", [])}
        imap = {i["ingredient_id"]: i for i in report.get("ingredient_usage", [])}
        summary.append({
            "formula_id": report["formula_id"], "version": report.get("version"),
            "cost_per_kg": report.get("formula_cost_per_kg"),
            "currency": report.get("cost_currency"),
            "nutrients": {n: nmap.get(n, {}).get("actual_per_kg") for n in nutrient_ids},
            "ingredient_inclusion_percent": {i: imap.get(i, {}).get("inclusion_percent", 0.0) for i in ingredient_ids},
            "validation_passed": report.get("validation", {}).get("passed", False),
        })
    currencies = {r.get("currency") for r in summary if r.get("cost_per_kg") is not None}
    cost_comparable = len(currencies) == 1 and all(r.get("cost_per_kg") is not None for r in summary)
    return {
        "status": "FORMULA_COMPARISON_READY",
        "formulas": summary,
        "nutrient_ids": nutrient_ids,
        "ingredient_ids": ingredient_ids,
        "cost_comparable": cost_comparable,
        "cost_currency": next(iter(currencies)) if len(currencies) == 1 else None,
        "production_eligible": False,
    }
