from __future__ import annotations

import pytest

from adineh.engine_v1_1_adapter import V11AdapterError, adapt_approved_lot_analyses


def lot(**updates):
    return {
        "lot_id": "lot-1", "tenant_id": "tenant-1", "ingredient_id": "MAIZE_GRAIN",
        "status": "verified", "deleted_at": None, "coa_document_ref": "private/coa/coa-1.pdf",
        "coa_review_status": "approved", **updates,
    }


def assay(nutrient_id="CRUDE_PROTEIN", **updates):
    return {
        "analysis_id": "analysis-1", "tenant_id": "tenant-1", "lot_id": "lot-1",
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


def test_total_lysine_is_not_relabelled_as_sid():
    row = assay("AA_LYS_TOTAL", value=11.0, unit="g/kg")
    result = adapt_approved_lot_analyses(lot(), [row])
    assert result["assays"] == []
    assert result["excluded_nutrient_ids"] == ["AA_LYS_TOTAL"]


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
    result = adapt_approved_lot_analyses(lot(), [assay(), assay("AA_LYS_TOTAL")])
    assert result["excluded_nutrient_ids"] == ["AA_LYS_TOTAL"]
    assert len(result["assays"]) == 1


def test_database_lysine_id_requires_explicit_sid_system_and_total_is_not_relabelled():
    total = assay("LYSINE", value=11.0, unit="g/kg", digestibility_system="total")
    with pytest.raises(V11AdapterError) as exc:
        adapt_approved_lot_analyses(lot(), [total])
    assert exc.value.code == "BLOCKED_NUTRIENT_SYSTEM_MISMATCH"
