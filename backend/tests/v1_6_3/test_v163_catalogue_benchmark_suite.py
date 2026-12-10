from __future__ import annotations
import csv
from collections import defaultdict
from pathlib import Path
import pytest
from adineh_v163.breeder_specs import BreederSpecResolver
ROOT = Path(__file__).resolve().parents[2] / "vendor/adineh_v163/package/core_engine"
BANK=ROOT.parent/"iran_ingredient_bank"
SPECS=ROOT/"data"/"breeder_nutrition_specs.csv"
def read_csv(path):
    with path.open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))
@pytest.fixture
def resolver():return BreederSpecResolver(SPECS)
def test_cobb500_digestible_amino_acid_catalogue_mapping_is_exact(resolver):
    expected={("MEDIUM_LARGE","STARTER"):[1.26,.48,.94,.21,.86,1.36,.96,.81,1.39],("MEDIUM_LARGE","GROWER1"):[1.16,.47,.88,.18,.78,1.25,.88,.75,1.28],("MEDIUM_LARGE","GROWER2"):[1.06,.44,.82,.19,.70,1.16,.81,.69,1.17],("MEDIUM_LARGE","FINISHER1"):[.96,.40,.74,.17,.62,1.05,.74,.63,1.06],("MEDIUM_LARGE","FINISHER2"):[.86,.35,.66,.15,.56,.95,.67,.57,.95],("SMALL","STARTER"):[1.26,.48,.94,.21,.86,1.36,.96,.81,1.39],("SMALL","GROWER1"):[1.16,.47,.88,.18,.78,1.25,.88,.75,1.28],("SMALL","GROWER2"):[1.08,.44,.83,.19,.71,1.18,.82,.70,1.19],("SMALL","FINISHER"):[1.04,.43,.80,.18,.67,1.13,.80,.69,1.14]}
    ids=["DIG_LYS","DIG_MET","DIG_MET_CYS","DIG_TRP","DIG_THR","DIG_ARG","DIG_VAL","DIG_ILE","DIG_LEU"]
    for (market,phase),values in expected.items():
        for nid,value in zip(ids,values):
            row=resolver.resolve("COBB_500",market,phase,nid,"2022")
            assert row["parsed_value"]==pytest.approx(value) and row["digestibility_system"]=="digestible_unspecified"
def test_soybean_variants_keep_origin_basis_and_energy_system_separate():
    rows=read_csv(BANK/"data"/"iran_studies"/"nutrient_observations.csv"); by=defaultdict(dict)
    for r in rows:
        if r["ingredient_id"] in {"SOYBEAN_MEAL_44","SOYBEAN_MEAL_46","SOYBEAN_MEAL_48"}:by[r["variant_id"]][r["analyte"]]=r
    g=by["SBM_48_FEEDTABLES"]; assert float(g["CP"]["value"])==pytest.approx(46.2) and g["CP"]["basis"]=="as-fed" and float(g["DM"]["value"])==pytest.approx(88) and g["AMEn_broiler"]["energy_system"]=="AMEn_BROILER"
    n=by["SBM_2026_NIRS"]; assert float(n["CP"]["value"])==pytest.approx(47.75) and n["CP"]["basis"]=="dry-matter" and float(n["DM"]["value"])==pytest.approx(89.99) and n["ME"]["energy_system"]=="AME_NIRS_REPORTED" and n["SID_AA_Lysine"]["digestibility_system"]=="SID_NIRS_REPORTED"
    for variant,value in {"SBM_BRAZIL_2018":47.3,"SBM_ARGENTINA_2018":46.2,"SBM_46_IRAN_2018":46.4}.items():assert float(by[variant]["CP"]["value"])==pytest.approx(value) and by[variant]["CP"]["basis"]=="as-reported"
    assert all(r["solver_eligible"].lower()=="false" for r in rows if r["ingredient_id"] in {"SOYBEAN_MEAL_44","SOYBEAN_MEAL_46","SOYBEAN_MEAL_48"})
def test_label_only_sbm44_is_not_treated_as_an_assayed_ingredient():
    variants=read_csv(BANK/"data"/"catalogs"/"ingredient_variants.csv"); obs=read_csv(BANK/"data"/"iran_studies"/"nutrient_observations.csv")
    assert any(v["variant_id"]=="SBM_44_LABEL" for v in variants) and not any(v["variant_id"]=="SBM_44_LABEL" for v in obs)
def test_hubbard_2026_study_replays_all_twelve_published_formula_arms():
    formulas=read_csv(BANK/"data"/"iran_studies"/"study_diet_formulations.csv"); validations=read_csv(BANK/"data"/"iran_studies"/"study_diet_validation.csv"); totals=defaultdict(float)
    for r in formulas:totals[(r["phase"],r["diet_arm"])]+=float(r["inclusion_pct"]); assert r["solver_eligible"].lower()=="false"
    assert len(totals)==12 and len(validations)==12 and all(abs(v-100)<=.02 for v in totals.values()) and all(r["status"]=="PASS_ROUNDING_TOLERANCE" for r in validations)
def test_hubbard_2026_deb_treatments_are_numerically_distinguishable():
    rows=read_csv(BANK/"data"/"iran_studies"/"study_diet_nutrients.csv"); deb={(r["phase"],r["diet_arm"]):float(r["value"]) for r in rows if r["measurement_type"]=="CALCULATED" and r["nutrient"]=="DEB"}
    for phase in {"STARTER_D1_10","GROWER_D11_22","FINISHER_D23_38"}:assert deb[(phase,"CM_H")]>deb[(phase,"CM_E")]>deb[(phase,"CM_L")] and deb[(phase,"CM_E")]==pytest.approx(deb[(phase,"SBM_CONTROL")],abs=1)
def test_cobb500_2026_published_recipe_mass_balance_is_not_auto_repaired():
    rows=read_csv(ROOT/"data"/"benchmark_diets"/"cobb500_phytogenic_ne_2026_formulations.csv"); totals=defaultdict(float)
    for r in rows:totals[r["phase"]]+=float(r["inclusion_pct"]); assert r["solver_eligible"].lower()=="false"
    assert len(rows)==60 and totals["STARTER"]==pytest.approx(99.998,abs=1e-6) and totals["GROWER"]==pytest.approx(100.055,abs=1e-6) and totals["FINISHER"]==pytest.approx(100.064,abs=1e-6)
    assert abs(totals["STARTER"]-100)<=.02 and abs(totals["GROWER"]-100)>.02 and abs(totals["FINISHER"]-100)>.02
def test_cobb500_2026_nirs_nutrients_preserve_non_sid_metadata():
    rows=read_csv(ROOT/"data"/"benchmark_diets"/"cobb500_phytogenic_ne_2026_nutrients.csv"); assert len(rows)==60 and all(r["solver_eligible"].lower()=="false" for r in rows)
    aa=[r for r in rows if r["nutrient_id"].startswith("DIG_")]; assert aa and all(r["digestibility_system"]=="digestible_unspecified" for r in aa)
    p=[r for r in rows if r["nutrient_id"]=="AVAILABLE_P"]; assert len(p)==3 and all(r["digestibility_system"]=="available_unspecified" for r in p)
    me=[r for r in rows if r["nutrient_id"]=="ME"]; assert len(me)==3 and all(r["energy_system"]=="AME" for r in me)
def test_cobb500_2026_soybean_grade_and_noncanonical_ingredients_are_not_guessed():
    rows=read_csv(ROOT/"data"/"benchmark_diets"/"cobb500_phytogenic_ne_2026_formulations.csv"); soy=[r for r in rows if r["source_ingredient_key"]=="SOYBEAN_MEAL_UNSPECIFIED"]
    assert len(soy)==3 and all(r["mapping_status"]=="UNMAPPED_GRADE_UNSPECIFIED" for r in soy) and any(r["mapping_status"]=="MISSING_CANONICAL_INGREDIENT" for r in rows)
def test_ross308_iranian_trial_replays_three_balanced_published_diets():
    rows=read_csv(ROOT/"data"/"benchmark_diets"/"ross308_iran_zinc_2024_formulations.csv"); totals=defaultdict(float)
    for r in rows:totals[r["phase"]]+=float(r["inclusion_pct"]); assert r["solver_eligible"].lower()=="false"
    assert len(rows)==36 and set(totals)=={"STARTER","GROWER","FINISHER"} and all(v==pytest.approx(100,abs=.02) for v in totals.values())
    soy=[r for r in rows if r["source_ingredient_key"]=="SOYBEAN_MEAL_UNSPECIFIED"]; assert len(soy)==3 and all(r["mapping_status"]=="UNMAPPED_GRADE_UNSPECIFIED" for r in soy)
def test_ross308_trial_metadata_cannot_be_promoted_to_sid_or_amen(resolver):
    rows=read_csv(ROOT/"data"/"benchmark_diets"/"ross308_iran_zinc_2024_nutrients.csv"); aa=[r for r in rows if r["nutrient_id"] in {"TOTAL_LYS","TOTAL_MET","TOTAL_MET_CYS","TOTAL_THR"}]
    assert len(aa)==12 and all(r["digestibility_system"]=="total" for r in aa)
    me=next(r for r in rows if r["nutrient_id"]=="ME"); ross=resolver.resolve("ROSS_BROILER_2022",">3.5kg","STARTER","ME","2022")
    assert me["energy_system"]=="AME" and ross["energy_system"]=="ME_WPSA" and all(r["solver_eligible"].lower()=="false" for r in rows)
def test_ross_cobb_hubbard_profiles_keep_distinct_amino_acid_semantics(resolver):
    ross=resolver.resolve("ROSS_BROILER_2022",">3.5kg","STARTER","SID_LYS","2022"); cob=resolver.resolve("COBB_500","MEDIUM_LARGE","STARTER","DIG_LYS","2022"); hub=resolver.resolve("HUBBARD_EFFICIENCY_PLUS","1.8-2.2kg","STARTER","DIG_LYS","2022")
    assert ross["digestibility_system"]=="SID" and cob["digestibility_system"]=="digestible_unspecified" and hub["digestibility_system"]=="digestible_unspecified"
    assert hub["energy_normalization_system"]=="ME" and hub["unit"]=="g/1000 kcal ME"
    assert float(ross["value"])==pytest.approx(1.32) and float(cob["value"])==pytest.approx(1.26) and float(hub["value"])==pytest.approx(4.23)
