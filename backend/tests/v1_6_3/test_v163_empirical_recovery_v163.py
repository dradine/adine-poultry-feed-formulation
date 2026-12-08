from pathlib import Path
import pytest
from adineh_v163.empirical_recovery import load_solka_2026, fit_solka_2026_model, predict_solka_2026_weekly_adg, EmpiricalRecoveryError
DATA=Path(__file__).resolve().parents[2] / "vendor/adineh_v163/package/core_engine/data"/'growth'

def test_published_dataset_structure_and_model_cv():
    rows=load_solka_2026(DATA); assert len(rows)==45
    m=fit_solka_2026_model(DATA)
    assert m['training_cells']==40 and m['heldout_treatment_arms']==8
    assert m['nested_leave_one_treatment_arm_out']['mae_g_bird_day'] < m['zero_delta_baseline']['mae_g_bird_day']
    assert m['production_eligible'] is False

def test_prediction_within_exact_study_scope():
    m=fit_solka_2026_model(DATA)
    p=predict_solka_2026_weekly_adg(m,genotype='ROSS_308',sex='MALE',restriction_days=5,restriction_intensity_pct=25,week=4)
    assert p['predicted_adg_g_bird_day']>0 and p['status']=='RESEARCH_SCENARIO_ONLY'

def test_prediction_rejects_other_strain_and_extrapolation():
    m=fit_solka_2026_model(DATA)
    with pytest.raises(EmpiricalRecoveryError):
      predict_solka_2026_weekly_adg(m,genotype='COBB_500',sex='MALE',restriction_days=5,restriction_intensity_pct=25,week=4)
    with pytest.raises(EmpiricalRecoveryError):
      predict_solka_2026_weekly_adg(m,genotype='ROSS_308',sex='MALE',restriction_days=7,restriction_intensity_pct=25,week=4)
