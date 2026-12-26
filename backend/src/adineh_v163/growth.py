"""Dimensionally explicit growth primitives. Parameter provenance/domain is supplied separately."""
from __future__ import annotations
from math import exp, log, isfinite

def _positive(name,v):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not isfinite(v) or v <= 0:
        raise ValueError(f'{name} must be a finite number and >0')

def gompertz_body_protein_kg(t_day:float,bpmax_kg:float,rate_per_day:float,t_star_day:float)->float:
    _positive('bpmax_kg',bpmax_kg);_positive('rate_per_day',rate_per_day)
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not isfinite(v) for v in (t_day, t_star_day)):
        raise ValueError('time values must be finite numbers')
    z=-rate_per_day*(t_day-t_star_day)
    if z>700: return 0.0
    return bpmax_kg*exp(-exp(z))

def protein_deposition_g_day(t_day:float,bpmax_kg:float,rate_per_day:float,t_star_day:float)->float:
    bp=gompertz_body_protein_kg(t_day,bpmax_kg,rate_per_day,t_star_day)
    if bp<=0: return 0.0
    return 1000.0*rate_per_day*bp*log(bpmax_kg/bp)

def allometry_y_from_log_intercept(bp_g:float,intercept_a:float,exponent_b:float)->float:
    _positive('bp_g',bp_g)
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not isfinite(v) for v in (intercept_a, exponent_b)):
        raise ValueError('allometry parameters must be finite numbers')
    # ln(Y)=a+b ln(BP); a may be negative and is NOT ln(a).
    return exp(intercept_a)*(bp_g**exponent_b)

def gompertz_bp_initial_residual(wi_kg:float,bpmax_kg:float,rate_per_day:float,t_star_day:float)->float:
    """Reported Wi minus curve-derived BP(0); non-zero residual is surfaced, never silently forced."""
    _positive('wi_kg',wi_kg)
    return wi_kg-gompertz_body_protein_kg(0.0,bpmax_kg,rate_per_day,t_star_day)

def finite_difference_deposition_g_day(t_day:float,dt_day:float,bpmax_kg:float,rate_per_day:float,t_star_day:float)->float:
    _positive('dt_day',dt_day)
    a=gompertz_body_protein_kg(t_day-dt_day/2,bpmax_kg,rate_per_day,t_star_day)
    b=gompertz_body_protein_kg(t_day+dt_day/2,bpmax_kg,rate_per_day,t_star_day)
    return (b-a)*1000.0/dt_day


def resolve_sakomura_body_protein_profile(strain_product_id: str, sex: str) -> dict:
    """Resolve exact research Gompertz body-protein parameters; never a production target."""
    import csv
    from pathlib import Path
    if not isinstance(strain_product_id,str) or not strain_product_id.strip():
        raise ValueError("strain_product_id is required")
    if sex not in {"MALE","FEMALE"}:
        raise ValueError("sex must be MALE or FEMALE")
    data=Path(__file__).resolve().parents[2] / "vendor/adineh_v163/package/core_engine/data"/"growth"/"sakomura_2026_broiler_growth_parameters.csv"
    with data.open(encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    matches=[r for r in rows if r["strain_product_id"]==strain_product_id and r["sex"]==sex and r["component"]=="body_protein"]
    if len(matches)!=1:
        raise ValueError(f"no unique Sakomura 2026 body-protein profile for {strain_product_id}/{sex}; no proxy fallback")
    r=matches[0]
    if r["evidence_class"]!="RESEARCH_GROWTH_POTENTIAL" or r["production_eligible"].lower()!="false":
        raise ValueError("growth profile evidence/release class is not the expected research-only class")
    age_domain=tuple(int(x) for x in r["age_domain_day"].split("-"))
    return {"strain_product_id":strain_product_id,"sex":sex,"bpmax_kg":float(r["mature_weight_kg"]),
            "rate_per_day":float(r["rate_per_day"]),"inflection_age_day":float(r["inflection_age_day"]),
            "age_domain_day":age_domain,"source_id":r["source_id"],"source_locator":r["source_locator"],
            "evidence_class":r["evidence_class"],"production_eligible":False}
