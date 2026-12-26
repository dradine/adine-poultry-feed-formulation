"""Study-bounded empirical recovery model fitted to published treatment-cell means.

This predicts weekly ADG deviation from the contemporaneous control ONLY for the
exact Ross 308 male, day-8-start, 5/10-day, 22.5-30% restriction protocol in Solka et al.
It is not a general broiler or production model and does not replace the protein-gap model.
"""
from __future__ import annotations
from pathlib import Path
import csv, math
import numpy as np

FEATURES = ("restriction_days", "severity_pct", "refeed_days_in_week", "cumulative_refeed_days",
            "duration_x_cumulative_refeed", "severity_x_cumulative_refeed", "duration_x_severity")
ALPHA = 10.0

class EmpiricalRecoveryError(ValueError): pass


def load_solka_2026(data_dir: str | Path) -> list[dict]:
    path=Path(data_dir)/"solka_2026_weekly_performance.csv"
    with path.open(encoding="utf-8-sig",newline="") as f: rows=list(csv.DictReader(f))
    if len(rows)!=45: raise EmpiricalRecoveryError(f"expected 45 treatment-week rows, got {len(rows)}")
    keys={(int(r['week']),r['group_id']) for r in rows}
    if len(keys)!=45: raise EmpiricalRecoveryError("duplicate week/group cell")
    if {int(r['week']) for r in rows}!={2,3,4,5,6}: raise EmpiricalRecoveryError("unexpected week coverage")
    if sum(r['group_id']=='CONTROL' for r in rows)!=5: raise EmpiricalRecoveryError("one control row per week is required")
    for r in rows:
        for k in ('adg_g_bird_day','feed_intake_g_bird_day','sem_adg_g_bird_day'):
            v=float(r[k])
            if not math.isfinite(v) or v<=0: raise EmpiricalRecoveryError(f"invalid {k}")
    return rows


def _design(rows):
    X=[]; y=[]; groups=[]; base={}
    for r in rows:
        if r['group_id']=='CONTROL': base[int(r['week'])]=float(r['adg_g_bird_day'])
    treated=[r for r in rows if r['group_id']!='CONTROL']
    for r in treated:
        d=float(r['restriction_days']); s=float(r['restriction_intensity_pct_below_guide'])
        rw=float(r['refeed_days_in_week']); rc=float(r['cumulative_refeed_days_at_week_end'])
        X.append([d,s,rw,rc,d*rc,s*rc,d*s])
        y.append(float(r['adg_g_bird_day'])-base[int(r['week'])])
        groups.append(r['group_id'])
    return np.asarray(X,float),np.asarray(y,float),np.asarray(groups),base


def _fit_ridge(X,y,alpha=ALPHA):
    mean=X.mean(axis=0); scale=X.std(axis=0); scale[scale==0]=1.0
    Z=(X-mean)/scale
    A=np.column_stack([np.ones(len(Z)),Z])
    penalty=np.eye(A.shape[1])*alpha; penalty[0,0]=0.0
    beta=np.linalg.solve(A.T@A+penalty,A.T@y)
    return {"mean":mean,"scale":scale,"beta":beta}


def _predict(fit,X):
    Z=(X-fit['mean'])/fit['scale']; A=np.column_stack([np.ones(len(Z)),Z])
    return A@fit['beta']


def _select_alpha(X, y, groups, candidates=(0.1, 1.0, 10.0, 100.0)):
    best_alpha=None; best_mae=float("inf")
    unique=sorted(set(groups))
    for alpha in candidates:
        preds=np.zeros_like(y)
        for held in unique:
            train=groups!=held; test=groups==held
            if train.sum()==0 or test.sum()==0: continue
            preds[test]=_predict(_fit_ridge(X[train],y[train],alpha),X[test])
        mae=float(np.mean(np.abs(preds-y)))
        if mae<best_mae:
            best_mae=mae; best_alpha=float(alpha)
    return best_alpha,best_mae


def fit_solka_2026_model(data_dir: str | Path) -> dict:
    rows=load_solka_2026(data_dir); X,y,groups,base=_design(rows)
    unique=sorted(set(groups)); preds=np.zeros_like(y); selected={}
    # Nested leave-one-treatment-arm-out CV: hyperparameter selection happens only
    # inside each outer training fold, preventing the held-out arm from selecting alpha.
    for held in unique:
        outer_train=groups!=held; outer_test=groups==held
        alpha,_=_select_alpha(X[outer_train],y[outer_train],groups[outer_train])
        selected[held]=alpha
        fit=_fit_ridge(X[outer_train],y[outer_train],alpha)
        preds[outer_test]=_predict(fit,X[outer_test])
    residual=preds-y
    baseline_residual=-y
    final_alpha,_=_select_alpha(X,y,groups)
    final_fit=_fit_ridge(X,y,final_alpha)
    metric=lambda z:{"n":int(len(z)),"mae_g_bird_day":float(np.mean(np.abs(z))),"rmse_g_bird_day":float(np.sqrt(np.mean(z*z))),"bias_g_bird_day":float(np.mean(z))}
    return {
        "model_id":"SOLKA_2026_ROSS308_MALE_WEEKLY_ADG_RIDGE_V1",
        "status":"STUDY_SPECIFIC_FIT_NESTED_TREATMENT_ARM_CV_ONLY",
        "scope":{"genotype":"ROSS_308","sex":"MALE","restriction_start_day":8,"restriction_days":[5,10],
                 "restriction_intensity_pct_below_guide":[22.5,30.0],"prediction_weeks":[2,3,4,5,6],
                 "response":"weekly ADG deviation from same-week control, g/bird/day"},
        "training_cells":int(len(y)),"heldout_treatment_arms":len(unique),"alpha_candidates":[0.1,1.0,10.0,100.0],
        "final_alpha_selected_by_leave_one_arm_out":final_alpha,
        "nested_leave_one_treatment_arm_out":metric(residual),"zero_delta_baseline":metric(baseline_residual),
        "outer_fold_alpha_selection":selected,
        "control_adg_by_week_g_day":{str(k):v for k,v in sorted(base.items())},
        "features":list(FEATURES),
        "fit_parameters":{"mean":final_fit['mean'].tolist(),"scale":final_fit['scale'].tolist(),"beta":final_fit['beta'].tolist()},
        "production_eligible":False,
        "limitations":["one published experiment only","pen-level raw data unavailable; published treatment-cell means used",
                        "one genotype and sex","no body-protein deposition measurements","no local Iranian farm validation",
                        "do not extrapolate outside the listed restriction protocol or weeks"],
    }


def predict_solka_2026_weekly_adg(model: dict, *, genotype: str, sex: str, restriction_days: int,
                                   restriction_intensity_pct: float, week: int) -> dict:
    scope=model.get('scope',{})
    if genotype!='ROSS_308' or sex!='MALE': raise EmpiricalRecoveryError("model scope is Ross 308 male only")
    if restriction_days not in (5,10): raise EmpiricalRecoveryError("restriction_days must be 5 or 10")
    if isinstance(restriction_intensity_pct,bool) or not 22.5<=float(restriction_intensity_pct)<=30.0:
        raise EmpiricalRecoveryError("restriction intensity outside 22.5-30.0% study domain")
    if week not in (2,3,4,5,6): raise EmpiricalRecoveryError("week outside study domain 2-6")
    start=(week-1)*7+1; end=week*7; refeed_start=13 if restriction_days==5 else 18
    rw=max(0,end-max(start,refeed_start)+1); rc=max(0,end-refeed_start+1)
    d=float(restriction_days); s=float(restriction_intensity_pct)
    x=np.asarray([[d,s,rw,rc,d*rc,s*rc,d*s]],float)
    fit=model['fit_parameters']; f={"mean":np.asarray(fit['mean']),"scale":np.asarray(fit['scale']),"beta":np.asarray(fit['beta'])}
    delta=float(_predict(f,x)[0]); control=float(model['control_adg_by_week_g_day'][str(week)])
    return {"predicted_adg_g_bird_day":control+delta,"predicted_delta_vs_control_g_day":delta,
            "control_reference_adg_g_bird_day":control,"refeed_days_in_week":rw,"cumulative_refeed_days":rc,
            "model_id":model['model_id'],"status":"RESEARCH_SCENARIO_ONLY","production_eligible":False}
