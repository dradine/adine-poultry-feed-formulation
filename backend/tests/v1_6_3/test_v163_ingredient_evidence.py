from pathlib import Path
import pytest

from adineh_v163.ingredient_matrix import (
    IngredientMatrix, LotAssay, ManualNutrientEntry, ManualScenarioMatrixBuilder,
    LiteratureScenarioMatrixBuilder,
)


DATA = Path(__file__).parents[2] / "vendor/adineh_v163/package/core_engine/data"


@pytest.fixture
def im():
    return IngredientMatrix(DATA / "ingredient_priors")


def test_nasem_digestibility_prior_exact_method(im):
    x = im.digestibility_prior("Corn grain, dry", "Lysine", "SID")
    assert x["basis"] == "SID"
    assert x["solver_eligible"] is False
    assert x["value_pct"] > 0


def test_digestibility_prior_rejects_unspecified_basis(im):
    with pytest.raises(ValueError):
        im.digestibility_prior("Corn grain, dry", "Lysine", "DIGESTIBLE_UNSPECIFIED")


def test_nasem_energy_prior_ame_substitution(im):
    x = im.energy_prior("Corn grain, as-fed", "AME", "C-3b")
    assert x["kcal_kg"] == 3341
    assert x["system"] == "AME"
    assert x["solver_eligible"] is False


def test_nasem_energy_prior_amen_substitution(im):
    x = im.energy_prior("Corn grain, as-fed", "AMEn", "C-3d")
    assert x["kcal_kg"] == 3165
    assert x["system"] == "AMEn"


def test_nasem_energy_prior_blank_does_not_become_zero(im):
    with pytest.raises(LookupError):
        im.energy_prior("Corn grain, as-fed", "AME", "C-3a")


def test_evonik_global_prior_is_reference_only(im):
    x = im.evonik_2025_prior("MAIZE_GRAIN", "CP")
    assert x["mean"] == pytest.approx(7.39)
    assert x["solver_eligible"] is False
    assert x["basis"] == "as-fed standardized to 88% DM"


def test_feedipedia_regional_prior_requires_exact_geography(im):
    x = im.feedipedia_prior("MAIZE_GRAIN", "Crude protein", "North Africa and Middle East")
    assert x["mean"] == pytest.approx(8.8)
    assert x["evidence_class"] == "REGIONAL_REFERENCE_PRIOR"
    with pytest.raises(LookupError):
        im.feedipedia_prior("MAIZE_GRAIN", "Crude protein", "Iran")


def test_evonik_poultry_digestibility_method_is_unspecified(im):
    x = im.evonik_poultry_digestibility_prior("LYS")
    assert x["system_id"] == "EVONIK_POULTRY_DIGESTIBILITY_UNSPECIFIED"
    assert x["solver_eligible"] is False


def test_digestibility_conversion_requires_exact_method(im):
    assert im.apply_digestibility_coefficient(10, 85, "SID", "SID") == pytest.approx(8.5)
    with pytest.raises(ValueError):
        im.apply_digestibility_coefficient(10, 85, "EVONIK_POULTRY_DIGESTIBILITY_UNSPECIFIED", "SID")


def test_evonik_quality_indicator_prior(im):
    x = im.evonik_quality_prior("SOYBEAN_MEAL_46", "Protein_solubility_KOH")
    assert x["mean"] == pytest.approx(81.9)
    assert x["solver_eligible"] is False


def test_lot_assay_validation_and_date():
    a = LotAssay("CORN", "L1", "CP", 8.5, "%", "as-fed", "AOAC", "LAB", "2026-11-01", "APPROVED", .2, "NA", "COA-1", "reports/COA-1.pdf", "QA", "2026-11-02", 3)
    assert IngredientMatrix.validate_lot_assay(a)
    bad = LotAssay("CORN", "L1", "CP", 8.5, "%", "as-fed", "AOAC", "LAB", "not-a-date", "APPROVED", .2, "NA", "COA-1", "reports/COA-1.pdf", "QA", "2026-11-02", 3)
    with pytest.raises(ValueError):
        IngredientMatrix.validate_lot_assay(bad)


def test_lot_assay_pending_and_negative_values_block():
    pending = LotAssay("CORN", "L1", "CP", 8.5, "%", "as-fed", "AOAC", "LAB", "2026-11-01", "PENDING", .2, "NA", "COA-1", "reports/COA-1.pdf", "QA", "2026-11-02", 3)
    with pytest.raises(ValueError):
        IngredientMatrix.validate_lot_assay(pending)
    negative = LotAssay("CORN", "L1", "CP", -1, "%", "as-fed", "AOAC", "LAB", "2026-11-01", "APPROVED", .2, "NA", "COA-1", "reports/COA-1.pdf", "QA", "2026-11-02", 3)
    with pytest.raises(ValueError):
        IngredientMatrix.validate_lot_assay(negative)


def test_dm_conversions_are_explicit():
    assert IngredientMatrix.as_fed_to_dm(8, 10) == pytest.approx(8 / .9)
    assert IngredientMatrix.dm_to_as_fed(8, 10) == pytest.approx(7.2)
    with pytest.raises(ValueError):
        IngredientMatrix.as_fed_to_dm(8, 100)


def test_manual_matrix_no_entries_blocks():
    x = ManualScenarioMatrixBuilder().build([], 1, "IRR")
    assert x.status == "BLOCKED_NO_MANUAL_ENTRIES"


def test_manual_matrix_mixed_ingredients_blocks():
    b = ManualScenarioMatrixBuilder()
    entries = [
        ManualNutrientEntry("A", "CP", 200, "g/kg", "as-fed", "NA", "MANUAL", "v1", "form", "operator"),
        ManualNutrientEntry("B", "CP", 300, "g/kg", "as-fed", "NA", "MANUAL", "v1", "form", "operator"),
    ]
    assert b.build(entries, 1, "IRR").status == "BLOCKED_MIXED_INGREDIENTS"


def test_manual_matrix_currency_and_provenance_required():
    b = ManualScenarioMatrixBuilder()
    e = ManualNutrientEntry("A", "CP", 200, "g/kg", "as-fed", "NA", "MANUAL", "v1", "form", "operator")
    assert b.build([e], 1, "").status == "BLOCKED_CURRENCY_MISSING"
    e2 = ManualNutrientEntry("A", "CP", 200, "g/kg", "as-fed", "NA", "", "v1", "form", "operator")
    assert b.build([e2], 1, "IRR").status == "BLOCKED_PROVENANCE_MISSING"


def test_manual_matrix_duplicate_and_invalid_values_block():
    b = ManualScenarioMatrixBuilder()
    e = ManualNutrientEntry("A", "CP", 200, "g/kg", "as-fed", "NA", "MANUAL", "v1", "form", "operator")
    assert b.build([e, e], 1, "IRR").status == "BLOCKED_DUPLICATE_NUTRIENT"
    bad = ManualNutrientEntry("A", "CP", -1, "g/kg", "as-fed", "NA", "MANUAL", "v1", "form", "operator")
    assert b.build([bad], 1, "IRR").status == "BLOCKED_INVALID_VALUE"


def test_manual_matrix_valid_is_scenario_only():
    b = ManualScenarioMatrixBuilder()
    e = ManualNutrientEntry("A", "CP", 200, "g/kg", "as-fed", "NA", "MANUAL", "v1", "form row 4", "operator")
    x = b.build([e], 1.2, "IRR")
    assert x.status == "SCENARIO_MATRIX_READY"
    assert x.ingredient.matrix_status == "MANUAL_SCENARIO"
    assert x.ingredient.nutrient_metadata["CP"].unit == "g/kg"
    assert x.ingredient.cost_currency == "IRR"


def test_lot_assay_approval_and_detection_limit_validation():
    base = dict(
        ingredient_id="CORN", lot_id="L1", analyte_id="CP", value=8.5, unit="%",
        basis="as-fed", method_id="AOAC", lab_id="LAB", sample_date="2026-11-01",
        source_status="APPROVED", uncertainty_sd=.2, system_id="NA",
        coa_id="COA-1", source_locator="reports/COA-1.pdf",
        approved_by="QA", approval_date="2026-11-02", sample_n=3,
    )
    from adineh_v163.ingredient_matrix import LotAssay
    assert IngredientMatrix.validate_lot_assay(LotAssay(**base, lod=.1, loq=.2))
    with pytest.raises(ValueError):
        IngredientMatrix.validate_lot_assay(LotAssay(**{**base, "approval_date": "2026-10-31"}))
    with pytest.raises(ValueError):
        IngredientMatrix.validate_lot_assay(LotAssay(**{**base, "sample_n": 0}))
    with pytest.raises(ValueError):
        IngredientMatrix.validate_lot_assay(LotAssay(**base, lod=.3, loq=.2))


def test_literature_scenario_matrix_builder_and_solver_mode():
    from adineh_v163.formulation import solve_least_cost, NutrientConstraint
    entries = [
        ManualNutrientEntry("CORN", "CP", 85, "g/kg", "as-fed", "NA",
                            "FEEDIPEDIA", "2025", "global-prior-row-1", "system-import"),
    ]
    x = LiteratureScenarioMatrixBuilder().build(entries, 1.0, "IRR")
    assert x.status == "LITERATURE_SCENARIO_MATRIX_READY"
    assert x.ingredient.matrix_status == "LITERATURE_PRIOR"
    result = solve_least_cost(
        [x.ingredient],
        [NutrientConstraint("CP", minimum_per_kg=80, unit="g/kg", basis="as-fed", system_id="NA")],
        run_mode="SCENARIO",
    )
    assert result.status == "OPTIMAL_SCENARIO"
    assert result.production_eligible is False


def test_literature_builder_rejects_manual_source_and_missing_provenance():
    b = LiteratureScenarioMatrixBuilder()
    manual = ManualNutrientEntry("CORN", "CP", 85, "g/kg", "as-fed", "NA",
                                 "USER_MANUAL", "v1", "form", "operator")
    assert b.build([manual], 1, "IRR").status == "BLOCKED_SOURCE_CLASS"
    no_source = ManualNutrientEntry("CORN", "CP", 85, "g/kg", "as-fed", "NA",
                                    "", "v1", "form", "system")
    assert b.build([no_source], 1, "IRR").status == "BLOCKED_PROVENANCE_MISSING"


def test_caecectomized_rooster_digestibility_system_is_supported_but_not_sourced_from_nasem_table(im):
    from adineh_v163.ingredient_matrix import IngredientMatrix
    assert IngredientMatrix.apply_digestibility_coefficient(10, 80, "CR", "CR") == pytest.approx(8.0)
    with pytest.raises(LookupError, match="does not provide CR"):
        im.digestibility_prior("Corn grain, dry", "Lysine", "CR")
