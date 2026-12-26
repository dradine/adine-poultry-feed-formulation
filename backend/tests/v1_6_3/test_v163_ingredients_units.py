from pathlib import Path
import pytest
from adineh_v163.ingredient_matrix import *
from adineh_v163.units import *
D=Path(__file__).parents[2] / "vendor/adineh_v163/package/core_engine/data"/'ingredient_priors'
@pytest.fixture
def m():return IngredientMatrix(D)
def test_digestibility_data_count(m):assert len(m.digestibility)==266
def test_corn_cp_sid_prior(m):
 x=m.digestibility_prior('Corn grain, dry','Crude protein (N × 6.25)');assert x['value_pct']==pytest.approx(91.3) and not x['solver_eligible']
def test_aid_sid_separate(m):assert m.digestibility_prior('Corn grain, dry','Arginine','AID')['basis']=='AID'
def test_energy_system_separate(m):
 # A source record can be absent; no automatic AME->AMEn conversion.
 with pytest.raises(LookupError):m.energy_prior('Corn grain, as-fed','AMEn','regression')
def test_missing_energy_not_zero(m):
 with pytest.raises(LookupError):m.energy_prior('Unknown ingredient','AMEn','regression')
def test_assay_requires_provenance(m):
 a=LotAssay('CORN','L1','CP',8.5,'%','as-fed','AOAC','LAB1','2026-01-01', coa_id='COA-1', source_locator='reports/COA-1.pdf', approved_by='QA', approval_date='2026-01-02', sample_n=3);assert m.validate_lot_assay(a)
def test_assay_rejects_missing_lab(m):
 a=LotAssay('CORN','L1','CP',8.5,'%','as-fed','AOAC','','2026-01-01', coa_id='COA-1', source_locator='reports/COA-1.pdf', approved_by='QA', approval_date='2026-01-02', sample_n=3)
 with pytest.raises(ValueError):m.validate_lot_assay(a)
def test_assay_rejects_unapproved(m):
 a=LotAssay('CORN','L1','CP',8.5,'%','as-fed','AOAC','LAB1','2026-01-01','PENDING', coa_id='COA-1', source_locator='reports/COA-1.pdf', approved_by='QA', approval_date='2026-01-02', sample_n=3)
 with pytest.raises(ValueError):m.validate_lot_assay(a)
def test_asfed_dm_conversion():assert as_fed_to_dm(8,10)==pytest.approx(8.8888889)
def test_dm_asfed_roundtrip():assert dm_to_as_fed(as_fed_to_dm(8,10),10)==pytest.approx(8)
def test_percent_gkg():assert percent_to_g_per_kg(12.5)==125
def test_kcal_mj():assert kcal_per_kg_to_mj_per_kg(3000)==pytest.approx(12.552)
def test_nasem_energy_substitution_method_is_explicit(m):
 x=m.energy_prior('Corn grain, as-fed','AME','substitution');assert x['kcal_kg']==3341 and x['system']=='AME'
def test_nasem_amen_corn_substitution_is_distinct(m):
 x=m.energy_prior('Corn grain, as-fed','AMEn','substitution');assert x['kcal_kg']==3165 and x['system']=='AMEn'
def test_energy_na_is_not_zero(m):
 with pytest.raises(LookupError):m.energy_prior('Corn grain, as-fed','AMEn','regression')
from adineh_v163.energy import *
def test_ne_from_digestible_nutrients():
 x=diet_ne_from_digestible_nutrients({'digestible_fat':100,'digestible_crude_protein':180,'digestible_starch':400,'digestible_sugars':30,'digestible_residue':80})
 assert x.system=='NE' and x.value==pytest.approx((100*32.87+180*14.23+400*13.07+30*7.61+80*11.07)/1000)
def test_ne_requires_all_digestible_fractions():
 with pytest.raises(ValueError):diet_ne_from_digestible_nutrients({'digestible_fat':10})
def test_ne_rejects_negative_nutrient():
 x={'digestible_fat':-1,'digestible_crude_protein':1,'digestible_starch':1,'digestible_sugars':1,'digestible_residue':1}
 with pytest.raises(ValueError):diet_ne_from_digestible_nutrients(x)
def test_energy_intake_system_kept():assert energy_intake_from_feed(.1,12.5,'AMEn').value==pytest.approx(1.25)
def test_energy_intake_rejects_ambiguous_system():
 with pytest.raises(ValueError):energy_intake_from_feed(.1,12.5,'ME')
def test_assay_negative_sd_rejected(m):
 a=LotAssay('CORN','L1','CP',8.5,'%','as-fed','AOAC','LAB1','2026-01-01','APPROVED',-0.1,'NA','COA-1','reports/COA-1.pdf','QA','2026-01-02',3)
 with pytest.raises(ValueError):m.validate_lot_assay(a)
def test_asfed_to_dm_moisture_invalid():
 with pytest.raises(ValueError):as_fed_to_dm(8,100)
def test_dm_to_asfed_moisture_invalid():
 with pytest.raises(ValueError):dm_to_as_fed(8,-1)
def test_matrix_static_asfed_dm():assert IngredientMatrix.as_fed_to_dm(8,10)==pytest.approx(8.8888889)
def test_matrix_static_dm_asfed():assert IngredientMatrix.dm_to_as_fed(8,10)==pytest.approx(7.2)
def test_matrix_static_invalid_moisture():
 with pytest.raises(ValueError):IngredientMatrix.as_fed_to_dm(8,100)
def test_evonik_2025_maize_prior(m):
 x=m.evonik_2025_prior('MAIZE_GRAIN','CP')
 assert x['mean']==pytest.approx(7.39) and x['n']==363 and x['solver_eligible'] is False
 assert '88% DM' in x['basis']
def test_evonik_2025_sbm_prior(m):
 x=m.evonik_2025_prior('SOYBEAN_MEAL_46','LYS')
 assert x['mean']==pytest.approx(2.84) and x['n']==252

def test_evonik_2025_ddgs_prior(m):
 x=m.evonik_2025_prior('DDGS','CP');assert x['mean']==pytest.approx(28.98) and x['n']==55

def test_evonik_digestibility_not_assumed_sid(m):
 x=m.evonik_poultry_digestibility_prior('LYS')
 assert x['coefficient_pct']==88 and x['solver_eligible'] is False and 'UNSPECIFIED' in x['system_id']

def test_evonik_quality_indicator(m):
 x=m.evonik_quality_prior('SOYBEAN_MEAL_46','Trypsin_inhibitor_activity')
 assert x['mean']==pytest.approx(3.4) and x['solver_eligible'] is False

def test_evonik_missing_ingredient_blocks(m):
 with pytest.raises(LookupError):m.evonik_2025_prior('ARIAN_CORN','CP')
