from pathlib import Path
import pytest
from adineh_v163.requirements import *
D=Path(__file__).parents[2] / "vendor/adineh_v163/package/core_engine/data"/'nasem2026'
@pytest.fixture
def r():return NASEM2026Requirements(D)
def test_table14_1_rows_56(r):assert len(r.t141)==56
def test_table14_1_cobb_male(r):
 x=r.cobb500_daily(1,'male');assert x['body_weight_g']==55 and x['sid_lysine_mg_bird_day']==172
def test_table14_1_female(r):assert r.cobb500_daily(1,'female')['sex']=='female'
def test_table14_1_age_zero_block(r):
 with pytest.raises(OutOfDomain):r.cobb500_daily(0,'male')
def test_table14_1_age_57_block(r):
 with pytest.raises(OutOfDomain):r.cobb500_daily(57,'male')
def test_as_hatched_not_invented(r):
 with pytest.raises(ScopeMismatch):r.cobb500_daily(10,'as-hatched')
def test_table14_3_records_55(r):assert len(r.t143)==55
def test_table14_3_male_sid_aa(r):
 x=r.sid_aa_by_bw('Methionine',1000,'male');assert x.unit=='mg/bird/day' and x.value>0
def test_table14_3_female_block(r):
 with pytest.raises(ScopeMismatch):r.sid_aa_by_bw('Methionine',1000,'female')
def test_table14_3_above_domain_block(r):
 with pytest.raises(OutOfDomain):r.sid_aa_by_bw('Methionine',4500)
def test_table14_3_regression_valid(r):assert r.sid_lys_regression(1000)['sid_lys_mg_bird_day']>0
def test_table14_3_regression_below_domain(r):
 with pytest.raises(OutOfDomain):r.sid_lys_regression(100)
def test_table14_3_regression_above_domain(r):
 with pytest.raises(OutOfDomain):r.sid_lys_regression(5000)
def test_ratio_to_sid_lys(r):assert r.sid_aa_ratio('Threonine').value==pytest.approx(.68)
def test_missing_ratio(r):
 with pytest.raises(MissingEvidence):r.sid_aa_ratio('Unknown AA')
def test_empirical_cell_only(r):
 x=r.vitamin_mineral_per_kg_feed('Potassium (K)',4000);assert x.confidence_class=='Empirical_Minimum'
def test_shaded_or_guidance_cell_blocked(r):
 with pytest.raises(MissingEvidence):r.vitamin_mineral_per_kg_feed('Vitamin A',500)
def test_guidance_requires_explicit_opt_in(r):
 with pytest.raises(MissingEvidence):r.vitamin_mineral_per_kg_feed('Vitamin A',4000)
def test_guidance_opt_in_explicit(r):assert r.vitamin_mineral_per_kg_feed('Vitamin A',4000,True).confidence_class=='Guidance_BoldItalic'
def test_daily_to_concentration():
 x=NASEM2026Requirements.daily_to_feed_concentration(100,50);assert x['mg_per_kg_feed']==2000 and x['percent_feed']==.2
def test_zero_fi_block():
 with pytest.raises(RequirementError):NASEM2026Requirements.daily_to_feed_concentration(10,0)
def test_table14_5_600g_boundary_first_band(r):
 with pytest.raises(MissingEvidence):r.vitamin_mineral_per_kg_feed('Vitamin A',600)
def test_table14_5_1600g_boundary_second_band(r):
 with pytest.raises(MissingEvidence):r.vitamin_mineral_per_kg_feed('Vitamin A',1600)
def test_table14_5_3600g_boundary_fourth_band(r):
 with pytest.raises(MissingEvidence):r.vitamin_mineral_per_kg_feed('Vitamin A',3600)
def test_table14_5_600_1g_not_silently_interpolated(r):
 with pytest.raises(OutOfDomain):r.vitamin_mineral_per_kg_feed('Vitamin A',600.5)
def test_table14_1_lysine_concentration_consistency(r):
    # mg/bird/day and feed intake imply a diet % close to the printed table value; rounding retained.
    for row in r.t141:
        for sex in ('male','female'):
            implied=float(row[f'{sex}_sid_lys_mg_day'])/(float(row[f'{sex}_fi_g_day'])*10)
            printed=float(row[f'{sex}_sid_lys_pct_diet'])
            assert abs(implied-printed)<0.07

def test_table14_5_exact_cell_count(r):assert len(r.t145)==125

def test_table14_5_empirical_only_cells_are_14(r):assert sum(x['interpretation_class']=='Empirical_Minimum' for x in r.t145)==14
