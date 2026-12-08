"""Build solver-eligible nutrient vectors only from complete, approved, same-lot assays."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable
import math

from .ingredient_matrix import LotAssay, IngredientMatrix
from .formulation import Ingredient, NutrientMeta


# Profile tuple: (assay_unit, assay_basis, nutrient_system, normalization_kind)
ROSS_308_PROFILE = {
    "ME": ("kcal/kg", "as-fed", "ME_WPSA", "identity"),
    "CP": ("%", "as-fed", "NA", "percent"),
    "SID_LYS": ("%", "as-fed", "SID", "percent"),
    "SID_MET": ("%", "as-fed", "SID", "percent"),
    "SID_MET_CYS": ("%", "as-fed", "SID", "percent"),
    "SID_THR": ("%", "as-fed", "SID", "percent"),
    "SID_VAL": ("%", "as-fed", "SID", "percent"),
    "SID_ILE": ("%", "as-fed", "SID", "percent"),
    "SID_ARG": ("%", "as-fed", "SID", "percent"),
    "SID_TRP": ("%", "as-fed", "SID", "percent"),
    "SID_LEU": ("%", "as-fed", "SID", "percent"),
    "TOTAL_CA": ("%", "as-fed", "TOTAL", "percent"),
    "AVAILABLE_P": ("%", "as-fed", "CLASSICAL_AVAILABLE_P", "percent"),
    "NA": ("%", "as-fed", "TOTAL", "percent"),
    "CL": ("%", "as-fed", "TOTAL", "percent"),
    "K": ("%", "as-fed", "TOTAL", "percent"),
}

COBB500_PROFILE = {
    "AMEn": ("kcal/kg", "as-fed", "AMEn", "identity"),
    "CP": ("%", "as-fed", "NA", "percent"),
    "DIG_LYS": ("%", "as-fed", "DIGESTIBLE_UNSPECIFIED", "percent"),
    "DIG_MET": ("%", "as-fed", "DIGESTIBLE_UNSPECIFIED", "percent"),
    "DIG_MET_CYS": ("%", "as-fed", "DIGESTIBLE_UNSPECIFIED", "percent"),
    "DIG_THR": ("%", "as-fed", "DIGESTIBLE_UNSPECIFIED", "percent"),
    "DIG_VAL": ("%", "as-fed", "DIGESTIBLE_UNSPECIFIED", "percent"),
    "DIG_ILE": ("%", "as-fed", "DIGESTIBLE_UNSPECIFIED", "percent"),
    "DIG_ARG": ("%", "as-fed", "DIGESTIBLE_UNSPECIFIED", "percent"),
    "DIG_TRP": ("%", "as-fed", "DIGESTIBLE_UNSPECIFIED", "percent"),
    "DIG_LEU": ("%", "as-fed", "DIGESTIBLE_UNSPECIFIED", "percent"),
    "TOTAL_CA": ("%", "as-fed", "TOTAL", "percent"),
    "AVAILABLE_P": ("%", "as-fed", "AVAILABLE_UNSPECIFIED", "percent"),
    "NA": ("%", "as-fed", "TOTAL", "percent"),
    "CL": ("%", "as-fed", "TOTAL", "percent"),
    "K": ("%", "as-fed", "TOTAL", "percent"),
}

ARIAN_BROILER_PROFILE = {
    "ME": ("kcal/kg", "as-fed", "ME_UNSPECIFIED", "identity"),
    "CP": ("%", "as-fed", "NA", "percent"),
    "DIG_LYS": ("%", "as-fed", "DIGESTIBLE_UNSPECIFIED", "percent"),
    "DIG_MET": ("%", "as-fed", "DIGESTIBLE_UNSPECIFIED", "percent"),
    "DIG_MET_CYS": ("%", "as-fed", "DIGESTIBLE_UNSPECIFIED", "percent"),
    "DIG_THR": ("%", "as-fed", "DIGESTIBLE_UNSPECIFIED", "percent"),
    "DIG_VAL": ("%", "as-fed", "DIGESTIBLE_UNSPECIFIED", "percent"),
    "DIG_ILE": ("%", "as-fed", "DIGESTIBLE_UNSPECIFIED", "percent"),
    "DIG_ARG": ("%", "as-fed", "DIGESTIBLE_UNSPECIFIED", "percent"),
    "DIG_TRP": ("%", "as-fed", "DIGESTIBLE_UNSPECIFIED", "percent"),
    "DIG_LEU": ("%", "as-fed", "DIGESTIBLE_UNSPECIFIED", "percent"),
    "TOTAL_CA": ("%", "as-fed", "TOTAL", "percent"),
    "AVAILABLE_P": ("%", "as-fed", "AVAILABLE_UNSPECIFIED", "percent"),
    "NA": ("%", "as-fed", "TOTAL", "percent"),
    "CL": ("%", "as-fed", "TOTAL", "percent"),
    "K": ("%", "as-fed", "TOTAL", "percent"),
    "LINOLEIC_ACID": ("%", "as-fed", "TOTAL", "percent"),
}

HUBBARD_EP_PROFILE = {
    "ME": ("kcal/kg", "as-fed", "ME_UNSPECIFIED", "identity"),
    "CP": ("%", "as-fed", "NA", "percent"),
    "DIG_LYS": ("%", "as-fed", "DIGESTIBLE_UNSPECIFIED", "percent"),
    "DIG_MET": ("%", "as-fed", "DIGESTIBLE_UNSPECIFIED", "percent"),
    "DIG_MET_CYS": ("%", "as-fed", "DIGESTIBLE_UNSPECIFIED", "percent"),
    "DIG_THR": ("%", "as-fed", "DIGESTIBLE_UNSPECIFIED", "percent"),
    "DIG_VAL": ("%", "as-fed", "DIGESTIBLE_UNSPECIFIED", "percent"),
    "DIG_ILE": ("%", "as-fed", "DIGESTIBLE_UNSPECIFIED", "percent"),
    "DIG_ARG": ("%", "as-fed", "DIGESTIBLE_UNSPECIFIED", "percent"),
    "DIG_TRP": ("%", "as-fed", "DIGESTIBLE_UNSPECIFIED", "percent"),
    "DIG_LEU": ("%", "as-fed", "DIGESTIBLE_UNSPECIFIED", "percent"),
    "TOTAL_CA": ("%", "as-fed", "TOTAL", "percent"),
    "AVAILABLE_P": ("%", "as-fed", "AVAILABLE_UNSPECIFIED", "percent"),
    "NA": ("%", "as-fed", "TOTAL", "percent"),
    "CL": ("%", "as-fed", "TOTAL", "percent"),
    "K": ("%", "as-fed", "TOTAL", "percent"),
}

PROFILE_BY_STRAIN = {
    "ROSS_BROILER_2022": ROSS_308_PROFILE,
    "ROSS_308": ROSS_308_PROFILE,
    "ARBOR_ACRES_BROILER_2022": ROSS_308_PROFILE,
    "COBB_500": COBB500_PROFILE,
    "HUBBARD_EFFICIENCY_PLUS": HUBBARD_EP_PROFILE,
    "ARIAN_BROILER": ARIAN_BROILER_PROFILE,
}
DEFAULT_BROILER_PROFILE = ROSS_308_PROFILE


def profile_for_strain(strain_product_id: str) -> dict:
    try:
        return dict(PROFILE_BY_STRAIN[strain_product_id])
    except KeyError as exc:
        raise ValueError(f"No exact lot-assay profile for {strain_product_id}; select or define a product-specific profile") from exc


@dataclass(frozen=True)
class MatrixBuildResult:
    status: str
    ingredient: Ingredient | None
    missing_analytes: tuple[str, ...]
    provenance: tuple[dict, ...]
    message: str


class LotMatrixBuilder:
    def __init__(self, profile: dict | None = None):
        self.profile = profile or DEFAULT_BROILER_PROFILE

    def build(
        self,
        assays: Iterable[LotAssay],
        cost_per_kg: float,
        min_inclusion: float = 0,
        max_inclusion: float = 1,
        cost_currency: str | None = None,
    ) -> MatrixBuildResult:
        data = list(assays)
        if not data:
            return MatrixBuildResult("BLOCKED_NO_ASSAYS", None, tuple(self.profile), (), "No lot assay records supplied")
        if (
            isinstance(cost_per_kg, bool) or not isinstance(cost_per_kg, (int, float)) or not math.isfinite(cost_per_kg) or cost_per_kg < 0
            or isinstance(min_inclusion, bool) or isinstance(max_inclusion, bool)
            or not isinstance(min_inclusion, (int, float)) or not isinstance(max_inclusion, (int, float)) or not math.isfinite(min_inclusion) or not math.isfinite(max_inclusion)
            or not 0 <= min_inclusion <= max_inclusion <= 1
        ):
            return MatrixBuildResult("BLOCKED_INVALID_INPUT", None, (), (), "Invalid price or inclusion bounds")
        try:
            for a in data:
                IngredientMatrix.validate_lot_assay(a)
        except ValueError as exc:
            return MatrixBuildResult("BLOCKED_INVALID_ASSAY", None, (), (), str(exc))
        lot_ids = {(a.ingredient_id, a.lot_id) for a in data}
        if len(lot_ids) != 1:
            return MatrixBuildResult("BLOCKED_MIXED_LOTS", None, tuple(sorted(self.profile)), (), "Assays from different ingredient lots cannot be combined")
        coa_ids = {a.coa_id for a in data}
        source_locators = {a.source_locator for a in data}
        sample_dates = {a.sample_date for a in data}
        lab_ids = {a.lab_id for a in data}
        if len(coa_ids) != 1 or None in coa_ids:
            return MatrixBuildResult("BLOCKED_MIXED_COA", None, (), (), "All analytes must trace to one explicit COA/report ID")
        if len(source_locators) != 1 or None in source_locators:
            return MatrixBuildResult("BLOCKED_MIXED_COA_SOURCE", None, (), (), "All analytes must trace to one COA source locator")
        if len(sample_dates) != 1:
            return MatrixBuildResult("BLOCKED_MIXED_SAMPLE_DATES", None, (), (), "Assays from different sample dates cannot be combined")
        if len(lab_ids) != 1:
            return MatrixBuildResult("BLOCKED_MIXED_LABS", None, (), (), "Assays from different laboratories cannot be combined")
        ingredient_id, lot_id = next(iter(lot_ids))
        coa_id = next(iter(coa_ids))
        coa_locator = next(iter(source_locators))
        lookup = {}
        for a in data:
            if a.analyte_id in lookup:
                return MatrixBuildResult("BLOCKED_DUPLICATE_ASSAY", None, (), (), "Duplicate analyte requires explicit QC resolution")
            lookup[a.analyte_id] = a
        missing = tuple(sorted(set(self.profile) - set(lookup)))
        if missing:
            return MatrixBuildResult("BLOCKED_INCOMPLETE_MATRIX", None, missing, (), "Required nutrients missing; no literature substitution or zero imputation")
        if not cost_currency:
            return MatrixBuildResult("BLOCKED_COST_CURRENCY_MISSING", None, (), (), "Price currency must be explicit")
        nutrients, metadata, provenance = {}, {}, []
        for analyte, (unit, basis, system, kind) in self.profile.items():
            a = lookup[analyte]
            if a.unit != unit or a.basis.casefold() != basis.casefold() or a.system_id != system:
                return MatrixBuildResult(
                    "BLOCKED_BASIS_OR_SYSTEM_MISMATCH", None, (), (),
                    f"Unit, basis or nutrient system mismatch for {analyte}",
                )
            if kind == "percent":
                value = a.value * 10.0
                normalized_unit = "g/kg"
            elif kind == "identity":
                value = a.value
                normalized_unit = unit
            else:
                return MatrixBuildResult("BLOCKED_UNKNOWN_NORMALIZATION", None, (), (), f"Unknown normalization kind {kind}")
            nutrients[analyte] = value
            metadata[analyte] = NutrientMeta(normalized_unit, basis, system)
            provenance.append({
                "analyte_id": analyte, "lot_id": lot_id, "method_id": a.method_id,
                "lab_id": a.lab_id, "sample_date": a.sample_date, "coa_id": a.coa_id,
                "source_locator": a.source_locator, "approved_by": a.approved_by,
                "approval_date": a.approval_date, "sample_n": a.sample_n,
                "lod": a.lod, "loq": a.loq, "unit_original": a.unit,
                "unit_normalized": normalized_unit, "basis": a.basis, "system_id": a.system_id,
                "uncertainty_sd": a.uncertainty_sd,
            })
        ing = Ingredient(
            ingredient_id=ingredient_id, cost_per_kg=cost_per_kg,
            nutrients_per_kg=nutrients, min_inclusion=min_inclusion,
            max_inclusion=max_inclusion, matrix_status="APPROVED_LOT_ASSAY",
            nutrient_metadata=metadata, cost_currency=cost_currency,
            evidence_class="APPROVED_SAME_LOT_ASSAY",
            source_id="LAB_COA", source_version=coa_id,
            source_locator=coa_locator,
        )
        return MatrixBuildResult(
            "APPROVED_LOT_MATRIX", ing, (), tuple(provenance),
            "Complete same-lot assay matrix; percent values normalized to g/kg; energy retained in kcal/kg.",
        )
