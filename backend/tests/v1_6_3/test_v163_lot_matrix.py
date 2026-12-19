from adineh_v163.ingredient_matrix import LotAssay
from adineh_v163.lot_matrix import *


def assays(profile=DEFAULT_BROILER_PROFILE):
    out = []
    for n, (unit, basis, system, kind) in profile.items():
        value = 3000 if n in {"ME", "AMEn"} else 20 if n == "CP" else 1.0
        out.append(LotAssay("CORN", "LOT-1", n, value, unit, basis, "AOAC-2023", "LAB-1", "2026-11-01", "APPROVED", .1, system, "COA-1", "reports/COA-1.pdf", "QA", "2026-11-02", 3))
    return out


def test_complete_lot_matrix_builds():
    x = LotMatrixBuilder().build(assays(), 1.2, cost_currency="IRR")
    assert x.status == "APPROVED_LOT_MATRIX"
    assert x.ingredient.matrix_status == "APPROVED_LOT_ASSAY"
    assert x.ingredient.cost_currency == "IRR"


def test_matrix_normalizes_percent_to_gkg_and_carries_metadata():
    x = LotMatrixBuilder().build(assays(), 1.2, cost_currency="IRR")
    assert x.ingredient.nutrients_per_kg["CP"] == 200
    assert x.ingredient.nutrients_per_kg["SID_LYS"] == 10
    assert x.ingredient.nutrient_metadata["SID_LYS"].unit == "g/kg"
    assert x.ingredient.nutrient_metadata["SID_LYS"].system_id == "SID"


def test_missing_analyte_blocks():
    x = LotMatrixBuilder().build(assays()[:-1], 1.2, cost_currency="IRR")
    assert x.status == "BLOCKED_INCOMPLETE_MATRIX" and "K" in x.missing_analytes


def test_mixed_lots_block():
    a = assays()
    a[0] = LotAssay("CORN", "LOT-2", "ME", 3000, "kcal/kg", "as-fed", "AOAC", "LAB-1", "2026-11-01", "APPROVED", None, "ME_WPSA", "COA-1", "reports/COA-1.pdf", "QA", "2026-11-02", 3)
    x = LotMatrixBuilder().build(a, 1.2, cost_currency="IRR")
    assert x.status == "BLOCKED_MIXED_LOTS"


def test_basis_mismatch_blocks():
    a = assays()
    a[0] = LotAssay("CORN", "LOT-1", "ME", 3000, "kcal/kg", "dry-matter", "AOAC", "LAB-1", "2026-11-01", "APPROVED", None, "ME_WPSA", "COA-1", "reports/COA-1.pdf", "QA", "2026-11-02", 3)
    x = LotMatrixBuilder().build(a, 1.2, cost_currency="IRR")
    assert x.status == "BLOCKED_BASIS_OR_SYSTEM_MISMATCH"


def test_sid_vs_total_aa_mismatch_blocks():
    a = assays()
    a[2] = LotAssay("CORN", "LOT-1", "SID_LYS", 1, "%", "as-fed", "AOAC", "LAB-1", "2026-11-01", "APPROVED", None, "TOTAL", "COA-1", "reports/COA-1.pdf", "QA", "2026-11-02", 3)
    x = LotMatrixBuilder().build(a, 1.2, cost_currency="IRR")
    assert x.status == "BLOCKED_BASIS_OR_SYSTEM_MISMATCH"


def test_unapproved_assay_blocks():
    a = assays()
    a[0] = LotAssay("CORN", "LOT-1", "ME", 3000, "kcal/kg", "as-fed", "AOAC", "LAB-1", "2026-11-01", "PENDING", None, "ME_WPSA", "COA-1", "reports/COA-1.pdf", "QA", "2026-11-02", 3)
    x = LotMatrixBuilder().build(a, 1.2, cost_currency="IRR")
    assert x.status == "BLOCKED_INVALID_ASSAY"


def test_duplicate_assay_blocks():
    a = assays()
    a.append(a[0])
    x = LotMatrixBuilder().build(a, 1.2, cost_currency="IRR")
    assert x.status == "BLOCKED_DUPLICATE_ASSAY"


def test_currency_is_mandatory_only_after_matrix_checks():
    x = LotMatrixBuilder().build(assays(), 1.2)
    assert x.status == "BLOCKED_COST_CURRENCY_MISSING"


def test_arian_profile_preserves_unspecified_digestibility():
    profile = profile_for_strain("ARIAN_BROILER")
    assert profile["DIG_LYS"][2] == "DIGESTIBLE_UNSPECIFIED"
    assert profile["ME"][2] == "ME_UNSPECIFIED"
    assert profile["ME"][1] == "as-fed"


def test_mixed_sample_dates_block():
    a = assays()
    a[0] = LotAssay("CORN", "LOT-1", "ME", 3000, "kcal/kg", "as-fed", "AOAC", "LAB-1",
                    "2026-10-31", "APPROVED", None, "ME_WPSA", "COA-1", "reports/COA-1.pdf", "QA", "2026-11-02", 3)
    x = LotMatrixBuilder().build(a, 1.2, cost_currency="IRR")
    assert x.status == "BLOCKED_MIXED_SAMPLE_DATES"


def test_mixed_laboratories_block():
    a = assays()
    a[0] = LotAssay("CORN", "LOT-1", "ME", 3000, "kcal/kg", "as-fed", "AOAC", "LAB-2",
                    "2026-11-01", "APPROVED", None, "ME_WPSA", "COA-1", "reports/COA-1.pdf", "QA", "2026-11-02", 3)
    x = LotMatrixBuilder().build(a, 1.2, cost_currency="IRR")
    assert x.status == "BLOCKED_MIXED_LABS"


def test_missing_coa_provenance_blocks():
    a = assays()
    a[0] = LotAssay("CORN", "LOT-1", "ME", 3000, "kcal/kg", "as-fed", "AOAC", "LAB-1",
                    "2026-11-01", "APPROVED", None, "ME_WPSA")
    x = LotMatrixBuilder().build(a, 1.2, cost_currency="IRR")
    assert x.status == "BLOCKED_INVALID_ASSAY"
