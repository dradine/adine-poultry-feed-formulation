"""Generic, source-agnostic ration analysis and least-cost LP kernels.

These are reference kernels, not a released broiler formulation engine. They
require complete, explicitly scoped ingredient and requirement snapshots. No
missing nutrient is imputed as zero. All formula outputs are candidates only.
"""
from __future__ import annotations
from typing import Any
import math
import numpy as np
from scipy.optimize import linprog


class RationDataError(ValueError):
    pass


def _finite(x, name):
    try:
        y=float(x)
    except (TypeError, ValueError):
        raise RationDataError(f"{name} must be numeric")
    if not math.isfinite(y):
        raise RationDataError(f"{name} must be finite")
    return y


def _nutrient_meta(ingredient, nutrient_id):
    nutrients=ingredient.get("nutrients", {})
    if nutrient_id not in nutrients or nutrients[nutrient_id] is None:
        raise RationDataError(f"Missing nutrient {nutrient_id} for ingredient {ingredient.get('ingredient_id')}; NULL is not zero")
    rec=nutrients[nutrient_id]
    if not isinstance(rec, dict) or rec.get("value") is None:
        raise RationDataError(f"Missing nutrient value {nutrient_id} for {ingredient.get('ingredient_id')}")
    value=_finite(rec["value"], f"{nutrient_id} value")
    if value < 0:
        raise RationDataError(f"Negative nutrient concentration {nutrient_id}")
    basis=rec.get("basis")
    unit=rec.get("unit")
    energy_system=rec.get("energy_system")
    if basis not in {"as_fed", "dry_matter"} or not unit:
        raise RationDataError(f"Missing/invalid unit or basis for {nutrient_id}")
    return value, unit, basis, energy_system


def analyze_ration(inclusions: dict, ingredients: list, requirements: list, *, tolerance=1e-8) -> dict:
    """Analyze an existing ration without changing inclusion percentages."""
    if not isinstance(inclusions, dict) or not inclusions:
        raise RationDataError("Inclusions must be a non-empty ingredient_id -> fraction mapping")
    if not requirements:
        raise RationDataError("At least one explicit nutrient requirement is required")
    tolerance=_finite(tolerance,"tolerance")
    if tolerance <= 0:
        raise RationDataError("tolerance must be positive")
    by_id={x.get("ingredient_id"):x for x in ingredients}
    if len(by_id)!=len(ingredients) or None in by_id:
        raise RationDataError("Ingredient IDs must be unique and non-empty")
    unknown=set(inclusions)-set(by_id)
    if unknown:
        raise RationDataError(f"Unknown ingredient IDs: {sorted(unknown)}")
    x={k:_finite(v,f"inclusion {k}") for k,v in inclusions.items()}
    if any(v<0 or v>1 for v in x.values()):
        raise RationDataError("Inclusion fractions must be in [0,1]")
    if abs(sum(x.values())-1)>tolerance:
        raise RationDataError("Mass balance must equal 1.0; input formula is not auto-corrected")
    result=[]
    req_ids=[r.get("nutrient_id") for r in requirements]
    if len(set(req_ids)) != len(req_ids):
        raise RationDataError("Requirement nutrient_id values must be unique")
    for req in requirements:
        nid=req.get("nutrient_id")
        if not nid: raise RationDataError("Requirement missing nutrient_id")
        expected=(req.get("unit"),req.get("basis"),req.get("energy_system"))
        if not expected[0] or expected[1] not in {"as_fed","dry_matter"}:
            raise RationDataError(f"Requirement {nid} has missing unit/basis")
        supply=0.0
        for iid, fraction in x.items():
            if fraction == 0:
                continue
            value,unit,basis,es=_nutrient_meta(by_id[iid],nid)
            if (unit,basis,es)!=expected:
                raise RationDataError(f"Metadata mismatch for {nid}: ingredient {iid} {(unit,basis,es)} != requirement {expected}")
            supply += fraction*value
        lower=req.get("lower")
        upper=req.get("upper")
        lower=None if lower is None else _finite(lower,f"{nid} lower")
        upper=None if upper is None else _finite(upper,f"{nid} upper")
        if (lower is not None and lower < 0) or (upper is not None and upper < 0):
            raise RationDataError(f"Negative requirement bound for {nid}")
        if lower is not None and upper is not None and lower>upper:
            raise RationDataError(f"Invalid requirement range for {nid}: lower > upper")
        result.append({
            "nutrient_id":nid,"supply":supply,"unit":expected[0],"basis":expected[1],
            "energy_system":expected[2],"lower":lower,"upper":upper,
            "status":"LOW" if lower is not None and supply<lower-tolerance else "HIGH" if upper is not None and supply>upper+tolerance else "WITHIN_RANGE"
        })
    return {"status":"ANALYSIS_ONLY_NO_FORMULA_CHANGE","mass_balance":sum(x.values()),"nutrients":result}


def formulate_least_cost_lp(ingredients: list, requirements: list, *, currency: str,
                             tolerance=1e-8) -> dict:
    """Solve continuous LP candidate with explicit units/basis and hard bounds."""
    if not ingredients:
        raise RationDataError("At least one ingredient is required")
    if not requirements:
        raise RationDataError("At least one explicit nutrient requirement is required")
    if not currency:
        raise RationDataError("Currency code is required")
    ids=[x.get("ingredient_id") for x in ingredients]
    if any(not x for x in ids) or len(set(ids))!=len(ids):
        raise RationDataError("Ingredient IDs must be unique and non-empty")
    costs=[]; bounds=[]
    for ing in ingredients:
        if ing.get("cost_currency")!=currency or ing.get("cost_basis")!="per_kg_as_fed":
            raise RationDataError("All costs must use the same currency per kg as-fed")
        cost=_finite(ing.get("cost_per_kg"),f"cost {ing['ingredient_id']}")
        lo=_finite(ing.get("min_inclusion",0),"minimum inclusion")
        hi=_finite(ing.get("max_inclusion",1),"maximum inclusion")
        if cost<0 or lo<0 or hi>1 or lo>hi:
            raise RationDataError(f"Invalid cost/inclusion bounds for {ing['ingredient_id']}")
        costs.append(cost); bounds.append((lo,hi))
    A_ub=[]; b_ub=[]; row_meta=[]
    req_ids=[r.get("nutrient_id") for r in requirements]
    if len(set(req_ids)) != len(req_ids):
        raise RationDataError("Requirement nutrient_id values must be unique")
    for req in requirements:
        nid=req.get("nutrient_id")
        if not nid: raise RationDataError("Requirement missing nutrient_id")
        meta=(req.get("unit"),req.get("basis"),req.get("energy_system"))
        if not meta[0] or meta[1] not in {"as_fed","dry_matter"}:
            raise RationDataError(f"Requirement {nid} missing unit/basis")
        coeff=[]
        for ing in ingredients:
            value,unit,basis,es=_nutrient_meta(ing,nid)
            if (unit,basis,es)!=meta:
                raise RationDataError(f"Metadata mismatch for {nid} in {ing['ingredient_id']}")
            coeff.append(value)
        lower=req.get("lower"); upper=req.get("upper")
        lower=None if lower is None else _finite(lower,f"{nid} lower")
        upper=None if upper is None else _finite(upper,f"{nid} upper")
        if (lower is not None and lower < 0) or (upper is not None and upper < 0):
            raise RationDataError(f"Negative requirement bound for {nid}")
        if lower is not None and upper is not None and lower>upper:
            raise RationDataError(f"Invalid requirement range for {nid}")
        if lower is not None:
            A_ub.append([-v for v in coeff]); b_ub.append(-lower); row_meta.append((nid,"lower",lower))
        if upper is not None:
            A_ub.append(coeff); b_ub.append(upper); row_meta.append((nid,"upper",upper))
    A_eq=[[1.0]*len(ingredients)]; b_eq=[1.0]
    res=linprog(np.array(costs),A_ub=np.array(A_ub) if A_ub else None,
                b_ub=np.array(b_ub) if b_ub else None,A_eq=np.array(A_eq),b_eq=np.array(b_eq),
                bounds=bounds,method="highs")
    if not res.success:
        return {"status":"INFEASIBLE_OR_SOLVER_ERROR","solver_status":int(res.status),"message":res.message,"candidate":None}
    fractions={iid:float(v) for iid,v in zip(ids,res.x)}
    analysis=analyze_ration(fractions,ingredients,requirements,tolerance=tolerance)
    cost=sum(fractions[iid]*costs[i] for i,iid in enumerate(ids))
    return {"status":"CANDIDATE_NOT_APPROVED","solver":"scipy.optimize.linprog(method=highs)",
            "currency":currency,"cost_per_kg_as_fed":cost,"inclusions":fractions,
            "analysis":analysis,"source_data_status":"CALLER_SUPPLIED_SNAPSHOT_REQUIRES_PROVENANCE"}


def independently_validate_candidate(candidate: dict, ingredients: list, requirements: list,
                                      *, currency: str, tolerance=1e-8) -> dict:
    """Recompute inclusion, nutrient supply and objective without using solver internals."""
    if not candidate or not isinstance(candidate.get("inclusions"),dict):
        raise RationDataError("Candidate has no inclusion vector")
    inc=candidate["inclusions"]
    analysis=analyze_ration(inc,ingredients,requirements,tolerance=tolerance)
    by_id={x["ingredient_id"]:x for x in ingredients}
    if set(inc)!=set(by_id):
        raise RationDataError("Candidate ingredient set differs from validation snapshot")
    for iid, ing in by_id.items():
        v=_finite(inc[iid],f"inclusion {iid}")
        lo=_finite(ing.get("min_inclusion",0),"min inclusion")
        hi=_finite(ing.get("max_inclusion",1),"max inclusion")
        if v<lo-tolerance or v>hi+tolerance:
            raise RationDataError(f"Inclusion bound violation for {iid}")
    if currency!=candidate.get("currency"):
        raise RationDataError("Currency mismatch")
    cost=0.0
    for iid, fraction in inc.items():
        ing=by_id[iid]
        if ing.get("cost_currency")!=currency or ing.get("cost_basis")!="per_kg_as_fed":
            raise RationDataError("Cost metadata mismatch")
        cost += fraction*_finite(ing["cost_per_kg"],"cost")
    if abs(cost-float(candidate["cost_per_kg_as_fed"]))>tolerance*max(1.0,abs(cost)):
        raise RationDataError("Independent cost recomputation mismatch")
    return {"status":"VALIDATED_CANDIDATE_NOT_APPROVED","analysis":analysis,"recomputed_cost":cost}
