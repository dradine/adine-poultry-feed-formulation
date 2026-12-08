"""User-defined, provenance-bound nutrient equations (no dynamic eval)."""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Mapping
import math

from .formulation import Ingredient, NutrientMeta


@dataclass(frozen=True)
class NutrientEquation:
    equation_id: str
    output_nutrient_id: str
    input_coefficients: Mapping[str, float]
    intercept: float
    output_meta: NutrientMeta
    input_meta: Mapping[str, NutrientMeta]
    source_id: str
    source_version: str
    source_locator: str
    method_id: str
    applicability: str = "INGREDIENT"

    def validate(self) -> None:
        if not self.equation_id or not self.output_nutrient_id or not self.source_id or not self.source_version or not self.source_locator or not self.method_id:
            raise ValueError("equation identity and source provenance are required")
        if self.applicability not in {"INGREDIENT", "FORMULA", "BOTH"}:
            raise ValueError("applicability must be INGREDIENT, FORMULA or BOTH")
        if not self.input_coefficients or set(self.input_coefficients) != set(self.input_meta):
            raise ValueError("input coefficient and metadata keys must match")
        if isinstance(self.intercept, bool) or not isinstance(self.intercept, (int, float)) or not math.isfinite(self.intercept):
            raise ValueError("equation intercept must be finite")
        for key, coefficient in self.input_coefficients.items():
            if isinstance(coefficient, bool) or not isinstance(coefficient, (int, float)) or not math.isfinite(coefficient):
                raise ValueError(f"{key}: equation coefficient must be finite")
            if not isinstance(self.input_meta[key], NutrientMeta):
                raise ValueError(f"{key}: input nutrient metadata must be NutrientMeta")
        if not isinstance(self.output_meta, NutrientMeta):
            raise ValueError("output_meta must be NutrientMeta")


def calculate_derived_nutrient(
    nutrient_values: Mapping[str, float],
    nutrient_metadata: Mapping[str, NutrientMeta],
    equation: NutrientEquation,
) -> dict:
    equation.validate()
    missing = set(equation.input_coefficients) - set(nutrient_values)
    if missing:
        raise ValueError(f"equation inputs missing: {sorted(missing)}")
    for nutrient_id, expected_meta in equation.input_meta.items():
        actual_meta = nutrient_metadata.get(nutrient_id)
        if actual_meta != expected_meta:
            raise ValueError(f"{nutrient_id}: equation input unit/basis/system mismatch")
    total = float(equation.intercept)
    contributions = {}
    for nutrient_id, coefficient in equation.input_coefficients.items():
        value = nutrient_values[nutrient_id]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f"{nutrient_id}: input value must be finite")
        contribution = float(coefficient) * float(value)
        contributions[nutrient_id] = contribution
        total += contribution
    return {
        "equation_id": equation.equation_id,
        "output_nutrient_id": equation.output_nutrient_id,
        "value": total,
        "unit": equation.output_meta.unit,
        "basis": equation.output_meta.basis,
        "system_id": equation.output_meta.system_id,
        "input_contributions": contributions,
        "source_id": equation.source_id,
        "source_version": equation.source_version,
        "source_locator": equation.source_locator,
        "method_id": equation.method_id,
        "solver_eligible": False,
        "review_required": True,
    }


def apply_equation_to_ingredient(ingredient: Ingredient, equation: NutrientEquation) -> dict:
    if equation.applicability not in {"INGREDIENT", "BOTH"}:
        raise ValueError("equation is not applicable to ingredient matrices")
    result = calculate_derived_nutrient(ingredient.nutrients_per_kg, ingredient.nutrient_metadata or {}, equation)
    nutrients = dict(ingredient.nutrients_per_kg)
    metadata = dict(ingredient.nutrient_metadata or {})
    nutrients[equation.output_nutrient_id] = result["value"]
    metadata[equation.output_nutrient_id] = equation.output_meta
    updated = replace(
        ingredient, nutrients_per_kg=nutrients, nutrient_metadata=metadata,
        matrix_status="MANUAL_SCENARIO", evidence_class="USER_DEFINED_EQUATION_REQUIRES_REVIEW",
        source_id=equation.source_id, source_version=equation.source_version,
        source_locator=equation.source_locator,
    )
    return {"ingredient": updated, "equation_result": result,
            "production_eligible": False}
