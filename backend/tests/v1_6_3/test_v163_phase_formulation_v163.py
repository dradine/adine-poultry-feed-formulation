from pathlib import Path
import pytest
from adineh_v163.formulation import Ingredient, NutrientMeta, NutrientConstraint
from adineh_v163.premix import build_reusable_premix
from adineh_v163.phase_formulation import build_indian_river_constraints, build_custom_phase_constraints, solve_phase_formula, solve_indian_river_phase, solve_custom_young_phase, PhaseFormulationError

def test_starter_reference_requires_explicit_policy():
    with pytest.raises(PhaseFormulationError,match='explicit policy missing'):
        build_indian_river_constraints('IR_STD_LE_2KG','STARTER',{})

def test_starter_constraints_map_with_policy_and_solver_validator():
    import csv
    data=Path(__file__).resolve().parents[2] / "vendor/adineh_v163/package/core_engine/data"/'indian_river'/'Nutrient_Data_Long.csv'
    with data.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
    source_rows=[r for r in rows if r['profile_code']=='IR_STD_LE_2KG' and r['phase_code']=='STARTER']
    policy={}
    for r in source_rows:
      sem=r['constraint_semantics']; code=r['nutrient_code']
      if sem=='GUIDANCE_NOT_REQUIREMENT':
        policy[code]={'mode':'EXCLUDE'}
      elif sem=='RANGE':
        policy[code]={'mode':'BAND'}
      elif sem=='TARGET_REFERENCE':
        policy[code]={'mode':'TARGET_BAND','tolerance':25,'approval_id':'TEST-APP-01','approved_by':'QA_TEST','reason':'synthetic integration test only'}
      elif sem=='SPECIFICATION_REFERENCE':
        policy[code]={'mode':'MINIMUM','approval_id':'TEST-APP-01','approved_by':'QA_TEST','reason':'synthetic integration test only'}
      elif sem=='ADDED_AMOUNT':
        policy[code]={'mode':'EXACT','approval_id':'TEST-APP-01','approved_by':'QA_TEST','reason':'synthetic premix integration test only'}
      elif sem in {'MINIMUM','MINIMUM_TOTAL'}:
        policy[code]={'mode':'MINIMUM'}
      else:
        raise AssertionError(f'unhandled semantics {sem}')
    constraints,prov=build_indian_river_constraints('IR_STD_LE_2KG','STARTER',policy)
    assert len(constraints)>25 and prov['SID_LYS']['source_id']=='IR_NUTR_2022_STD'
    by_id={c.nutrient_id:c for c in constraints}
    # Composite source prose must be split into physical as-fed basis and
    # nutrient-system metadata before it reaches the LP.
    assert (by_id['SID_LYS'].basis,by_id['SID_LYS'].system_id)==('as-fed','SID')
    assert (by_id['AMEn'].basis,by_id['AMEn'].system_id)==('as-fed','AMEn')
    assert (by_id['AVAILABLE_PHOSPHORUS_CLASSICAL'].basis,by_id['AVAILABLE_PHOSPHORUS_CLASSICAL'].system_id)==('as-fed','AVAILABLE_CLASSICAL')
    assert (by_id['TOTAL_CALCIUM'].basis,by_id['TOTAL_CALCIUM'].system_id)==('as-fed','not_applicable')
    assert (by_id['ADDED_VITAMIN_A'].basis,by_id['ADDED_VITAMIN_A'].system_id)==('as-fed','not_applicable')
    assert (by_id['CHOLINE_MIN_TOTAL'].basis,by_id['CHOLINE_MIN_TOTAL'].system_id)==('as-fed','not_applicable')
    added={c.nutrient_id:c for c in constraints if prov[c.nutrient_id]['constraint_route']=='PREMIX_DOSING'}
    assert len(added)>10
    # Synthetic matrix only: raw ingredients provide base nutrients; a 1% premix supplies added amounts.
    raw_values={}; premix_values={}; metas={}
    for c in constraints:
      metas[c.nutrient_id]=NutrientMeta(c.unit,c.basis,c.system_id)
      if c.nutrient_id in added:
        raw_values[c.nutrient_id]=0.0
        premix_values[c.nutrient_id]=c.minimum_per_kg/0.01
      elif c.minimum_per_kg is not None and c.maximum_per_kg is not None:
        raw_values[c.nutrient_id]=c.minimum_per_kg+0.8*(c.maximum_per_kg-c.minimum_per_kg)
        premix_values[c.nutrient_id]=0.0
      elif c.minimum_per_kg is not None:
        raw_values[c.nutrient_id]=c.minimum_per_kg*1.10+0.01
        premix_values[c.nutrient_id]=0.0
      else:
        raw_values[c.nutrient_id]=c.maximum_per_kg*0.5
        premix_values[c.nutrient_id]=0.0
    premix_a={k:(v*0.8 if k in added else 0.0) for k,v in premix_values.items()}
    premix_b={k:(v*1.2 if k in added else 0.0) for k,v in premix_values.items()}
    premix_components=[
      Ingredient('PMX_A',10,premix_a,0,1,'MANUAL_SCENARIO',metas,'IRR'),
      Ingredient('PMX_B',12,premix_b,0,1,'MANUAL_SCENARIO',metas,'IRR'),
    ]
    premix_def=build_reusable_premix('PREMIX',{'PMX_A':0.5,'PMX_B':0.5},premix_components,
      premix_version='SYNTH_TEST_1',source_formula_id='SYNTH_STARTER_TEST',min_inclusion=0.01,max_inclusion=0.01)
    ing=[
      Ingredient('BASE',1,raw_values,0.99,0.99,'MANUAL_SCENARIO',metas,'IRR'),
      premix_def.premix_ingredient,
    ]
    report=solve_indian_river_phase(target_weight_kg=1.9,age_day=5,profile_code='IR_STD_LE_2KG',ingredients=ing,policy=policy,run_mode='SCENARIO')
    assert report.status=='SOLVER_AND_INDEPENDENT_VALIDATOR_PASS'
    assert report.production_eligible is False
    assert report.solver_result.inclusion_fraction['PREMIX']==pytest.approx(.01)


def test_prestarter_custom_profile_contract_and_solver_path():
    profile={'profile_id':'PRESTARTER_TEST_ONLY','phase_code':'PRE_STARTER','strain_product_id':'COBB_500',
      'sex_basis':'mixed','start_day':1,'end_day':10,'source_id':'SYNTHETIC_TEST_FIXTURE','source_version':'test-1',
      'source_locator':'unit-test fixture','evidence_class':'RESEARCH_REFERENCE_ONLY','energy_system':'AME',
      'aa_system':'DAA','phosphorus_system':'not_configured',
      'nutrient_rows':[{'nutrient_id':'AME','minimum_per_kg':2900,'maximum_per_kg':3000,'unit':'kcal/kg','basis':'as-fed','system_id':'AME',
         'source_id':'SYNTHETIC_TEST_FIXTURE','source_version':'test-1','source_locator':'unit-test fixture'},
        {'nutrient_id':'DAA_LYS','minimum_per_kg':1.2,'maximum_per_kg':1.5,'unit':'%','basis':'DAA, as-fed','system_id':'DAA',
         'source_id':'SYNTHETIC_TEST_FIXTURE','source_version':'test-1','source_locator':'unit-test fixture'}]}
    constraints,meta=build_custom_phase_constraints(profile)
    assert len(constraints)==2 and meta['AME']['source_id']=='SYNTHETIC_TEST_FIXTURE'
    ing=[
      Ingredient('CORN',1,{'AME':2900,'DAA_LYS':1.2},0,1,'MANUAL_SCENARIO',
        {'AME':NutrientMeta('kcal/kg','as-fed','AME'),'DAA_LYS':NutrientMeta('%','DAA, as-fed','DAA')},'IRR'),
      Ingredient('SOY',2,{'AME':3000,'DAA_LYS':1.5},0,1,'MANUAL_SCENARIO',
        {'AME':NutrientMeta('kcal/kg','as-fed','AME'),'DAA_LYS':NutrientMeta('%','DAA, as-fed','DAA')},'IRR'),
    ]
    report=solve_phase_formula(profile_id='PRESTARTER_TEST_ONLY',phase_code='PRE_STARTER',source_id='SYNTHETIC_TEST_FIXTURE',source_version='test-1',
      ingredients=ing,constraints=constraints,run_mode='SCENARIO')
    assert report.status=='SOLVER_AND_INDEPENDENT_VALIDATOR_PASS' and report.production_eligible is False
    with pytest.raises(PhaseFormulationError):
      build_custom_phase_constraints({**profile,'nutrient_rows':[]})
    with pytest.raises(PhaseFormulationError,match='outside'):
      solve_custom_young_phase(profile=profile,age_day=11,ingredients=ing,run_mode='SCENARIO')


def test_operational_phase_solve_requires_breeder_approval():
    from adineh_v163.phase_formulation import solve_phase_formula
    from adineh_v163.formulation import NutrientConstraint
    with pytest.raises(PhaseFormulationError,match='BREEDER_APPROVED'):
      solve_phase_formula(profile_id='PRE',phase_code='PRE_STARTER',source_id='PAPER',source_version='1',
        ingredients=[],constraints=[NutrientConstraint('X',1,None,'g/kg','as-fed','X')],run_mode='OPERATIONAL')


def test_indian_river_starter_extension_uses_starter_source_phase():
    import csv
    data=Path(__file__).resolve().parents[2] / "vendor/adineh_v163/package/core_engine/data"/'indian_river'/'Nutrient_Data_Long.csv'
    with data.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
    source_rows=[r for r in rows if r['profile_code']=='IR_STD_LE_2KG' and r['phase_code']=='STARTER']
    policy={}
    for r in source_rows:
      sem=r['constraint_semantics']; code=r['nutrient_code']
      if sem=='GUIDANCE_NOT_REQUIREMENT': policy[code]={'mode':'EXCLUDE'}
      elif sem=='RANGE': policy[code]={'mode':'BAND'}
      elif sem=='TARGET_REFERENCE': policy[code]={'mode':'TARGET_BAND','tolerance':25,'approval_id':'TEST','approved_by':'QA','reason':'test'}
      elif sem=='SPECIFICATION_REFERENCE': policy[code]={'mode':'MINIMUM','approval_id':'TEST','approved_by':'QA','reason':'test'}
      elif sem=='ADDED_AMOUNT': policy[code]={'mode':'EXACT','approval_id':'TEST','approved_by':'QA','reason':'test'}
      else: policy[code]={'mode':'MINIMUM'}
    constraints,_=build_indian_river_constraints('IR_STD_LE_2KG','STARTER',policy)
    added={c.nutrient_id:c for c in constraints if _is_added_policy(policy,c.nutrient_id)}
    vals={c.nutrient_id:(0.0 if c.nutrient_id in added else (c.minimum_per_kg+0.8*(c.maximum_per_kg-c.minimum_per_kg) if c.minimum_per_kg is not None and c.maximum_per_kg is not None else (c.minimum_per_kg*1.1+0.01 if c.minimum_per_kg is not None else c.maximum_per_kg*.5))) for c in constraints}
    metas={c.nutrient_id:NutrientMeta(c.unit,c.basis,c.system_id) for c in constraints}
    vals2={c.nutrient_id:(c.minimum_per_kg/.01 if c.nutrient_id in added else 0.0) for c in constraints}
    ing=[Ingredient('BASE',1,vals,.99,.99,'MANUAL_SCENARIO',metas,'IRR'),Ingredient('PREMIX',2,vals2,.01,.01,'MANUAL_SCENARIO',metas,'IRR')]
    report=solve_indian_river_phase(target_weight_kg=1.9,age_day=12,profile_code='IR_STD_LE_2KG',ingredients=ing,policy=policy,starter_extension_end_day=14)
    assert report.phase_code=='STARTER_EXTENDED'
    assert report.provenance['source_phase_code']=='STARTER'
    assert report.status=='SOLVER_AND_INDEPENDENT_VALIDATOR_PASS'

def _is_added_policy(policy, nutrient_id):
    return policy[nutrient_id]['mode']=='EXACT'



def test_indian_river_source_basis_normalization_is_exact_and_fail_closed():
    from adineh_v163.phase_formulation import _source_basis_metadata
    assert _source_basis_metadata("SID, as-fed diet") == ("as-fed", "SID")
    assert _source_basis_metadata("AMEn; as-fed feed") == ("as-fed", "AMEn")
    assert _source_basis_metadata("classical available P, as-fed diet") == ("as-fed", "AVAILABLE_CLASSICAL")
    with pytest.raises(PhaseFormulationError, match="unsupported Indian River source basis"):
        _source_basis_metadata("dry matter; guessed digestible")
