from datetime import date

import pytest

from adineh_v163.formulation import (
    Ingredient, NutrientConstraint, NutrientMeta, RatioConstraint,
)
from adineh_v163.multi_blend import BlendFormula, solve_multi_blend
from adineh_v163.robust_formulation import NutrientInterval, solve_interval_robust


def _ratio_inputs(*, approved=False):
    cp = NutrientMeta("g/kg", "as-fed", "NA")
    lys = NutrientMeta("g/kg", "as-fed", "SID")
    me = NutrientMeta("kcal/kg", "as-fed", "AMEn")
    ingredients = []
    for ingredient_id, price, lysine in (("A", 100.0, 18.0), ("B", 200.0, 6.0)):
        kwargs = {}
        if approved:
            kwargs = {
                "matrix_status": "APPROVED_LOT_ASSAY",
                "evidence_class": "APPROVED_SAME_LOT_ASSAY",
                "source_id": "LAB_COA",
                "source_version": "assay-v1",
                "source_locator": f"coa/{ingredient_id}.pdf",
                "variant_id": f"VAR_{ingredient_id}",
                "lot_id": f"LOT_{ingredient_id}",
            }
        else:
            kwargs = {
                "matrix_status": "MANUAL_SCENARIO",
                "evidence_class": "USER_ENTERED_SCENARIO",
                "source_id": "USER",
                "source_version": "scenario-v1",
                "source_locator": f"scenario/{ingredient_id}",
            }
        ingredients.append(Ingredient(
            ingredient_id, price,
            {"CP": 300.0, "SID_LYS": lysine, "AMEn": 3000.0},
            nutrient_metadata={"CP": cp, "SID_LYS": lys, "AMEn": me},
            cost_currency="IRR",
            **kwargs,
        ))
    constraints = [
        NutrientConstraint("CP", minimum_per_kg=0.0, maximum_per_kg=500.0,
                           unit="g/kg", basis="as-fed", system_id="NA")
    ]
    ratio = RatioConstraint(
        "SID_LYS", "AMEn", minimum_ratio=2.0, denominator_minimum=1e-6,
        maximum_ratio=4.0, ratio_scale=1000.0,
        numerator_unit="g/kg", denominator_unit="kcal/kg",
        numerator_basis="as-fed", denominator_basis="as-fed",
        numerator_system_id="SID", denominator_system_id="AMEn",
    )
    return ingredients, constraints, ratio


def test_multi_blend_enforces_scaled_ratio_maximum_and_independent_validation():
    ingredients, constraints, ratio = _ratio_inputs()
    result = solve_multi_blend(
        ingredients,
        [BlendFormula("starter", ("A", "B"), tuple(constraints), 1000.0,
                      batches=1, ratio_constraints=(ratio,))],
        run_mode="SCENARIO",
    )
    assert result["status"] == "MULTIBLEND_SCENARIO_OPTIMAL"
    fractions = result["formulas"]["starter"]["inclusion_fraction"]
    assert fractions["A"] == pytest.approx(0.5, abs=1e-7)
    assert fractions["B"] == pytest.approx(0.5, abs=1e-7)
    assert result["formulas"]["starter"]["independent_validation"]["passed"] is True
    assert result["production_eligible"] is False


def test_multi_blend_marks_missing_shared_availability_as_unbounded_scenario():
    ingredients, constraints, ratio = _ratio_inputs()
    result = solve_multi_blend(
        ingredients,
        [BlendFormula("starter", ("A", "B"), tuple(constraints), 1000.0,
                      batches=1, ratio_constraints=(ratio,))],
        run_mode="SCENARIO",
    )
    assert result["availability_mode"] == "UNBOUNDED_SCENARIO_ASSUMPTION"
    assert result["shared_ingredient_usage"]["A"]["availability_known"] is False
    assert result["shared_ingredient_usage"]["A"]["available_kg"] is None
    assert result["shared_ingredient_usage"]["A"]["used_kg"] == pytest.approx(500.0, abs=1e-7)


def test_robust_solver_enforces_scaled_upper_ratio_with_distinct_units():
    ingredients, constraints, ratio = _ratio_inputs(approved=True)
    intervals = {}
    meta = {
        "CP": ("g/kg", "as-fed", "NA"),
        "SID_LYS": ("g/kg", "as-fed", "SID"),
        "AMEn": ("kcal/kg", "as-fed", "AMEn"),
    }
    values = {"A": {"CP": 300.0, "SID_LYS": 18.0, "AMEn": 3000.0},
              "B": {"CP": 300.0, "SID_LYS": 6.0, "AMEn": 3000.0}}
    for ing in ingredients:
        for nutrient_id, value in values[ing.ingredient_id].items():
            unit, basis, system_id = meta[nutrient_id]
            intervals[(ing.ingredient_id, nutrient_id)] = NutrientInterval(
                ingredient_id=ing.ingredient_id,
                nutrient_id=nutrient_id,
                lower_per_kg=value,
                upper_per_kg=value,
                unit=unit,
                basis=basis,
                system_id=system_id,
                scope_type="LOT",
                interval_semantics="HARD_BOUNDS",
                method="AOAC",
                replicate_n=2,
                sample_date=date(2026, 12, 10),
                source_id="LAB_COA",
                source_locator=f"coa/{ing.ingredient_id}.pdf",
                status="APPROVED",
                approved_by="reviewer",
                approved_date=date(2026, 12, 11),
                variant_id=ing.variant_id,
                lot_id=ing.lot_id,
            )
    result = solve_interval_robust(
        ingredients, constraints, intervals,
        ratio_constraints=(ratio,),
        run_mode="OPERATIONAL",
        as_of_date=date(2026, 12, 16),
        max_sample_age_days=10,
    )
    assert result["status"] == "ROBUST_VALIDATED"
    ratio_result = result["robust_ratio_values"]["SID_LYS/AMEn"]
    assert ratio_result["worst_case_lower_ratio"] == pytest.approx(4.0, abs=1e-7)
    assert ratio_result["worst_case_upper_ratio"] == pytest.approx(4.0, abs=1e-7)
    assert result["production_eligible"] is False


def test_robust_solver_rejects_partial_or_invalid_ratio_metadata():
    ingredients, constraints, ratio = _ratio_inputs(approved=True)
    bad_ratio = RatioConstraint(
        "SID_LYS", "AMEn", minimum_ratio=2.0, denominator_minimum=1e-6,
        maximum_ratio=4.0, ratio_scale=0.0,
        numerator_unit="g/kg", denominator_unit="kcal/kg",
        numerator_basis="as-fed", denominator_basis="as-fed",
        numerator_system_id="SID", denominator_system_id="AMEn",
    )
    intervals = {}
    meta = {"CP": ("g/kg", "as-fed", "NA"), "SID_LYS": ("g/kg", "as-fed", "SID"),
            "AMEn": ("kcal/kg", "as-fed", "AMEn")}
    values = {"A": {"CP": 300.0, "SID_LYS": 18.0, "AMEn": 3000.0},
              "B": {"CP": 300.0, "SID_LYS": 6.0, "AMEn": 3000.0}}
    for ing in ingredients:
        for nutrient_id, value in values[ing.ingredient_id].items():
            unit, basis, system_id = meta[nutrient_id]
            intervals[(ing.ingredient_id, nutrient_id)] = NutrientInterval(
                ing.ingredient_id, nutrient_id, value, value, unit, basis, system_id,
                scope_type="LOT", interval_semantics="HARD_BOUNDS", method="AOAC",
                replicate_n=2, sample_date=date(2026, 12, 10), source_id="LAB_COA",
                source_locator=f"coa/{ing.ingredient_id}.pdf", status="APPROVED",
                approved_by="reviewer", approved_date=date(2026, 12, 11),
                variant_id=ing.variant_id, lot_id=ing.lot_id,
            )
    with pytest.raises(ValueError, match="ratio bounds"):
        solve_interval_robust(
            ingredients, constraints, intervals, ratio_constraints=(bad_ratio,),
            run_mode="OPERATIONAL", as_of_date=date(2026, 12, 16),
            max_sample_age_days=10,
        )


from adineh_v163.stock_projection import project_raw_material_stock


def _operational_stock_record(*, snapshot_verified=True, lot_total=300.0):
    return {
        "tenant_id": "TENANT_1",
        "site_id": "SITE_1",
        "variant_id": "VAR_A",
        "snapshot_verified": snapshot_verified,
        "snapshot_hash": "a" * 64,
        "snapshot_version": 1,
        "availability_status": "IN_STOCK",
        "checked_date": "2026-12-16",
        "stock_kg": 300.0,
        "lead_time_days": 0,
        "safety_stock_days": 0,
        "minimum_order_kg": 0,
        "pack_size_kg": 0,
        "supplier_max_purchase_kg": 1000,
        "inbound_deliveries": [],
        "lot_balances": [
            {"lot_id": "LOT_B", "variant_id": "VAR_A", "status": "verified",
             "quantity_kg": 100.0, "expires_on": "2027-01-15", "received_on": "2026-11-01"},
            {"lot_id": "LOT_A", "variant_id": "VAR_A", "status": "verified",
             "quantity_kg": lot_total - 100.0, "expires_on": "2026-12-30", "received_on": "2026-12-01"},
        ],
    }


def test_operational_stock_projection_blocks_unverified_snapshot():
    result = project_raw_material_stock(
        {"starter": {"A": 1.0}}, {"starter": 100.0},
        {"A": _operational_stock_record(snapshot_verified=False)},
        horizon_days=3, expected_tenant_id="TENANT_1", expected_site_id="SITE_1",
        expected_variant_ids={"A": "VAR_A"}, as_of_date=date(2026, 12, 16),
        run_mode="OPERATIONAL",
    )
    assert result["status"] == "STOCK_PROJECTION_BLOCKED"
    assert result["ingredients"]["A"]["status"] == "UNVERIFIED_STOCK_SNAPSHOT"
    assert result["ingredients"]["A"]["purchase_recommendation_kg"] is None


def test_operational_stock_projection_requires_lot_balances_to_reconcile_and_orders_fefo():
    result = project_raw_material_stock(
        {"starter": {"A": 1.0}}, {"starter": 100.0},
        {"A": _operational_stock_record()},
        horizon_days=3, expected_tenant_id="TENANT_1", expected_site_id="SITE_1",
        expected_variant_ids={"A": "VAR_A"}, as_of_date=date(2026, 12, 16),
        run_mode="OPERATIONAL",
    )
    assert result["status"] == "STOCK_PROJECTION_COMPLETE"
    assert [row["lot_id"] for row in result["ingredients"]["A"]["fefo_lot_order"]] == ["LOT_A", "LOT_B"]
    assert result["production_eligible"] is False


def test_operational_stock_projection_blocks_lot_total_mismatch():
    result = project_raw_material_stock(
        {"starter": {"A": 1.0}}, {"starter": 100.0},
        {"A": _operational_stock_record(lot_total=250.0)},
        horizon_days=3, expected_tenant_id="TENANT_1", expected_site_id="SITE_1",
        expected_variant_ids={"A": "VAR_A"}, as_of_date=date(2026, 12, 16),
        run_mode="OPERATIONAL",
    )
    assert result["status"] == "STOCK_PROJECTION_BLOCKED"
    assert result["ingredients"]["A"]["status"] == "FEFO_LOT_SNAPSHOT_INVALID"


def test_operational_stock_projection_treats_verified_zero_stock_as_reorderable():
    record = {
        "tenant_id": "TENANT_1",
        "site_id": "SITE_1",
        "variant_id": "VAR_A",
        "snapshot_verified": True,
        "snapshot_hash": "b" * 64,
        "snapshot_version": 1,
        "availability_status": "OUT_OF_STOCK",
        "checked_date": "2026-12-16",
        "stock_kg": 0.0,
        "lead_time_days": 2,
        "safety_stock_days": 1,
        "minimum_order_kg": 0.0,
        "pack_size_kg": 0.0,
        "supplier_max_purchase_kg": 1000.0,
        "inbound_deliveries": [],
        "lot_balances": [],
    }
    result = project_raw_material_stock(
        {"starter": {"A": 1.0}}, {"starter": 100.0}, {"A": record},
        horizon_days=3, target_cover_days=7,
        expected_tenant_id="TENANT_1", expected_site_id="SITE_1",
        expected_variant_ids={"A": "VAR_A"}, as_of_date=date(2026, 12, 16),
        run_mode="OPERATIONAL",
    )
    row = result["ingredients"]["A"]
    assert result["status"] == "STOCK_PROJECTION_COMPLETE"
    assert row["availability_status"] == "OUT_OF_STOCK"
    assert row["projected_stockout_day"] == 1
    assert row["purchase_recommendation_kg"] == pytest.approx(1000.0)
