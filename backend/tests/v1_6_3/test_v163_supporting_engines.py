from datetime import date
import pytest

from adineh_v163.ration_analysis import *
from adineh_v163.formulation import NutrientMeta
from adineh_v163.economics import *
from adineh_v163.robustness import *
from adineh_v163.procurement import *
from adineh_v163.manufacturing import *
from adineh_v163.decision_policy import *
from adineh_v163.feed_intake import *
from adineh_v163.units import *


def meta(unit="g/kg", basis="as-fed", system="NA"):
    return NutrientMeta(unit, basis, system)


def test_ration_analysis_supply_and_deficit():
    matrix = {"A": {"CP": 100, "ME": 3000}, "B": {"CP": 300, "ME": 2500}}
    md = {
        "A": {"CP": meta(), "ME": meta("kcal/kg", "as-fed", "ME_WPSA")},
        "B": {"CP": meta(), "ME": meta("kcal/kg", "as-fed", "ME_WPSA")},
    }
    x = analyze_ration(
        {"A": .5, "B": .5}, matrix,
        {"CP": Target(250, None), "ME": Target(2600, None, "kcal/kg", "as-fed", "ME_WPSA")},
        matrix_metadata=md,
    )
    assert x["nutrient_supply"]["CP"]["supply"] == 200 and x["status"] == "NUTRIENT_WARNING"


def test_ration_analysis_pass():
    matrix = {"A": {"CP": 300}}
    md = {"A": {"CP": meta()}}
    x = analyze_ration({"A": 1}, matrix, {"CP": Target(250, 350)}, matrix_metadata=md)
    assert x["status"] == "PASS"


def test_ration_analysis_mass_error():
    with pytest.raises(ValueError):
        analyze_ration({"A": .5}, {"A": {"CP": 300}}, {}, matrix_metadata={"A": {"CP": meta()}})


def test_ration_analysis_missing_nutrient():
    with pytest.raises(ValueError):
        analyze_ration(
            {"A": 1}, {"A": {"CP": 300}}, {"ME": Target(2000, None)},
            matrix_metadata={"A": {"CP": meta()}},
        )


def test_ration_analysis_requires_unit_basis_system_match():
    with pytest.raises(ValueError, match="metadata mismatch"):
        analyze_ration(
            {"A": 1}, {"A": {"CP": 300}}, {"CP": Target(250, None, "g/kg", "dry-matter", "NA")},
            matrix_metadata={"A": {"CP": meta()}},
        )


def test_ration_cost():
    matrix = {"A": {"CP": 1}, "B": {"CP": 2}}
    md = {"A": {"CP": meta()}, "B": {"CP": meta()}}
    x = analyze_ration(
        {"A": .5, "B": .5}, matrix, {"CP": Target(0, None)},
        {"A": 1, "B": 3}, matrix_metadata=md,
    )
    assert x["ingredient_cost_per_kg_feed"] == 2


def test_economics_feed_cost_only():
    x = evaluate_economics(.5, 4, 2)
    assert x["feed_cost_per_bird"] == 2 and x["feed_cost_per_kg_live_gain"] == 1


def test_economics_sale_margin():
    p = Price(100, "IRR", "currency/kg liveweight", date(2026, 12, 1), "market snapshot")
    x = evaluate_economics(.5, 4, 2, p, sale_live_weight_kg=2.2, chick_cost_per_bird=10, currency="IRR")
    assert x["revenue_per_bird"] == pytest.approx(220)
    assert x["gross_margin_after_listed_variable_costs"] == pytest.approx(208)


def test_economics_requires_sale_weight():
    p = Price(100, "IRR", "currency/kg liveweight", date(2026, 12, 1), "market")
    with pytest.raises(ValueError):
        evaluate_economics(.5, 4, 2, p, currency="IRR")


def test_economics_currency_mismatch():
    p = Price(100, "USD", "currency/kg liveweight", date(2026, 12, 1), "market")
    with pytest.raises(ValueError):
        evaluate_economics(.5, 4, 2, p, sale_live_weight_kg=2, currency="IRR")


def test_robustness_scenarios_all_pass():
    sc = {
        "nominal": {"nutrients_per_kg": {"A": {"CP": 300}}, "cost_per_kg": {"A": 1}},
        "stress": {"nutrients_per_kg": {"A": {"CP": 270}}, "cost_per_kg": {"A": 1.2}},
    }
    x = scenario_robustness({"A": 1}, sc, {"CP": (250, None)})
    assert x["all_scenarios_meet_targets"]


def test_robustness_detects_worst_case_deficit():
    sc = {"stress": {"nutrients_per_kg": {"A": {"CP": 200}}}}
    x = scenario_robustness({"A": 1}, sc, {"CP": (250, None)})
    assert not x["all_scenarios_meet_targets"]


def test_robustness_does_not_claim_probability():
    sc = {"a": {"nutrients_per_kg": {"A": {"CP": 1}}}}
    x = scenario_robustness({"A": 1}, sc, {"CP": (0, None)})
    assert x["probability_statement"] is None


def test_procurement_shortage():
    x = plan_procurement(
        {"starter": {"A": .5, "B": .5}}, {"starter": 100}, {"starter": 2}, {"A": 50, "B": 100}
    )
    assert x["ingredients"]["A"]["shortage_kg"] == 50 and x["status"] == "PURCHASES_REQUIRED"


def test_procurement_stock_sufficient():
    x = plan_procurement({"starter": {"A": 1}}, {"starter": 100}, {"starter": 1}, {"A": 100})
    assert x["status"] == "STOCK_SUFFICIENT"


def test_procurement_invalid_mass_balance():
    with pytest.raises(ValueError):
        plan_procurement({"starter": {"A": .9}}, {"starter": 100}, {"starter": 1}, {"A": 100})


def test_procurement_requires_exact_plan_keys():
    with pytest.raises(ValueError):
        plan_procurement({"starter": {"A": 1}}, {"starter": 100, "grower": 100}, {"starter": 1}, {"A": 100})


def test_manufacturing_pass():
    x = check_manufacturing({"A": .5, "B": .5}, 100, .1, 10, 200, {"A": 1}, 2, 5)
    assert x["status"] == "PASS_MASS_ONLY"
    assert x["validation_scope"] == "MASS_ONLY"
    assert x["production_eligible"] is False


def test_manufacturing_microdose_block():
    x = check_manufacturing({"A": .001, "B": .999}, 100, .1, 10, 200, {"A": 1}, 2, 5)
    assert x["status"] == "BLOCKED"


def test_manufacturing_mixer_cv_missing_blocks():
    x = check_manufacturing({"A": 1}, 100, .1, 10, 200, {}, None, 5)
    assert x["status"] == "BLOCKED"


def test_production_decision_all_gates_go():
    gates = {g: True for g in PRODUCTION_RELEASE_GATES}
    assert production_release_decision(gates)["decision"] == "GO"


def test_production_decision_missing_gate_no_go():
    assert production_release_decision({"iran_raw_material_lab_validation": True})["decision"] == "NO_GO"


def test_production_decision_false_gate_no_go():
    gates = {g: True for g in PRODUCTION_RELEASE_GATES}
    gates["feed_mill_mixer_validation"] = False
    assert release_decision(gates)["decision"] == "NO_GO"


def test_developer_handoff_independent_of_external_validation():
    gates = {g: True for g in DEVELOPER_HANDOFF_GATES}
    x = developer_handoff_decision(gates)
    assert x["decision"] == "GO"
    assert x["decision_type"] == "DEVELOPER_HANDOFF"


def test_feed_intake_from_energy():
    x = estimate_feed_intake_from_energy(300, 3000, "AMEn")
    assert x["predicted_feed_intake_g_day"] == pytest.approx(100)


def test_feed_intake_observed_preferred_and_reported():
    x = estimate_feed_intake_from_energy(300, 3000, "AMEn", observed_feed_intake_g_day=110)
    assert x["status"] == "OBSERVED_AND_PREDICTED" and x["difference_g_day"] == pytest.approx(10)


def test_feed_intake_system_not_ambiguous():
    with pytest.raises(ValueError):
        estimate_feed_intake_from_energy(300, 12, "NE")


def test_requirement_to_percent():
    assert daily_requirement_to_diet_percent(100, 50) == pytest.approx(.2)


def test_requirement_to_percent_fi_zero_block():
    with pytest.raises(ValueError):
        daily_requirement_to_diet_percent(100, 0)


def test_negative_percent_to_gkg_blocks():
    with pytest.raises(ValueError):
        percent_to_g_per_kg(-1)


def test_negative_gkg_to_percent_blocks():
    with pytest.raises(ValueError):
        g_per_kg_to_percent(-1)


def test_negative_mgkg_to_gkg_blocks():
    with pytest.raises(ValueError):
        mg_per_kg_to_g_per_kg(-1)


def test_negative_energy_conversion_blocks():
    with pytest.raises(ValueError):
        kcal_per_kg_to_mj_per_kg(-1)


def test_positive_unit_conversions():
    assert g_per_kg_to_percent(100) == 10
    assert mg_per_kg_to_g_per_kg(1000) == 1


def test_packaged_gate_status_matches_two_release_decisions():
    import csv
    from pathlib import Path
    p = Path(__file__).parents[2] / "vendor/adineh_v163/package/core_engine/data" / "handoff_gate_status.csv"
    with p.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    internal = {r["gate_name"]: r["status"] == "PASS" for r in rows if r["decision_type"] == "developer_handoff"}
    external = {r["gate_name"]: r["status"] == "PASS" for r in rows if r["decision_type"] == "production_release"}
    assert developer_handoff_decision(internal)["decision"] == "GO"
    assert production_release_decision(external)["decision"] == "NO_GO"
