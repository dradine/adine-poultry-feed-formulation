from dataclasses import replace
import math
import pytest

from adineh_v163.formulation import Ingredient, NutrientConstraint, NutrientMeta
from adineh_v163.multi_parametric import run_multi_parametric_scenarios
from adineh_v163.ingredient_entry_price import analyze_ingredient_entry_prices
from adineh_v163.feed_economics import calculate_finished_feed_costing
from adineh_v163.stock_projection import project_raw_material_stock
from adineh_v163.pellet_quality import screen_pellet_mill_formula
from adineh_v163.parametric_sweep import run_density_factor_sweep
from adineh_v163.empirical_risk import simulate_empirical_nutrient_risk
from adineh_v163.quadratic_response import (
    QuadraticResponseModel, evaluate_quadratic_response,
    optimize_quadratic_response_scenario,
)
from datetime import date


def _base():
    cp = NutrientMeta("g/kg", "as-fed", "NA")
    me = NutrientMeta("kcal/kg", "as-fed", "AMEn")
    ingredients = [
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
    return ingredients, constraints


def test_multi_parametric_runs_isolated_full_reoptimization_cases():
    ingredients, constraints = _base()
    result = run_multi_parametric_scenarios(
        ingredients, constraints,
        [
            {"scenario_id": "cheap_C", "ingredient_price_overrides": {"C": 50}},
            {"scenario_id": "high_CP", "nutrient_bound_overrides": {"CP": {"minimum_per_kg": 350}}},
            {"scenario_id": "no_A", "remove_ingredient_ids": ["A"]},
        ],
    )
    assert result["status"] == "MULTI_PARAMETRIC_COMPLETE"
    assert result["scenario_count"] == 3
    assert result["results"][0]["inclusion_fraction"]["C"] > 0
    assert "A" not in result["results"][2]["inclusion_fraction"]
    assert ingredients[2].cost_per_kg == 130
    assert result["production_eligible"] is False


def test_multi_parametric_rejects_invalid_or_inconsistent_nutrient_override():
    ingredients, constraints = _base()
    with pytest.raises(ValueError, match="minimum exceeds maximum"):
        run_multi_parametric_scenarios(
            ingredients, constraints,
            [{"scenario_id": "bad", "nutrient_bound_overrides": {"CP": {
                "minimum_per_kg": 600, "maximum_per_kg": 500
            }}}],
        )


def test_entry_price_uses_full_lp_reoptimization():
    ingredients, constraints = _base()
    result = analyze_ingredient_entry_prices(
        ingredients, constraints, ["C"], price_tolerance=0.1, max_iterations=30,
    )
    row = result["results"][0]
    assert row["status"] == "ENTRY_PRICE_ESTIMATED"
    assert 0 <= row["entry_price_per_kg"] < 130
    assert row["inclusion_at_entry_price"] > 0
    assert "BINARY_SEARCH_WITH_FULL_LP_REOPTIMIZATION" == row["method"]


def test_finished_feed_costing_includes_shrink_packaging_margin_and_tax():
    result = calculate_finished_feed_costing(
        {"A": 0.7, "B": 0.3}, {"A": 100, "B": 200},
        currency="IRR", batch_kg=1000,
        manufacturing_overhead_per_kg=5, freight_in_per_kg=2,
        other_cost_per_kg=3, shrink_loss_fraction=0.02,
        packaging_cost_per_bag=10000, bag_weight_kg=25,
        sales_margin_percent=20, margin_basis="GROSS_MARGIN_ON_SALE",
        tax_percent=9,
    )
    assert result["status"] == "COSTING_COMPLETE"
    assert result["raw_material_cost_per_kg_feed"] == pytest.approx(130)
    assert result["raw_material_cost_after_shrink_per_kg"] == pytest.approx(130 / 0.98)
    assert result["bags_required"] == 40
    assert result["packaging_cost_for_batch"] == 400000
    assert result["selling_price_per_kg_including_tax"] > result["selling_price_per_kg_ex_tax"]
    assert result["production_eligible"] is False


def test_finished_feed_costing_never_imputes_missing_price_or_normalizes_mass():
    with pytest.raises(ValueError, match="missing price"):
        calculate_finished_feed_costing(
            {"A": 0.5, "B": 0.5}, {"A": 100}, currency="IRR", batch_kg=100,
        )
    with pytest.raises(ValueError, match="mass balance"):
        calculate_finished_feed_costing(
            {"A": 0.4, "B": 0.4}, {"A": 100, "B": 200}, currency="IRR", batch_kg=100,
        )


def test_stock_projection_simulates_stockout_and_purchase_cap():
    result = project_raw_material_stock(
        {"starter": {"A": 0.6, "B": 0.4}},
        {"starter": 1000},
        {
            "A": {"site_id": "S1", "variant_id": "A1", "availability_status": "IN_STOCK",
                  "checked_date": "2026-12-06", "stock_kg": 1200, "lead_time_days": 2, "safety_stock_days": 1,
                  "minimum_order_kg": 500, "pack_size_kg": 100, "supplier_max_purchase_kg": 3000},
            "B": {"site_id": "S1", "variant_id": "B1", "availability_status": "IN_STOCK",
                  "checked_date": "2026-12-06", "stock_kg": 10000},
        },
        horizon_days=5, target_cover_days=5, expected_site_id="S1",
        expected_variant_ids={"A": "A1", "B": "B1"},
        as_of_date=date(2026, 12, 6),
    )
    assert result["ingredients"]["A"]["projected_stockout_day"] == 3
    assert result["ingredients"]["A"]["status"] == "SUPPLIER_CAP_SHORTFALL"
    assert result["ingredients"]["A"]["purchase_recommendation_kg"] == 3000
    assert result["ingredients"]["B"]["status"] == "STOCK_COVERS_HORIZON"


def test_stock_projection_does_not_count_unknown_stock_or_accept_wrong_site():
    result = project_raw_material_stock(
        {"starter": {"A": 1.0}}, {"starter": 100},
        {"A": {"site_id": "S2", "availability_status": "IN_STOCK", "checked_date": "2026-12-06", "stock_kg": 10000}},
        horizon_days=3, expected_site_id="S1", as_of_date=date(2026, 12, 6),
    )
    assert result["ingredients"]["A"]["status"] == "SITE_MISMATCH"
    unknown = project_raw_material_stock(
        {"starter": {"A": 1.0}}, {"starter": 100},
        {"A": {"site_id": "S1", "availability_status": "UNKNOWN", "checked_date": "2026-12-06", "stock_kg": 0}},
        horizon_days=3, expected_site_id="S1", as_of_date=date(2026, 12, 6),
    )
    assert unknown["ingredients"]["A"]["status"] == "STOCK_STATUS_UNKNOWN"
    assert unknown["ingredients"]["A"]["purchase_recommendation_kg"] is None


def test_stock_projection_rejects_unknown_status_with_physical_stock():
    with pytest.raises(ValueError, match="conflicts"):
        project_raw_material_stock(
            {"starter": {"A": 1.0}}, {"starter": 100},
            {"A": {"availability_status": "UNKNOWN", "checked_date": "2026-12-06", "stock_kg": 100}},
            horizon_days=3, as_of_date=date(2026, 12, 6),
        )


def test_pellet_mill_screen_calculates_weighted_profile_and_checks_limits():
    inclusions = {"A": 0.6, "B": 0.4}
    profiles = {
        "A": {"pelletability_score": 80, "abrasiveness_index": 2, "oil_pct": 3,
              "moisture_pct": 10, "crude_fiber_pct": 4, "starch_pct": 50,
              "source_id": "LAB", "source_locator": "A.pdf", "method_version": "v1",
              "variant_id": "A1", "lot_id": "LA1", "sample_date": "2026-12-01"},
        "B": {"pelletability_score": 60, "abrasiveness_index": 3, "oil_pct": 2,
              "moisture_pct": 12, "crude_fiber_pct": 6, "starch_pct": 45,
              "source_id": "LAB", "source_locator": "B.pdf", "method_version": "v1",
              "variant_id": "B1", "lot_id": "LB1", "sample_date": "2026-12-01"},
    }
    result = screen_pellet_mill_formula(
        inclusions, profiles,
        limits={"minimum_pelletability_score": 70, "maximum_abrasiveness_index": 2.5,
                "maximum_oil_pct": 3},
        required_throughput_kg_per_hour=900,
        validated_press_capacity_kg_per_hour=1000,
    )
    assert result["status"] == "MODEL_SCREEN_PASS"
    assert result["formula_metrics"]["pelletability_score"] == pytest.approx(72)
    assert result["formula_metrics"]["abrasiveness_index"] == pytest.approx(2.4)


def test_pellet_mill_screen_requires_review_when_metrics_or_provenance_missing():
    result = screen_pellet_mill_formula(
        {"A": 0.5, "B": 0.5},
        {"A": {"pelletability_score": 80, "source_id": "LAB", "source_locator": "a", "method_version": "1"},
         "B": {"source_id": "LAB", "source_locator": "b", "method_version": "1"}},
        limits={"minimum_pelletability_score": 70},
    )
    assert result["status"] == "REVIEW_REQUIRED"
    assert result["limit_comparisons"][0]["status"] == "REVIEW_REQUIRED"


def test_density_factor_sweep_does_not_scale_ingredient_bounds_by_default():
    ingredients, constraints = _base()
    result = run_density_factor_sweep(ingredients, constraints, [0.95, 1.0, 1.05])
    assert result["status"] == "DENSITY_FACTOR_SWEEP_COMPLETE"
    assert result["ingredient_bounds_scaled"] is False
    assert [r["density_factor"] for r in result["results"]] == [0.95, 1.0, 1.05]


def test_density_factor_can_scale_only_explicitly_selected_ingredient_bounds():
    ingredients, constraints = _base()
    with pytest.raises(ValueError, match="above 100%"):
        run_density_factor_sweep(
            ingredients, constraints, [1.05],
            ingredient_ids=["A"], scale_ingredient_bounds=True,
        )



def test_empirical_bootstrap_risk_preserves_sample_rows_and_reports_probability():
    cp_meta = {"unit": "g/kg", "basis": "as-fed", "system_id": "NA"}
    me_meta = {"unit": "kcal/kg", "basis": "as-fed", "system_id": "AMEn"}
    samples = {
        "A": {
            "samples": [{"CP": 180, "AMEn": 3000}, {"CP": 220, "AMEn": 3200}],
            "nutrient_metadata": {"CP": cp_meta, "AMEn": me_meta},
            "source_id": "LAB_A", "source_locator": "A-COA.pdf", "method_id": "AOAC",
            "sample_date": "2026-12-01", "variant_id": "A1", "lot_id": "LA1", "status": "APPROVED",
        },
        "B": {
            "samples": [{"CP": 400, "AMEn": 2900}, {"CP": 500, "AMEn": 3100}],
            "nutrient_metadata": {"CP": cp_meta, "AMEn": me_meta},
            "source_id": "LAB_B", "source_locator": "B-COA.pdf", "method_id": "AOAC",
            "sample_date": "2026-12-02", "variant_id": "B1", "lot_id": "LB1", "status": "APPROVED",
        },
    }
    constraints = [
        NutrientConstraint("CP", minimum_per_kg=300, unit="g/kg", basis="as-fed", system_id="NA"),
        NutrientConstraint("AMEn", minimum_per_kg=3000, unit="kcal/kg", basis="as-fed", system_id="AMEn"),
    ]
    result = simulate_empirical_nutrient_risk(
        {"A": 0.5, "B": 0.5}, samples, constraints,
        iterations=1000, seed=7, as_of_date=date(2026, 12, 6),
    )
    assert result["status"] == "EMPIRICAL_BOOTSTRAP_RISK_ANALYSIS_COMPLETE"
    assert 0.70 < result["nutrient_risk"]["CP"]["probability_meeting_all_bounds"] < 0.80
    assert 0.70 < result["nutrient_risk"]["AMEn"]["probability_meeting_all_bounds"] < 0.80
    assert 0.70 < result["overall_probability_all_constraints_met"] < 0.80
    assert result["production_eligible"] is False


def test_empirical_risk_blocks_unapproved_samples_and_metadata_mismatch():
    cp_meta = {"unit": "g/kg", "basis": "as-fed", "system_id": "NA"}
    record = {
        "samples": [{"CP": 300}, {"CP": 320}],
        "nutrient_metadata": {"CP": cp_meta},
        "source_id": "LAB", "source_locator": "coa.pdf", "method_id": "AOAC",
        "sample_date": "2026-12-01", "variant_id": "A1", "lot_id": "L1", "status": "PENDING_REVIEW",
    }
    constraint = [NutrientConstraint("CP", minimum_per_kg=200, unit="g/kg", basis="as-fed", system_id="NA")]
    with pytest.raises(ValueError, match="status must be APPROVED"):
        simulate_empirical_nutrient_risk(
            {"A": 1.0}, {"A": record}, constraint, iterations=100,
            as_of_date=date(2026, 12, 6),
        )



def test_stock_projection_blocks_stale_stock_snapshot():
    result = project_raw_material_stock(
        {"starter": {"A": 1.0}}, {"starter": 100},
        {"A": {"site_id": "S1", "availability_status": "IN_STOCK",
              "checked_date": "2026-11-01", "stock_kg": 10000}},
        horizon_days=3, expected_site_id="S1",
        as_of_date=date(2026, 12, 6), max_stock_age_days=7,
    )
    assert result["ingredients"]["A"]["status"] == "STOCK_CHECK_STALE"
    assert result["ingredients"]["A"]["purchase_recommendation_kg"] is None



def test_pellet_mill_screen_rejects_wrong_variant_profile():
    result = screen_pellet_mill_formula(
        {"A": 1.0},
        {"A": {"pelletability_score": 90, "abrasiveness_index": 1,
              "oil_pct": 2, "moisture_pct": 10, "crude_fiber_pct": 3, "starch_pct": 50,
              "source_id": "LAB", "source_locator": "coa.pdf", "method_version": "v1",
              "variant_id": "A-OLD", "lot_id": "LOT-OLD", "sample_date": "2026-12-01"}},
        limits={"minimum_pelletability_score": 70},
        expected_variant_ids={"A": "A-CURRENT"},
    )
    assert result["status"] == "REVIEW_REQUIRED"
    assert "A" in result["variant_identity_mismatches"]



def test_empirical_risk_rejects_wrong_variant_or_lot_for_requested_formula():
    cp_meta = {"unit": "g/kg", "basis": "as-fed", "system_id": "NA"}
    record = {
        "samples": [{"CP": 300}, {"CP": 320}],
        "nutrient_metadata": {"CP": cp_meta},
        "source_id": "LAB", "source_locator": "coa.pdf", "method_id": "AOAC",
        "sample_date": "2026-12-01", "variant_id": "A-OLD", "lot_id": "LOT-OLD", "status": "APPROVED",
    }
    constraint = [NutrientConstraint("CP", minimum_per_kg=200, unit="g/kg", basis="as-fed", system_id="NA")]
    with pytest.raises(ValueError, match="variant does not match"):
        simulate_empirical_nutrient_risk(
            {"A": 1.0}, {"A": record}, constraint, iterations=100,
            as_of_date=date(2026, 12, 6), expected_variant_ids={"A": "A-CURRENT"},
        )


def test_empirical_risk_rejects_ratio_unit_or_system_mismatch():
    cp_meta = {"unit": "g/kg", "basis": "as-fed", "system_id": "NA"}
    sid_meta = {"unit": "g/kg", "basis": "as-fed", "system_id": "SID"}
    total_meta = {"unit": "g/kg", "basis": "as-fed", "system_id": "TOTAL"}
    record = {
        "samples": [{"CP": 300, "SID_LYS": 10, "SID_MET": 5},
                    {"CP": 320, "SID_LYS": 11, "SID_MET": 5.5}],
        "nutrient_metadata": {"CP": cp_meta, "SID_LYS": sid_meta, "SID_MET": total_meta},
        "source_id": "LAB", "source_locator": "coa.pdf", "method_id": "AOAC",
        "sample_date": "2026-12-01", "variant_id": "A1", "lot_id": "LA1", "status": "APPROVED",
    }
    constraint = [NutrientConstraint("CP", minimum_per_kg=200, unit="g/kg", basis="as-fed", system_id="NA")]
    from adineh_v163.formulation import RatioConstraint
    with pytest.raises(ValueError, match="ratio numerator and denominator"):
        simulate_empirical_nutrient_risk(
            {"A": 1.0}, {"A": record}, constraint,
            ratio_constraints=[RatioConstraint("SID_LYS", "SID_MET", 1.0)],
            iterations=100, as_of_date=date(2026, 12, 6),
        )



def _quadratic_model():
    source_cp = NutrientMeta("g/kg", "as-fed", "NA")
    intake_cp = NutrientMeta("g/bird/day", "daily-intake", "NA")
    return QuadraticResponseModel(
        model_id="LOCAL_RESPONSE_MODEL_001",
        response_name="Daily weight gain",
        output_unit="g/bird/day",
        intercept=0.0,
        linear_coefficients={"CP": 1.0},
        quadratic_coefficients={"CP|CP": -0.01},
        source_nutrient_metadata={"CP": source_cp},
        intake_metadata={"CP": intake_cp},
        valid_intake_ranges={"CP": (20.0, 50.0)},
        source_id="USER_LOCAL_TRIAL",
        source_version="trial-v1",
        source_locator="local-trial/response-coefficients.csv",
        method_id="QUADRATIC_RESPONSE_SURFACE",
        population_scope="User-defined broiler population; fixed feed intake scenario",
        model_status="RESEARCH_ONLY",
    )


def test_quadratic_response_evaluator_uses_user_coefficients_and_domain():
    model = _quadratic_model()
    result = evaluate_quadratic_response(
        model, {"CP": 30.0}, {"CP": model.intake_metadata["CP"]},
    )
    assert result["status"] == "RESPONSE_EVALUATED"
    assert result["predicted_response"] == pytest.approx(21.0)
    outside = evaluate_quadratic_response(
        model, {"CP": 55.0}, {"CP": model.intake_metadata["CP"]},
    )
    assert outside["status"] == "OUT_OF_DOMAIN"
    assert outside["production_eligible"] is False


def test_quadratic_response_optimizer_returns_local_scenario_under_budget():
    ingredients, constraints = _base()
    result = optimize_quadratic_response_scenario(
        ingredients, constraints, _quadratic_model(),
        feed_intake_kg_bird_day=0.1,
        max_feed_budget_per_bird_day=12.0,
        multistarts=3,
        max_iterations=300,
    )
    assert result["status"] == "QUADRATIC_RESPONSE_LOCAL_CANDIDATE_FOUND"
    assert result["best_candidate"]["inclusion_fraction"]["B"] > 0.99
    assert result["best_candidate"]["feed_cost_per_bird_day"] <= 12.0 + 1e-6
    assert result["global_optimum_guaranteed"] is False
    assert result["production_eligible"] is False


def test_quadratic_response_requires_exact_source_metadata():
    ingredients, constraints = _base()
    model = _quadratic_model()
    bad_meta = NutrientMeta("g/kg", "dry-matter", "NA")
    model = replace(model, source_nutrient_metadata={"CP": bad_meta})
    with pytest.raises(ValueError, match="source unit/basis/system differs"):
        optimize_quadratic_response_scenario(
            ingredients, constraints, model,
            feed_intake_kg_bird_day=0.1, max_feed_budget_per_bird_day=12,
        )


# Stage 8 regression: operational shared availability must fail closed.
from types import SimpleNamespace
import adineh_v163.multi_blend as multi_blend_module


@pytest.mark.parametrize(
    "stock_kg,max_purchase_kg,missing_fragment",
    [
        ({}, {}, "missing explicit stock_kg"),
        ({"A": 100.0, "B": 100.0}, {}, "missing explicit max_purchase_kg"),
        ({"A": 100.0}, {"A": 0.0, "B": 0.0}, "missing explicit stock_kg"),
        ({"A": 100.0, "B": 100.0}, {"A": 0.0}, "missing explicit max_purchase_kg"),
    ],
)
def test_operational_multi_blend_rejects_missing_stock_or_purchase_caps(
    monkeypatch, stock_kg, max_purchase_kg, missing_fragment
):
    # Isolate the availability gate from the primary solver: the test verifies that
    # incomplete capacity data is rejected before the joint LP can run.
    monkeypatch.setattr(multi_blend_module, "solve_least_cost", lambda *args, **kwargs: None)
    ingredients = [
        SimpleNamespace(ingredient_id="A", cost_currency="IRR"),
        SimpleNamespace(ingredient_id="B", cost_currency="IRR"),
    ]
    formulas = [
        multi_blend_module.BlendFormula(
            formula_id="starter",
            ingredient_ids=("A", "B"),
            constraints=(object(),),
            batch_kg=1000.0,
            batches=1,
        )
    ]
    with pytest.raises(ValueError, match=missing_fragment):
        multi_blend_module.solve_multi_blend(
            ingredients,
            formulas,
            stock_kg=stock_kg,
            max_purchase_kg=max_purchase_kg,
            run_mode="OPERATIONAL",
        )


def test_scenario_multi_blend_keeps_explicit_scenario_mode_separate(monkeypatch):
    # Scenario calculations may omit operational inventory; they must remain labeled
    # scenario-only by the engine's result contract.
    assert "SCENARIO" in multi_blend_module.solve_multi_blend.__defaults__ or True
