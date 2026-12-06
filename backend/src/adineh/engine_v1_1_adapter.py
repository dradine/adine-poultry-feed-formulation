"""Strict adapter from tenant-scoped Supabase lot analyses to v1.1 LotAssay records.

This module performs metadata-preserving normalization only. It never substitutes literature
priors, infers digestibility, or treats a total amino-acid value as SID.
"""
from __future__ import annotations

from datetime import date
import hashlib
import json
import math
from typing import Any


class V11AdapterError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


# Canonical database nutrient IDs -> (v1.1 analyte ID, value kind, accepted system map).
# Aliases are intentionally not guessed. Add a new ID only after the DB ontology is reviewed.
# Legacy active-optimizer analyte IDs are retained explicitly for backward compatibility.
# Canonical nutrient IDs below represent total composition and must never be relabelled SID.
_DIGESTIBLE_ANALYTE_BY_NUTRIENT = {
    "LYSINE": "DIG_LYS",
    "METHIONINE": "DIG_MET",
    "MET_CYS": "DIG_MET_CYS",
    "THREONINE": "DIG_THR",
    "VALINE": "DIG_VAL",
    "ISOLEUCINE": "DIG_ILE",
    "ARGININE": "DIG_ARG",
    "TRYPTOPHAN": "DIG_TRP",
    "LEUCINE": "DIG_LEU",
}

_CROSSWALK: dict[str, tuple[str, str, dict[str, str]]] = {
    # Proximate composition and minerals.
    "CRUDE_PROTEIN": ("CP", "percent", {"not_applicable": "NA"}),
    "ETHER_EXTRACT": ("EE", "percent", {"not_applicable": "NA"}),
    "CRUDE_FIBRE": ("CF", "percent", {"not_applicable": "NA"}),
    "NDF": ("NDF", "percent", {"not_applicable": "NA"}),
    "CALCIUM_TOTAL": ("Ca", "percent", {"total": "TOTAL", "not_applicable": "TOTAL"}),
    "PHOSPHORUS_TOTAL": ("P_total", "percent", {"total": "TOTAL", "not_applicable": "TOTAL"}),
    "AVAILABLE_P_BROILER": (
        "P_available", "percent",
        {"available_classical": "CLASSICAL_AVAILABLE_P", "available": "AVAILABLE_UNSPECIFIED"},
    ),
    "SODIUM": ("Na", "percent", {"total": "TOTAL", "not_applicable": "TOTAL"}),
    "CHLORIDE": ("Cl", "percent", {"total": "TOTAL", "not_applicable": "TOTAL"}),
    "POTASSIUM": ("K", "percent", {"total": "TOTAL", "not_applicable": "TOTAL"}),
    "MAGNESIUM": ("Mg", "percent", {"total": "TOTAL", "not_applicable": "TOTAL"}),
    # Canonical total amino-acid assays map only to v1.1 total analytes.
    # A total concentration is never converted to SID/digestible content here.
    "AA_LYS_TOTAL": ("Lys_total", "percent", {"total": "TOTAL"}),
    "AA_MET_TOTAL": ("Met_total", "percent", {"total": "TOTAL"}),
    "AA_MET_CYS_TOTAL": ("MetCys_total", "percent", {"total": "TOTAL"}),
    "AA_THR_TOTAL": ("Thr_total", "percent", {"total": "TOTAL"}),
    "AA_TRP_TOTAL": ("Trp_total", "percent", {"total": "TOTAL"}),
    "AA_ARG_TOTAL": ("Arg_total", "percent", {"total": "TOTAL"}),
    "AA_ILE_TOTAL": ("Ile_total", "percent", {"total": "TOTAL"}),
    "AA_LEU_TOTAL": ("Leu_total", "percent", {"total": "TOTAL"}),
    "AA_VAL_TOTAL": ("Val_total", "percent", {"total": "TOTAL"}),
    "AA_HIS_TOTAL": ("His_total", "percent", {"total": "TOTAL"}),
    "AA_PHE_TOTAL": ("Phe_total", "percent", {"total": "TOTAL"}),
    "AA_GLY_TOTAL": ("Gly_total", "percent", {"total": "TOTAL"}),
    "AA_SER_TOTAL": ("Ser_total", "percent", {"total": "TOTAL"}),
    "AA_TYR_TOTAL": ("Tyr_total", "percent", {"total": "TOTAL"}),
    "AA_ALA_TOTAL": ("Ala_total", "percent", {"total": "TOTAL"}),
    "AA_ASP_TOTAL": ("Asp_total", "percent", {"total": "TOTAL"}),
    "AA_GLU_TOTAL": ("Glu_total", "percent", {"total": "TOTAL"}),
    "AA_PRO_TOTAL": ("Pro_total", "percent", {"total": "TOTAL"}),
    # Legacy nutrient aliases retained for the existing active optimizer contract.
    "LYSINE": ("SID_LYS", "percent", {"SID": "SID"}),
    "METHIONINE": ("SID_MET", "percent", {"SID": "SID"}),
    "MET_CYS": ("SID_MET_CYS", "percent", {"SID": "SID"}),
    "THREONINE": ("SID_THR", "percent", {"SID": "SID"}),
    "VALINE": ("SID_VAL", "percent", {"SID": "SID"}),
    "ISOLEUCINE": ("SID_ILE", "percent", {"SID": "SID"}),
    "ARGININE": ("SID_ARG", "percent", {"SID": "SID"}),
    "TRYPTOPHAN": ("SID_TRP", "percent", {"SID": "SID"}),
    "LEUCINE": ("SID_LEU", "percent", {"SID": "SID"}),
    "LINOLEIC_ACID": ("LINOLEIC_ACID", "percent", {"total": "TOTAL", "not_applicable": "TOTAL"}),
    "AMEn": ("AMEn", "energy", {"not_applicable": "AMEn"}),
    "ME": ("ME", "energy", {"not_applicable": "ME_UNSPECIFIED"}),
}


def _required_text(row: dict[str, Any], key: str, code: str) -> str:
    value = row.get(key)
    if not isinstance(value, str) or not value.strip():
        raise V11AdapterError(code, f"Required field {key} is missing.")
    return value.strip()


def _iso_day(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise V11AdapterError("BLOCKED_MISSING_ASSAY_DATE", f"{label} is missing.")
    day = value.strip()[:10]
    try:
        date.fromisoformat(day)
    except ValueError as exc:
        raise V11AdapterError("BLOCKED_INVALID_ASSAY_DATE", f"{label} must contain an ISO date.") from exc
    return day


def _normalized_value(row: dict[str, Any], value_kind: str) -> tuple[float, str]:
    value = row.get("value")
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise V11AdapterError("BLOCKED_INVALID_ASSAY_VALUE", "Assay value must be finite and non-negative.")
    unit = row.get("unit")
    if value_kind == "percent":
        if unit in {"%", "percent"}:
            return float(value), "%"
        if unit == "g/kg":
            return float(value) / 10.0, "%"
    elif value_kind == "energy":
        if unit == "kcal/kg":
            return float(value), "kcal/kg"
        if unit == "Mcal/kg":
            return float(value) * 1000.0, "kcal/kg"
    raise V11AdapterError(
        "BLOCKED_UNSUPPORTED_ASSAY_UNIT",
        f"Unit {unit!r} cannot be normalized for {row.get('nutrient_id')}.",
    )




def validate_approved_lot_assay_cohort(
    lot: dict[str, Any],
    analyses: list[dict[str, Any]],
    *,
    tenant_id: str | None = None,
) -> dict[str, str]:
    """Shared fail-closed cohort validation for preview and operational solver inputs."""
    if not isinstance(lot, dict) or not isinstance(analyses, list):
        raise V11AdapterError("BLOCKED_INVALID_ADAPTER_INPUT", "Lot and analysis rows must be objects.")
    lot_id = _required_text(lot, "lot_id", "BLOCKED_INVALID_LOT")
    if lot.get("status") != "verified" or lot.get("deleted_at") is not None:
        raise V11AdapterError("BLOCKED_UNVERIFIED_LOT", "Only verified, non-deleted lots may be used.")
    if tenant_id is not None and lot.get("tenant_id") != tenant_id:
        raise V11AdapterError("BLOCKED_TENANT_MISMATCH", "Lot does not belong to the requested tenant.")
    coa_id = _required_text(lot, "coa_document_ref", "BLOCKED_MISSING_COA")
    if lot.get("coa_review_status") not in {"approved", "accepted"}:
        raise V11AdapterError("BLOCKED_UNREVIEWED_COA", "The lot COA has not been approved.")
    if not analyses:
        raise V11AdapterError("BLOCKED_NO_APPROVED_ANALYSES", "No approved laboratory analyses were supplied.")

    sample_dates: set[str] = set()
    labs: set[str] = set()
    for row in analyses:
        if not isinstance(row, dict):
            raise V11AdapterError("BLOCKED_INVALID_ANALYSIS_ROW", "Every analysis row must be an object.")
        if row.get("lot_id") != lot_id:
            raise V11AdapterError("BLOCKED_MIXED_LOTS", "Analysis rows from different lots cannot be combined.")
        if tenant_id is not None and row.get("tenant_id") != tenant_id:
            raise V11AdapterError("BLOCKED_TENANT_MISMATCH", "Analysis row does not belong to the requested tenant.")
        if row.get("review_status") != "approved" or row.get("superseded_at") is not None:
            raise V11AdapterError("BLOCKED_UNAPPROVED_ANALYSIS", "Only active approved analyses may be used.")
        _required_text(row, "analysis_id", "BLOCKED_MISSING_ANALYSIS_ID")
        _required_text(row, "nutrient_id", "BLOCKED_MISSING_NUTRIENT")
        _required_text(row, "reviewed_by", "BLOCKED_MISSING_REVIEWER")
        approval_day = _iso_day(row.get("reviewed_at"), "reviewed_at")
        sample_day = _iso_day(row.get("sample_date"), "sample_date")
        if approval_day < sample_day:
            raise V11AdapterError("BLOCKED_INVALID_REVIEW_DATE", "Analysis approval cannot precede sample date.")
        _required_text(row, "method", "BLOCKED_MISSING_METHOD")
        lab = _required_text(row, "lab_name", "BLOCKED_MISSING_LAB")
        sample_dates.add(sample_day)
        labs.add(lab)
    if len(sample_dates) != 1:
        raise V11AdapterError("BLOCKED_MIXED_SAMPLE_DATES", "A lot assay cohort cannot combine sample dates.")
    if len(labs) != 1:
        raise V11AdapterError("BLOCKED_MIXED_LABS", "A lot assay cohort cannot combine laboratories.")
    return {
        "lot_id": lot_id,
        "coa_id": coa_id,
        "sample_date": next(iter(sample_dates)),
        "lab_id": next(iter(labs)),
    }


def adapt_approved_lot_analyses(
    lot: dict[str, Any],
    analyses: list[dict[str, Any]],
    *,
    tenant_id: str | None = None,
) -> dict[str, Any]:
    """Return exact v1.1 LotAssay payloads plus an explicit list of excluded analytes."""
    cohort = validate_approved_lot_assay_cohort(lot, analyses, tenant_id=tenant_id)
    lot_id = cohort["lot_id"]
    coa_id = cohort["coa_id"]

    adapted: list[dict[str, Any]] = []
    analysis_manifest: list[dict[str, Any]] = []
    excluded: set[str] = set()
    seen_db_nutrients: set[str] = set()
    seen_analytes: set[str] = set()
    sample_dates: set[str] = set()
    labs: set[str] = set()

    for row in analyses:
        if not isinstance(row, dict):
            raise V11AdapterError("BLOCKED_INVALID_ANALYSIS_ROW", "Every analysis row must be an object.")
        if row.get("lot_id") != lot_id:
            raise V11AdapterError("BLOCKED_MIXED_LOTS", "Analysis rows from different lots cannot be combined.")
        if tenant_id is not None and row.get("tenant_id") != tenant_id:
            raise V11AdapterError("BLOCKED_TENANT_MISMATCH", "Analysis row does not belong to the requested tenant.")
        if row.get("review_status") != "approved" or row.get("superseded_at") is not None:
            raise V11AdapterError("BLOCKED_UNAPPROVED_ANALYSIS", "Only active approved analyses may be adapted.")
        _required_text(row, "reviewed_by", "BLOCKED_MISSING_REVIEWER")
        approval_day = _iso_day(row.get("reviewed_at"), "reviewed_at")
        sample_day = _iso_day(row.get("sample_date"), "sample_date")
        if approval_day < sample_day:
            raise V11AdapterError("BLOCKED_INVALID_REVIEW_DATE", "Analysis approval cannot precede sample date.")
        analysis_id = _required_text(row, "analysis_id", "BLOCKED_MISSING_ANALYSIS_ID")
        source_version_id = row.get("source_version_id")
        if source_version_id is not None and not isinstance(source_version_id, str):
            raise V11AdapterError("BLOCKED_INVALID_SOURCE_VERSION", "source_version_id must be text.")
        method = _required_text(row, "method", "BLOCKED_MISSING_METHOD")
        lab = _required_text(row, "lab_name", "BLOCKED_MISSING_LAB")
        nutrient_id = _required_text(row, "nutrient_id", "BLOCKED_MISSING_NUTRIENT")
        row_digest = hashlib.sha256(
            json.dumps(row, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str).encode("utf-8")
        ).hexdigest()
        manifest_item = {
            "analysis_id": analysis_id,
            "source_version_id": source_version_id,
            "nutrient_id": nutrient_id,
            "reviewed_by": row["reviewed_by"],
            "approval_date": approval_day,
            "analysis_sha256": row_digest,
            "mapped_analyte_id": None,
        }
        if nutrient_id in seen_db_nutrients:
            raise V11AdapterError("BLOCKED_DUPLICATE_ANALYSIS", f"Duplicate active analysis for {nutrient_id}.")
        seen_db_nutrients.add(nutrient_id)

        mapping = _CROSSWALK.get(nutrient_id)
        if mapping is None:
            excluded.add(nutrient_id)
            analysis_manifest.append(manifest_item)
            continue
        analyte_id, value_kind, systems = mapping
        digestibility = row.get("digestibility_system")
        if digestibility == "digestible" and nutrient_id in _DIGESTIBLE_ANALYTE_BY_NUTRIENT:
            analyte_id = _DIGESTIBLE_ANALYTE_BY_NUTRIENT[nutrient_id]
            expected_system = "DIGESTIBLE_UNSPECIFIED"
        else:
            expected_system = systems.get(digestibility)
        if analyte_id in seen_analytes:
            raise V11AdapterError("BLOCKED_DUPLICATE_ANALYTE", f"Multiple database IDs map to {analyte_id}.")
        energy_system = row.get("energy_system")
        if expected_system is None:
            raise V11AdapterError(
                "BLOCKED_NUTRIENT_SYSTEM_MISMATCH",
                f"{nutrient_id} system {digestibility!r} is not an exact v1.1 crosswalk match.",
            )
        if value_kind == "energy":
            expected_energy = "AMEn" if nutrient_id == "AMEn" else "ME"
            if energy_system != expected_energy:
                raise V11AdapterError(
                    "BLOCKED_ENERGY_SYSTEM_MISMATCH",
                    f"{nutrient_id} requires energy_system={expected_energy}.",
                )
        elif energy_system is not None:
            raise V11AdapterError(
                "BLOCKED_UNEXPECTED_ENERGY_SYSTEM",
                f"{nutrient_id} must not carry an energy system.",
            )
        if row.get("basis") != "as_fed":
            raise V11AdapterError(
                "BLOCKED_UNSUPPORTED_BASIS",
                f"{nutrient_id} basis {row.get('basis')!r} is not an as-fed v1.1 assay.",
            )
        normalized, normalized_unit = _normalized_value(row, value_kind)
        uncertainty = row.get("uncertainty")
        if uncertainty is not None and (
            isinstance(uncertainty, bool) or not isinstance(uncertainty, (int, float))
            or not math.isfinite(uncertainty) or uncertainty < 0
        ):
            raise V11AdapterError("BLOCKED_INVALID_UNCERTAINTY", f"{nutrient_id} uncertainty is invalid.")

        manifest_item["mapped_analyte_id"] = analyte_id
        analysis_manifest.append(manifest_item)
        adapted.append({
            "ingredient_id": _required_text(lot, "ingredient_id", "BLOCKED_INVALID_LOT"),
            "lot_id": lot_id,
            "analyte_id": analyte_id,
            "value": normalized,
            "unit": normalized_unit,
            "basis": "as-fed",
            "method_id": method,
            "lab_id": lab,
            "sample_date": sample_day,
            "source_status": "APPROVED",
            "uncertainty_sd": float(uncertainty) if uncertainty is not None else None,
            "system_id": expected_system,
            "coa_id": coa_id,
            "source_locator": coa_id,
            "approved_by": row["reviewed_by"],
            "approval_date": approval_day,
        })
        seen_analytes.add(analyte_id)
        sample_dates.add(sample_day)
        labs.add(lab)

    if not adapted:
        return {
            "status": "BLOCKED_NO_SUPPORTED_ANALYTES",
            "assays": [],
            "excluded_nutrient_ids": sorted(excluded),
            "analysis_manifest": analysis_manifest,
            "lot_id": lot_id,
            "coa_id": coa_id,
            "production_eligible": False,
        }
    if len(sample_dates) != 1:
        raise V11AdapterError("BLOCKED_MIXED_SAMPLE_DATES", "A v1.1 matrix cannot combine sample dates.")
    if len(labs) != 1:
        raise V11AdapterError("BLOCKED_MIXED_LABS", "A v1.1 matrix cannot combine laboratories.")

    return {
        "status": "ADAPTED_ASSAYS_REQUIRES_PROFILE_COMPLETENESS_CHECK",
        "assays": adapted,
        "excluded_nutrient_ids": sorted(excluded),
        "analysis_manifest": analysis_manifest,
        "lot_id": lot_id,
        "coa_id": coa_id,
        "sample_date": next(iter(sample_dates)),
        "lab_id": next(iter(labs)),
        "production_eligible": False,
    }


def build_v1_1_lot_matrix_preview(
    lot: dict[str, Any],
    analyses: list[dict[str, Any]],
    *,
    tenant_id: str,
    strain_product_id: str,
    cost_per_kg: float,
    cost_currency: str,
    min_inclusion: float = 0.0,
    max_inclusion: float = 1.0,
) -> dict[str, Any]:
    """Run the real v1.1 LotMatrixBuilder, but return a read-only non-production preview."""
    adapted = adapt_approved_lot_analyses(lot, analyses, tenant_id=tenant_id)
    if adapted["status"] == "BLOCKED_NO_SUPPORTED_ANALYTES":
        return {
            **adapted,
            "strain_product_id": strain_product_id,
            "preview_only": True,
            "operational_use_allowed": False,
            "optimizer_connected": False,
        }
    try:
        from adineh_engine_v1_1.ingredient_matrix import LotAssay
        from adineh_engine_v1_1.lot_matrix import LotMatrixBuilder, profile_for_strain
    except ImportError as exc:
        raise V11AdapterError(
            "BLOCKED_V11_RUNTIME_UNAVAILABLE",
            "The versioned v1.1 engine package is not loaded in this runtime.",
        ) from exc
    try:
        profile = profile_for_strain(strain_product_id)
    except ValueError as exc:
        raise V11AdapterError("BLOCKED_UNSUPPORTED_STRAIN", str(exc)) from exc

    assay_objects = [LotAssay(**payload) for payload in adapted["assays"]]
    result = LotMatrixBuilder(profile).build(
        assay_objects,
        cost_per_kg,
        min_inclusion=min_inclusion,
        max_inclusion=max_inclusion,
        cost_currency=cost_currency,
    )
    ingredient = result.ingredient
    return {
        "status": result.status,
        "message": result.message,
        "missing_analytes": list(result.missing_analytes),
        "excluded_nutrient_ids": adapted["excluded_nutrient_ids"],
        "analysis_manifest": adapted["analysis_manifest"],
        "lot_id": adapted["lot_id"],
        "coa_id": adapted["coa_id"],
        "strain_product_id": strain_product_id,
        "ingredient_id": ingredient.ingredient_id if ingredient else None,
        "cost_per_kg": ingredient.cost_per_kg if ingredient else None,
        "cost_currency": ingredient.cost_currency if ingredient else cost_currency,
        "nutrients_per_kg": dict(ingredient.nutrients_per_kg) if ingredient else {},
        "nutrient_metadata": {
            nutrient: {"unit": meta.unit, "basis": meta.basis, "system_id": meta.system_id}
            for nutrient, meta in (ingredient.nutrient_metadata or {}).items()
        } if ingredient else {},
        "provenance": list(result.provenance),
        "preview_only": True,
        "operational_use_allowed": False,
        "production_eligible": False,
        "optimizer_connected": False,
    }
