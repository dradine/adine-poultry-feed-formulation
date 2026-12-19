from pathlib import Path
import pytest
from adineh_v163.growth_profiles import Sakomura2026GrowthProfiles, GrowthProfileError
from adineh_v163.factorial_aa import *
from adineh_v163.energy_requirement import *
D=Path(__file__).parents[2] / "vendor/adineh_v163/package/core_engine/data"/'growth'
@pytest.fixture
def gp():return Sakomura2026GrowthProfiles(D)
def test_growth_profile_count(gp):assert len(gp.parameters)==24
def test_ross_male_bp_profile(gp):
 x=gp.simulate_day('ROSS_308','MALE',43);assert x['body_protein_kg']==pytest.approx(1.266/2.718281828,rel=1e-6)

def test_growth_profile_reports_initial_bp_residual(gp):
 x=gp.simulate_day('COBB_500','MALE',0);assert x['initial_bp_residual_g']>0 and x['production_eligible'] is False

def test_growth_profile_has_components(gp):
 x=gp.simulate_day('COBB_500','FEMALE',28);assert x['water_g']>0 and x['lipid_g']>0 and x['ash_g']>0

def test_growth_profile_age_over_112_block(gp):
 with pytest.raises(GrowthProfileError):gp.simulate_day('ROSS_308','MALE',113)

def test_unknown_strain_block(gp):
 with pytest.raises(GrowthProfileError):gp.simulate_day('ARIAN','MALE',28)

def test_factorial_m1_lysine():
 x=model1_requirement_mg_day('lysine',1.0,30);assert x['requirement_mg_bird_day']>0 and x['aad_mg_day']>0

def test_factorial_m1_aa_units_documented():
 x=model1_requirement_mg_day('threonine',1.0,30);assert 'AAD mg/day' in x['unit_interpretation']

def test_factorial_m1_low_gain_negative_aad_block():
 with pytest.raises(FactorialAAError):model1_requirement_mg_day('lysine',.1,0)

def test_factorial_m1_all_six_amino_acids():
 for aa in PARAMS: assert model1_requirement_mg_day(aa,1.2,35)['requirement_mg_bird_day']>0

def test_factorial_m2_lysine():
 x=model2_requirement_mg_day('lysine',.5,1.2,80,5,0.5,feather_loss_rate_per_day=.01);assert x['requirement_mg_bird_day']>0 and x['maturity_fraction']<1

def test_factorial_m2_requires_bp_le_bpm():
 with pytest.raises(FactorialAAError):model2_requirement_mg_day('lysine',1.2,1.0,80,5,.5,feather_loss_rate_per_day=.01)

def test_factorial_m2_feather_loss_per_day():
 x=model2_requirement_mg_day('lysine',.5,1.2,80,5,.5,feather_loss_rate_per_day=.01);assert x['feather_maintenance_mg_day']==pytest.approx(.01*80*18)

def test_factorial_models_compare_without_averaging():
 a=model1_requirement_mg_day('lysine',1.0,30);b=model2_requirement_mg_day('lysine',.5,1.2,80,5,.5,feather_loss_rate_per_day=.01)
 c=compare_models(a,b);assert c['absolute_difference_mg_day']>=0 and 'Do not average' in c['policy']

def test_critical_temperature_feathering():
 assert critical_temperature_from_feathering(0)==pytest.approx(24.54)
 assert critical_temperature_from_feathering(1)==pytest.approx(18.89)

def test_critical_temperature_fraction_invalid():
 with pytest.raises(EnergyRequirementError):critical_temperature_from_feathering(100)

def test_me_broiler_thermoneutral():
 x=broiler_me_requirement_kcal_day(1.0,30,22,22);assert x['requirement_kcal_bird_day']==pytest.approx(113+7.62*30)

def test_me_broiler_cold_increases_maintenance():
 cold=broiler_me_requirement_kcal_day(1,30,10,22);tn=broiler_me_requirement_kcal_day(1,30,22,22)
 assert cold['maintenance_kcal_day']>tn['maintenance_kcal_day']

def test_me_broiler_hot_increases_maintenance():
 hot=broiler_me_requirement_kcal_day(1,30,32,22);tn=broiler_me_requirement_kcal_day(1,30,22,22)
 assert hot['maintenance_kcal_day']>tn['maintenance_kcal_day']

def test_ne_maintenance_age_ct_declines():
 a=broiler_ne_maintenance_kcal_kg_bw075_day(1,22);b=broiler_ne_maintenance_kcal_kg_bw075_day(50,22)
 assert a['critical_temperature_c']>b['critical_temperature_c']

def test_ne_total_partition():
 x=broiler_ne_requirement_kcal_day(1,28,22,5,3)
 assert x['requirement_kcal_bird_day']==pytest.approx(x['maintenance_kcal_day']+5.66*5+9.37*3)

def test_me_and_ne_are_separate_systems():
 me=broiler_me_requirement_kcal_day(1,30,22,22);ne=broiler_ne_requirement_kcal_day(1,28,22,5,3)
 assert me['system']=='AME_REQUIREMENT' and ne['system']=='NE'

def test_daily_model_integrates_growth_energy_and_aa():
    from adineh_v163.daily_model import simulate_daily_requirements
    x=simulate_daily_requirements(D,'ROSS_308','MALE',28,22,feathering_fraction=.8)
    assert x['growth']['whole_body_gain_g_day']>0
    assert x['growth']['lipid_deposition_g_day']>0
    assert x['energy']['ME']['requirement_kcal_bird_day']>0
    assert x['energy']['NE']['requirement_mj_bird_day']>0
    assert len(x['amino_acids'])==6
    assert x['production_eligible'] is False

def test_daily_model_models_not_averaged():
    from adineh_v163.daily_model import simulate_daily_requirements
    x=simulate_daily_requirements(D,'COBB_500','FEMALE',35,24,feathering_fraction=.8)
    assert x['amino_acids']['lysine']['model1']['requirement_mg_bird_day']>0
    assert x['amino_acids']['lysine']['model2']['status']=='BLOCKED_SOURCE_CONFLICT'
    assert x['amino_acids']['lysine']['comparison']['status']=='NOT_COMPARABLE'
def test_ne_maintenance_hot_side_branch():
    x=broiler_ne_maintenance_kcal_kg_bw075_day(40,35)
    assert x['nem_kcal_kg_bw075_day']>0

def test_ne_maintenance_invalid_fhp_bounds():
    with pytest.raises(EnergyRequirementError):broiler_ne_maintenance_kcal_kg_bw075_day(20,22,fhp_kcal_kg_bw075_day=0)

def test_ne_requirement_negative_total_blocks():
    with pytest.raises(EnergyRequirementError):broiler_ne_requirement_kcal_day(1,28,22,-100,-100)


def test_daily_model_requires_explicit_feathering_fraction():
    from adineh_v163.daily_model import simulate_daily_requirements, DailyModelError
    with pytest.raises(DailyModelError):
        simulate_daily_requirements(D, 'ROSS_308', 'MALE', 28, 22)


def test_daily_model_ne_includes_feather_protein_deposition():
    from adineh_v163.daily_model import simulate_daily_requirements
    x = simulate_daily_requirements(D, 'ROSS_308', 'MALE', 28, 22, feathering_fraction=.8)
    parts = x['energy']['protein_deposition_components_g_day']
    assert parts['total_used_by_NE_model'] == pytest.approx(
        parts['feather_free_body'] + parts['feather']
    )
    assert x['energy']['NE']['protein_deposition_g_day'] == pytest.approx(
        parts['total_used_by_NE_model']
    )


def test_factorial_m2_requires_explicit_feather_loss_rate():
    with pytest.raises(FactorialAAError):
        model2_requirement_mg_day('lysine',.5,1.2,80,5,.5)

def test_daily_model_blocks_factorial_m2_source_conflict():
    from adineh_v163.daily_model import simulate_daily_requirements
    x=simulate_daily_requirements(D,'ROSS_308','MALE',28,22,feathering_fraction=.8)
    assert x['amino_acids']['lysine']['model2']['status']=='BLOCKED_SOURCE_CONFLICT'
