from dataclasses import replace
from datetime import date
import pytest

from adineh_v163.formulation import Ingredient, NutrientConstraint, NutrientMeta, RatioConstraint, solve_least_cost
from adineh_v163.manual_workbench import (
    prepare_manual_workbench, optimize_manual_workbench, analyze_manual_formula,
)
from adineh_v163.mixing_sheet import build_mixing_sheet, reconcile_actual_weighing
from adineh_v163.robust_formulation import NutrientInterval, solve_interval_robust


def _base():
    cp = NutrientMeta("g/kg", "as-fed", "NA")
    me = NutrientMeta("kcal/kg", "as-fed", "AMEn")
    items = [
        Ingredient("A", 100, {"CP": 200, "AMEn": 3100}, matrix_status="MANUAL_SCENARIO",
                   nutrient_metadata={"CP": cp, "AMEn": me}, cost_currency="IRR",
                   evidence_class="USER_ENTERED_SCENARIO", source_id="USER", source_version="v1", source_locator="fixture/A"),
        Ingredient("B", 120, {"CP": 500, "AMEn": 3000}, matrix_status="MANUAL_SCENARIO",
                   nutrient_metadata={"CP": cp, "AMEn": me}, cost_currency="IRR",
                   evidence_class="USER_ENTERED_SCENARIO", source_id="USER", source_version="v1", source_locator="fixture/B"),
        Ingredient("C", 130, {"CP": 400, "AMEn": 3200}, matrix_status="MANUAL_SCENARIO",
                   nutrient_metadata={"CP": cp, "AMEn": me}, cost_currency="IRR",
                   evidence_class="USER_ENTERED_SCENARIO", source_id="USER", source_version="v1", source_locator="fixture/C"),
    ]
    constraints = [
        NutrientConstraint("CP", minimum_per_kg=300, unit="g/kg", basis="as-fed", system_id="NA"),
        NutrientConstraint("AMEn", minimum_per_kg=3000, unit="kcal/kg", basis="as-fed", system_id="AMEn"),
    ]
    return items, constraints


def test_lp_sensitivity_report_contains_shadow_prices_and_reduced_costs():
    ingredients, constraints = _base()
    result = solve_least_cost(ingredients, constraints, run_mode="SCENARIO")
    assert result.status == "OPTIMAL_SCENARIO"
    assert result.sensitivity_report["status"] == "AVAILABLE_LOCAL_LP_SENSITIVITY"
    assert {x["ingredient_id"] for x in result.sensitivity_report["ingredient_variables"]} == {"A", "B", "C"}
    assert any(x["kind"] == "NUTRIENT_MINIMUM" for x in result.sensitivity_report["inequality_constraints"])


def test_manual_workbench_remove_add_and_full_reoptimization():
    ingredients, constraints = _base()
    d = replace(ingredients[2], ingredient_id="D", cost_per_kg=110)
    draft = prepare_manual_workbench(
        ingredients, constraints, remove_ingredient_ids=["A"], add_ingredients=[d],
        requested_run_mode="OPERATIONAL",
    )
    assert draft["run_mode"] == "SCENARIO"
    assert "A" not in {i.ingredient_id for i in draft["ingredients"]}
    result = optimize_manual_workbench(draft)
    assert result["status"] == "OPTIMIZED_MANUAL_DRAFT"
    assert "A" not in result["inclusion_fraction"]
    assert result["production_eligible"] is False


def test_manual_replace_ingredient_and_keep_audit_lineage():
    ingredients, constraints = _base()
    replacement = replace(ingredients[2], ingredient_id="SOY_CONCENTRATE", cost_per_kg=125)
    draft = prepare_manual_workbench(
        ingredients, constraints,
        replace_ingredients={"B": replacement},
        override_reasons={"replace:B": "Supplier changed grade; nutritionist selected alternate product."},
    )
    assert "SOY_CONCENTRATE" in {i.ingredient_id for i in draft["ingredients"]}
    assert any(e["action"] == "REPLACE_INGREDIENT" for e in draft["audit_log"])


def test_manual_nutrient_override_forces_scenario_and_marks_matrix_manual():
    ingredients, constraints = _base()
    draft = prepare_manual_workbench(
        ingredients, constraints,
        ingredient_overrides={"A": {"nutrients_per_kg": {"CP": 220, "AMEn": 3100}}},
        override_reasons={"ingredient:A": "New lab result entered for an experimental scenario."},
    )
    a = next(i for i in draft["ingredients"] if i.ingredient_id == "A")
    assert draft["run_mode"] == "SCENARIO"
    assert a.matrix_status == "MANUAL_SCENARIO"
    assert a.evidence_class == "MANUAL_EXPERT_OVERRIDE"


def test_manual_lock_inclusion_and_reoptimize():
    ingredients, constraints = _base()
    draft = prepare_manual_workbench(ingredients, constraints, locked_inclusions={"A": 0.25})
    result = optimize_manual_workbench(draft)
    assert result["inclusion_fraction"]["A"] == pytest.approx(0.25)


def test_relaxing_nutrient_constraint_requires_authorization_and_reason():
    ingredients, constraints = _base()
    relaxed = NutrientConstraint("CP", minimum_per_kg=250, unit="g/kg", basis="as-fed", system_id="NA")
    with pytest.raises(ValueError, match="authorized_expert_override"):
        prepare_manual_workbench(ingredients, constraints, constraint_overrides={"CP": relaxed})
    draft = prepare_manual_workbench(
        ingredients, constraints, constraint_overrides={"CP": relaxed},
        authorized_expert_override=True,
        override_reasons={"constraint:CP": "Research-only test formulation; not a production recipe."},
    )
    result = optimize_manual_workbench(draft)
    assert result["status"] == "OPTIMIZED_WITH_EXPERT_OVERRIDE"
    assert result["production_eligible"] is False
    assert result["original_profile_validation"] is not None


def test_constraint_removal_is_visible_and_not_a_compliance_override():
    ingredients, constraints = _base()
    draft = prepare_manual_workbench(
        ingredients, constraints, constraint_overrides={"CP": None},
        authorized_expert_override=True,
        override_reasons={"constraint:CP": "Explicit research sensitivity run."},
    )
    assert "CP" not in {c.nutrient_id for c in draft["constraints"]}
    assert any(e["action"] == "RELAX_OR_REMOVE_NUTRIENT_CONSTRAINT" for e in draft["audit_log"])


def test_manual_formula_percent_input_analyzes_without_optimization():
    ingredients, constraints = _base()
    result = analyze_manual_formula(
        {"A": 40, "B": 60}, ingredients, constraints, input_unit="PERCENT",
        batch_size_kg=1000,
    )
    assert result["method"].startswith("EXACT_USER_FORMULA_ANALYSIS")
    assert result["ingredient_cost_per_kg_feed"] == pytest.approx(112)
    assert result["batch_cost"] == pytest.approx(112000)
    assert result["production_eligible"] is False


def test_manual_formula_does_not_silently_normalize_mass():
    ingredients, constraints = _base()
    with pytest.raises(ValueError, match="sum to exactly 1.0"):
        analyze_manual_formula({"A": 0.4, "B": 0.4}, ingredients, constraints)


def test_accepted_deviation_remains_noncompliant():
    ingredients, constraints = _base()
    result = analyze_manual_formula(
        {"A": 0.8, "B": 0.2}, ingredients, constraints,
        accepted_deviation_nutrient_ids=["CP"],
        override_reason="Experimental evaluation only.",
    )
    assert result["status"] == "EXPERT_ACCEPTED_DEVIATION_NOT_COMPLIANT"
    assert result["compliance_claim"] == "NOT_COMPLIANT"


def test_mixing_sheet_scales_and_rounds_with_residual_visible():
    ingredients, constraints = _base()
    sheet = build_mixing_sheet(
        {"A": 0.4, "B": 0.6}, 1000, batch_count=2,
        display_unit="kg", scale_increment_kg=0.01,
        ingredient_metadata={"A": {"name": "A feed"}, "B": {"name": "B feed"}},
    )
    assert sheet["status"] == "MIXING_SHEET_READY"
    assert sum(x["rounded_amount_all_batches_kg"] for x in sheet["items"]) == pytest.approx(2000)
    assert sheet["actual_weighing_required"] is True


def test_actual_weighing_reconciliation_detects_deviation():
    sheet = build_mixing_sheet({"A": 0.5, "B": 0.5}, 100, decimal_places=2)
    result = reconcile_actual_weighing(sheet, {"A": 50.5, "B": 49.5}, tolerance_fraction=0.001)
    assert result["status"] == "WEIGHING_DEVIATION"
    assert result["passed"] is False


def test_robust_interval_solver_uses_adverse_lower_bound_for_minimum():
    ingredients, constraints = _base()
    intervals = {}
    for ing, lo, hi in [(ingredients[0], 180, 220), (ingredients[1], 450, 520), (ingredients[2], 390, 430)]:
        intervals[(ing.ingredient_id, "CP")] = NutrientInterval(
            ing.ingredient_id, "CP", lo, hi, "g/kg", "as-fed", "NA",
            scope_type="INGREDIENT", interval_semantics="HARD_BOUNDS",
            method="validated-test-range", replicate_n=3, sample_date=date(2026, 12, 1),
            source_id="RESEARCH", source_locator=f"data/{ing.ingredient_id}", status="SCENARIO",
        )
    result = solve_interval_robust(
        ingredients, [constraints[0]], intervals, run_mode="SCENARIO",
        as_of_date=date(2026, 12, 6),
    )
    assert result["status"] == "ROBUST_SCENARIO_VALIDATED"
    assert result["robust_nutrient_supply"]["CP"]["lower_supply"] >= 300 - 1e-8
    assert result["production_eligible"] is False
    assert result["probability_statement"] is None


def test_robust_operational_requires_exact_lot_variant_and_fresh_assay():
    ingredients, constraints = _base()
    approved = [replace(i, matrix_status="APPROVED_LOT_ASSAY", evidence_class="APPROVED_SAME_LOT_ASSAY",
                        source_id="LAB_COA", source_version="COA-1", source_locator="coa.pdf",
                        lot_id=f"LOT-{i.ingredient_id}", variant_id=f"{i.ingredient_id}-V1") for i in ingredients]
    intervals = {
        (i.ingredient_id, "CP"): NutrientInterval(
            i.ingredient_id, "CP", 300, 330, "g/kg", "as-fed", "NA",
            scope_type="LOT", interval_semantics="HARD_BOUNDS", method="lab-range",
            replicate_n=3, sample_date=date(2026, 12, 1), source_id="LAB_COA",
            source_locator="coa.pdf", status="APPROVED", approved_by="reviewer",
            approved_date=date(2026, 12, 2), variant_id=i.variant_id, lot_id=i.lot_id,
        ) for i in approved
    }
    result = solve_interval_robust(
        approved, [constraints[0]], intervals, run_mode="OPERATIONAL",
        as_of_date=date(2026, 12, 6), max_sample_age_days=10,
    )
    assert result["status"] == "ROBUST_VALIDATED"
    assert result["production_eligible"] is False


def test_robust_operational_blocks_generic_or_mismatched_variant():
    ingredients, constraints = _base()
    approved = [replace(i, matrix_status="APPROVED_LOT_ASSAY", evidence_class="APPROVED_SAME_LOT_ASSAY",
                        source_id="LAB_COA", source_version="COA-1", source_locator="coa.pdf",
                        lot_id=f"LOT-{i.ingredient_id}", variant_id=f"{i.ingredient_id}-V1") for i in ingredients]
    intervals = {
        (i.ingredient_id, "CP"): NutrientInterval(
            i.ingredient_id, "CP", 300, 330, "g/kg", "as-fed", "NA",
            scope_type="LOT", interval_semantics="HARD_BOUNDS", method="lab-range",
            replicate_n=3, sample_date=date(2026, 12, 1), source_id="LAB_COA",
            source_locator="coa.pdf", status="APPROVED", approved_by="reviewer",
            approved_date=date(2026, 12, 2), variant_id="OTHER-VARIANT", lot_id=i.lot_id,
        ) for i in approved
    }
    with pytest.raises(ValueError, match="exact ingredient variant"):
        solve_interval_robust(
            approved, [constraints[0]], intervals, run_mode="OPERATIONAL",
            as_of_date=date(2026, 12, 6), max_sample_age_days=10,
        )


def test_price_quote_with_unconfirmed_unit_cannot_be_approved():
    from adineh_v163.price_book import PriceQuote
    quote = PriceQuote(
        "Q-1", "A", 1000, "IRR_PER_KG", date(2026, 12, 1),
        "MARKET_REFERENCE", "Public portal", status="APPROVED",
        source_id="PUBLIC", approved_by="reviewer", approved_date=date(2026, 12, 2),
        unit_status="PORTAL_UNIT_NOT_EXPLICIT",
    )
    with pytest.raises(ValueError, match="unconfirmed unit assumption"):
        quote.validate()


def test_availability_variant_mismatch_excludes_ingredient_in_market_confirmed_mode():
    from adineh_v163.multi_scenario import IngredientAvailability, generate_multi_scenario_formulations
    ingredients, constraints = _base()
    ingredients = [replace(i, variant_id=f"{i.ingredient_id}-V1") for i in ingredients]
    availability = {
        i.ingredient_id: IngredientAvailability(
            i.ingredient_id, "AVAILABLE_FOR_PURCHASE", date(2026, 12, 6),
            max_purchase_kg=1000, source="supplier", variant_id=("OTHER-V" if i.ingredient_id == "A" else i.variant_id),
        ) for i in ingredients
    }
    result = generate_multi_scenario_formulations(
        ingredients, constraints, run_mode="SCENARIO", availability=availability,
        availability_mode="MARKET_CONFIRMED", as_of_date=date(2026, 12, 6),
    )
    assert "A" in result["excluded_ingredients"]
    assert "A:AVAILABILITY_VARIANT_MISMATCH" in result["warnings"]


def test_procurement_rounds_to_pack_size_and_enforces_supplier_capacity():
    from adineh_v163.procurement import plan_procurement
    result = plan_procurement(
        {"starter": {"A": 0.5, "B": 0.5}}, {"starter": 100}, {"starter": 2},
        {"A": 50, "B": 0}, purchase_min_kg={"A": 20, "B": 30},
        max_purchase_kg={"A": 100, "B": 40}, pack_size_kg={"A": 25, "B": 25},
        prices_per_kg={"A": 100, "B": 200}, price_currency="IRR",
    )
    assert result["ingredients"]["A"]["suggested_purchase_kg"] == 50
    assert result["ingredients"]["B"]["suggested_purchase_kg"] == 0
    assert result["status"] == "PROCUREMENT_INFEASIBLE"
    assert result["ingredients"]["B"]["uncovered_shortage_kg"] == 100


def test_procurement_from_availability_requires_exact_supplier_quote_link_in_operational_mode():
    from adineh_v163.multi_scenario import IngredientAvailability
    from adineh_v163.procurement import plan_procurement_from_availability
    availability = {
        "A": IngredientAvailability(
            "A", "IN_STOCK", date(2026, 12, 6), stock_kg=10,
            max_purchase_kg=100, source="warehouse", stock_source_locator="stock-sheet/row-1",
            supplier_offer_quote_id="QUOTE-A", variant_id="A-V1",
        )
    }
    price_snapshot = {
        "currency": "IRR", "unit": "per_kg", "as_of_date": "2026-12-06",
        "selected_prices_irr_per_kg": {"A": 1000},
        "provenance": {"A": {"quote_id": "QUOTE-B", "quote_kind": "SUPPLIER_OFFER"}},
    }
    with pytest.raises(ValueError, match="supplier offer price quote mismatch"):
        plan_procurement_from_availability(
            {"starter": {"A": 1}}, {"starter": 100}, {"starter": 1}, availability,
            ingredient_variant_ids={"A": "A-V1"}, price_snapshot=price_snapshot,
            as_of_date=date(2026, 12, 6), run_mode="OPERATIONAL",
        )


def test_parametric_energy_density_sweep_resolves_each_requested_point():
    from adineh_v163.parametric_sweep import run_energy_density_sweep
    ingredients, constraints = _base()
    result = run_energy_density_sweep(
        ingredients, constraints, "AMEn", [3000, 3050, 3100], run_mode="SCENARIO",
    )
    assert result["status"] == "PARAMETRIC_SWEEP_COMPLETE"
    assert [r["swept_value"] for r in result["results"]] == [3000, 3050, 3100]
    assert result["biological_optimum_claim"] is False


def test_joint_multi_blend_respects_shared_stock_capacity():
    from adineh_v163.multi_blend import BlendFormula, solve_multi_blend
    ingredients, constraints = _base()
    formulas = [
        BlendFormula("starter", ("A", "B", "C"), tuple(constraints), 100, 1),
        BlendFormula("grower", ("A", "B", "C"), tuple(constraints), 100, 1),
    ]
    result = solve_multi_blend(
        ingredients, formulas, stock_kg={"A": 40}, max_purchase_kg={"A": 0},
        run_mode="SCENARIO",
    )
    assert result["status"] == "MULTIBLEND_SCENARIO_OPTIMAL"
    assert result["shared_ingredient_usage"]["A"]["used_kg"] <= 40 + 1e-8
    assert set(result["formulas"]) == {"starter", "grower"}
    assert result["production_eligible"] is False


def test_elastic_lp_infeasibility_diagnosis_proposes_but_never_applies_relaxation():
    from adineh_v163.infeasibility import diagnose_infeasibility
    ingredients, constraints = _base()
    impossible = [NutrientConstraint("CP", minimum_per_kg=650, unit="g/kg", basis="as-fed", system_id="NA")]
    result = diagnose_infeasibility(ingredients, impossible)
    assert result["status"] == "CONFLICTS_IDENTIFIED"
    assert result["candidate_relaxations"]
    assert result["source_constraints_modified"] is False
    assert result["automatic_relaxation"] is False


def test_reusable_premix_rolls_up_cost_and_nutrients_and_expands_to_raw_materials():
    from adineh_v163.premix import build_reusable_premix, expand_formula_with_premixes
    ingredients, constraints = _base()
    premix = build_reusable_premix(
        "CUSTOM_PREMIX", {"A": 0.5, "B": 0.5}, ingredients,
        premix_version="v1", source_formula_id="premix-source-1",
    )
    assert premix.premix_ingredient.cost_per_kg == pytest.approx(110)
    assert premix.premix_ingredient.nutrients_per_kg["CP"] == pytest.approx(350)
    assert premix.premix_ingredient.matrix_status == "MANUAL_SCENARIO"
    expanded = expand_formula_with_premixes(
        {"CUSTOM_PREMIX": 1.0}, {"CUSTOM_PREMIX": premix},
    )
    assert expanded["raw_ingredient_inclusion_fraction"] == pytest.approx({"A": 0.5, "B": 0.5})


def test_premix_cycle_is_rejected():
    from adineh_v163.premix import PremixDefinition, expand_formula_with_premixes
    ingredients, constraints = _base()
    p1 = PremixDefinition(ingredients[0], {"P2": 1.0}, "v1", "f1")
    p2 = PremixDefinition(ingredients[1], {"P1": 1.0}, "v1", "f2")
    with pytest.raises(ValueError, match="circular premix"):
        expand_formula_with_premixes({"P1": 1.0}, {"P1": p1, "P2": p2})


def test_enzyme_dose_tier_is_explicit_scenario_and_fixed_dose():
    from adineh_v163.enzyme_response import EnzymeDoseTier, run_enzyme_dose_tier_scenarios
    ingredients, constraints = _base()
    tier = EnzymeDoseTier(
        "PHYTASE_500", 0.01, {"CP": 1.0},
        "ENZYME_PRODUCT_LABEL", "product-spec/page-2", "spec-v1",
    )
    result = run_enzyme_dose_tier_scenarios(
        ingredients, constraints, "C", [tier], run_mode="SCENARIO",
    )
    assert result["status"] == "ENZYME_TIER_SCENARIOS_COMPLETE"
    assert result["results"][0]["inclusion_fraction"]["C"] == pytest.approx(0.01)
    assert result["production_eligible"] is False


def test_formula_report_has_feed_spec_nutrient_margins_and_chart_data():
    from adineh_v163.formula_report import build_formula_report
    ingredients, constraints = _base()
    report = build_formula_report(
        "starter-v1", "1", {"A": 0.4, "B": 0.6}, ingredients, constraints,
        batch_kg=1000,
    )
    assert report["status"] == "FORMULA_REPORT_READY"
    assert report["formula_cost_per_kg"] == pytest.approx(112)
    assert report["nutrient_specification"]
    assert report["chart_data"]["nutrient_actual_vs_minimum"]


def test_formula_report_comparison_requires_two_distinct_formula_ids():
    from adineh_v163.formula_report import build_formula_report, compare_formula_reports
    ingredients, constraints = _base()
    r1 = build_formula_report("F1", "1", {"A": 0.4, "B": 0.6}, ingredients, constraints)
    r2 = build_formula_report("F2", "1", {"A": 0.5, "B": 0.5}, ingredients, constraints)
    comparison = compare_formula_reports([r1, r2])
    assert comparison["status"] == "FORMULA_COMPARISON_READY"
    assert comparison["cost_comparable"] is True


def test_digestible_true_protein_requires_explicit_coefficient_provenance():
    from adineh_v163.true_protein import calculate_digestible_true_protein
    result = calculate_digestible_true_protein(
        {"LYS": 10.0, "MET": 4.0}, {"LYS": 90.0, "MET": 85.0},
        {"LYS": 1.0, "MET": 1.0}, digestibility_system_id="SID", basis="as-fed",
        coefficient_provenance={
            "LYS": {"source_id": "LAB", "source_locator": "coa/aa", "method_version": "v1"},
            "MET": {"source_id": "LAB", "source_locator": "coa/aa", "method_version": "v1"},
        },
    )
    assert result["digestible_true_protein_g_per_kg"] == pytest.approx(12.4)
    assert result["production_eligible"] is False


def test_choline_or_betaine_conversion_never_defaults_to_100_percent():
    from adineh_v163.true_protein import calculate_digestible_true_protein
    with pytest.raises(ValueError, match="explicit validated conversion factor"):
        calculate_digestible_true_protein(
            {"LYS": 10}, {"LYS": 90}, {"LYS": 1},
            digestibility_system_id="SID", basis="as-fed",
            coefficient_provenance={"LYS": {"source_id": "LAB", "source_locator": "coa", "method_version": "v1"}},
            choline_equivalent_g_per_kg=2,
        )


def test_solve_least_cost_with_diagnostics_attaches_elastic_lp_explanation():
    from adineh_v163.infeasibility import solve_least_cost_with_diagnostics
    ingredients, constraints = _base()
    impossible = [NutrientConstraint("CP", minimum_per_kg=650, unit="g/kg", basis="as-fed", system_id="NA")]
    result = solve_least_cost_with_diagnostics(ingredients, impossible, run_mode="SCENARIO")
    assert result["status"] == "INFEASIBLE_WITH_DIAGNOSIS"
    assert result["diagnostics"]["candidate_relaxations"]
    assert result["automatic_relaxation"] is False


def test_user_defined_nutrient_equation_requires_exact_metadata_and_provenance():
    from adineh_v163.nutrient_equations import NutrientEquation, calculate_derived_nutrient
    ingredients, constraints = _base()
    equation = NutrientEquation(
        "USER-AMEn-v1", "DERIVED_ENERGY", {"CP": 2.0, "AMEn": 1.0}, 0.0,
        NutrientMeta("kcal/kg", "as-fed", "AMEn"),
        {"CP": NutrientMeta("g/kg", "as-fed", "NA"),
         "AMEn": NutrientMeta("kcal/kg", "as-fed", "AMEn")},
        "USER_EQUATION", "v1", "equations/page-1", "manual-linear-equation",
    )
    result = calculate_derived_nutrient(
        ingredients[0].nutrients_per_kg, ingredients[0].nutrient_metadata, equation,
    )
    assert result["value"] == pytest.approx(3500)
    assert result["solver_eligible"] is False


def test_user_defined_equation_rejects_basis_or_system_mismatch():
    from adineh_v163.nutrient_equations import NutrientEquation, calculate_derived_nutrient
    ingredients, constraints = _base()
    equation = NutrientEquation(
        "BAD", "X", {"CP": 1}, 0,
        NutrientMeta("g/kg", "as-fed", "NA"),
        {"CP": NutrientMeta("g/kg", "dry-matter", "NA")},
        "USER", "v1", "doc/1", "linear",
    )
    with pytest.raises(ValueError, match="unit/basis/system mismatch"):
        calculate_derived_nutrient(ingredients[0].nutrients_per_kg, ingredients[0].nutrient_metadata, equation)


def test_dated_price_scenarios_apply_contract_lock_only_until_expiry():
    from adineh_v163.price_forecast import run_dated_price_scenarios
    from adineh_v163.price_sensitivity import run_price_sensitivity
    ingredients = _base()[0]
    constraints = _base()[1]
    snapshot = {
        "status": "PRICE_SNAPSHOT_READY", "currency": "IRR", "unit": "per_kg",
        "as_of_date": "2026-12-06",
        "selected_prices_irr_per_kg": {"A": 100, "B": 120, "C": 130},
        "provenance": {k: {"quote_id": f"Q-{k}", "quote_kind": "SUPPLIER_OFFER",
                            "quote_status": "APPROVED", "variant_id": None}
                       for k in ("A", "B", "C")},
    }
    result = run_dated_price_scenarios(
        ingredients, constraints, snapshot,
        {"2026-12-10": {"A": 150}, "2027-01-10": {"A": 180}},
        contract_price_locks={"A": {"price_irr_per_kg": 90, "valid_until": "2026-12-31", "quote_id": "CONTRACT-A"}},
        run_mode="SCENARIO",
    )
    assert result["forecast_type"] == "USER_DEFINED_DATED_PRICE_SCENARIOS_NOT_STATISTICAL_FORECAST"
    assert any(e["applied"] is True for e in result["contract_price_lock_events"])
    assert any(e.get("reason") == "CONTRACT_PRICE_EXPIRED" for e in result["contract_price_lock_events"])


def test_availability_isolated_by_feed_mill_site():
    from adineh_v163.multi_scenario import IngredientAvailability, generate_multi_scenario_formulations
    ingredients, constraints = _base()
    availability = {
        i.ingredient_id: IngredientAvailability(
            i.ingredient_id, "AVAILABLE_FOR_PURCHASE", date(2026, 12, 6),
            max_purchase_kg=1000, source="supplier", site_id="MILL_A",
        ) for i in ingredients
    }
    result = generate_multi_scenario_formulations(
        ingredients, constraints, run_mode="SCENARIO", availability=availability,
        availability_mode="MARKET_CONFIRMED", site_id="MILL_B", as_of_date=date(2026, 12, 6),
    )
    assert set(result["excluded_ingredients"]) == {"A", "B", "C"}
    assert "A:AVAILABILITY_SITE_MISMATCH" in result["warnings"]


def test_active_ingredient_selection_keeps_storage_catalog_unchanged():
    from adineh_v163.ingredient_selection import select_active_ingredients
    ingredients, constraints = _base()
    result = select_active_ingredients(
        ingredients, ["A", "C"], required_ingredient_ids=["A"],
    )
    assert result["active_ingredient_ids"] == ["A", "C"]
    assert result["storage_only_ingredient_ids"] == ["B"]
    assert result["catalog_unchanged"] is True


def test_manual_price_override_requires_currency_and_records_manual_source():
    ingredients, constraints = _base()
    draft = prepare_manual_workbench(
        ingredients, constraints,
        ingredient_overrides={"A": {"cost_per_kg": 150}},
        override_reasons={"ingredient:A": "Manual supplier quotation entered."},
    )
    a = next(i for i in draft["ingredients"] if i.ingredient_id == "A")
    assert a.source_id == "USER_MANUAL_PRICE_OVERRIDE"
    assert a.cost_currency == "IRR"
    assert draft["run_mode"] == "SCENARIO"


def test_manual_price_override_rejects_nonpositive_price():
    ingredients, constraints = _base()
    with pytest.raises(ValueError, match="must be finite and >0"):
        prepare_manual_workbench(
            ingredients, constraints,
            ingredient_overrides={"A": {"cost_per_kg": 0}},
            override_reasons={"ingredient:A": "Bad price test."},
        )


def test_manual_bounds_relaxation_requires_authorization_and_reason():
    ingredients, constraints = _base()
    ingredients = [replace(i, min_inclusion=0.1, max_inclusion=0.5) if i.ingredient_id == "A" else i for i in ingredients]
    with pytest.raises(ValueError, match="authorized_expert_override"):
        prepare_manual_workbench(ingredients, constraints, ingredient_bounds={"A": (0, 1)})
    with pytest.raises(ValueError, match="override reason"):
        prepare_manual_workbench(
            ingredients, constraints, ingredient_bounds={"A": (0, 1)},
            authorized_expert_override=True,
        )


def test_manual_lock_outside_existing_bounds_requires_expert_authorization():
    ingredients, constraints = _base()
    bounded = [replace(i, min_inclusion=0.1, max_inclusion=0.5) if i.ingredient_id == "A" else i for i in ingredients]
    with pytest.raises(ValueError, match="outside existing bounds"):
        prepare_manual_workbench(bounded, constraints, locked_inclusions={"A": 0.8})
    draft = prepare_manual_workbench(
        bounded, constraints, locked_inclusions={"A": 0.8},
        authorized_expert_override=True,
        override_reasons={"lock:A": "Research-only fixed-dose test."},
    )
    assert draft["run_mode"] == "SCENARIO"


def test_forced_ingredient_minimum_and_new_constraint_are_recorded():
    ingredients, constraints = _base()
    new = NutrientConstraint("SODIUM", minimum_per_kg=1, unit="g/kg", basis="as-fed", system_id="NA")
    updated = [replace(i, nutrients_per_kg={**i.nutrients_per_kg, "SODIUM": 1.2}) for i in ingredients]
    # Add metadata for the newly introduced nutrient.
    updated = [replace(i, nutrient_metadata={**i.nutrient_metadata, "SODIUM": NutrientMeta("g/kg", "as-fed", "NA")}) for i in updated]
    draft = prepare_manual_workbench(
        updated, constraints, forced_inclusion_minimums={"A": 0.05},
        constraint_overrides={"SODIUM": new},
    )
    assert any(e["action"] == "FORCE_INGREDIENT" for e in draft["audit_log"])
    assert "SODIUM" in {c.nutrient_id for c in draft["constraints"]}


def test_ratio_constraint_removal_requires_authorization_and_reason():
    ingredients, constraints = _base()
    ratio = RatioConstraint("CP", "AMEn", 0.05, 1000)
    with pytest.raises(ValueError, match="authorized_expert_override"):
        prepare_manual_workbench(ingredients, constraints, base_ratio_constraints=[ratio], remove_ratio_ids=["CP/AMEn"])
    draft = prepare_manual_workbench(
        ingredients, constraints, base_ratio_constraints=[ratio], remove_ratio_ids=["CP/AMEn"],
        authorized_expert_override=True,
        override_reasons={"ratio:CP/AMEn": "Research sensitivity only."},
    )
    assert not draft["ratio_constraints"]


def test_manual_workbench_rejects_removing_all_ingredients_and_all_constraints():
    ingredients, constraints = _base()
    with pytest.raises(ValueError, match="removed all ingredients"):
        prepare_manual_workbench(ingredients, constraints, remove_ingredient_ids=["A", "B", "C"])
    with pytest.raises(ValueError, match="at least one active nutrient or ratio"):
        prepare_manual_workbench(
            ingredients, constraints,
            constraint_overrides={c.nutrient_id: None for c in constraints},
            authorized_expert_override=True,
            override_reasons={f"constraint:{c.nutrient_id}": "test" for c in constraints},
        )


def test_manual_formula_mixed_currency_marks_cost_incomplete():
    ingredients, constraints = _base()
    mixed = [replace(i, cost_currency="USD") if i.ingredient_id == "B" else i for i in ingredients]
    result = analyze_manual_formula({"A": 0.4, "B": 0.6}, mixed, constraints)
    assert result["cost_status"] == "INCOMPLETE"
    assert result["ingredient_cost_per_kg_feed"] is None


def test_manual_formula_requires_reason_for_accepted_deviation_and_known_nutrient():
    ingredients, constraints = _base()
    with pytest.raises(ValueError, match="override_reason"):
        analyze_manual_formula({"A": 0.4, "B": 0.6}, ingredients, constraints,
                               accepted_deviation_nutrient_ids=["CP"])
    with pytest.raises(ValueError, match="unknown nutrient"):
        analyze_manual_formula({"A": 0.4, "B": 0.6}, ingredients, constraints,
                               accepted_deviation_nutrient_ids=["UNKNOWN"],
                               override_reason="Research only.")


def test_robust_solver_reports_infeasible_and_enforces_cost_cap():
    ingredients, constraints = _base()
    intervals = {
        (i.ingredient_id, "CP"): NutrientInterval(
            i.ingredient_id, "CP", 100, 120, "g/kg", "as-fed", "NA",
            method="test", replicate_n=2, source_id="LAB", source_locator=f"lab/{i.ingredient_id}",
        ) for i in ingredients
    }
    impossible = solve_interval_robust(
        ingredients, [NutrientConstraint("CP", minimum_per_kg=600, unit="g/kg", basis="as-fed", system_id="NA")],
        intervals, run_mode="SCENARIO",
    )
    assert impossible["status"] == "ROBUST_INFEASIBLE"
    expensive = solve_interval_robust(
        ingredients, [constraints[0]], intervals, run_mode="SCENARIO", max_cost_per_kg=1,
    )
    assert expensive["status"] == "ROBUST_INFEASIBLE"


def test_robust_solver_rejects_confidence_interval_as_hard_robust_bound():
    ingredients, constraints = _base()
    intervals = {
        (i.ingredient_id, "CP"): NutrientInterval(
            i.ingredient_id, "CP", 100, 120, "g/kg", "as-fed", "NA",
            method="test", replicate_n=2, source_id="LAB", source_locator=f"lab/{i.ingredient_id}",
            interval_semantics="CONFIDENCE_INTERVAL",
        ) for i in ingredients
    }
    with pytest.raises(ValueError, match="only HARD_BOUNDS or MIN_MAX_OBSERVED"):
        solve_interval_robust(ingredients, [constraints[0]], intervals, run_mode="SCENARIO")


def test_robust_solver_requires_complete_intervals_and_matching_units():
    ingredients, constraints = _base()
    intervals = {
        (i.ingredient_id, "CP"): NutrientInterval(
            i.ingredient_id, "CP", 300, 330, "mg/kg", "as-fed", "NA",
            method="test", replicate_n=2, source_id="LAB", source_locator=f"lab/{i.ingredient_id}",
        ) for i in ingredients
    }
    with pytest.raises(ValueError, match="unit/basis/system mismatch"):
        solve_interval_robust(ingredients, [constraints[0]], intervals, run_mode="SCENARIO")


def test_parametric_sweep_rejects_unknown_nutrient_and_invalid_values():
    from adineh_v163.parametric_sweep import run_nutrient_requirement_sweep
    ingredients, constraints = _base()
    with pytest.raises(ValueError, match="constraint not found"):
        run_nutrient_requirement_sweep(ingredients, constraints, "UNKNOWN", [1])
    with pytest.raises(ValueError, match="finite and >=0"):
        run_nutrient_requirement_sweep(ingredients, constraints, "CP", [-1])


def test_optimization_time_lock_forces_scenario_and_is_audited():
    ingredients, constraints = _base()
    draft = prepare_manual_workbench(ingredients, constraints)
    result = optimize_manual_workbench(draft, locked_inclusions={"A": 0.25})
    assert result["run_mode"] == "SCENARIO"
    assert any(e["action"] == "LOCK_INCLUSION_AT_OPTIMIZE" for e in result["audit_log"])
    assert result["production_eligible"] is False


def test_manual_workbench_rejects_duplicate_ratio_constraints_and_string_remove_list():
    ingredients, constraints = _base()
    ratio = RatioConstraint("CP", "AMEn", 0.05, 1000)
    with pytest.raises(ValueError, match="unique"):
        prepare_manual_workbench(
            ingredients, constraints,
            base_ratio_constraints=[ratio, ratio],
        )
    with pytest.raises(ValueError, match="sequences, not strings"):
        prepare_manual_workbench(ingredients, constraints, remove_ingredient_ids="A")


def test_robust_solver_rejects_missing_intervals_and_bad_interval_order():
    ingredients, constraints = _base()
    with pytest.raises(ValueError, match="missing nutrient intervals"):
        solve_interval_robust(ingredients, [constraints[0]], {}, run_mode="SCENARIO")
    bad = {
        (i.ingredient_id, "CP"): NutrientInterval(
            i.ingredient_id, "CP", 400, 300, "g/kg", "as-fed", "NA",
            method="test", replicate_n=2, source_id="LAB", source_locator=f"lab/{i.ingredient_id}",
        ) for i in ingredients
    }
    with pytest.raises(ValueError, match="lower bound cannot exceed upper"):
        solve_interval_robust(ingredients, [constraints[0]], bad, run_mode="SCENARIO")


def test_robust_operational_requires_explicit_freshness_and_lab_interval():
    ingredients, constraints = _base()
    approved = [replace(i, matrix_status="APPROVED_LOT_ASSAY", evidence_class="APPROVED_SAME_LOT_ASSAY",
                        source_id="LAB_COA", source_version="COA-1", source_locator="coa.pdf",
                        lot_id=f"LOT-{i.ingredient_id}", variant_id=f"{i.ingredient_id}-V1") for i in ingredients]
    intervals = {
        (i.ingredient_id, "CP"): NutrientInterval(
            i.ingredient_id, "CP", 300, 330, "g/kg", "as-fed", "NA",
            scope_type="LOT", method="lab-range", replicate_n=3,
            sample_date=date(2026, 12, 1), source_id="LAB_COA", source_locator="coa.pdf",
            status="APPROVED", approved_by="reviewer", approved_date=date(2026, 12, 2),
            variant_id=i.variant_id, lot_id=i.lot_id,
        ) for i in approved
    }
    with pytest.raises(ValueError, match="max_sample_age_days"):
        solve_interval_robust(approved, [constraints[0]], intervals, run_mode="OPERATIONAL")
    stale = {k: replace(v, sample_date=date(2026, 1, 1)) for k, v in intervals.items()}
    with pytest.raises(ValueError, match="exceeds max_sample_age_days"):
        solve_interval_robust(approved, [constraints[0]], stale, run_mode="OPERATIONAL",
                              as_of_date=date(2026, 12, 6), max_sample_age_days=10)


def test_robust_solver_enforces_upper_nutrient_bound_using_upper_interval():
    ingredients, constraints = _base()
    intervals = {
        (i.ingredient_id, "CP"): NutrientInterval(
            i.ingredient_id, "CP", 100, 700, "g/kg", "as-fed", "NA",
            method="test", replicate_n=2, source_id="LAB", source_locator=f"lab/{i.ingredient_id}",
        ) for i in ingredients
    }
    result = solve_interval_robust(
        ingredients, [NutrientConstraint("CP", maximum_per_kg=600, unit="g/kg", basis="as-fed", system_id="NA")],
        intervals, run_mode="SCENARIO",
    )
    assert result["status"] == "ROBUST_INFEASIBLE"


def test_robust_ratio_uses_worst_case_numerator_and_denominator():
    ingredients, constraints = _base()
    ingredients = [
        replace(i,
                nutrients_per_kg={**i.nutrients_per_kg, "LYS": 10 if i.ingredient_id == "A" else 25,
                                  "MET": 5 if i.ingredient_id == "A" else 10},
                nutrient_metadata={**i.nutrient_metadata,
                                   "LYS": NutrientMeta("g/kg", "as-fed", "SID"),
                                   "MET": NutrientMeta("g/kg", "as-fed", "SID")})
        for i in ingredients
    ]
    intervals = {}
    for i in ingredients:
        cp = i.nutrients_per_kg["CP"]
        lys = i.nutrients_per_kg["LYS"]
        met = i.nutrients_per_kg["MET"]
        for nutrient_id, value, system in [("CP", cp, "NA"), ("LYS", lys, "SID"), ("MET", met, "SID")]:
            intervals[(i.ingredient_id, nutrient_id)] = NutrientInterval(
                i.ingredient_id, nutrient_id, value * 0.9, value * 1.1, "g/kg", "as-fed", system,
                method="test", replicate_n=2, source_id="LAB", source_locator=f"lab/{i.ingredient_id}/{nutrient_id}",
            )
    result = solve_interval_robust(
        ingredients, [constraints[0]], intervals,
        ratio_constraints=[RatioConstraint("LYS", "MET", 1.5, 1)],
        run_mode="SCENARIO",
    )
    assert result["status"] == "ROBUST_SCENARIO_VALIDATED"
    assert result["robust_ratio_values"]["LYS/MET"]["worst_case_ratio"] >= 1.5


def test_price_sensitivity_blocks_missing_required_prices_and_bad_scenarios():
    from adineh_v163.price_sensitivity import run_price_sensitivity
    ingredients, constraints = _base()
    incomplete = {"currency": "IRR", "unit": "per_kg", "selected_prices_irr_per_kg": {"A": 100}, "provenance": {}}
    blocked = run_price_sensitivity(ingredients, constraints, incomplete, scenarios={"BASE": {}}, required_ingredient_ids=["B"])
    assert blocked["status"] == "BLOCKED_PRICE_COVERAGE"
    full = {"currency": "IRR", "unit": "per_kg", "selected_prices_irr_per_kg": {"A": 100, "B": 120, "C": 130}, "provenance": {}}
    with pytest.raises(ValueError, match="known ingredient IDs"):
        run_price_sensitivity(ingredients, constraints, full, scenarios={"BAD": {"UNKNOWN": 2}})
    with pytest.raises(ValueError, match="finite and >0"):
        run_price_sensitivity(ingredients, constraints, full, scenarios={"BAD": {"A": 0}})


def test_low_base_high_market_sensitivity_marks_missing_ranges():
    from adineh_v163.price_sensitivity import run_low_base_high_market_sensitivity
    ingredients, constraints = _base()
    snapshot = {
        "currency": "IRR", "unit": "per_kg", "as_of_date": "2026-12-06",
        "selected_prices_irr_per_kg": {"A": 100, "B": 120, "C": 130},
        "provenance": {"A": {"market_min_irr_per_kg": 90, "market_max_irr_per_kg": 110}},
    }
    result = run_low_base_high_market_sensitivity(ingredients, constraints, snapshot, run_mode="SCENARIO")
    assert result["status"] == "PRICE_SENSITIVITY_COMPLETE"
    assert result["market_range_missing_ingredient_ids"] == ["B", "C"]


def test_procurement_planner_reports_stock_sufficient_and_incomplete_prices():
    from adineh_v163.procurement import plan_procurement
    result = plan_procurement(
        {"starter": {"A": 0.5, "B": 0.5}}, {"starter": 100}, {"starter": 1},
        {"A": 100, "B": 100}, prices_per_kg={"A": 100}, price_currency="IRR",
    )
    assert result["status"] == "STOCK_SUFFICIENT"
    assert result["total_purchase_cost"] == 0
    assert result["purchase_cost_status"] == "COMPLETE"


def test_procurement_planner_rejects_unknown_price_or_capacity_ids():
    from adineh_v163.procurement import plan_procurement
    with pytest.raises(ValueError, match="only known ingredient IDs"):
        plan_procurement(
            {"starter": {"A": 1}}, {"starter": 100}, {"starter": 1}, {"A": 0},
            prices_per_kg={"UNKNOWN": 100}, price_currency="IRR",
        )


def test_procurement_operational_rejects_stale_or_unknown_availability():
    from adineh_v163.multi_scenario import IngredientAvailability
    from adineh_v163.procurement import plan_procurement_from_availability
    availability = {
        "A": IngredientAvailability("A", "IN_STOCK", date(2026, 1, 1), stock_kg=100,
                                     source="warehouse", stock_source_locator="stock/1")
    }
    with pytest.raises(ValueError, match="stale"):
        plan_procurement_from_availability(
            {"starter": {"A": 1}}, {"starter": 100}, {"starter": 1}, availability,
            as_of_date=date(2026, 12, 6), run_mode="OPERATIONAL",
        )
    unknown = {"A": IngredientAvailability("A", "UNKNOWN", date(2026, 12, 6), source="unknown")}
    with pytest.raises(ValueError, match="UNKNOWN"):
        plan_procurement_from_availability(
            {"starter": {"A": 1}}, {"starter": 100}, {"starter": 1}, unknown,
            as_of_date=date(2026, 12, 6), run_mode="OPERATIONAL",
        )


def test_operational_procurement_requires_confirmed_supplier_capacity_for_shortage():
    from adineh_v163.multi_scenario import IngredientAvailability
    from adineh_v163.procurement import plan_procurement_from_availability
    availability = {
        "A": IngredientAvailability(
            "A", "IN_STOCK", date(2026, 12, 6), stock_kg=10,
            source="warehouse", stock_source_locator="stock/1",
        )
    }
    price_snapshot = {
        "currency": "IRR", "unit": "per_kg", "site_id": None,
        "allow_global_quotes": False, "as_of_date": "2026-12-06",
        "selected_prices_irr_per_kg": {"A": 1000},
        "provenance": {"A": {"quote_id": "Q-A", "quote_kind": "SUPPLIER_OFFER",
                              "quote_status": "APPROVED", "unit_status": "EXPLICIT",
                              "site_id": None, "age_days": 0}},
    }
    with pytest.raises(ValueError, match="confirmed supplier max_purchase_kg"):
        plan_procurement_from_availability(
            {"starter": {"A": 1}}, {"starter": 100}, {"starter": 1}, availability,
            price_snapshot=price_snapshot, as_of_date=date(2026, 12, 6), run_mode="OPERATIONAL",
        )


def test_uffda_style_density_factor_sweep_is_explicitly_not_classic_optimum_density():
    from adineh_v163.parametric_sweep import run_density_factor_sweep
    ingredients, constraints = _base()
    result = run_density_factor_sweep(ingredients, constraints, [0.95, 1.0, 1.05])
    assert result["status"] == "DENSITY_FACTOR_SWEEP_COMPLETE"
    assert result["not_equivalent_to_classic_uffda_optimum_density"] is True
    assert [r["density_factor"] for r in result["results"]] == [0.95, 1.0, 1.05]

def test_ross308_iranian_published_diets_market_cost_and_mixing_scenario():
    """Replay the published Iranian Ross diets with dated, non-operational price assumptions."""
    import csv
    from decimal import Decimal
    from pathlib import Path
    from adineh_v163.price_book import normalize_price_to_irr_per_kg

    backend_root = Path(__file__).parents[2]
    benchmark_path = (
        backend_root / "vendor" / "adineh_v163" / "package" / "core_engine"
        / "data" / "benchmark_diets" / "ross308_iran_zinc_2024_formulations.csv"
    )
    price_path = backend_root / "tests" / "fixtures" / "ross308_iran_zinc_2024_price_scenario_1405-09-24.csv"

    def read_rows(path):
        with path.open(encoding="utf-8-sig", newline="") as handle:
            return [{k: (v or "").strip() for k, v in row.items()} for row in csv.DictReader(handle)]

    formula_rows = read_rows(benchmark_path)
    price_rows = read_rows(price_path)
    assert len(formula_rows) == 36
    assert len(price_rows) == 12

    prices, lows, highs = {}, {}, {}
    for row in price_rows:
        ingredient_id = row["ingredient_id"]
        assert ingredient_id not in prices
        assert row["quote_status"] == "PENDING_REVIEW"
        assert row["production_eligible"].lower() == "false"
        assert row["raw_price_unit"] in {"TOMAN_PER_KG", "IRR_PER_KG"}
        divisor = Decimal("10")
        prices[ingredient_id] = (
            Decimal(normalize_price_to_irr_per_kg(row["raw_price"], row["raw_price_unit"])) / divisor
        )
        lows[ingredient_id] = (
            Decimal(normalize_price_to_irr_per_kg(row["low_price"], row["raw_price_unit"])) / divisor
        )
        highs[ingredient_id] = (
            Decimal(normalize_price_to_irr_per_kg(row["high_price"], row["raw_price_unit"])) / divisor
        )
        assert lows[ingredient_id] <= prices[ingredient_id] <= highs[ingredient_id]
        if row["provenance_class"] == "SCENARIO_ASSUMPTION":
            assert not row["source_url"]
        else:
            assert row["source_url"] and row["source_date_jalali"] == "1405/09/24"

    expected_base_cost = {
        "STARTER": Decimal("85362.83"),
        "GROWER": Decimal("82988.795"),
        "FINISHER": Decimal("80613.65"),
    }
    for phase, expected_cost in expected_base_cost.items():
        phase_rows = [r for r in formula_rows if r["phase"] == phase]
        assert len(phase_rows) == 12
        assert all(r["solver_eligible"].lower() == "false" for r in phase_rows)
        inclusion_pct = {
            r["source_ingredient_key"]: Decimal(r["inclusion_pct"])
            for r in phase_rows
        }
        assert set(inclusion_pct) == set(prices)
        assert abs(sum(inclusion_pct.values()) - Decimal("100")) <= Decimal("0.02")

        base_cost = sum(inclusion_pct[k] / Decimal("100") * prices[k] for k in inclusion_pct)
        low_cost = sum(inclusion_pct[k] / Decimal("100") * lows[k] for k in inclusion_pct)
        high_cost = sum(inclusion_pct[k] / Decimal("100") * highs[k] for k in inclusion_pct)
        assert base_cost == pytest.approx(float(expected_cost), abs=0.01)
        assert low_cost < base_cost < high_cost

        sheet = build_mixing_sheet(
            {k: float(v / Decimal("100")) for k, v in inclusion_pct.items()},
            1000,
            batch_count=1,
            display_unit="kg",
            scale_increment_kg=0.01,
            max_rounding_error_fraction=0.001,
        )
        assert sheet["status"] == "MIXING_SHEET_READY"
        assert sheet["rounding_passed"] is True
        assert sheet["production_status"] == "INSTRUCTIONS_ONLY_NOT_PRODUCTION_CONFIRMATION"
        actual = {r["ingredient_id"]: r["rounded_amount_all_batches_kg"] for r in sheet["items"]}
        reconciled = reconcile_actual_weighing(sheet, actual, tolerance_fraction=0.001)
        assert reconciled["status"] == "WEIGHING_RECONCILED_PASS"
        assert reconciled["passed"] is True
        assert reconciled["production_release"] is False

        deviated = dict(actual)
        first_id = next(iter(deviated))
        deviated[first_id] += 1.0
        deviation_check = reconcile_actual_weighing(sheet, deviated, tolerance_fraction=0.001)
        assert deviation_check["status"] == "WEIGHING_DEVIATION"
        assert deviation_check["passed"] is False

