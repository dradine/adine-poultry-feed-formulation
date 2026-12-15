"""Phase-aware LP integration with explicit source/constraint semantics and independent validation."""
from __future__ import annotations
from dataclasses import dataclass, replace
from typing import Mapping, Sequence
import csv, math
from pathlib import Path
from .formulation import Ingredient, NutrientConstraint, NutrientMeta, RatioConstraint, solve_least_cost
from .validator import validate_formula
from . import indian_river

class PhaseFormulationError(ValueError): pass


# The source CSV's "basis" field preserves breeder wording and combines the
# physical feed basis with nutrient-system labels. Normalize only exact audited
# strings; never pass composite prose into the solver as a basis/system ID.
_INDIAN_RIVER_SOURCE_BASIS = {
    "AMEn; as-fed feed": ("as-fed", "AMEn"),
    "SID, as-fed diet": ("as-fed", "SID"),
    "as-fed diet": ("as-fed", "not_applicable"),
    "total, as-fed diet": ("as-fed", "not_applicable"),
    "classical available P, as-fed diet": ("as-fed", "AVAILABLE_CLASSICAL"),
    "minimum in complete feed; ingredient contribution included": ("as-fed", "not_applicable"),
    "supplemented amount per kg complete feed": ("as-fed", "not_applicable"),
}


def _source_basis_metadata(source_basis: str) -> tuple[str, str]:
    try:
        return _INDIAN_RIVER_SOURCE_BASIS[source_basis]
    except (KeyError, TypeError) as exc:
        raise PhaseFormulationError(
            f"unsupported Indian River source basis/system wording: {source_basis!r}"
        ) from exc


@dataclass(frozen=True)
class PhaseSolveReport:
    phase_code: str
    profile_id: str
    solver_result: object
    validator_report: object | None
    status: str
    production_eligible: bool = False
    provenance: Mapping | None = None


def _read_ir_rows(profile_code: str, phase_code: str):
    path=Path(indian_river.DATA)/"Nutrient_Data_Long.csv"
    with path.open(encoding="utf-8-sig",newline="") as f: all_rows=list(csv.DictReader(f))
    return [r for r in all_rows if r['profile_code']==profile_code and r['phase_code']==phase_code]


def build_indian_river_constraints(profile_code: str, phase_code: str,
                                   policy: Mapping[str, Mapping[str, object]]) -> tuple[list[NutrientConstraint], dict]:
    """Map source rows to LP only after explicit, auditable semantic policy is supplied.

    policy[nutrient_code] = {mode: EXCLUDE|MINIMUM|MAXIMUM|BAND|TARGET_BAND|EXACT,
      tolerance?: number, approval_id?: str, approved_by?: str, reason?: str}.
    TARGET_REFERENCE/SPECIFICATION_REFERENCE require explicit approval metadata.
    ADDED_AMOUNT is excluded from ingredient LP and belongs to premix/dosing logic.
    """
    rows=_read_ir_rows(profile_code,phase_code)
    if not rows: raise PhaseFormulationError("no source rows for selected Indian River profile/phase")
    if not isinstance(policy,Mapping): raise PhaseFormulationError("explicit nutrient policy mapping is required")
    constraints=[]; metadata={}; seen=set()
    for r in rows:
        code=r['nutrient_code']
        if code in seen: raise PhaseFormulationError(f"duplicate source nutrient {code}")
        seen.add(code)
        p=policy.get(code)
        if p is None: raise PhaseFormulationError(f"explicit policy missing for {code}; do not auto-convert source references to hard constraints")
        mode=str(p.get('mode','')).upper()
        if mode=='EXCLUDE': continue
        sem=r['constraint_semantics']
        if sem=='GUIDANCE_NOT_REQUIREMENT': raise PhaseFormulationError(f"{code} is guidance, not a requirement; cannot be a hard LP constraint")
        if sem in {'SPECIFICATION_REFERENCE','TARGET_REFERENCE','ADDED_AMOUNT'}:
            if not all(str(p.get(k,'')).strip() for k in ('approval_id','approved_by','reason')):
                raise PhaseFormulationError(f"{code} requires approval_id, approved_by and reason to become an LP constraint")
        value=float(r['value']) if r.get('value') not in ('',None) else None
        lo=float(r['min_value']) if r.get('min_value') not in ('',None) else None
        hi=float(r['max_value']) if r.get('max_value') not in ('',None) else None
        if sem=='ADDED_AMOUNT' and mode=='EXACT':
            if value is None: raise PhaseFormulationError(f"{code} has no source value for EXACT premix amount")
            lo,hi=value,value
        elif mode=='MINIMUM':
            if value is None: raise PhaseFormulationError(f"{code} has no source value for MINIMUM")
            lo,hi=value,None
        elif mode=='MAXIMUM':
            if value is None: raise PhaseFormulationError(f"{code} has no source value for MAXIMUM")
            lo,hi=None,value
        elif mode=='BAND':
            if sem not in {'RANGE','ADDED_AMOUNT'}: raise PhaseFormulationError(f"{code} BAND requires a source RANGE or an added-amount target with tolerance")
            if sem=='RANGE' and (lo is None or hi is None): raise PhaseFormulationError(f"{code} BAND requires source RANGE with min and max")
            if sem=='ADDED_AMOUNT':
                if value is None: raise PhaseFormulationError(f"{code} added amount requires source value")
                tol=p.get('tolerance')
                if isinstance(tol,bool) or not isinstance(tol,(int,float)) or not math.isfinite(tol) or tol<0:
                    raise PhaseFormulationError(f"{code} added amount BAND requires finite non-negative tolerance")
                lo=max(0.0,value-float(tol)); hi=value+float(tol)
        elif mode=='TARGET_BAND':
            if value is None: raise PhaseFormulationError(f"{code} TARGET_BAND requires source target value")
            tol=p.get('tolerance')
            if isinstance(tol,bool) or not isinstance(tol,(int,float)) or not math.isfinite(tol) or tol<0:
                raise PhaseFormulationError(f"{code} TARGET_BAND requires finite non-negative tolerance")
            lo=max(0.0,value-float(tol)); hi=value+float(tol)
        else:
            raise PhaseFormulationError(f"unsupported or missing policy mode for {code}: {mode!r}")
        normalized_basis, system_id = _source_basis_metadata(r['basis'])
        c=NutrientConstraint(code,lo,hi,r['unit'],normalized_basis,system_id)
        constraints.append(c)
        metadata[code]={"source_id":r['source_id'],"source_table":r['source_table'],"source_page":r['source_page_printed'],
                        "record_status":r['record_status'],"constraint_semantics":sem,
                        "source_basis_wording":r['basis'],"normalized_basis":normalized_basis,"system_id":system_id,
                        "constraint_route":"PREMIX_DOSING" if sem=='ADDED_AMOUNT' else "COMPLETE_FEED",
                        "policy":dict(p)}
    if not constraints: raise PhaseFormulationError("policy excluded all nutrients; no LP constraints remain")
    return constraints,metadata


def build_custom_phase_constraints(profile: Mapping[str, object]) -> tuple[list[NutrientConstraint], dict]:
    """Build constraints from an explicitly sourced Pre-Starter/Starter profile.

    No built-in numeric Pre-Starter target is assumed. The profile must declare its
    genotype, sex, age, AME/AMEn, AA and phosphorus systems, source and numeric targets.
    """
    required={"profile_id","phase_code","strain_product_id","sex_basis","start_day","end_day",
              "source_id","source_version","source_locator","evidence_class","energy_system","aa_system",
              "phosphorus_system","nutrient_rows"}
    missing=required-set(profile)
    if missing: raise PhaseFormulationError(f"custom phase profile missing {sorted(missing)}")
    if profile['phase_code'] not in {"PRE_STARTER","STARTER","STARTER_EXTENDED"}:
        raise PhaseFormulationError("custom profile phase must be PRE_STARTER/STARTER/STARTER_EXTENDED")
    if not (isinstance(profile['start_day'],int) and isinstance(profile['end_day'],int) and 0<=profile['start_day']<=profile['end_day']<=14):
        raise PhaseFormulationError("young-chick custom phase age window must be integer days within 0-14")
    if not all(str(profile[k]).strip() for k in ("profile_id","strain_product_id","sex_basis","source_id","source_version","source_locator","energy_system","aa_system","phosphorus_system")):
        raise PhaseFormulationError("custom profile identity/source/system fields cannot be blank")
    if profile["evidence_class"] == "BREEDER_APPROVED":
        if not (profile.get("approval_id") and profile.get("approved_by")):
            raise PhaseFormulationError("BREEDER_APPROVED custom profile requires approval_id and approved_by")
        required_ids=profile.get("required_nutrient_ids")
        if not isinstance(required_ids,list) or not required_ids:
            raise PhaseFormulationError("BREEDER_APPROVED custom profile requires non-empty required_nutrient_ids")
    if not isinstance(profile['nutrient_rows'],list) or not profile['nutrient_rows']:
        raise PhaseFormulationError("custom profile requires numeric nutrient_rows")
    constraints=[]; metadata={}; seen=set()
    for i,r in enumerate(profile['nutrient_rows']):
        req={"nutrient_id","minimum_per_kg","maximum_per_kg","unit","basis","system_id","source_id","source_version","source_locator"}
        if not isinstance(r,Mapping) or not req.issubset(r): raise PhaseFormulationError(f"nutrient_rows[{i}] schema incomplete")
        n=str(r['nutrient_id']).strip()
        if not n or n in seen: raise PhaseFormulationError(f"duplicate/blank nutrient_id {n!r}")
        seen.add(n)
        lo=r['minimum_per_kg']; hi=r['maximum_per_kg']
        if lo is None and hi is None: raise PhaseFormulationError(f"{n} requires minimum or maximum")
        for v in (lo,hi):
            if v is not None and (isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v<0):
                raise PhaseFormulationError(f"{n} contains invalid bound")
        if lo is not None and hi is not None and lo>hi: raise PhaseFormulationError(f"{n} min exceeds max")
        c=NutrientConstraint(n,lo,hi,str(r['unit']),str(r['basis']),str(r['system_id']))
        constraints.append(c)
        metadata[n]={"source_id":r['source_id'],"source_version":r['source_version'],"source_locator":r['source_locator']}
    if profile["evidence_class"] == "BREEDER_APPROVED":
        required_ids=set(profile.get("required_nutrient_ids", []))
        if not required_ids or not required_ids.issubset(seen):
            raise PhaseFormulationError("BREEDER_APPROVED profile required_nutrient_ids are missing from numeric constraints")
    return constraints,metadata



def solve_indian_river_phase(*, target_weight_kg: float, age_day: int, ingredients: Sequence[Ingredient],
                             policy: Mapping[str, Mapping[str, object]], profile_code: str | None=None,
                             profile_kind: str="standard_corn_wheat_soy", starter_extension_end_day: int | None=None,
                             run_mode: str="SCENARIO", approval_id: str | None=None,
                             approved_by: str | None=None, required_nutrient_ids: Sequence[str]=()) -> PhaseSolveReport:
    """Resolve Indian River phase by target weight and age, then LP-solve and independently validate."""
    code=indian_river.resolve_profile(target_weight_kg,profile_code,profile_kind)
    guard=indian_river.release_guard(code,target_weight_kg,age_day,starter_extension_end_day=starter_extension_end_day)
    if guard["status"]=="BLOCKED":
        raise PhaseFormulationError(f"Indian River phase release guard blocked: {guard['issues']}")
    resolved_phase=guard["phase"]["phase"]
    source_phase="STARTER" if resolved_phase=="STARTER_EXTENDED" else resolved_phase
    source_id="IR_NUTR_2022_AP" if code=="IR_ALL_PLANT_1_7_TO_3_5KG" else "IR_NUTR_2022_STD"
    constraints,policy_provenance=build_indian_river_constraints(code,source_phase,policy)
    report=solve_phase_formula(profile_id=code,phase_code=resolved_phase,source_id=source_id,source_version="2022",
       ingredients=ingredients,constraints=constraints,run_mode=run_mode,evidence_class="BREEDER_SPECIFICATION_REFERENCE",
       approval_id=approval_id,approved_by=approved_by,required_nutrient_ids=required_nutrient_ids)
    provenance=dict(report.provenance or {})
    provenance.update({"target_weight_kg":target_weight_kg,"age_day":age_day,"source_phase_code":source_phase,
                       "phase_resolution":guard["phase"],"release_guard_status":guard["status"],
                       "policy_rows":len(policy_provenance)})
    return PhaseSolveReport(report.phase_code,report.profile_id,report.solver_result,report.validator_report,
                            report.status,False,provenance)


def solve_custom_young_phase(*, profile: Mapping[str, object], age_day: int, ingredients: Sequence[Ingredient],
                             run_mode: str="SCENARIO") -> PhaseSolveReport:
    """Solve a sourced custom Pre-Starter/Starter profile after validating its age window."""
    if not isinstance(profile,Mapping): raise PhaseFormulationError("custom phase profile must be a mapping")
    if isinstance(age_day,bool) or not isinstance(age_day,int): raise PhaseFormulationError("age_day must be an integer")
    constraints,metadata=build_custom_phase_constraints(profile)
    if age_day<int(profile["start_day"]) or age_day>int(profile["end_day"]):
        raise PhaseFormulationError("age_day is outside the custom young-phase profile window")
    report=solve_phase_formula(profile_id=str(profile["profile_id"]),phase_code=str(profile["phase_code"]),
       source_id=str(profile["source_id"]),source_version=str(profile["source_version"]),ingredients=ingredients,
       constraints=constraints,run_mode=run_mode,evidence_class=str(profile["evidence_class"]),
       approval_id=profile.get("approval_id"),approved_by=profile.get("approved_by"),
       required_nutrient_ids=profile.get("required_nutrient_ids",()))
    provenance=dict(report.provenance or {})
    provenance.update({"age_day":age_day,"start_day":profile["start_day"],"end_day":profile["end_day"],
                       "strain_product_id":profile["strain_product_id"],"sex_basis":profile["sex_basis"],
                       "nutrient_source_records":metadata})
    return PhaseSolveReport(report.phase_code,report.profile_id,report.solver_result,report.validator_report,
                            report.status,False,provenance)

def _independent_validate(result, ingredients: Sequence[Ingredient], constraints: Sequence[NutrientConstraint],
                          ratios: Sequence[RatioConstraint]):
    if result.status not in {"OPTIMAL","OPTIMAL_SCENARIO"}: return None
    nutrient_map={i.ingredient_id:dict(i.nutrients_per_kg) for i in ingredients}
    nutrient_meta={i.ingredient_id:dict(i.nutrient_metadata or {}) for i in ingredients}
    c_map={c.nutrient_id:(c.minimum_per_kg,c.maximum_per_kg) for c in constraints}
    c_meta={c.nutrient_id:NutrientMeta(c.unit,c.basis,c.system_id) for c in constraints}
    ratio_tuples=tuple((r.numerator_nutrient_id,r.denominator_nutrient_id,r.minimum_ratio/r.ratio_scale,r.denominator_minimum,
                        r.maximum_ratio/r.ratio_scale if r.maximum_ratio is not None else None) for r in ratios)
    ratio_meta={f"{r.numerator_nutrient_id}/{r.denominator_nutrient_id}": {
        "numerator": {"unit":r.numerator_unit,"basis":r.numerator_basis,"system_id":r.numerator_system_id},
        "denominator": {"unit":r.denominator_unit,"basis":r.denominator_basis,"system_id":r.denominator_system_id},
    } for r in ratios if r.numerator_unit is not None}
    report = validate_formula(
        result.inclusion_fraction,
        nutrient_map,
        c_map,
        inclusion_bounds={i.ingredient_id:(i.min_inclusion,i.max_inclusion) for i in ingredients},
        ratio_constraints=ratio_tuples,
        nutrient_metadata=nutrient_meta,
        constraint_metadata=c_meta,
        require_metadata=True,
        ratio_metadata=ratio_meta,
    )
    errors = list(report.errors)
    ingredient_ids = {i.ingredient_id for i in ingredients}
    if set(result.inclusion_fraction) == ingredient_ids:
        currencies = {i.cost_currency for i in ingredients}
        currency_values_valid = (
            len(currencies) == 1
            and all(isinstance(value, str) and value.strip() for value in currencies)
            and isinstance(result.cost_currency, str)
            and bool(result.cost_currency.strip())
            and result.cost_currency in currencies
        )
        if not currency_values_valid:
            errors.append("independent cost validation: ingredient/result currency mismatch or blank currency")
        recomputed_cost = 0.0
        cost_inputs_valid = True
        for item in ingredients:
            cost = item.cost_per_kg
            if (
                isinstance(cost, bool)
                or not isinstance(cost, (int, float))
                or not math.isfinite(cost)
                or cost < 0
            ):
                errors.append(f"independent cost validation: invalid price for {item.ingredient_id}")
                cost_inputs_valid = False
                continue
            recomputed_cost += result.inclusion_fraction[item.ingredient_id] * float(cost)
        if not math.isfinite(recomputed_cost):
            errors.append("independent cost validation: recomputed cost is non-finite")
            cost_inputs_valid = False
        reported_cost = result.objective_cost_per_kg
        if (
            reported_cost is None
            or isinstance(reported_cost, bool)
            or not isinstance(reported_cost, (int, float))
            or not math.isfinite(reported_cost)
            or reported_cost < 0
        ):
            errors.append("independent cost validation: solver-reported feed cost is invalid")
        elif cost_inputs_valid and abs(float(reported_cost) - recomputed_cost) > 1e-8 * max(1.0, abs(recomputed_cost)):
            errors.append("independent cost validation: solver-reported feed cost differs from recomputed cost")
        cap = result.cost_cap_per_kg
        if cap is not None:
            if isinstance(cap, bool) or not isinstance(cap, (int, float)) or not math.isfinite(cap) or cap < 0:
                errors.append("independent cost validation: configured cost cap is invalid")
            elif cost_inputs_valid and recomputed_cost > float(cap) + 1e-8 * max(1.0, abs(float(cap))):
                errors.append("independent cost validation: recomputed feed cost exceeds configured cost cap")
        if result.objective_name == "MIN_COST":
            objective_value = result.objective_value
            if (
                objective_value is None
                or isinstance(objective_value, bool)
                or not isinstance(objective_value, (int, float))
                or not math.isfinite(objective_value)
                or (cost_inputs_valid and abs(float(objective_value) - recomputed_cost) > 1e-8 * max(1.0, abs(recomputed_cost)))
            ):
                errors.append("independent cost validation: MIN_COST objective does not equal recomputed feed cost")
    else:
        errors.append("independent cost validation: inclusion vector does not match ingredient snapshot")
    return replace(report, passed=not errors, errors=tuple(errors))


def solve_phase_formula(*, profile_id: str, phase_code: str, source_id: str, source_version: str,
                        ingredients: Sequence[Ingredient], constraints: Sequence[NutrientConstraint],
                        ratio_constraints: Sequence[RatioConstraint]=(), run_mode: str="SCENARIO",
                        evidence_class: str="RESEARCH_REFERENCE_ONLY", approval_id: str | None=None,
                        approved_by: str | None=None, required_nutrient_ids: Sequence[str]=()) -> PhaseSolveReport:
    if not all(str(x).strip() for x in (profile_id,phase_code,source_id,source_version)):
        raise PhaseFormulationError("phase identity and source provenance are mandatory")
    if run_mode not in {"SCENARIO", "OPERATIONAL"}:
        raise PhaseFormulationError("run_mode must be SCENARIO or OPERATIONAL")
    if run_mode == "OPERATIONAL":
        if evidence_class != "BREEDER_APPROVED" or not approval_id or not approved_by:
            raise PhaseFormulationError("operational phase solve requires BREEDER_APPROVED evidence plus approval_id and approved_by")
        if not required_nutrient_ids or not set(required_nutrient_ids).issubset({c.nutrient_id for c in constraints}):
            raise PhaseFormulationError("operational phase solve must include every approved required_nutrient_id constraint")
    if not constraints and not ratio_constraints: raise PhaseFormulationError("phase formulation requires constraints")
    solver=solve_least_cost(list(ingredients),list(constraints),ratio_constraints=list(ratio_constraints),run_mode=run_mode)
    independent=_independent_validate(solver,ingredients,constraints,ratio_constraints)
    if solver.status in {"OPTIMAL","OPTIMAL_SCENARIO"} and independent and independent.passed:
        status="SOLVER_AND_INDEPENDENT_VALIDATOR_PASS"
    elif solver.status in {"OPTIMAL","OPTIMAL_SCENARIO"}:
        status="INDEPENDENT_VALIDATION_FAILED"
    else:
        status=solver.status
    return PhaseSolveReport(phase_code,profile_id,solver,independent,status,False,
        {"source_id":source_id,"source_version":source_version,"evidence_class":evidence_class,
         "approval_id":approval_id,"approved_by":approved_by,"required_nutrient_ids":list(required_nutrient_ids),
         "constraint_count":len(constraints),"ratio_count":len(ratio_constraints)})
