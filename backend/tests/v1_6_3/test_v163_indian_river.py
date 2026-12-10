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


def test_all_four_indian_river_profiles_have_complete_phase_and_37_nutrient_coverage():
    expected = {
        "IR_STD_LE_2KG": ["STARTER", "GROWER", "FINISHER"],
        "IR_STD_2_0_TO_3_5KG": ["STARTER", "GROWER", "FINISHER_1", "FINISHER_2"],
        "IR_STD_GT_3_5KG": ["STARTER", "GROWER", "FINISHER_1", "FINISHER_2", "FINISHER_3"],
        "IR_ALL_PLANT_1_7_TO_3_5KG": ["STARTER", "GROWER_1", "GROWER_2", "FINISHER_1", "FINISHER_2"],
    }
    for profile, phases in expected.items():
        for phase in phases:
            rows = ir.nutrient_rows(profile, phase)
            assert len(rows) == 37
            assert {r["profile_code"] for r in rows} == {profile}
            assert {r["phase_code"] for r in rows} == {phase}
            assert all(r["source_id"] and r["source_table"] and r["source_page_printed"] for r in rows)
            for row in rows:
                expected_status = (
                    "SOURCE_CONFLICT_CONVERSION"
                    if (
                        profile == "IR_STD_2_0_TO_3_5KG"
                        and phase == "FINISHER_2"
                        and row["nutrient_code"] == "AMEn"
                    )
                    else "RAW_AS_PUBLISHED"
                )
                assert row["record_status"] == expected_status


def test_indian_river_live_weight_boundaries_are_explicit_and_non_overlapping():
    assert ir.resolve_profile(2.0, profile_code="IR_STD_LE_2KG") == "IR_STD_LE_2KG"
    assert ir.resolve_profile(2.0, profile_code="IR_STD_2_0_TO_3_5KG") == "IR_STD_2_0_TO_3_5KG"
    assert ir.resolve_profile(3.5) == "IR_STD_2_0_TO_3_5KG"
    assert ir.resolve_profile(3.5001) == "IR_STD_GT_3_5KG"
    assert ir.resolve_profile(1.7, profile_kind="all_plant_protein_based") == "IR_ALL_PLANT_1_7_TO_3_5KG"
    for weight in (0, -0.1, 1.69, 3.5001):
        try:
            ir.resolve_profile(weight, profile_kind="all_plant_protein_based")
        except ValueError:
            pass
        else:
            assert False, f"out-of-domain target weight {weight} was accepted"


def test_indian_river_phase_maps_have_no_unintended_gaps_or_overlaps():
    domains = {
        "IR_STD_LE_2KG": range(0, 40),
        "IR_STD_2_0_TO_3_5KG": range(0, 61),
        "IR_STD_GT_3_5KG": range(0, 61),
        "IR_ALL_PLANT_1_7_TO_3_5KG": range(0, 61),
    }
    for profile, days in domains.items():
        for day in days:
            phase = ir.resolve_phase(profile, day)
            assert phase["profile_code"] == profile
            assert int(phase["start_day"]) <= day
            assert phase["end_day"] in ("", None) or day <= int(phase["end_day"])
    for profile, day in (("IR_STD_LE_2KG", 40),):
        try:
            ir.resolve_phase(profile, day)
        except ValueError:
            pass
        else:
            assert False, "Table 1 age domain must not be extrapolated beyond day 39"


def test_indian_river_nutrient_basis_is_preserved_across_all_profiles():
    for profile, phases in {
        "IR_STD_LE_2KG": ["STARTER", "GROWER", "FINISHER"],
        "IR_STD_2_0_TO_3_5KG": ["STARTER", "GROWER", "FINISHER_1", "FINISHER_2"],
        "IR_STD_GT_3_5KG": ["STARTER", "GROWER", "FINISHER_1", "FINISHER_2", "FINISHER_3"],
        "IR_ALL_PLANT_1_7_TO_3_5KG": ["STARTER", "GROWER_1", "GROWER_2", "FINISHER_1", "FINISHER_2"],
    }.items():
        for phase in phases:
            rows = ir.nutrient_rows(profile, phase)
            by_id = {r["nutrient_code"]: r for r in rows}
            assert by_id["AMEn"]["unit"] == "kcal/kg"
            assert "AMEn" in by_id["AMEn"]["basis"]
            assert by_id["SID_LYS"]["unit"] == "%"
            assert "SID" in by_id["SID_LYS"]["basis"]
            assert "classical available P" in by_id["AVAILABLE_PHOSPHORUS_CLASSICAL"]["basis"]
            assert by_id["CRUDE_PROTEIN"]["constraint_semantics"] == "GUIDANCE_NOT_REQUIREMENT"
