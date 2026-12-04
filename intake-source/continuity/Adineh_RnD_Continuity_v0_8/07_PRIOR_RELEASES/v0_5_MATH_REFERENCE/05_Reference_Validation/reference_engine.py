"""Adineh reference calculation harness v0.5. NOT production software."""
import math
import numpy as np
from scipy.optimize import linprog
from scipy.linalg import eigvalsh

def gompertz_body_protein_kg(t_d, BPm_kg, B_per_d, tstar_d):
    if BPm_kg <= 0 or B_per_d <= 0: raise ValueError("BPm and B must be positive")
    return BPm_kg * math.exp(-math.exp(-B_per_d * (t_d - tstar_d)))

def gompertz_protein_deposition_g_d(t_d, BPm_kg, B_per_d, tstar_d):
    BP_kg = gompertz_body_protein_kg(t_d, BPm_kg, B_per_d, tstar_d)
    return 1000.0 * B_per_d * BP_kg * math.log(BPm_kg / BP_kg)

def derive_gompertz_tstar(Wi_kg, Wm_kg, B_per_d):
    if not (0 < Wi_kg < Wm_kg and B_per_d > 0): raise ValueError("Require 0 < Wi < Wm and B > 0")
    return math.log(-math.log(Wi_kg / Wm_kg)) / B_per_d

def allometry_component_g(BP_g, log_intercept_a, b):
    if BP_g <= 0: raise ValueError("BP_g must be positive")
    return math.exp(log_intercept_a) * BP_g ** b

def aa_model1_requirement_mg_d(BW_kg, BWG_g_d, AAm_mg_per_kg_BW075, a_mg_d, b_mg_per_g_BWG, k):
    if BW_kg <= 0 or k <= 0: raise ValueError("BW and k must be positive")
    AAD_mg_d = a_mg_d + b_mg_per_g_BWG * BWG_g_d
    if AAD_mg_d < 0: raise ValueError("OUT_OF_DOMAIN: predicted AAD is negative")
    return AAm_mg_per_kg_BW075 * BW_kg ** 0.75 + AAD_mg_d / k

def aa_model2_requirement_mg_d(BP_kg, BPm_kg, FP_g, PD_g_d, FPD_g_d, AAm_mg_per_kg_BP073_d, FL_per_d, AAf_mg_per_g, AAb_mg_per_g, k):
    if not (0 < BP_kg <= BPm_kg <= 5.0) or k <= 0 or FL_per_d < 0:
        raise ValueError("Invalid Model 2 inputs or likely kg/g unit error")
    u = BP_kg / BPm_kg
    maintenance = AAm_mg_per_kg_BP073_d * BP_kg ** 0.73 * u
    feather_loss = FL_per_d * FP_g * AAf_mg_per_g
    growth = (AAb_mg_per_g * PD_g_d + AAf_mg_per_g * FPD_g_d) / k
    return maintenance + feather_loss + growth

def requirement_percent_from_mg_d(req_mg_d, FI_kg_asfed_d):
    if req_mg_d < 0 or FI_kg_asfed_d <= 0: raise ValueError("Invalid requirement/intake")
    return req_mg_d / (FI_kg_asfed_d * 10000.0)

def requirement_gkg_from_mg_d(req_mg_d, FI_kg_asfed_d):
    if req_mg_d < 0 or FI_kg_asfed_d <= 0: raise ValueError("Invalid requirement/intake")
    return req_mg_d / (FI_kg_asfed_d * 1000.0)

def asfed_to_dm(value_asfed, dm_fraction):
    if not 0 < dm_fraction <= 1: raise ValueError("DM fraction must be in (0,1]")
    return value_asfed / dm_fraction

def dm_to_asfed(value_dm, dm_fraction):
    if not 0 < dm_fraction <= 1: raise ValueError("DM fraction must be in (0,1]")
    return value_dm * dm_fraction

def deb_mEq_kg(Na_pct, K_pct, Cl_pct):
    return 10000.0 * (Na_pct/22.989769 + K_pct/39.0983 - Cl_pct/35.45)

def nasem14_3_sid_lys_percent(BW_g):
    if not 108 <= BW_g <= 4306: raise ValueError("OUT_OF_DOMAIN: extracted equation domain is 108–4306 g")
    return 1.265 - 0.000167*BW_g + 0.0000000178*BW_g**2

def nasem14_3_sid_lys_mg_d(BW_g):
    if not 108 <= BW_g <= 4306: raise ValueError("OUT_OF_DOMAIN: extracted equation domain is 108–4306 g")
    return 328.1 + 0.979*BW_g - 0.000133*BW_g**2

def nasem14_1_feed_intake_g_d(ME_req_kcal_d, diet_ME_Mcal_kg):
    if ME_req_kcal_d < 0 or diet_ME_Mcal_kg <= 0: raise ValueError("Invalid energy input")
    return ME_req_kcal_d / diet_ME_Mcal_kg

def assert_same_energy_system(input_system, target_system):
    if input_system != target_system: raise ValueError("ENERGY_SYSTEM_MISMATCH")
    return True

def ratio_constraint_slack(numerator, denominator, minimum_ratio):
    if denominator <= 0: raise ValueError("Ratio denominator must be positive")
    return numerator - minimum_ratio * denominator

def validate_covariance_psd(matrix, tol=1e-10):
    M=np.asarray(matrix,dtype=float)
    if M.ndim!=2 or M.shape[0]!=M.shape[1]: raise ValueError("Covariance must be square")
    if not np.allclose(M,M.T,atol=tol): raise ValueError("Covariance must be symmetric")
    if np.min(eigvalsh(M)) < -tol: raise ValueError("Covariance must be positive semidefinite")
    return True

def solve_synthetic_lp():
    # Synthetic ingredients only; not a recommended broiler ration.
    c=np.array([0.30,0.50,0.80])
    A_ub=np.array([[-8,-46,0],[-0.25,-2.90,0],[-13.5,-10.5,-35],[0,0,1]],float)
    b_ub=np.array([-18,-0.90,-12.5,0.08],float)
    A_eq=np.array([[1.,1.,1.]])
    b_eq=np.array([1.])
    bounds=[(0,None),(0.15,0.35),(0,0.08)]
    return linprog(c,A_ub=A_ub,b_ub=b_ub,A_eq=A_eq,b_eq=b_eq,bounds=bounds,method="highs")

def independent_validate_synthetic_lp(x,tol=1e-8):
    cp=8*x[0]+46*x[1]
    lys=.25*x[0]+2.90*x[1]
    energy=13.5*x[0]+10.5*x[1]+35*x[2]
    return {"mass_balance":abs(float(np.sum(x))-1)<=tol,"cp_min":cp+tol>=18,
            "lys_min":lys+tol>=.90,"energy_min":energy+tol>=12.5,
            "soy_bounds":.15-tol<=x[1]<=.35+tol,"oil_max":x[2]<=.08+tol,
            "nonnegative":bool(np.all(x>=-tol)),
            "cp_value":float(cp),"lys_value":float(lys),"energy_value":float(energy)}
