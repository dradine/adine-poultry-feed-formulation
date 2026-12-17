"""Indian River source-controlled profile adapter for Adineh v1.6.3."""
from __future__ import annotations
import csv, math
from pathlib import Path
DATA = Path(__file__).resolve().parents[2] / "vendor/adineh_v163/package/core_engine/data" / "indian_river"
PROFILES = {
    "IR_STD_LE_2KG": (0.0, 2.0, True, True, "standard_corn_wheat_soy"),
    "IR_STD_2_0_TO_3_5KG": (2.0, 3.5, True, True, "standard_corn_wheat_soy"),
    "IR_STD_GT_3_5KG": (3.5, None, False, False, "standard_corn_wheat_soy"),
    "IR_ALL_PLANT_1_7_TO_3_5KG": (1.7, 3.5, True, True, "all_plant_protein_based"),
}

def _rows(name):
    with (DATA / f"{name}.csv").open(encoding="utf-8-sig", newline="") as f: return list(csv.DictReader(f))

def resolve_profile(target_weight_kg: float, profile_code: str | None = None, profile_kind: str = "standard_corn_wheat_soy"):
    if isinstance(target_weight_kg,bool) or not isinstance(target_weight_kg,(int,float)) or not math.isfinite(target_weight_kg) or target_weight_kg<=0:
        raise ValueError("target_weight_kg must be finite and positive")
    if profile_code:
        if profile_code not in PROFILES: raise ValueError("unknown Indian River profile_code")
        lo,hi,li,ui,kind=PROFILES[profile_code]
        if kind!=profile_kind or target_weight_kg<lo or (hi is not None and (target_weight_kg>hi or (target_weight_kg==hi and not ui))) or (target_weight_kg==lo and not li):
            raise ValueError("target weight outside selected profile domain")
        return profile_code
    if profile_kind=="all_plant_protein_based":
        if not 1.7<=target_weight_kg<=3.5: raise ValueError("all-plant profile supports 1.70-3.50 kg only")
        return "IR_ALL_PLANT_1_7_TO_3_5KG"
    if profile_kind!="standard_corn_wheat_soy": raise ValueError("unsupported profile_kind")
    if target_weight_kg==2.0: raise ValueError("exactly 2.0 kg overlaps Table 1 and Table 2; explicit profile_code required")
    if target_weight_kg<2.0: return "IR_STD_LE_2KG"
    if target_weight_kg<=3.5: return "IR_STD_2_0_TO_3_5KG"
    return "IR_STD_GT_3_5KG"

def resolve_phase(profile_code: str, age_day: int):
    if profile_code not in PROFILES: raise ValueError("unknown Indian River profile_code")
    if isinstance(age_day,bool) or not isinstance(age_day,int) or age_day<0: raise ValueError("age_day must be a non-negative integer")
    matches=[]
    for r in _rows("Phase_Map"):
        if r.get("profile_code")!=profile_code: continue
        start=int(float(r["start_day"])); end=r.get("end_day","")
        if age_day>=start and (end in (None,"") or age_day<=int(float(end))): matches.append(r)
    if len(matches)!=1: raise ValueError(f"phase resolution must produce exactly one match; got {len(matches)}")
    return matches[0]

def nutrient_rows(profile_code: str, phase_code: str):
    rows=[r for r in _rows("Nutrient_Data_Long") if r["profile_code"]==profile_code and r["phase_code"]==phase_code]
    if len(rows)!=37: raise ValueError(f"expected 37 nutrient records for profile-phase; got {len(rows)}")
    return rows

def _validate_prestarter(pre_starter: dict) -> list[str]:
    issues=[]
    required={"start_day","end_day","nutrient_rows","source_id","source_version","source_locator",
              "strain_product_id","sex_basis","energy_system","aa_system","phosphorus_system","evidence_class","required_nutrient_ids"}
    if not isinstance(pre_starter,dict) or not required.issubset(pre_starter): return ["PRE_STARTER_OVERRIDE_SCHEMA_INVALID"]
    if not all(str(pre_starter.get(k,"")).strip() for k in ("source_id","source_version","source_locator","strain_product_id","sex_basis","energy_system","aa_system","phosphorus_system","evidence_class")):
        issues.append("PRE_STARTER_SOURCE_OR_SYSTEM_METADATA_MISSING")
    if not (isinstance(pre_starter["start_day"],int) and isinstance(pre_starter["end_day"],int) and 0<=pre_starter["start_day"]<=pre_starter["end_day"]<=14):
        issues.append("PRE_STARTER_AGE_RANGE_INVALID")
    rows=pre_starter.get("nutrient_rows")
    if not isinstance(rows,list) or not rows: return issues+["PRE_STARTER_NUMERIC_PROFILE_MISSING"]
    seen=set()
    for i,r in enumerate(rows):
        req={"nutrient","value","unit","basis","system_id","source_id","source_version","source_locator"}
        if not isinstance(r,dict) or not req.issubset(r): issues.append(f"PRE_STARTER_ROW_{i}_SCHEMA_INVALID"); continue
        n=str(r["nutrient"]).strip().casefold()
        if not n or n in seen: issues.append(f"PRE_STARTER_ROW_{i}_DUPLICATE_NUTRIENT")
        seen.add(n)
        v=r["value"]
        if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v<=0: issues.append(f"PRE_STARTER_ROW_{i}_VALUE_INVALID")
        if not all(str(r[k]).strip() for k in ("unit","basis","system_id","source_id","source_version","source_locator")):
            issues.append(f"PRE_STARTER_ROW_{i}_PROVENANCE_OR_UNIT_MISSING")
    required_ids=pre_starter.get("required_nutrient_ids")
    available_ids={str(r.get("nutrient", "")).strip() for r in rows if isinstance(r,dict)}
    if not isinstance(required_ids,list) or not required_ids or not set(required_ids).issubset(available_ids):
        issues.append("PRE_STARTER_REQUIRED_NUTRIENT_COVERAGE_INCOMPLETE")
    if pre_starter.get("evidence_class")!="BREEDER_APPROVED" or not pre_starter.get("approval_id") or not pre_starter.get("approved_by"):
        issues.append("PRE_STARTER_NOT_BREEDER_APPROVED_PRODUCTION_PROFILE")
    return issues

def release_guard(profile_code: str, target_weight_kg: float, age_day: int,
                  approved_additional_finisher: bool=False, pre_starter: dict | None=None,
                  starter_extension_end_day: int | None=None):
    phase=resolve_phase(profile_code,age_day); issues=[]
    if isinstance(target_weight_kg,bool) or not isinstance(target_weight_kg,(int,float)) or not math.isfinite(target_weight_kg) or target_weight_kg<=0:
        issues.append("TARGET_WEIGHT_INVALID")
    if not isinstance(approved_additional_finisher,bool): issues.append("ADDITIONAL_FINISHER_APPROVAL_INVALID")
    active_pre=False
    if pre_starter is not None:
        issues.extend(_validate_prestarter(pre_starter))
        if isinstance(pre_starter,dict) and isinstance(pre_starter.get("start_day"),int) and isinstance(pre_starter.get("end_day"),int):
            active_pre=pre_starter["start_day"]<=age_day<=pre_starter["end_day"]
            if active_pre and not issues:
                phase={"profile_code":profile_code,"phase":"PRE_STARTER","start_day":pre_starter["start_day"],
                       "end_day":pre_starter["end_day"],"source_id":pre_starter["source_id"],"source_version":pre_starter["source_version"],"override":True}
    if starter_extension_end_day is not None:
        if active_pre: issues.append("PRESTARTER_STARTER_EXTENSION_CONFLICT")
        if isinstance(starter_extension_end_day,bool) or not isinstance(starter_extension_end_day,int) or not 10<=starter_extension_end_day<=14:
            issues.append("STARTER_EXTENSION_OUT_OF_RANGE")
        elif age_day<=starter_extension_end_day and age_day>10:
            phase={"profile_code":profile_code,"phase":"STARTER_EXTENDED","start_day":0,"end_day":starter_extension_end_day,
                   "override":True,"note":"Explicit management override; numeric profile must be separately approved."}
        elif age_day==starter_extension_end_day+1:
            issues.append("STARTER_EXTENSION_TRANSITION_REQUIRES_REVIEW")
    if (target_weight_kg>2.5 or age_day>42) and profile_code in {"IR_STD_2_0_TO_3_5KG","IR_ALL_PLANT_1_7_TO_3_5KG"} and not approved_additional_finisher:
        issues.append("ADDITIONAL_FINISHER_REVIEW_REQUIRED")
    ratio=ratio_reference_guard(age_day, profile_code)
    if ratio["status"]=="BLOCKED": issues.append(ratio["reason"])
    if ratio["status"]=="REVIEW_REQUIRED": issues.append("TABLE2_FINISHER2_RATIO_SPLIT_REQUIRES_REVIEW")
    if profile_code=="IR_STD_2_0_TO_3_5KG" and phase.get("phase")=="FINISHER_2": issues.append("TABLE2_FINISHER2_ENERGY_SOURCE_CONFLICT")
    if profile_code=="IR_STD_GT_3_5KG" and phase.get("phase")!="FINISHER_3" and age_day>=52: issues.append("TABLE3_PHASE_MAPPING_CONFLICT")
    return {"status":"BLOCKED" if issues else "REVIEW_REQUIRED","phase":phase,"issues":issues,"production_approval":False}

def ideal_aa_ratio_rows(profile_code: str, age_day: int):
    """Return the source's ideal-AA ratio references for the selected Indian River schedule."""
    if isinstance(age_day,bool) or not isinstance(age_day,int) or age_day<0:
        raise ValueError("age_day must be a non-negative integer")
    if profile_code in {"IR_ALL_PLANT_1_7_TO_3_5KG", "IR_ALL_PLANT"}:
        source_profile = "IR_ALL_PLANT"
    elif profile_code in {"IR_STANDARD", "IR_STD_LE_2KG", "IR_STD_2_0_TO_3_5KG", "IR_STD_GT_3_5KG"}:
        source_profile = "IR_STANDARD"
    else:
        raise ValueError("unknown Indian River ratio profile")
    matches=[]
    for row in _rows("AA_Ratios"):
        if row.get("profile_code") != source_profile:
            continue
        start=int(row["phase_start_day"])
        end=row.get("phase_end_day","")
        if age_day>=start and (not end or age_day<=int(end)):
            matches.append(row)
    return matches

def ratio_reference_guard(age_day: int, profile_code: str = "IR_STANDARD"):
    if isinstance(age_day,bool) or not isinstance(age_day,int) or age_day<0: raise ValueError("age_day must be non-negative integer")
    if profile_code == "IR_ALL_PLANT_1_7_TO_3_5KG":
        return {"status":"REFERENCE_ONLY","reason":"ALL_PLANT_HAS_ITS_OWN_FIVE_PHASE_IDEAL_AA_RATIO_SCHEDULE"}
    if profile_code not in {"IR_STANDARD", "IR_STD_LE_2KG", "IR_STD_2_0_TO_3_5KG", "IR_STD_GT_3_5KG"}:
        raise ValueError("unknown Indian River ratio profile")
    if age_day==52: return {"status":"BLOCKED","reason":"STANDARD_IDEAL_AA_RATIO_DAY_52_GAP"}
    if age_day>52: return {"status":"REVIEW_REQUIRED","reason":"TABLE2_FINISHER2_RATIO_SPLIT_REQUIRES_REVIEW"}
    return {"status":"REFERENCE_ONLY","reason":"IDEAL_AA_RATIO_IS_NOT_DEFAULT_HARD_MINIMUM"}

def metadata():
    return {"strain_id":"INDIAN_RIVER","is_proxy":False,"numeric_nutrition_spec_version":"2022",
            "supporting_guidance_version":"2025","sex_basis":"as_hatched","amino_acid_basis":"SID",
            "energy_system":"AMEn","phosphorus_system":"CLASSICAL_AVAILABLE",
            "growth_engine":"DISABLED_NO_INDIAN_RIVER_GOMPERTZ_PROFILE","performance_engine":"REFERENCE_ONLY_18_SPOT_CHECKS"}
