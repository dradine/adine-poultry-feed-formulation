from __future__ import annotations

import pytest

from pathlib import Path

from adineh.v1_1_vendor import extract_v1_1_bundle, verify_v1_1_engine
from adineh.engine_v1_1_adapter import (
    V11AdapterError, adapt_approved_lot_analyses, build_v1_1_lot_matrix_preview,
    validate_approved_lot_assay_cohort,
)


def lot(**updates):
    return {
        "lot_id": "lot-1", "tenant_id": "tenant-1", "ingredient_id": "MAIZE_GRAIN",
        "status": "verified", "deleted_at": None, "coa_document_ref": "private/coa/coa-1.pdf",
        "coa_review_status": "approved", **updates,
    }


def assay(nutrient_id="CRUDE_PROTEIN", **updates):
    return {
        "analysis_id": "analysis-1", "source_version_id": "source-version-1", "tenant_id": "tenant-1", "lot_id": "lot-1",
        "nutrient_id": nutrient_id, "value": 85.0, "unit": "g/kg", "basis": "as_fed",
        "digestibility_system": "not_applicable", "energy_system": None,
        "method": "AOAC-990.03", "lab_name": "Lab-A", "uncertainty": 1.5,
        "sample_date": "2026-11-01", "review_status": "approved",
        "reviewed_by": "reviewer-1", "reviewed_at": "2026-11-03T10:00:00Z",
        "superseded_at": None, **updates,
    }


def test_maps_cp_g_per_kg_to_v11_percent_without_changing_basis():
    result = adapt_approved_lot_analyses(lot(), [assay()], tenant_id="tenant-1")
    assert result["assays"] == [{
        "ingredient_id": "MAIZE_GRAIN", "lot_id": "lot-1", "analyte_id": "CP",
        "value": 8.5, "unit": "%", "basis": "as-fed", "method_id": "AOAC-990.03",
        "lab_id": "Lab-A", "sample_date": "2026-11-01", "source_status": "APPROVED",
        "uncertainty_sd": 1.5, "system_id": "NA", "coa_id": "private/coa/coa-1.pdf",
        "source_locator": "private/coa/coa-1.pdf", "approved_by": "reviewer-1",
        "approval_date": "2026-11-03",
    }]
    assert result["production_eligible"] is False


def test_maps_only_explicit_sid_amino_acid_systems():
    row = assay("LYSINE", value=1.1, unit="%", digestibility_system="SID")
    result = adapt_approved_lot_analyses(lot(), [row])
    assert result["assays"][0]["analyte_id"] == "SID_LYS"
    assert result["assays"][0]["system_id"] == "SID"


def test_maps_generic_digestible_amino_acid_only_to_v11_unspecified_digestible_class():
    row = assay("LYSINE", value=1.1, unit="%", digestibility_system="digestible")
    result = adapt_approved_lot_analyses(lot(), [row])
    assert result["assays"][0]["analyte_id"] == "DIG_LYS"
    assert result["assays"][0]["system_id"] == "DIGESTIBLE_UNSPECIFIED"


def test_maps_linoleic_acid_as_total_not_as_digestible_amino_acid():
    row = assay("LINOLEIC_ACID", value=1.2, unit="%", digestibility_system="total")
    result = adapt_approved_lot_analyses(lot(), [row])
    assert result["assays"][0]["analyte_id"] == "LINOLEIC_ACID"
    assert result["assays"][0]["system_id"] == "TOTAL"


def test_canonical_total_lysine_is_excluded_until_builder_retains_total_aa():
    row = assay("AA_LYS_TOTAL", value=11.0, unit="g/kg", digestibility_system="total")
    result = adapt_approved_lot_analyses(lot(), [row])
    assert result["assays"] == []
    assert result["excluded_nutrient_ids"] == ["AA_LYS_TOTAL"]

def test_canonical_total_lysine_is_never_relabelled_as_sid():
    row = assay("AA_LYS_TOTAL", value=11.0, unit="g/kg", digestibility_system="SID")
    result = adapt_approved_lot_analyses(lot(), [row])
    assert result["assays"] == []
    assert result["excluded_nutrient_ids"] == ["AA_LYS_TOTAL"]

def test_canonical_total_phosphorus_maps_separately_from_available_phosphorus():
    row = assay("PHOSPHORUS_TOTAL", value=6.5, unit="g/kg", digestibility_system="total")
    result = adapt_approved_lot_analyses(lot(), [row])
    assert result["assays"][0]["analyte_id"] == "P_total"
    assert result["assays"][0]["value"] == pytest.approx(0.65)

def test_canonical_ndf_maps_to_v11_ndf_analyte():
    row = assay("NDF", value=12.0, unit="%", digestibility_system="not_applicable")
    result = adapt_approved_lot_analyses(lot(), [row])
    assert result["assays"][0]["analyte_id"] == "NDF"
    assert result["assays"][0]["value"] == pytest.approx(12.0)


def test_converts_mcal_to_kcal_only_for_matching_amen():
    row = assay("AMEn", value=3.05, unit="Mcal/kg", energy_system="AMEn")
    result = adapt_approved_lot_analyses(lot(), [row])
    assert result["assays"][0]["value"] == pytest.approx(3050)
    assert result["assays"][0]["unit"] == "kcal/kg"
    assert result["assays"][0]["system_id"] == "AMEn"


@pytest.mark.parametrize("changes,code", [
    ({"review_status": "pending"}, "BLOCKED_UNAPPROVED_ANALYSIS"),
    ({"reviewed_by": None}, "BLOCKED_MISSING_REVIEWER"),
    ({"reviewed_at": None}, "BLOCKED_MISSING_ASSAY_DATE"),
    ({"basis": "dry_matter"}, "BLOCKED_UNSUPPORTED_BASIS"),
    ({"unit": "mg/kg"}, "BLOCKED_UNSUPPORTED_ASSAY_UNIT"),
    ({"digestibility_system": "total"}, "BLOCKED_NUTRIENT_SYSTEM_MISMATCH"),
    ({"energy_system": "ME"}, "BLOCKED_UNEXPECTED_ENERGY_SYSTEM"),
])
def test_fail_closed_on_unverified_or_incompatible_assay_metadata(changes, code):
    with pytest.raises(V11AdapterError) as exc:
        adapt_approved_lot_analyses(lot(), [assay(**changes)])
    assert exc.value.code == code


def test_blocks_unverified_lot_missing_coa_and_wrong_tenant():
    cases = [
        (lot(status="pending"), None, "BLOCKED_UNVERIFIED_LOT"),
        (lot(coa_document_ref=None), None, "BLOCKED_MISSING_COA"),
        (lot(coa_review_status="pending"), None, "BLOCKED_UNREVIEWED_COA"),
        (lot(), "tenant-2", "BLOCKED_TENANT_MISMATCH"),
    ]
    for lot_row, tenant, code in cases:
        with pytest.raises(V11AdapterError) as exc:
            adapt_approved_lot_analyses(lot_row, [assay()], tenant_id=tenant)
        assert exc.value.code == code


def test_blocks_mixed_lot_duplicate_and_mixed_sample_date_or_lab():
    with pytest.raises(V11AdapterError, match="different lots"):
        adapt_approved_lot_analyses(lot(), [assay(), assay("SODIUM", lot_id="lot-2")])
    with pytest.raises(V11AdapterError, match="Duplicate active analysis"):
        adapt_approved_lot_analyses(lot(), [assay(), assay()])
    with pytest.raises(V11AdapterError) as exc:
        adapt_approved_lot_analyses(lot(), [assay(), assay("SODIUM", sample_date="2026-11-02")])
    assert exc.value.code == "BLOCKED_MIXED_SAMPLE_DATES"
    with pytest.raises(V11AdapterError) as exc:
        adapt_approved_lot_analyses(lot(), [assay(), assay("SODIUM", lab_name="Lab-B")])
    assert exc.value.code == "BLOCKED_MIXED_LABS"


def test_reports_non_v11_analytes_instead_of_silently_using_them():
    result = adapt_approved_lot_analyses(lot(), [assay(), assay("ZINC")])
    assert result["excluded_nutrient_ids"] == ["ZINC"]
    assert len(result["assays"]) == 1


def test_database_lysine_id_requires_explicit_sid_system_and_total_is_not_relabelled():
    total = assay("LYSINE", value=11.0, unit="g/kg", digestibility_system="total")
    with pytest.raises(V11AdapterError) as exc:
        adapt_approved_lot_analyses(lot(), [total])
    assert exc.value.code == "BLOCKED_NUTRIENT_SYSTEM_MISMATCH"


def test_analysis_manifest_preserves_database_ids_and_row_hash():
    result = adapt_approved_lot_analyses(lot(), [assay()])
    item = result["analysis_manifest"][0]
    assert item["analysis_id"] == "analysis-1"
    assert item["source_version_id"] == "source-version-1"
    assert item["mapped_analyte_id"] == "CP"
    assert len(item["analysis_sha256"]) == 64


def _complete_arian_assays():
    rows = []
    specs = [
        ("ME", 3000.0, "kcal/kg", "not_applicable", "ME"),
        ("CRUDE_PROTEIN", 20.0, "%", "not_applicable", None),
        ("ETHER_EXTRACT", 5.0, "%", "not_applicable", None),
        ("CRUDE_FIBRE", 3.0, "%", "not_applicable", None),
        ("NDF", 12.0, "%", "not_applicable", None),
        ("PHOSPHORUS_TOTAL", 6.5, "g/kg", "total", None),
        ("MAGNESIUM", 0.2, "%", "total", None),
        ("LYSINE", 1.0, "%", "digestible", None),
        ("METHIONINE", 0.5, "%", "digestible", None),
        ("MET_CYS", 0.9, "%", "digestible", None),
        ("THREONINE", 0.7, "%", "digestible", None),
        ("VALINE", 0.8, "%", "digestible", None),
        ("ISOLEUCINE", 0.7, "%", "digestible", None),
        ("ARGININE", 1.2, "%", "digestible", None),
        ("TRYPTOPHAN", 0.2, "%", "digestible", None),
        ("LEUCINE", 1.4, "%", "digestible", None),
        ("CALCIUM_TOTAL", 0.9, "%", "total", None),
        ("AVAILABLE_P_BROILER", 0.45, "%", "available", None),
        ("SODIUM", 0.15, "%", "total", None),
        ("CHLORIDE", 0.2, "%", "total", None),
        ("POTASSIUM", 0.7, "%", "total", None),
        ("LINOLEIC_ACID", 1.5, "%", "total", None),
    ]
    for index, (nutrient, value, unit, system, energy) in enumerate(specs, start=1):
        rows.append(assay(
            nutrient, analysis_id=f"analysis-{index}", source_version_id=f"source-version-{index}",
            value=value, unit=unit, digestibility_system=system, energy_system=energy,
        ))
    return rows


@pytest.fixture(scope="module", autouse=True)
def _load_real_v1_1_runtime(tmp_path_factory):
    backend_root = Path(__file__).resolve().parents[1]
    archive = backend_root / "vendor" / "Adineh_Internal_Research_Engine_v1_1_Patched.zip"
    vendor_dir = tmp_path_factory.mktemp("v1_1_vendor")
    package_root = extract_v1_1_bundle(archive, vendor_dir)
    verify_v1_1_engine(package_root)


def test_runs_real_v11_lot_matrix_builder_as_read_only_preview():
    result = build_v1_1_lot_matrix_preview(
        lot(), _complete_arian_assays(), tenant_id="tenant-1",
        strain_product_id="ARIAN_BROILER", cost_per_kg=12000, cost_currency="IRR",
    )
    assert result["status"] == "APPROVED_LOT_MATRIX", {"message": result.get("message"), "missing_analytes": result.get("missing_analytes"), "metadata": result.get("nutrient_metadata")}
    assert result["nutrients_per_kg"]["CP"] == pytest.approx(200)
    assert result["nutrients_per_kg"]["ME"] == pytest.approx(3000)
    expected_optional = {"EE", "CF", "NDF", "P_total", "Mg"}
    missing_optional = expected_optional.difference(result["nutrients_per_kg"])
    assert not missing_optional, {"missing": sorted(missing_optional), "available": sorted(result["nutrients_per_kg"].keys())}
    assert result["optimizer_connected"] is False
    assert result["production_eligible"] is False
    assert result["preview_only"] is True


def test_real_v11_builder_rejects_unmatched_ross_energy_system():
    result = build_v1_1_lot_matrix_preview(
        lot(), _complete_arian_assays(), tenant_id="tenant-1",
        strain_product_id="ROSS_308", cost_per_kg=12000, cost_currency="IRR",
    )
    assert result["status"] == "BLOCKED_INCOMPLETE_MATRIX" or result["status"] == "BLOCKED_BASIS_OR_SYSTEM_MISMATCH"
    assert result["production_eligible"] is False


def test_real_v11_builder_rejects_non_positive_price():
    result = build_v1_1_lot_matrix_preview(
        lot(), _complete_arian_assays(), tenant_id="tenant-1",
        strain_product_id="ARIAN_BROILER", cost_per_kg=0, cost_currency="IRR",
    )
    assert result["status"] == "BLOCKED_INVALID_INPUT"
    assert result["production_eligible"] is False


def test_shared_cohort_validator_checks_unsupported_rows_for_mixed_date_and_lab():
    unsupported = assay("AA_LYS_TOTAL", analysis_id="analysis-2", sample_date="2026-11-02")
    with pytest.raises(V11AdapterError) as mixed_date:
        validate_approved_lot_assay_cohort(lot(), [assay(), unsupported], tenant_id="tenant-1")
    assert mixed_date.value.code == "BLOCKED_MIXED_SAMPLE_DATES"

    unsupported_same_day_other_lab = assay(
        "AA_LYS_TOTAL", analysis_id="analysis-3", lab_name="Lab-B"
    )
    with pytest.raises(V11AdapterError) as mixed_lab:
        validate_approved_lot_assay_cohort(lot(), [assay(), unsupported_same_day_other_lab], tenant_id="tenant-1")
    assert mixed_lab.value.code == "BLOCKED_MIXED_LABS"
