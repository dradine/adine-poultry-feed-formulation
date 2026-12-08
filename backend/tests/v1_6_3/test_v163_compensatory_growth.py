import pytest
from adineh_v163.compensatory_growth import evaluate_compensatory_growth, CompensatoryGrowthError

def test_compensatory_required_adg_and_scenarios():
    x=evaluate_compensatory_growth(current_weight_kg=1.2, reference_weight_kg=1.5,
        days_to_market=20, expected_adg_g_day=70, refeeding_adg_scenarios_g_day=[70,85,90],
        restriction_type="QUANTITATIVE", restriction_days=7, restriction_severity_pct=25,
        genotype="ROSS_308", evidence_id="USER_STUDY_01")
    assert x["weight_gap_g"]==pytest.approx(300)
    assert x["required_adg_to_catch_up_g_day"]==pytest.approx(85)
    assert x["refeeding_scenarios"][1]["meets_reference_weight"] is True
    assert x["production_eligible"] is False

def test_compensatory_no_gap():
    x=evaluate_compensatory_growth(current_weight_kg=1.6,reference_weight_kg=1.5,
        days_to_market=10,expected_adg_g_day=60)
    assert x["weight_gap_g"]==0

def test_compensatory_rejects_bad_inputs():
    with pytest.raises(CompensatoryGrowthError):
        evaluate_compensatory_growth(current_weight_kg=0,reference_weight_kg=1.5,
            days_to_market=10,expected_adg_g_day=60)
