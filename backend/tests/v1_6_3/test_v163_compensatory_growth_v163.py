import math, pytest
from adineh_v163.compensatory_growth import evaluate_mechanistic_compensation, evaluate_compensation_from_growth_profile, calibrate_mechanistic_parameters, CompensatoryGrowthError

def test_original_gap_activation_and_cap_equation():
    r=evaluate_mechanistic_compensation(bp_potential_kg=0.50,bp_actual_kg=0.40,refeed_days=5,
      tau_on_days=5,cmax_per_day=0.02,bpd_base_g_day=20,bpd_cap_g_day=30,
      aa_limit_g_day=40,energy_limit_g_day=38,physiology_cap_g_day=36)
    assert r['protein_gap_kg']==pytest.approx(.10)
    assert r['refeed_activation']==pytest.approx(1-math.exp(-1))
    assert r['raw_extra_bpd_g_day']==pytest.approx(2*(1-math.exp(-1)))
    assert r['actual_bpd_g_day']==pytest.approx(20+2*(1-math.exp(-1)))
    assert r['production_eligible'] is False

def test_no_gap_no_extra_protein_deposition():
    r=evaluate_mechanistic_compensation(bp_potential_kg=.4,bp_actual_kg=.5,refeed_days=5,tau_on_days=5,
      cmax_per_day=.02,bpd_base_g_day=20,bpd_cap_g_day=30,aa_limit_g_day=40,energy_limit_g_day=38,physiology_cap_g_day=36)
    assert r['protein_gap_kg']==0 and r['extra_bpd_before_biological_limits_g_day']==0

def test_caps_cannot_force_bpd_below_base_without_block():
    r=evaluate_mechanistic_compensation(bp_potential_kg=.5,bp_actual_kg=.4,refeed_days=5,tau_on_days=5,
      cmax_per_day=.02,bpd_base_g_day=20,bpd_cap_g_day=19,aa_limit_g_day=18,energy_limit_g_day=38,physiology_cap_g_day=36)
    assert r['status']=='BLOCKED_BASE_EXCEEDS_BIOLOGICAL_CAP'

def test_mechanistic_rejects_bad_units_values():
    with pytest.raises(CompensatoryGrowthError):
        evaluate_mechanistic_compensation(bp_potential_kg=.5,bp_actual_kg=.4,refeed_days=-1,tau_on_days=5,
          cmax_per_day=.02,bpd_base_g_day=20,bpd_cap_g_day=30,aa_limit_g_day=40,energy_limit_g_day=38,physiology_cap_g_day=36)

def _rows(flock_prefix, cmax=.02, tau=5):
    out=[]
    for f in range(2):
      for gap in (.05,.10,.15,.20):
       for days in (0,3,7):
        row={'farm_id':f'{flock_prefix}farm{f}','flock_id':f'{flock_prefix}{f}','strain_product_id':'ROSS_308','sex_basis':'MALE','protocol_id':'TEST_PROTOCOL_01','age_day':14+days,'bp_potential_model_id':'GOMPERTZ_TEST_V1','bp_potential_source_id':'SYNTH_TEST','bpd_base_model_id':'BPD_BASE_TEST_V1','aa_limit_model_id':'AA_LIMIT_TEST_V1','energy_limit_model_id':'ENERGY_LIMIT_TEST_V1','physiology_cap_model_id':'PHYS_CAP_TEST_V1','body_protein_method':'LAB_METHOD_TEST','bp_potential_kg':.5,'bp_actual_kg':.5-gap,
             'refeed_days':days,'bpd_base_g_day':20,'bpd_cap_g_day':35,'aa_limit_g_day':40,
             'energy_limit_g_day':39,'physiology_cap_g_day':38}
        activation=1-math.exp(-days/tau); extra=min(cmax*gap*1000*activation,15)
        row['observed_bpd_g_day']=min(20+extra,40,39,38); out.append(row)
    return out

def test_calibration_requires_separate_flock_holdout_and_recovers_parameters():
    train=_rows('train'); val=_rows('holdout')
    r=calibrate_mechanistic_parameters(train,val,parameter_bounds={'cmax_per_day':(0.001,0.1),'tau_on_days':(1.0,20.0)})
    assert r['parameters']['cmax_per_day']==pytest.approx(.02,rel=.05)
    assert r['parameters']['tau_on_days']==pytest.approx(5,rel=.05)
    assert r['production_eligible'] is False

def test_calibration_rejects_flock_leakage():
    rows=_rows('same')
    with pytest.raises(CompensatoryGrowthError,match='farm leakage'):
        calibrate_mechanistic_parameters(rows[::2],rows[1::2],parameter_bounds={'cmax_per_day':(0.001,0.1),'tau_on_days':(1.0,20.0)})


def test_calibration_rejects_same_farm_holdout():
    train=_rows('samefarm_train'); holdout=_rows('samefarm_holdout')
    for r in holdout: r['farm_id']=train[0]['farm_id']
    with pytest.raises(CompensatoryGrowthError,match='farm leakage'):
        calibrate_mechanistic_parameters(train,holdout,parameter_bounds={'cmax_per_day':(0.001,0.1),'tau_on_days':(1.0,20.0)})


def test_calibration_rejects_strain_sex_or_protocol_mismatch():
    train=_rows('train'); val=_rows('holdout')
    val[0]['strain_product_id']='COBB_500'
    with pytest.raises(CompensatoryGrowthError,match='scope mismatch'):
        calibrate_mechanistic_parameters(train,val,parameter_bounds={'cmax_per_day':(0.001,0.1),'tau_on_days':(1.0,20.0)})


def test_c03_gompertz_body_protein_is_connected_to_c05_compensation():
    r=evaluate_compensation_from_growth_profile(strain_product_id='ROSS_308',sex='MALE',age_day=14,bp_actual_kg=.04,
      refeed_days=5,tau_on_days=5,cmax_per_day=.02,bpd_cap_g_day=30,aa_limit_g_day=30,energy_limit_g_day=29,physiology_cap_g_day=28)
    assert r['growth_potential']['source_id']=='SAKOMURA_2026'
    assert r['growth_potential']['bp_potential_kg']>0
    assert r['growth_potential']['bpd_base_g_day']>0
    assert r['production_eligible'] is False

def test_c03_c05_connection_has_no_strain_proxy_fallback():
    with pytest.raises(CompensatoryGrowthError,match='no unique'):
      evaluate_compensation_from_growth_profile(strain_product_id='ARIAN_BROILER',sex='MALE',age_day=14,bp_actual_kg=.04,
        refeed_days=5,tau_on_days=5,cmax_per_day=.02,bpd_cap_g_day=30,aa_limit_g_day=30,energy_limit_g_day=29,physiology_cap_g_day=28)


def test_source_strings_alone_do_not_mark_mechanistic_parameters_calibrated():
    r=evaluate_mechanistic_compensation(bp_potential_kg=.5,bp_actual_kg=.4,refeed_days=5,tau_on_days=5,cmax_per_day=.02,
      bpd_base_g_day=20,bpd_cap_g_day=30,aa_limit_g_day=40,energy_limit_g_day=38,physiology_cap_g_day=36,
      parameter_source_id='some-source',parameter_version='1',calibration_id='fake-id')
    assert r['status']=='SCENARIO_ONLY_UNCALIBRATED'
    assert r['parameter_provenance']['calibration_record_valid'] is False


def test_mechanistic_calibration_record_alone_does_not_skip_scope_check():
    rec={'status':'FITTED_RESEARCH_ONLY_REQUIRES_EXPERT_REVIEW','parameters':{'cmax_per_day':.02,'tau_on_days':5},
         'scope':{'strain_product_id':'ROSS_308','sex_basis':'MALE','protocol_id':'TEST'}}
    r=evaluate_mechanistic_compensation(bp_potential_kg=.5,bp_actual_kg=.4,refeed_days=5,tau_on_days=5,cmax_per_day=.02,
      bpd_base_g_day=20,bpd_cap_g_day=30,aa_limit_g_day=40,energy_limit_g_day=38,physiology_cap_g_day=36,calibration_record=rec)
    assert r['status']=='CALIBRATION_RECORD_PARAMETER_MATCH_SCOPE_UNVERIFIED'
    assert r['production_eligible'] is False


def test_bpd_cap_is_reported_as_the_active_limit_when_it_binds():
    r=evaluate_mechanistic_compensation(bp_potential_kg=.5,bp_actual_kg=.4,refeed_days=20,tau_on_days=5,cmax_per_day=.2,
      bpd_base_g_day=20,bpd_cap_g_day=21,aa_limit_g_day=40,energy_limit_g_day=38,physiology_cap_g_day=36)
    assert r['actual_bpd_g_day']==pytest.approx(21)
    assert r['active_biological_limit']=='BPD_CAP'
