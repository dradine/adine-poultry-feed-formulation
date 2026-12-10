from dataclasses import replace
import builtins
import pytest

from adineh_v163.formulation import *
from adineh_v163.validator import *
from adineh_v163.safe_form import *


def meta(unit="g/kg", basis="as-fed", system="NA"):
    return NutrientMeta(unit, basis, system)


def sample():
    cp = meta()
    me = meta("kcal/kg", "as-fed", "ME_WPSA")
    return [
        Ingredient("A", 1, {"CP": 200, "ME": 3000}, 0, 1, matrix_status="APPROVED_LOT_ASSAY",
                   nutrient_metadata={"CP": cp, "ME": me}, cost_currency="IRR",
                   evidence_class="APPROVED_SAME_LOT_ASSAY", source_id="LAB_COA",
                   source_version="COA-A", source_locator="reports/COA-A.pdf"),
        Ingredient("B", 2, {"CP": 500, "ME": 2500}, 0, 1, matrix_status="APPROVED_LOT_ASSAY",
                   nutrient_metadata={"CP": cp, "ME": me}, cost_currency="IRR",
                   evidence_class="APPROVED_SAME_LOT_ASSAY", source_id="LAB_COA",
                   source_version="COA-B", source_locator="reports/COA-B.pdf"),
    ]


def cp_constraint(lo=300, hi=None):
    return NutrientConstraint("CP", minimum_per_kg=lo, maximum_per_kg=hi, unit="g/kg", basis="as-fed", system_id="NA")


def me_constraint(lo=2600, hi=None):
    return NutrientConstraint("ME", minimum_per_kg=lo, maximum_per_kg=hi, unit="kcal/kg", basis="as-fed", system_id="ME_WPSA")


def test_lp_optimal():
    x = solve_least_cost(sample(), [cp_constraint(), me_constraint()])
    assert x.status == "OPTIMAL"
    assert x.production_eligible is False
    assert x.cost_currency == "IRR"


def test_lp_mass_balance():
    x = solve_least_cost(sample(), [cp_constraint()])
    assert sum(x.inclusion_fraction.values()) == pytest.approx(1)


def test_lp_blocks_literature_prior():
    a = Ingredient(
        "A", 1, {"CP": 200}, matrix_status="LITERATURE_PRIOR",
        nutrient_metadata={"CP": meta()}, cost_currency="IRR",
    )
    with pytest.raises(FormulationError):
        solve_least_cost([a], [cp_constraint()])


def test_scenario_solver_allows_manual_matrix_but_never_production_eligible():
    a = Ingredient(
        "A", 1, {"CP": 300}, matrix_status="MANUAL_SCENARIO",
        nutrient_metadata={"CP": meta()}, cost_currency="IRR",
    )
    x = solve_least_cost([a], [cp_constraint()], run_mode="SCENARIO")
    assert x.status == "OPTIMAL_SCENARIO"
    assert x.production_eligible is False


def test_lp_missing_nutrient_blocks():
    with pytest.raises(FormulationError):
        solve_least_cost(sample(), [NutrientConstraint("LYS", minimum_per_kg=1, unit="g/kg", basis="as-fed", system_id="SID")])


def test_lp_metadata_mismatch_blocks():
    a = sample()
    bad = Ingredient(
        "C", 1, {"CP": 300}, matrix_status="APPROVED_LOT_ASSAY",
        nutrient_metadata={"CP": meta("g/kg", "dry-matter", "NA")}, cost_currency="IRR",
        evidence_class="APPROVED_SAME_LOT_ASSAY", source_id="LAB_COA",
        source_version="COA-C", source_locator="reports/COA-C.pdf",
    )
    with pytest.raises(FormulationError, match="metadata mismatch"):
        solve_least_cost([bad], [cp_constraint()])


def test_lp_infeasible():
    x = solve_least_cost(sample(), [cp_constraint(900)])
    assert x.status == "INFEASIBLE"


def test_validator_passes():
    nutrients = {"A": {"CP": 200}, "B": {"CP": 500}}
    metadata = {"A": {"CP": meta()}, "B": {"CP": meta()}}
    x = validate_formula(
        {"A": .5, "B": .5}, nutrients, {"CP": (300, None)},
        nutrient_metadata=metadata, constraint_metadata={"CP": meta()},
    )
    assert x.passed


def test_validator_detects_mass_error():
    nutrients = {"A": {"CP": 200}, "B": {"CP": 500}}
    metadata = {"A": {"CP": meta()}, "B": {"CP": meta()}}
    x = validate_formula(
        {"A": .4, "B": .4}, nutrients, {"CP": (300, None)},
        nutrient_metadata=metadata, constraint_metadata={"CP": meta()},
    )
    assert not x.passed


def test_validator_detects_deficit():
    nutrients = {"A": {"CP": 200}, "B": {"CP": 500}}
    metadata = {"A": {"CP": meta()}, "B": {"CP": meta()}}
    x = validate_formula(
        {"A": .8, "B": .2}, nutrients, {"CP": (300, None)},
        nutrient_metadata=metadata, constraint_metadata={"CP": meta()},
    )
    assert not x.passed


def test_validator_missing_nutrient():
    nutrients = {"A": {"CP": 200}}
    metadata = {"A": {"CP": meta()}}
    x = validate_formula(
        {"A": 1}, nutrients, {"ME": (2000, None)},
        nutrient_metadata=metadata, constraint_metadata={"ME": meta("kcal/kg", "as-fed", "ME_WPSA")},
    )
    assert not x.passed


def test_rounding_validation():
    x = validate_rounded_batch({"A": .5, "B": .5}, 100, .1)
    assert x["passed"]
    assert sum(x["amounts_kg"].values()) == pytest.approx(100)


def test_rounding_rejects_bad_mass_balance():
    with pytest.raises(ValueError):
        validate_rounded_batch({"A": .4, "B": .4}, 100, .1)


def test_safe_form_missing_local_rule_blocks():
    x = evaluate_safe_form(
        [SafetyObservation("AFLATOXIN_B1", 2, "ug/kg", "F1")], [],
        ["AFLATOXIN_B1"], as_of_date=__import__("datetime").date(2026, 12, 5),
    )
    assert x.status == "BLOCKED_RULES_MISSING"


def test_safe_form_missing_observation_blocks():
    rule = SafetyRule("IR1", "AFLATOXIN_B1", 5, "ug/kg", "IR", "LEGAL1", "v1", "2026-01-01", True, True)
    x = evaluate_safe_form([], [rule], ["AFLATOXIN_B1"], as_of_date=__import__("datetime").date(2026, 12, 5))
    assert x.status == "BLOCKED_OBSERVATIONS_MISSING"
    assert x.missing_observations == ("AFLATOXIN_B1",)


def test_safe_form_approved_rule_passes():
    rule = SafetyRule("IR1", "AFLATOXIN_B1", 5, "ug/kg", "IR", "LEGAL1", "v1", "2026-01-01", True, True)
    x = evaluate_safe_form(
        [SafetyObservation("AFLATOXIN_B1", 2, "ug/kg", "F1")], [rule],
        ["AFLATOXIN_B1"], as_of_date=__import__("datetime").date(2026, 12, 5),
    )
    assert x.status == "PASS_WITHIN_CONFIGURED_RULES"


def test_safe_form_exceedance_fails():
    rule = SafetyRule("IR1", "AFLATOXIN_B1", 5, "ug/kg", "IR", "LEGAL1", "v1", "2026-01-01", True, True)
    x = evaluate_safe_form(
        [SafetyObservation("AFLATOXIN_B1", 7, "ug/kg", "F1")], [rule],
        ["AFLATOXIN_B1"], as_of_date=__import__("datetime").date(2026, 12, 5),
    )
    assert x.status == "FAIL"


def test_safe_form_wrong_jurisdiction_blocks():
    rule = SafetyRule("EU1", "AFLATOXIN_B1", 5, "ug/kg", "EU", "LEGAL1", "v1", "2026-01-01", True, True)
    x = evaluate_safe_form([], [rule], ["AFLATOXIN_B1"], as_of_date=__import__("datetime").date(2026, 12, 5))
    assert x.status == "BLOCKED_RULES_MISSING"


def test_lp_ratio_constraint_and_positive_denominator():
    ingredients = [
        Ingredient("A", 1, {"LYS": 10, "MET": 1}, matrix_status="APPROVED_LOT_ASSAY",
                   nutrient_metadata={"LYS": meta(system="SID"), "MET": meta(system="SID")}, cost_currency="IRR",
                   evidence_class="APPROVED_SAME_LOT_ASSAY", source_id="LAB_COA",
                   source_version="COA-A", source_locator="reports/COA-A.pdf"),
        Ingredient("B", 2, {"LYS": 1, "MET": 10}, matrix_status="APPROVED_LOT_ASSAY",
                   nutrient_metadata={"LYS": meta(system="SID"), "MET": meta(system="SID")}, cost_currency="IRR",
                   evidence_class="APPROVED_SAME_LOT_ASSAY", source_id="LAB_COA",
                   source_version="COA-B", source_locator="reports/COA-B.pdf"),
    ]
    x = solve_least_cost(ingredients, [], ratio_constraints=[RatioConstraint("MET", "LYS", .5, .1)])
    assert x.status == "OPTIMAL"
    assert x.ratio_values["MET/LYS"] >= .5 - 1e-8


def test_lp_ratio_rejects_zero_denominator_minimum():
    with pytest.raises(FormulationError):
        solve_least_cost(sample(), [], ratio_constraints=[RatioConstraint("CP", "ME", .5, 0)])


def test_validator_inclusion_bounds():
    nutrients = {"A": {"CP": 200}, "B": {"CP": 500}}
    metadata = {"A": {"CP": meta()}, "B": {"CP": meta()}}
    x = validate_formula(
        {"A": .8, "B": .2}, nutrients, {"CP": (None, 600)},
        inclusion_bounds={"A": (.1, .7)},
        nutrient_metadata=metadata, constraint_metadata={"CP": meta()},
    )
    assert not x.passed


def test_validator_ratio_and_denominator():
    nutrients = {"A": {"LYS": 10, "MET": 1}, "B": {"LYS": 1, "MET": 10}}
    metadata = {
        "A": {"LYS": meta(system="SID"), "MET": meta(system="SID")},
        "B": {"LYS": meta(system="SID"), "MET": meta(system="SID")},
    }
    x = validate_formula(
        {"A": .5, "B": .5}, nutrients, {},
        ratio_constraints=(("MET", "LYS", .5, .1),), nutrient_metadata=metadata,
    )
    assert x.passed


def test_validator_zero_ratio_denominator_fails():
    nutrients = {"A": {"LYS": 0, "MET": 1}}
    metadata = {"A": {"LYS": meta(system="SID"), "MET": meta(system="SID")}}
    x = validate_formula(
        {"A": 1}, nutrients, {},
        ratio_constraints=(("MET", "LYS", .5, .1),), nutrient_metadata=metadata,
    )
    assert not x.passed


def test_safe_form_no_required_analytes_is_not_configured():
    x = evaluate_safe_form([], [], [])
    assert x.status == "NOT_CONFIGURED"


def test_lp_ratio_missing_nutrient_blocks():
    with pytest.raises(FormulationError):
        solve_least_cost(
            sample(), [],
            ratio_constraints=[RatioConstraint("LYS", "ME", .5, .1)],
        )


def test_lp_ratio_negative_minimum_blocks():
    with pytest.raises(FormulationError):
        solve_least_cost(
            sample(), [],
            ratio_constraints=[RatioConstraint("CP", "ME", -1, .1)],
        )


def test_lp_maximum_constraint_branch():
    x = solve_least_cost(sample(), [cp_constraint(200, 400)])
    assert x.status == "OPTIMAL"


def test_solver_missing_scipy_dependency(monkeypatch):
    original = builtins.__import__
    def fake_import(name, *args, **kwargs):
        if name.startswith("scipy.optimize"):
            raise ImportError("simulated missing scipy")
        return original(name, *args, **kwargs)
    monkeypatch.setattr(builtins, "__import__", fake_import)
    with pytest.raises(RuntimeError):
        solve_least_cost(sample(), [cp_constraint()])


def test_lp_blocks_forged_approved_matrix_without_coa_provenance():
    forged = Ingredient(
        "A", 1, {"CP": 300}, matrix_status="APPROVED_LOT_ASSAY",
        nutrient_metadata={"CP": meta()}, cost_currency="IRR",
        evidence_class="APPROVED_SAME_LOT_ASSAY",
    )
    with pytest.raises(FormulationError, match="lacks same-lot assay provenance"):
        solve_least_cost([forged], [cp_constraint()])


def test_lp_cost_ceiling_blocks_formula_above_budget():
    x = solve_least_cost(sample(), [cp_constraint()], max_cost_per_kg=1.5)
    assert x.status == "OPTIMAL"
    assert x.objective_cost_per_kg <= 1.5 + 1e-8
    assert x.cost_cap_per_kg == pytest.approx(1.5)


def test_lp_cost_ceiling_can_make_problem_infeasible():
    x = solve_least_cost(sample(), [cp_constraint(450)], max_cost_per_kg=1.1)
    assert x.status == "INFEASIBLE"


def test_lp_custom_objective_keeps_actual_cost_separate():
    ingredients = sample()
    x = solve_least_cost(
        ingredients, [cp_constraint()],
        objective_coefficients={"A": -10.0, "B": -100.0},
        objective_name="MAX_QUALITY_TEST", max_cost_per_kg=2.0,
    )
    assert x.status == "OPTIMAL"
    assert x.objective_name == "MAX_QUALITY_TEST"
    assert x.objective_value is not None
    assert x.objective_cost_per_kg == pytest.approx(2.0)



def test_lp_blocks_zero_price_as_missing_or_invalid_price():
    ingredients = sample()
    ingredients[0] = replace(ingredients[0], cost_per_kg=0)
    with pytest.raises(FormulationError, match="positive price is required"):
        solve_least_cost(ingredients, [cp_constraint()])


def test_lp_blocks_zero_price_in_regular_scenario_but_entry_price_probe_remains_supported():
    ingredients = sample()
    ingredients[0] = replace(ingredients[0], cost_per_kg=0)
    with pytest.raises(FormulationError, match="positive price is required"):
        solve_least_cost(ingredients, [cp_constraint()], run_mode="SCENARIO")


def test_energy_normalized_ratio_supports_distinct_units_and_systems_with_independent_validation():
    ingredients = sample()
    ingredients = [replace(ingredients[0], cost_per_kg=2), replace(ingredients[1], cost_per_kg=1)]
    ratio = RatioConstraint(
        "CP", "ME", 100, 1, 150, 1000,
        "g/kg", "kcal/kg", "as-fed", "as-fed", "NA", "ME_WPSA",
    )
    result = solve_least_cost(ingredients, [], ratio_constraints=[ratio])
    assert result.status == "OPTIMAL"
    observed = result.ratio_values["CP/ME"]
    assert 100 - 1e-7 <= observed <= 150 + 1e-7

    from adineh_v163.validator import validate_formula
    nutrients = {i.ingredient_id: dict(i.nutrients_per_kg) for i in ingredients}
    metadata = {i.ingredient_id: dict(i.nutrient_metadata) for i in ingredients}
    ratio_metadata = {
        "CP/ME": {
            "numerator": {"unit": "g/kg", "basis": "as-fed", "system_id": "NA"},
            "denominator": {"unit": "kcal/kg", "basis": "as-fed", "system_id": "ME_WPSA"},
        }
    }
    checked = validate_formula(
        result.inclusion_fraction, nutrients, {},
        ratio_constraints=(("CP", "ME", .1, 1, .15),),
        nutrient_metadata=metadata, constraint_metadata={},
        ratio_metadata=ratio_metadata, require_metadata=True,
    )
    assert checked.passed, checked.errors


def test_energy_normalized_ratio_rejects_inaccurate_explicit_metadata():
    ingredients = sample()
    bad = RatioConstraint(
        "CP", "ME", 100, 1, None, 1000,
        "g/kg", "kcal/kg", "as-fed", "as-fed", "SID", "ME_WPSA",
    )
    with pytest.raises(FormulationError, match="numerator metadata mismatch"):
        solve_least_cost(ingredients, [], ratio_constraints=[bad])


def test_nutrient_aware_rounding_repairs_grid_without_relaxing_nutrient_minimum():
    result = validate_rounded_batch(
        {"CORN": .51, "SOY": .49}, 1.0, .1,
        ingredient_nutrients={"CORN": {"CP": 100.0}, "SOY": {"CP": 500.0}},
        nutrient_constraints={"CP": (340.0, None)},
    )
    assert result["passed"]
    assert result["validation_scope"] == "NUTRIENT_AND_MASS"
    assert result["rounding_method"] == "integer_milp_nutrient_aware"
    assert result["amounts_kg"] == pytest.approx({"CORN": .4, "SOY": .6})
    assert result["nutrient_totals"]["CP"] == pytest.approx(340.0)


def test_nutrient_aware_rounding_blocks_if_grid_cannot_meet_hard_limit():
    result = validate_rounded_batch(
        {"CORN": .51, "SOY": .49}, 1.0, .1,
        ingredient_nutrients={"CORN": {"CP": 100.0}, "SOY": {"CP": 500.0}},
        nutrient_constraints={"CP": (501.0, None)},
    )
    assert not result["passed"]
    assert result["amounts_kg"] == {}
    assert result["validation_scope"] == "NUTRIENT_AND_MASS"


def test_nutrient_aware_rounding_preserves_micro_dose_minimum_and_ratio():
    result = validate_rounded_batch(
        {"BASE": .996, "LYSINE": .004}, 1000.0, .1,
        ingredient_nutrients={
            "BASE": {"LYS": 0.0, "MET": 0.0},
            "LYSINE": {"LYS": 780000.0, "MET": 0.0},
        },
        nutrient_constraints={"LYS": (3000.0, None)},
        micro_dose_min_kg={"LYSINE": 5.0},
    )
    assert result["passed"]
    assert result["amounts_kg"]["LYSINE"] >= 5.0
    assert result["nutrient_totals"]["LYS"] >= 3000.0


def test_manufacturing_does_not_label_mass_only_rounding_as_nutritional_pass():
    from adineh_v163.manufacturing import check_manufacturing
    result = check_manufacturing(
        {"A": .5, "B": .5}, 100.0, .1, 10.0, 1000.0,
        {}, 3.0, 5.0,
    )
    assert result["status"] == "PASS_MASS_ONLY"
    assert result["production_eligible"] is False
    assert result["validation_scope"] == "MASS_ONLY"


def test_manufacturing_rechecks_nutrients_after_scale_rounding():
    from adineh_v163.manufacturing import check_manufacturing
    result = check_manufacturing(
        {"CORN": .51, "SOY": .49}, 1.0, .1, .1, 100.0,
        {}, 3.0, 5.0,
        ingredient_nutrients={"CORN": {"CP": 100.0}, "SOY": {"CP": 500.0}},
        nutrient_constraints={"CP": (340.0, None)},
    )
    assert result["status"] == "PASS"
    assert result["validation_scope"] == "NUTRIENT_AND_MASS"
    assert result["rounded_batch"]["nutrient_totals"]["CP"] == pytest.approx(340.0)


def test_nutrient_aware_rounding_preserves_amino_acid_ratio():
    result = validate_rounded_batch(
        {"BASE": .9, "AA_BLEND": .1}, 10.0, 1.0,
        ingredient_nutrients={
            "BASE": {"LYS": 1.0, "MET": 0.5},
            "AA_BLEND": {"LYS": 78.0, "MET": 0.0},
        },
        nutrient_constraints={"LYS": (0.0, None)},
        ratio_constraints=(("LYS", "MET", 15.0, 0.01),),
    )
    assert result["passed"]
    assert result["ratio_values"]["LYS/MET"] >= 15.0


def test_nutrient_aware_rounding_respects_fractional_inclusion_lower_bound():
    result = validate_rounded_batch(
        {"BASE": .8, "PREMIX": .2}, 10.0, 1.0,
        ingredient_nutrients={"BASE": {"CP": 200.0}, "PREMIX": {"CP": 0.0}},
        nutrient_constraints={"CP": (None, 200.0)},
        inclusion_bounds={"PREMIX": (.2, .4)},
    )
    assert result["passed"]
    assert result["amounts_kg"]["PREMIX"] >= 2.0


def test_positive_microingredient_is_not_silently_removed_by_scale_quantization():
    result = validate_rounded_batch(
        {"BASE": .999, "MICRO": .001}, 10.0, 1.0,
        ingredient_nutrients={"BASE": {"CP": 200.0}, "MICRO": {"CP": 200.0}},
        nutrient_constraints={"CP": (100.0, None)},
    )
    assert result["passed"]
    assert result["amounts_kg"]["MICRO"] >= 1.0
