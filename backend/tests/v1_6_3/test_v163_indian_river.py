import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2] / "src"))
from adineh_v163 import indian_river as ir

def test_exact_2kg_requires_explicit_choice():
    try: ir.resolve_profile(2.0)
    except ValueError as e: assert "overlaps" in str(e)
    else: assert False

def test_profile_boundaries():
    assert ir.resolve_profile(1.99)=="IR_STD_LE_2KG"
    assert ir.resolve_profile(2.01)=="IR_STD_2_0_TO_3_5KG"
    assert ir.resolve_profile(3.6)=="IR_STD_GT_3_5KG"

def test_all_plant_domain():
    assert ir.resolve_profile(1.7,profile_kind="all_plant_protein_based")=="IR_ALL_PLANT_1_7_TO_3_5KG"
    for w in (1.69,3.51):
        try: ir.resolve_profile(w,profile_kind="all_plant_protein_based")
        except ValueError: pass
        else: assert False

def test_phase_map_and_37_nutrients():
    p=ir.resolve_phase("IR_STD_GT_3_5KG",52)
    assert p["phase"]=="FINISHER_3"
    assert len(ir.nutrient_rows("IR_STD_GT_3_5KG","FINISHER_3"))==37

def test_standard_day52_ratio_blocked():
    assert ir.ratio_reference_guard(52)["status"]=="BLOCKED"

def test_late_table2_finisher_gate():
    x=ir.release_guard("IR_STD_2_0_TO_3_5KG",3.0,43)
    assert "ADDITIONAL_FINISHER_REVIEW_REQUIRED" in x["issues"]

def test_profile_metadata_non_proxy():
    m=ir.metadata(); assert m["strain_id"]=="INDIAN_RIVER" and m["is_proxy"] is False
    assert m["numeric_nutrition_spec_version"]=="2022"


def test_day52_ratio_gap_is_release_blocker():
    x=ir.release_guard("IR_STD_GT_3_5KG",3.8,52)
    assert x["status"]=="BLOCKED"
    assert "STANDARD_IDEAL_AA_RATIO_DAY_52_GAP" in x["issues"]

def test_all_plant_day52_uses_its_own_ratio_schedule():
    ratio=ir.ratio_reference_guard(52,"IR_ALL_PLANT_1_7_TO_3_5KG")
    assert ratio["status"]=="REFERENCE_ONLY"
    result=ir.release_guard("IR_ALL_PLANT_1_7_TO_3_5KG",2.0,52)
    assert "STANDARD_IDEAL_AA_RATIO_DAY_52_GAP" not in result["issues"]
    assert "ADDITIONAL_FINISHER_REVIEW_REQUIRED" in result["issues"]

def test_all_plant_ratio_rows_are_separate_and_cover_day52():
    rows=ir.ideal_aa_ratio_rows("IR_ALL_PLANT_1_7_TO_3_5KG",52)
    assert len(rows)==9
    assert {row["profile_code"] for row in rows}=={"IR_ALL_PLANT"}
    assert {row["source_id"] for row in rows}=={"IR_NUTR_2022_AP"}


def test_standard_ratio_rows_preserve_day52_gap():
    assert ir.ideal_aa_ratio_rows("IR_STD_GT_3_5KG",52)==[]
    assert len(ir.ideal_aa_ratio_rows("IR_STD_GT_3_5KG",53))==9

def test_table2_finisher2_energy_conflict_is_release_blocker():
    x=ir.release_guard("IR_STD_2_0_TO_3_5KG",3.0,45,approved_additional_finisher=True)
    assert x["status"]=="BLOCKED"
    assert "TABLE2_FINISHER2_ENERGY_SOURCE_CONFLICT" in x["issues"]

def test_prestarter_requires_source_and_numeric_profile():
    x=ir.release_guard("IR_STD_LE_2KG",1.9,3,pre_starter={"start_day":0,"end_day":4,"nutrient_rows":[],"source_id":"","approved":False})
    assert x["status"]=="BLOCKED"
    assert "PRE_STARTER_OVERRIDE_SCHEMA_INVALID" in x["issues"]

def test_prestarter_explicit_profile_only_override():
    rows=[{"nutrient":"AMEn","value":3000,"unit":"kcal/kg","basis":"as-fed","system_id":"AMEn","source_id":"BREEDER_DOC","source_version":"v1","source_locator":"Table 1"},
          {"nutrient":"SID_LYS","value":1.2,"unit":"%","basis":"SID, as-fed","system_id":"SID","source_id":"BREEDER_DOC","source_version":"v1","source_locator":"Table 1"}]
    profile={"start_day":0,"end_day":4,"nutrient_rows":rows,"source_id":"BREEDER_DOC","source_version":"v1","source_locator":"Table 1",
      "strain_product_id":"ROSS_308","sex_basis":"as_hatched","energy_system":"AMEn","aa_system":"SID","phosphorus_system":"available_P",
      "evidence_class":"BREEDER_APPROVED","approval_id":"APP-1","approved_by":"nutritionist",
      "required_nutrient_ids":["AMEn","SID_LYS"]}
    x=ir.release_guard("IR_STD_LE_2KG",1.9,3,pre_starter=profile)
    assert x["phase"]["phase"]=="PRE_STARTER"
    assert x["phase"]["override"] is True

def test_starter_extension_requires_explicit_day_window():
    x=ir.release_guard("IR_STD_LE_2KG",1.9,12,starter_extension_end_day=14)
    assert x["phase"]["phase"]=="STARTER_EXTENDED"
    y=ir.release_guard("IR_STD_LE_2KG",1.9,12,starter_extension_end_day=18)
    assert "STARTER_EXTENSION_OUT_OF_RANGE" in y["issues"]


def test_2025_supplement_is_registered_as_guidance_not_numeric_spec():
    import csv
    data_dir = Path(__file__).resolve().parents[2] / "vendor/adineh_v163/package/core_engine/data/indian_river"
    with (data_dir / "Source_Register.csv").open(encoding="utf-8-sig", newline="") as stream:
        sources = {row["source_id"]: row for row in csv.DictReader(stream)}
    numeric = sources["IR_NUTR_2022_STD"]
    supplement = sources["IR_SUPP_2025"]
    assert numeric["publication_year"] == "2022"
    assert "Primary numeric nutrient tables" in numeric["role_in_project"]
    assert supplement["publication_year"] == "2025"
    assert "not the numeric specification tables" in supplement["role_in_project"]


def test_standard_starter_extension_is_explicit_and_never_becomes_default_phase():
    default_day_14 = ir.resolve_phase("IR_STD_2_0_TO_3_5KG", 14)
    assert default_day_14["phase"] == "GROWER"
    extension = ir.release_guard(
        "IR_STD_2_0_TO_3_5KG", 2.4, 14, starter_extension_end_day=14
    )
    assert extension["phase"]["phase"] == "STARTER_EXTENDED"
    day_15 = ir.release_guard(
        "IR_STD_2_0_TO_3_5KG", 2.4, 15, starter_extension_end_day=14
    )
    assert day_15["phase"]["phase"] == "GROWER"
    assert "STARTER_EXTENSION_TRANSITION_REQUIRES_REVIEW" not in day_15["issues"]
