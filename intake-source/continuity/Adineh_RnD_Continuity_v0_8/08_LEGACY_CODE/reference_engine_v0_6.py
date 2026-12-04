"""Adineh v0.6 reference calculations.

This module is a non-production calculation harness. It is not a ration
recommendation engine. Source-dependent models remain fail-closed until
primary-source units, domains, coefficients, and approval are recorded.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np
from scipy.optimize import linprog


class ModelBlockedError(RuntimeError):
    """Raised when a source-dependent model has not passed its scientific gate."""


def _finite(*values: float) -> bool:
    return all(math.isfinite(float(v)) for v in values)


def _require_finite(**values: float) -> None:
    bad = [name for name, value in values.items() if not math.isfinite(float(value))]
    if bad:
        raise ValueError(f"Non-finite input(s): {', '.join(bad)}")


def gompertz_body_protein_kg(t_d: float, BPm_kg: float,
                              B_per_d: float, tstar_d: float) -> float:
    _require_finite(t_d=t_d, BPm_kg=BPm_kg, B_per_d=B_per_d, tstar_d=tstar_d)
    if BPm_kg <= 0 or B_per_d <= 0:
        raise ValueError("BPm_kg and B_per_d must be positive")
    return BPm_kg * math.exp(-math.exp(-B_per_d * (t_d - tstar_d)))


def gompertz_protein_deposition_g_d(t_d: float, BPm_kg: float,
                                    B_per_d: float, tstar_d: float) -> float:
    """Analytic derivative converted from kg/day to g/day."""
    BP_kg = gompertz_body_protein_kg(t_d, BPm_kg, B_per_d, tstar_d)
    return 1000.0 * B_per_d * BP_kg * math.log(BPm_kg / BP_kg)


def derive_tstar_from_initial_observation(Wi_kg: float, Wm_kg: float,
                                          B_per_d: float) -> float:
    """Calibration helper only; not a substitute for source-reported t*."""
    _require_finite(Wi_kg=Wi_kg, Wm_kg=Wm_kg, B_per_d=B_per_d)
    if not (0 < Wi_kg < Wm_kg and B_per_d > 0):
        raise ValueError("Require 0 < Wi_kg < Wm_kg and B_per_d > 0")
    return math.log(-math.log(Wi_kg / Wm_kg)) / B_per_d


def allometry_log_intercept_candidate_g(BP_g: float, log_intercept_a: float,
                                        b: float, *,
                                        interpretation_confirmed: bool = False) -> float:
    """Candidate Y=exp(a)*BP**b; blocked pending primary-source confirmation."""
    if not interpretation_confirmed:
        raise ModelBlockedError(
            "Allometry parameterization is unresolved: source equation prints ln(a), "
            "while some tabulated a coefficients are negative."
        )
    _require_finite(BP_g=BP_g, log_intercept_a=log_intercept_a, b=b)
    if BP_g <= 0:
        raise ValueError("BP_g must be positive")
    return math.exp(log_intercept_a) * BP_g ** b


def aa_model1_requirement_mg_d(*args: Any, **kwargs: Any) -> float:
    raise ModelBlockedError(
        "Sakomura Model 1 is blocked: Table 7 footnote reports BWG in kg, "
        "while the article text defines AAD and BWG in g/day. Confirm against "
        "the 2015 primary source/supplement before implementation."
    )


def aa_model2_requirement_mg_d(*args: Any, **kwargs: Any) -> float:
    raise ModelBlockedError(
        "Sakomura Model 2 is blocked: BP/FL dimensional definitions are "
        "inconsistent across the 2026 review text, table footnotes, and parameter table."
    )


def feed_intake_g_d_from_ME(ME_requirement_kcal_d: float,
                            diet_ME_Mcal_kg: float) -> float:
    """Numeric g/day = kcal/day ÷ (Mcal/kg); because 1 Mcal/kg = 1 kcal/g."""
    _require_finite(ME_requirement_kcal_d=ME_requirement_kcal_d,
                    diet_ME_Mcal_kg=diet_ME_Mcal_kg)
    if ME_requirement_kcal_d < 0 or diet_ME_Mcal_kg <= 0:
        raise ValueError("Invalid ME requirement or diet energy density")
    return ME_requirement_kcal_d / diet_ME_Mcal_kg


def feed_intake_kg_d_from_ME(ME_requirement_kcal_d: float,
                             diet_ME_Mcal_kg: float) -> float:
    return feed_intake_g_d_from_ME(ME_requirement_kcal_d, diet_ME_Mcal_kg) / 1000.0


def requirement_percent_from_mg_d(req_mg_d: float, FI_kg_asfed_d: float) -> float:
    _require_finite(req_mg_d=req_mg_d, FI_kg_asfed_d=FI_kg_asfed_d)
    if req_mg_d < 0 or FI_kg_asfed_d <= 0:
        raise ValueError("Invalid requirement/intake")
    return req_mg_d / (FI_kg_asfed_d * 10000.0)


def requirement_gkg_from_mg_d(req_mg_d: float, FI_kg_asfed_d: float) -> float:
    _require_finite(req_mg_d=req_mg_d, FI_kg_asfed_d=FI_kg_asfed_d)
    if req_mg_d < 0 or FI_kg_asfed_d <= 0:
        raise ValueError("Invalid requirement/intake")
    return req_mg_d / (FI_kg_asfed_d * 1000.0)


def asfed_to_dm(value_asfed: float, dm_fraction: float) -> float:
    _require_finite(value_asfed=value_asfed, dm_fraction=dm_fraction)
    if value_asfed < 0 or not 0 < dm_fraction <= 1:
        raise ValueError("Require value >= 0 and DM fraction in (0,1]")
    return value_asfed / dm_fraction


def dm_to_asfed(value_dm: float, dm_fraction: float) -> float:
    _require_finite(value_dm=value_dm, dm_fraction=dm_fraction)
    if value_dm < 0 or not 0 < dm_fraction <= 1:
        raise ValueError("Require value >= 0 and DM fraction in (0,1]")
    return value_dm * dm_fraction


def deb_mEq_kg(Na_pct: float, K_pct: float, Cl_pct: float) -> float:
    _require_finite(Na_pct=Na_pct, K_pct=K_pct, Cl_pct=Cl_pct)
    if min(Na_pct, K_pct, Cl_pct) < 0:
        raise ValueError("Electrolyte percentages cannot be negative")
    return 10000.0 * (Na_pct / 22.989769 + K_pct / 39.0983 - Cl_pct / 35.45)


def nasem14_3_sid_lys_percent(BW_g: float) -> float:
    """Research transcription only; domain limited to the extracted midpoint range."""
    _require_finite(BW_g=BW_g)
    if not 108 <= BW_g <= 4306:
        raise ValueError("OUT_OF_DOMAIN: extracted equation domain is 108–4306 g")
    return 1.265 - 0.000167 * BW_g + 0.0000000178 * BW_g ** 2


def nasem14_3_sid_lys_mg_d(BW_g: float) -> float:
    _require_finite(BW_g=BW_g)
    if not 108 <= BW_g <= 4306:
        raise ValueError("OUT_OF_DOMAIN: extracted equation domain is 108–4306 g")
    return 328.1 + 0.979 * BW_g - 0.000133 * BW_g ** 2


def assert_same_energy_system(input_system: str, target_system: str) -> bool:
    if input_system != target_system:
        raise ValueError("ENERGY_SYSTEM_MISMATCH")
    return True


def ratio_constraint_slack(numerator: float, denominator: float,
                           minimum_ratio: float) -> float:
    _require_finite(numerator=numerator, denominator=denominator,
                    minimum_ratio=minimum_ratio)
    if denominator <= 0 or minimum_ratio < 0:
        raise ValueError("Require denominator > 0 and minimum_ratio >= 0")
    return numerator - minimum_ratio * denominator


def validate_covariance_psd(matrix: Any, tol: float = 1e-10) -> bool:
    M = np.asarray(matrix, dtype=float)
    _require_finite(tol=tol)
    if tol < 0:
        raise ValueError("tol must be nonnegative")
    if M.ndim != 2 or M.shape[0] != M.shape[1]:
        raise ValueError("Covariance must be square")
    if not np.all(np.isfinite(M)):
        raise ValueError("Covariance must contain only finite values")
    if not np.allclose(M, M.T, atol=tol, rtol=0):
        raise ValueError("Covariance must be symmetric")
    if float(np.min(np.linalg.eigvalsh(M))) < -tol:
        raise ValueError("Covariance must be positive semidefinite")
    return True


def solve_synthetic_lp():
    """Synthetic fixture only; not a recommended broiler ration."""
    c = np.array([0.30, 0.50, 0.80])
    A_ub = np.array([[-8, -46, 0], [-0.25, -2.90, 0],
                     [-13.5, -10.5, -35], [0, 0, 1]], dtype=float)
    b_ub = np.array([-18, -0.90, -12.5, 0.08], dtype=float)
    A_eq = np.array([[1.0, 1.0, 1.0]])
    b_eq = np.array([1.0])
    bounds = [(0, None), (0.15, 0.35), (0, 0.08)]
    return linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq,
                   bounds=bounds, method="highs")


def independent_validate_synthetic_lp(x: Any, tol: float = 1e-8) -> dict:
    """Independent arithmetic check for the toy LP fixture only."""
    _require_finite(tol=tol)
    if tol <= 0:
        raise ValueError("tol must be positive")
    x = np.asarray(x, dtype=float)
    if x.shape != (3,) or not np.all(np.isfinite(x)):
        raise ValueError("Expected exactly three finite ingredient fractions")
    cp = 8 * x[0] + 46 * x[1]
    lys = 0.25 * x[0] + 2.90 * x[1]
    energy = 13.5 * x[0] + 10.5 * x[1] + 35 * x[2]
    return {
        "mass_balance": abs(float(np.sum(x)) - 1.0) <= tol,
        "cp_min": cp + tol >= 18.0,
        "lys_min": lys + tol >= 0.90,
        "energy_min": energy + tol >= 12.5,
        "soy_bounds": 0.15 - tol <= x[1] <= 0.35 + tol,
        "oil_max": x[2] <= 0.08 + tol,
        "nonnegative": bool(np.all(x >= -tol)),
        "cp_value": float(cp),
        "lys_value": float(lys),
        "energy_value": float(energy),
    }


def validate_solver_output(result: Any, tol: float = 1e-8) -> dict:
    """Check solver termination then run the independent toy-fixture validator."""
    if result is None or not getattr(result, "success", False):
        raise ValueError("Solver did not return a successful solution")
    if getattr(result, "status", None) != 0:
        raise ValueError("Solver status is not optimal")
    checks = independent_validate_synthetic_lp(result.x, tol=tol)
    flags = [checks[k] for k in (
        "mass_balance", "cp_min", "lys_min", "energy_min",
        "soy_bounds", "oil_max", "nonnegative"
    )]
    if not all(flags):
        raise ValueError("Independent validation failed")
    return checks
