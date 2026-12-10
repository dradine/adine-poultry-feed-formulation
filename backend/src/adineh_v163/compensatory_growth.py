"""Compensatory-growth engines for Adineh.

Two intentionally separate layers are provided:
1) mechanistic protein-deposition model restored from the v0.2 design;
2) legacy weight-gap scenario calculator retained for backwards compatibility.

The mechanistic coefficients are NOT defaulted. cmax and tau_on require longitudinal
body-protein/deposition data and independent flock/farm validation. No function in
this module grants production approval.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Mapping, Sequence
import math


class CompensatoryGrowthError(ValueError):
    pass


def _finite(name: str, value: float, *, minimum: float | None = None, strict: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise CompensatoryGrowthError(f"{name} must be finite numeric")
    value = float(value)
    if minimum is not None and (value <= minimum if strict else value < minimum):
        op = ">" if strict else ">="
        raise CompensatoryGrowthError(f"{name} must be {op} {minimum}")
    return value


def evaluate_mechanistic_compensation(
    *,
    bp_potential_kg: float,
    bp_actual_kg: float,
    refeed_days: float,
    tau_on_days: float,
    cmax_per_day: float,
    bpd_base_g_day: float,
    bpd_cap_g_day: float,
    aa_limit_g_day: float,
    energy_limit_g_day: float,
    physiology_cap_g_day: float,
    parameter_source_id: str | None = None,
    parameter_version: str | None = None,
    calibration_id: str | None = None,
    calibration_record: Mapping[str, object] | None = None,
) -> dict:
    """Evaluate the v0.2 bounded protein-gap recovery structure.

    BP inputs are kg body protein; BPD and all caps are g protein/day;
    cmax is day^-1; tau_on and refeed_days are days.
    """
    bp_p = _finite("bp_potential_kg", bp_potential_kg, minimum=0)
    bp_a = _finite("bp_actual_kg", bp_actual_kg, minimum=0)
    refeed = _finite("refeed_days", refeed_days, minimum=0)
    tau = _finite("tau_on_days", tau_on_days, minimum=0, strict=True)
    cmax = _finite("cmax_per_day", cmax_per_day, minimum=0)
    base = _finite("bpd_base_g_day", bpd_base_g_day, minimum=0)
    extra_cap = _finite("bpd_cap_g_day", bpd_cap_g_day, minimum=0)
    aa_cap = _finite("aa_limit_g_day", aa_limit_g_day, minimum=0)
    energy_cap = _finite("energy_limit_g_day", energy_limit_g_day, minimum=0)
    phys_cap = _finite("physiology_cap_g_day", physiology_cap_g_day, minimum=0)

    gap_kg = max(0.0, bp_p - bp_a)
    activation = 1.0 - math.exp(-refeed / tau)
    raw_extra = cmax * gap_kg * 1000.0 * activation  # kg -> g; cmax is day^-1
    available_extra_cap = max(0.0, extra_cap - base)
    extra_before_limits = min(raw_extra, available_extra_cap)
    proposed = base + extra_before_limits
    limiting_caps = {"BPD_CAP": extra_cap, "AA_LIMIT": aa_cap, "ENERGY_LIMIT": energy_cap, "PHYSIOLOGY_CAP": phys_cap}
    limiting_name = min(limiting_caps, key=limiting_caps.get)
    limiting_value = limiting_caps[limiting_name]
    active_cap = limiting_name if proposed >= limiting_value - 1e-12 else "NONE"
    final_bpd = min(proposed, aa_cap, energy_cap, phys_cap)
    blocked=min(aa_cap, energy_cap, phys_cap, extra_cap) + 1e-12 < base
    calibration_valid=False
    if isinstance(calibration_record,Mapping):
        params=calibration_record.get("parameters",{})
        try:
            calibration_valid=(calibration_record.get("status")=="FITTED_RESEARCH_ONLY_REQUIRES_EXPERT_REVIEW"
                and isinstance(params,Mapping)
                and math.isclose(float(params.get("cmax_per_day",float("nan"))),cmax,rel_tol=1e-8,abs_tol=1e-10)
                and math.isclose(float(params.get("tau_on_days",float("nan"))),tau,rel_tol=1e-8,abs_tol=1e-10))
        except (TypeError,ValueError):
            calibration_valid=False
    if blocked:
        status="BLOCKED_BASE_EXCEEDS_BIOLOGICAL_CAP"
    elif calibration_valid:
        status="CALIBRATION_RECORD_PARAMETER_MATCH_SCOPE_UNVERIFIED"
    else:
        status="SCENARIO_ONLY_UNCALIBRATED"
    return {
        "status": status,
        "protein_gap_kg": gap_kg,
        "refeed_activation": activation,
        "raw_extra_bpd_g_day": raw_extra,
        "bpd_cap_headroom_g_day": available_extra_cap,
        "extra_bpd_before_biological_limits_g_day": extra_before_limits,
        "proposed_bpd_g_day": proposed,
        "actual_bpd_g_day": final_bpd,
        "actual_extra_bpd_g_day": max(0.0, final_bpd - base),
        "active_biological_limit": active_cap,
        "limiting_cap_g_day": limiting_value,
        "units": {"bp": "kg", "bpd": "g/day", "cmax": "1/day", "time": "day"},
        "parameter_provenance": {"source_id": parameter_source_id, "version": parameter_version, "calibration_id": calibration_id,
                                  "calibration_record_valid":calibration_valid},
        "production_eligible": False,
        "release_note": "This calculation is not a ration recommendation; biological calibration and independent farm validation remain mandatory.",
    }


def _mechanistic_prediction(row: Mapping[str, float], cmax: float, tau: float) -> float:
    gap = max(0.0, float(row["bp_potential_kg"]) - float(row["bp_actual_kg"]))
    activation = 1.0 - math.exp(-float(row["refeed_days"]) / tau)
    base = float(row["bpd_base_g_day"])
    extra_cap = max(0.0, float(row["bpd_cap_g_day"]) - base)
    extra = min(cmax * gap * 1000.0 * activation, extra_cap)
    return min(base + extra, float(row["aa_limit_g_day"]), float(row["energy_limit_g_day"]), float(row["physiology_cap_g_day"]))


def calibrate_mechanistic_parameters(
    train_rows: Sequence[Mapping[str, object]],
    validation_rows: Sequence[Mapping[str, object]],
    *,
    parameter_bounds: Mapping[str, tuple[float, float]],
) -> dict:
    """Fit cmax/tau_on using observed body-protein deposition; requires flock holdout.

    This is deliberately unusable with body-weight-only datasets. The source schema
    must contain actual/potential body protein and measured/derived BPD plus limits.
    """
    required = {"farm_id", "flock_id", "strain_product_id", "sex_basis", "protocol_id", "age_day",
                "bp_potential_model_id", "bp_potential_source_id", "bpd_base_model_id", "aa_limit_model_id",
                "energy_limit_model_id", "physiology_cap_model_id", "body_protein_method",
                "bp_potential_kg", "bp_actual_kg", "refeed_days", "bpd_base_g_day", "bpd_cap_g_day",
                "aa_limit_g_day", "energy_limit_g_day", "physiology_cap_g_day", "observed_bpd_g_day"}
    if len(train_rows) < 8 or len(validation_rows) < 2:
        raise CompensatoryGrowthError("at least 8 training and 2 holdout observations are required")
    for label, rows in (("train", train_rows), ("validation", validation_rows)):
        for i, row in enumerate(rows):
            missing = required - set(row)
            if missing:
                raise CompensatoryGrowthError(f"{label}[{i}] missing fields: {sorted(missing)}")
            if not all(str(row[k]).strip() for k in ("farm_id","flock_id","strain_product_id","sex_basis","protocol_id",
                    "bp_potential_model_id","bp_potential_source_id","bpd_base_model_id","aa_limit_model_id",
                    "energy_limit_model_id","physiology_cap_model_id","body_protein_method")):
                raise CompensatoryGrowthError(f"{label}[{i}] requires farm/flock, strain, protocol, body-protein method and all model/source IDs")
            if isinstance(row["age_day"],bool) or not isinstance(row["age_day"],int) or row["age_day"]<1:
                raise CompensatoryGrowthError(f"{label}[{i}].age_day must be a positive integer")
            for k in required - {"farm_id", "flock_id", "strain_product_id", "sex_basis", "protocol_id", "age_day",
                    "bp_potential_model_id","bp_potential_source_id","bpd_base_model_id","aa_limit_model_id",
                    "energy_limit_model_id","physiology_cap_model_id","body_protein_method"}:
                _finite(f"{label}[{i}].{k}", row[k], minimum=0)
    scope_fields=("strain_product_id","sex_basis","protocol_id","bp_potential_model_id","bp_potential_source_id",
                  "bpd_base_model_id","aa_limit_model_id","energy_limit_model_id","physiology_cap_model_id","body_protein_method")
    scope_train={tuple(str(r[k]) for k in scope_fields) for r in train_rows}
    scope_val={tuple(str(r[k]) for k in scope_fields) for r in validation_rows}
    if len(scope_train)!=1 or scope_train!=scope_val:
        raise CompensatoryGrowthError("strain/sex/restriction-protocol scope mismatch between train and holdout")
    train_flocks = {(str(r["farm_id"]), str(r["flock_id"])) for r in train_rows}
    val_flocks = {(str(r["farm_id"]), str(r["flock_id"])) for r in validation_rows}
    train_farms = {str(r["farm_id"]) for r in train_rows}
    val_farms = {str(r["farm_id"]) for r in validation_rows}
    if train_farms & val_farms:
        raise CompensatoryGrowthError("farm leakage: validation farms must be fully held out from training")
    if train_flocks & val_flocks:
        raise CompensatoryGrowthError("flock leakage: validation flocks must be disjoint from training flocks")
    if len(train_flocks) < 2:
        raise CompensatoryGrowthError("training data must contain at least two independent farm/flock units")
    for label, rows in (("train",train_rows),("validation",validation_rows)):
        for i,row in enumerate(rows):
            caps=(float(row["bpd_cap_g_day"]),float(row["aa_limit_g_day"]),float(row["energy_limit_g_day"]),float(row["physiology_cap_g_day"]))
            if float(row["bpd_base_g_day"])>min(caps)+1e-9:
                raise CompensatoryGrowthError(f"{label}[{i}] baseline BPD exceeds a biological cap")
    gaps={round(float(r["bp_potential_kg"])-float(r["bp_actual_kg"]),6) for r in train_rows}
    refeed={round(float(r["refeed_days"]),6) for r in train_rows}
    if len(gaps)<3 or len(refeed)<3:
        raise CompensatoryGrowthError("cmax/tau identifiability requires at least three distinct protein gaps and refeeding durations")
    if len({str(r["farm_id"]) for r in validation_rows}) < 1:
        raise CompensatoryGrowthError("a separate holdout farm is required")
    if not isinstance(parameter_bounds, Mapping) or set(parameter_bounds)!={"cmax_per_day","tau_on_days"}:
        raise CompensatoryGrowthError("parameter_bounds must explicitly define cmax_per_day and tau_on_days")
    bounds=[]
    for key in ("cmax_per_day","tau_on_days"):
        pair=parameter_bounds[key]
        if not isinstance(pair,(tuple,list)) or len(pair)!=2:
            raise CompensatoryGrowthError(f"{key} bounds must be a (lower, upper) pair")
        lo=_finite(f"{key} lower bound",pair[0],minimum=0,strict=(key=="tau_on_days"))
        hi=_finite(f"{key} upper bound",pair[1],minimum=0,strict=True)
        if hi<=lo: raise CompensatoryGrowthError(f"{key} upper bound must exceed lower bound")
        bounds.append((lo,hi))
    try:
        import numpy as np
        from scipy.optimize import least_squares
    except Exception as exc:
        raise RuntimeError("numpy and scipy are required for calibration") from exc

    def residual(params, rows):
        cmax, tau = params
        return np.asarray([_mechanistic_prediction(r, cmax, tau) - float(r["observed_bpd_g_day"]) for r in rows])
    lower=[x[0] for x in bounds]; upper=[x[1] for x in bounds]
    x0=[max(lower[0]+1e-10,(lower[0]+upper[0])/2), math.sqrt(lower[1]*upper[1])]
    fit = least_squares(lambda p: residual(p, train_rows), x0=x0, bounds=(lower,upper), loss="soft_l1")
    if not fit.success or not all(math.isfinite(float(x)) for x in fit.x):
        raise CompensatoryGrowthError("mechanistic parameter optimizer failed to converge")
    cmax, tau = map(float, fit.x)
    tr = residual([cmax, tau], train_rows)
    va = residual([cmax, tau], validation_rows)
    metrics = lambda x: {"n": int(len(x)), "mae_g_day": float(np.mean(np.abs(x))), "rmse_g_day": float(np.sqrt(np.mean(x*x))), "bias_g_day": float(np.mean(x))}
    boundary_solution=any(abs(float(x)-lo)<=1e-6*max(1.0,abs(lo)) or abs(float(x)-hi)<=1e-6*max(1.0,abs(hi))
                          for x,(lo,hi) in zip(fit.x,bounds))
    baseline_train=np.asarray([float(r["bpd_base_g_day"])-float(r["observed_bpd_g_day"]) for r in train_rows])
    baseline_holdout=np.asarray([float(r["bpd_base_g_day"])-float(r["observed_bpd_g_day"]) for r in validation_rows])
    scope=next(iter(scope_train))
    scope_dict=dict(zip(scope_fields,scope))
    return {
        "status": "BOUNDARY_SOLUTION_REQUIRES_REVIEW" if boundary_solution else "FITTED_RESEARCH_ONLY_REQUIRES_EXPERT_REVIEW",
        "parameters": {"cmax_per_day": cmax, "tau_on_days": tau},
        "parameter_search_bounds": {"cmax_per_day":list(bounds[0]),"tau_on_days":list(bounds[1])},
        "scope":scope_dict,
        "training_metrics": metrics(tr), "holdout_metrics": metrics(va),
        "training_baseline_metrics":metrics(baseline_train),"holdout_baseline_metrics":metrics(baseline_holdout),
        "training_flocks": sorted([f"{a}/{b}" for a,b in train_flocks]), "holdout_flocks": sorted([f"{a}/{b}" for a,b in val_flocks]),
        "training_farms": sorted(train_farms), "holdout_farms": sorted(val_farms),
        "production_eligible": False,
        "note": "Fit requires actual body-protein observations; body-weight-only published studies cannot identify these parameters.",
    }



def evaluate_compensation_from_growth_profile(
    *, strain_product_id: str, sex: str, age_day: int, bp_actual_kg: float,
    refeed_days: float, tau_on_days: float, cmax_per_day: float,
    bpd_cap_g_day: float, aa_limit_g_day: float, energy_limit_g_day: float,
    physiology_cap_g_day: float, protocol_id: str | None=None,
    parameter_source_id: str | None=None, parameter_version: str | None=None,
    calibration_id: str | None=None, calibration_record: Mapping[str, object] | None=None,
    model_lineage: Mapping[str, str] | None=None,
) -> dict:
    """Connect C03 Gompertz body-protein potential to C05 compensatory recovery.

    Sakomura 2026 profiles are research growth-potential references only. The function
    requires measured BP_actual and explicit C05 parameters/caps; it does not fall
    back to another strain or mark the result production eligible.
    """
    if isinstance(age_day,bool) or not isinstance(age_day,int) or age_day<0:
        raise CompensatoryGrowthError("age_day must be a non-negative integer")
    from .growth import resolve_sakomura_body_protein_profile, gompertz_body_protein_kg, protein_deposition_g_day
    try:
        profile=resolve_sakomura_body_protein_profile(strain_product_id,sex)
    except Exception as exc:
        raise CompensatoryGrowthError(str(exc)) from exc
    lo,hi=profile["age_domain_day"]
    if not lo<=age_day<=hi:
        raise CompensatoryGrowthError(f"age_day outside growth-profile domain {lo}-{hi}")
    bp_potential=gompertz_body_protein_kg(age_day,profile["bpmax_kg"],profile["rate_per_day"],profile["inflection_age_day"])
    bpd_base=protein_deposition_g_day(age_day,profile["bpmax_kg"],profile["rate_per_day"],profile["inflection_age_day"])
    if calibration_record is not None:
        scope=calibration_record.get("scope",{}) if isinstance(calibration_record,Mapping) else {}
        lineage_keys=("bp_potential_model_id","bp_potential_source_id","bpd_base_model_id","aa_limit_model_id",
                      "energy_limit_model_id","physiology_cap_model_id","body_protein_method")
        if not protocol_id or scope.get("strain_product_id")!=strain_product_id or scope.get("sex_basis")!=sex or scope.get("protocol_id")!=protocol_id:
            raise CompensatoryGrowthError("calibration record scope does not match strain/sex/protocol")
        if not isinstance(model_lineage,Mapping) or not all(model_lineage.get(k) for k in lineage_keys):
            raise CompensatoryGrowthError("calibration record requires complete model_lineage for BP/BPD/AA/energy/physiology/body-protein method")
        if any(scope.get(k)!=model_lineage.get(k) for k in lineage_keys) or model_lineage.get("bp_potential_source_id")!=profile["source_id"]:
            raise CompensatoryGrowthError("calibration record model/source lineage does not match current growth/limit models")
    result=evaluate_mechanistic_compensation(bp_potential_kg=bp_potential,bp_actual_kg=bp_actual_kg,
        refeed_days=refeed_days,tau_on_days=tau_on_days,cmax_per_day=cmax_per_day,
        bpd_base_g_day=bpd_base,bpd_cap_g_day=bpd_cap_g_day,aa_limit_g_day=aa_limit_g_day,
        energy_limit_g_day=energy_limit_g_day,physiology_cap_g_day=physiology_cap_g_day,
        parameter_source_id=parameter_source_id,parameter_version=parameter_version,calibration_id=calibration_id,
        calibration_record=calibration_record)
    if calibration_record is not None and result["status"]=="CALIBRATION_RECORD_PARAMETER_MATCH_SCOPE_UNVERIFIED":
        result["status"]="CALIBRATED_PARAMETERS_REQUIRES_EXTERNAL_REVIEW"
        result["parameter_provenance"]["calibration_record_scope_valid"]=True
    result["growth_potential"]={**profile,"age_day":age_day,"bp_potential_kg":bp_potential,"bpd_base_g_day":bpd_base}
    result["production_eligible"]=False
    return result

def evaluate_compensatory_growth(
    current_weight_kg: float | None = None,
    reference_weight_kg: float | None = None,
    days_to_market: int | None = None,
    expected_adg_g_day: float | None = None,
    refeeding_adg_scenarios_g_day: Sequence[float] | None = None,
    restriction_type: str | None = None,
    restriction_days: int | None = None,
    restriction_severity_pct: float | None = None,
    genotype: str | None = None,
    evidence_id: str | None = None,
    *,
    reference_weight_g: float | None = None,
    current_weight_g: float | None = None,
    observed_adg_g_day: float | None = None,
    max_recovery_fraction: float = 0.25,
) -> dict:
    """Legacy weight-gap scenarios retained for backwards compatibility.

    This is not the mechanistic protein-deposition model. The latter is
    `evaluate_mechanistic_compensation` and has no default biological parameters.
    """
    if current_weight_kg is not None or reference_weight_kg is not None:
        if current_weight_kg is None or reference_weight_kg is None:
            raise CompensatoryGrowthError("current_weight_kg and reference_weight_kg must be supplied together")
        current_g=float(current_weight_kg)*1000.0; reference_g=float(reference_weight_kg)*1000.0
    else:
        current_g=current_weight_g; reference_g=reference_weight_g
    if current_g is None or reference_g is None or expected_adg_g_day is None:
        raise CompensatoryGrowthError("current/reference weight and expected ADG are required")
    vals=[current_g,reference_g,expected_adg_g_day]
    if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) for v in vals):
        raise CompensatoryGrowthError("weights and expected ADG must be finite numeric")
    if current_g<=0 or reference_g<=0 or expected_adg_g_day<0:
        raise CompensatoryGrowthError("current weight must be >0; reference weight >0; expected ADG >=0")
    if isinstance(days_to_market,bool) or not isinstance(days_to_market,int) or days_to_market<0:
        raise CompensatoryGrowthError("days_to_market must be a non-negative integer")
    gap=max(0.0,reference_g-current_g)
    required_adg=float(expected_adg_g_day)+(gap/days_to_market if days_to_market>0 else (0.0 if gap==0 else math.inf))
    scenarios=[]
    for adg in (refeeding_adg_scenarios_g_day or ([observed_adg_g_day] if observed_adg_g_day is not None else [])):
        if isinstance(adg,bool) or not isinstance(adg,(int,float)) or not math.isfinite(adg) or adg<0:
            raise CompensatoryGrowthError("refeeding ADG scenarios must be finite and >=0")
        final_weight=current_g+float(adg)*days_to_market
        scenarios.append({"adg_g_day":float(adg),"projected_final_weight_g":final_weight,
                          "meets_reference_weight":final_weight+1e-9>=reference_g})
    if restriction_days is not None and (isinstance(restriction_days,bool) or not isinstance(restriction_days,int) or restriction_days<0):
        raise CompensatoryGrowthError("restriction_days must be a non-negative integer")
    if restriction_severity_pct is not None and (isinstance(restriction_severity_pct,bool) or not isinstance(restriction_severity_pct,(int,float)) or not 0<=restriction_severity_pct<=100):
        raise CompensatoryGrowthError("restriction_severity_pct must be between 0 and 100")
    return {"weight_gap_g":gap,"required_adg_to_catch_up_g_day":required_adg,"refeeding_scenarios":scenarios,
            "restriction_type":restriction_type,"restriction_days":restriction_days,
            "restriction_severity_pct":restriction_severity_pct,"genotype":genotype,"evidence_id":evidence_id,
            "status":"NO_GAP" if gap==0 else "SCENARIO_ONLY","production_eligible":False}
