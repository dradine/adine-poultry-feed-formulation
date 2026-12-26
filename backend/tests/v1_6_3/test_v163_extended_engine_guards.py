from datetime import date
import csv
import shutil
import pytest

from adineh_v163.safe_form import SafetyRule, SafetyObservation, evaluate_safe_form
from adineh_v163.manufacturing import check_manufacturing
from adineh_v163.performance import ArianPerformanceReference, PerformanceReferenceError
from adineh_v163.procurement import plan_procurement
from adineh_v163.robustness import scenario_robustness
from adineh_v163.ration_analysis import analyze_ration, Target
from adineh_v163.formulation import NutrientMeta
from adineh_v163.validator import validate_formula, validate_rounded_batch
from adineh_v163.breeder_specs import BreederSpecResolver, BreederSpecError


def rule(analyte="A", max_value=10, unit="mg/kg", **kwargs):
    return SafetyRule(
        kwargs.get("rule_id", "R1"), analyte, max_value, unit, kwargs.get("jurisdiction", "IR"),
        kwargs.get("legal_source_id", "LAW"), kwargs.get("legal_source_version", "v1"),
        kwargs.get("effective_date", "2026-01-01"), True, kwargs.get("approved", True),
        kwargs.get("min_value"), kwargs.get("effective_until"),
    )


def obs(analyte="A", value=5, unit="mg/kg", sample="S1"):
    return SafetyObservation(analyte, value, unit, sample)


def test_safe_form_jurisdiction_missing():
    x = evaluate_safe_form([], [], ["A"], jurisdiction="")
    assert x.status == "NOT_CONFIGURED"


def test_safe_form_invalid_as_of_date():
    x = evaluate_safe_form([], [], ["A"], as_of_date="2026-01-01")
    assert x.status == "NOT_CONFIGURED"


def test_safe_form_missing_observation_fields_and_negative_values():
    x = evaluate_safe_form(
        [SafetyObservation("", 1, "", ""), obs(value=-1)],
        [rule()], ["A"], as_of_date=date(2026, 12, 5),
    )
    assert x.status == "BLOCKED_OBSERVATIONS_MISSING"
    assert len(x.violations) >= 2
    assert x.missing_observations == ("A",)


def test_safe_form_duplicate_observation_blocks():
    x = evaluate_safe_form(
        [obs(), obs(sample="S2")], [rule()], ["A"], as_of_date=date(2026, 12, 5)
    )
    assert x.status == "FAIL"
    assert any("duplicate" in e for e in x.violations)


def test_safe_form_unapproved_rule_does_not_count():
    x = evaluate_safe_form([obs()], [rule(approved=False)], ["A"], as_of_date=date(2026, 12, 5))
    assert x.status == "BLOCKED_RULES_MISSING"


def test_safe_form_rule_provenance_missing():
    x = evaluate_safe_form(
        [obs()], [rule(legal_source_id="")], ["A"], as_of_date=date(2026, 12, 5)
    )
    assert x.status == "BLOCKED_RULES_MISSING"
    assert x.warnings


def test_safe_form_invalid_rule_date_excluded():
    x = evaluate_safe_form(
        [obs()], [rule(effective_date="not-a-date")], ["A"], as_of_date=date(2026, 12, 5)
    )
    assert x.status == "BLOCKED_RULES_MISSING"


def test_safe_form_future_and_expired_rules_excluded():
    future = rule(effective_date="2027-01-01")
    expired = rule(rule_id="R2", effective_until="2026-01-01")
    x = evaluate_safe_form([obs()], [future, expired], ["A"], as_of_date=date(2026, 12, 5))
    assert x.status == "BLOCKED_RULES_MISSING"


def test_safe_form_invalid_rule_limits_excluded():
    bad_max = rule(max_value=-1)
    bad_min = rule(rule_id="R2", min_value=12, max_value=10)
    x = evaluate_safe_form([obs()], [bad_max, bad_min], ["A"], as_of_date=date(2026, 12, 5))
    assert x.status == "BLOCKED_RULES_MISSING"
    assert len(x.warnings) == 2


def test_safe_form_duplicate_current_rules_are_ambiguous():
    x = evaluate_safe_form([obs()], [rule(), rule(rule_id="R2")], ["A"], as_of_date=date(2026, 12, 5))
    assert x.status == "BLOCKED_RULES_AMBIGUOUS"


def test_safe_form_unit_mismatch_and_minimum_violation():
    x = evaluate_safe_form(
        [obs(value=1, unit="g/kg")], [rule(min_value=2)], ["A"], as_of_date=date(2026, 12, 5)
    )
    assert x.status == "FAIL"
    assert any("unit mismatch" in e for e in x.violations)


def test_safe_form_minimum_violation():
    x = evaluate_safe_form(
        [obs(value=1)], [rule(min_value=2)], ["A"], as_of_date=date(2026, 12, 5)
    )
    assert x.status == "FAIL"
    assert any("below" in e for e in x.violations)


def test_manufacturing_invalid_batch_parameters():
    x = check_manufacturing({"A": 1}, -1, .1, 10, 200, {}, 2, 5)
    assert x["status"] == "BLOCKED"


def test_manufacturing_negative_mass_tolerance_blocks():
    x = check_manufacturing({"A": 1}, 100, .1, 10, 200, {}, 2, 5, -0.1)
    assert x["status"] == "BLOCKED"


def test_manufacturing_batch_outside_plant_limits():
    x = check_manufacturing({"A": 1}, 500, .1, 10, 200, {}, 2, 5)
    assert any("outside plant limits" in e for e in x["errors"])


def test_manufacturing_invalid_formula_mass_blocks():
    x = check_manufacturing({"A": .8}, 100, .1, 10, 200, {}, 2, 5)
    assert x["status"] == "BLOCKED"
    assert x["rounded_batch"] is None


def test_manufacturing_invalid_microdose_minimum():
    x = check_manufacturing({"A": 1}, 100, .1, 10, 200, {"A": -1}, 2, 5)
    assert any("micro-dose minimum" in e for e in x["errors"])


def test_manufacturing_mixer_cv_invalid_and_excess():
    invalid = check_manufacturing({"A": 1}, 100, .1, 10, 200, {}, -1, 5)
    assert any("mixer CV values" in e for e in invalid["errors"])
    excess = check_manufacturing({"A": 1}, 100, .1, 10, 200, {}, 8, 5)
    assert any("exceeds validated limit" in e for e in excess["errors"])


def test_arian_performance_invalid_age_and_interval():
    ref = ArianPerformanceReference(__import__("pathlib").Path(__file__).parents[2] / "vendor/adineh_v163/package/core_engine/data")
    with pytest.raises(PerformanceReferenceError):
        ref.at_exact_age(True)
    with pytest.raises(PerformanceReferenceError):
        ref.interval(14, 14)
    with pytest.raises(PerformanceReferenceError):
        ref.interval(13, 20)
    assert len(ref.all_weekly_points()) == 6


def test_arian_performance_corrupt_source_blocks(tmp_path):
    source = __import__("pathlib").Path(__file__).parents[2] / "vendor/adineh_v163/package/core_engine/data"
    shutil.copy(source / "arian_performance_reference_1399.csv", tmp_path / "arian_performance_reference_1399.csv")
    shutil.copy(source / "arian_performance_weekly_derived_1399.csv", tmp_path / "arian_performance_weekly_derived_1399.csv")
    with (tmp_path / "arian_performance_reference_1399.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    with (tmp_path / "arian_performance_reference_1399.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows[:-1])
    with pytest.raises(PerformanceReferenceError):
        ArianPerformanceReference(tmp_path)


def test_procurement_empty_and_invalid_inputs():
    with pytest.raises(ValueError):
        plan_procurement({}, {}, {}, {})
    with pytest.raises(ValueError):
        plan_procurement({"": {"A": 1}}, {"": 100}, {"": 1}, {"A": 100})
    with pytest.raises(ValueError):
        plan_procurement({"F": {"A": -1}}, {"F": 100}, {"F": 1}, {"A": 100})


def test_procurement_invalid_batch_and_count():
    with pytest.raises(ValueError):
        plan_procurement({"F": {"A": 1}}, {"F": 0}, {"F": 1}, {"A": 100})
    with pytest.raises(ValueError):
        plan_procurement({"F": {"A": 1}}, {"F": 100}, {"F": True}, {"A": 100})


def test_procurement_invalid_stock_and_minimum_purchase():
    with pytest.raises(ValueError):
        plan_procurement({"F": {"A": 1}}, {"F": 100}, {"F": 1}, {"A": -1})
    with pytest.raises(ValueError):
        plan_procurement({"F": {"A": 1}}, {"F": 100}, {"F": 1}, {"A": 0}, {"A": -1})


def test_robustness_invalid_formula_and_target_guards():
    with pytest.raises(ValueError):
        scenario_robustness({}, {}, {})
    with pytest.raises(ValueError):
        scenario_robustness({"A": .8}, {"S": {"nutrients_per_kg": {"A": {"CP": 1}}}}, {"CP": (0, None)})
    with pytest.raises(ValueError):
        scenario_robustness({"A": 1}, {"S": {"nutrients_per_kg": {"A": {"CP": 1}}}}, {"CP": (None, None)})


def test_robustness_missing_scenario_data_and_bad_costs():
    with pytest.raises(ValueError):
        scenario_robustness({"A": 1}, {"S": {}}, {"CP": (0, None)})
    with pytest.raises(ValueError):
        scenario_robustness({"A": 1}, {"S": {"nutrients_per_kg": {"A": {} }}}, {"CP": (0, None)})
    with pytest.raises(ValueError):
        scenario_robustness(
            {"A": 1}, {"S": {"nutrients_per_kg": {"A": {"CP": 1}}, "cost_per_kg": {"B": 1}}},
            {"CP": (0, None)},
        )


def test_ration_analysis_invalid_tolerance_inclusions_and_empty_targets():
    with pytest.raises(ValueError):
        analyze_ration({"A": 1}, {"A": {"CP": 1}}, {"CP": Target(0)}, tolerance=-1,
                       matrix_metadata={"A": {"CP": NutrientMeta("g/kg", "as-fed", "NA")}})
    with pytest.raises(ValueError):
        analyze_ration({"A": -1}, {"A": {"CP": 1}}, {"CP": Target(0)},
                       matrix_metadata={"A": {"CP": NutrientMeta("g/kg", "as-fed", "NA")}})
    with pytest.raises(ValueError):
        analyze_ration({"A": 1}, {"A": {"CP": 1}}, {},
                       matrix_metadata={"A": {"CP": NutrientMeta("g/kg", "as-fed", "NA")}})


def test_ration_analysis_target_and_matrix_guards():
    md = {"A": {"CP": NutrientMeta("g/kg", "as-fed", "NA")}}
    with pytest.raises(ValueError):
        analyze_ration({"A": 1}, {"A": {"CP": 1}}, {"CP": object()}, matrix_metadata=md)
    with pytest.raises(ValueError):
        analyze_ration({"A": 1}, {"A": {"CP": 1}}, {"CP": Target(None, None)}, matrix_metadata=md)
    with pytest.raises(ValueError):
        analyze_ration({"A": 1}, {"A": {"CP": 1}}, {"CP": Target(2, 1)}, matrix_metadata=md)
    with pytest.raises(ValueError):
        analyze_ration({"A": 1}, {"A": {"CP": 1}}, {"CP": Target(0, None, "", "as-fed", "NA")}, matrix_metadata=md)


def test_ration_analysis_invalid_metadata_and_value_and_price():
    with pytest.raises(ValueError):
        analyze_ration({"A": 1}, {"A": {"CP": 1}}, {"CP": Target(0)}, matrix_metadata={"A": {}})
    with pytest.raises(ValueError):
        analyze_ration({"A": 1}, {"A": {"CP": -1}}, {"CP": Target(0)},
                       matrix_metadata={"A": {"CP": NutrientMeta("g/kg", "as-fed", "NA")}})
    with pytest.raises(ValueError):
        analyze_ration({"A": 1}, {"A": {"CP": 1}}, {"CP": Target(0)},
                       prices_per_kg={"A": -1},
                       matrix_metadata={"A": {"CP": NutrientMeta("g/kg", "as-fed", "NA")}})


def test_validator_empty_formula_and_bad_tolerance():
    x = validate_formula({}, {}, {})
    assert not x.passed
    x = validate_formula({"A": 1}, {"A": {"CP": 1}}, {"CP": (0, None)}, tol=-1, require_metadata=False)
    assert not x.passed


def test_validator_bad_bounds_and_key_mismatch():
    x = validate_formula({"A": 1}, {"B": {"CP": 1}}, {"CP": (0, None)}, require_metadata=False,
                          inclusion_bounds={"Z": (0, 1)})
    assert not x.passed


def test_validator_bad_constraint_shapes_and_bounds():
    x = validate_formula({"A": 1}, {"A": {"CP": 1}}, {"CP": (None, None), "ME": (1,)}, require_metadata=False)
    assert not x.passed


def test_validator_metadata_missing_and_mismatch():
    x = validate_formula({"A": 1}, {"A": {"CP": 1}}, {"CP": (0, None)})
    assert not x.passed
    x = validate_formula(
        {"A": 1}, {"A": {"CP": 1}}, {"CP": (0, None)},
        nutrient_metadata={"A": {"CP": NutrientMeta("g/kg", "DM", "NA")}},
        constraint_metadata={"CP": NutrientMeta("g/kg", "as-fed", "NA")},
    )
    assert not x.passed


def test_validator_invalid_ratio_shapes_and_metadata():
    x = validate_formula(
        {"A": 1}, {"A": {"LYS": 1, "MET": 1}}, {},
        ratio_constraints=(("MET", "LYS", -1, 1),), require_metadata=False,
    )
    assert not x.passed
    x = validate_formula(
        {"A": 1}, {"A": {"LYS": 1, "MET": 1}}, {},
        ratio_constraints=(("MET", "LYS", .5, 1),),
        nutrient_metadata={"A": {"LYS": NutrientMeta("g/kg", "as-fed", "SID"),
                                 "MET": NutrientMeta("%", "as-fed", "SID")}},
    )
    assert not x.passed


def test_rounded_batch_rejects_empty_and_invalid_increment():
    with pytest.raises(ValueError):
        validate_rounded_batch({}, 100, .1)
    with pytest.raises(ValueError):
        validate_rounded_batch({"A": 1}, 100, 0)
    with pytest.raises(ValueError):
        validate_rounded_batch({"A": -1}, 100, .1)


def test_rounded_batch_largest_remainder_allocates_scale_units():
    x = validate_rounded_batch({"A": .333, "B": .333, "C": .334}, 1, .1, .1)
    assert sum(x["amounts_kg"].values()) == pytest.approx(1.0)
    assert x["rounding_method"].startswith("largest_remainder")


def test_breeder_spec_missing_schema_and_blank_row(tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text("a,b\n1,2\n", encoding="utf-8")
    with pytest.raises(BreederSpecError, match="missing columns"):
        BreederSpecResolver(bad)
