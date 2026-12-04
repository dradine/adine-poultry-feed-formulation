"""Adineh v0.7 research reference kernels.

This is NOT a production ration formulation/recommendation engine.
It contains independently testable mathematical kernels and a synthetic LP
fixture only. Source-limited and research-candidate models are explicitly
scope-gated. Production use requires approved source snapshots, validated
parameter domains, lot-specific ingredient data, and an independent validator.
"""
from __future__ import annotations

import math
import csv
from pathlib import Path
from typing import Any

import numpy as np
from scipy.optimize import linprog


class ModelBlockedError(RuntimeError):
    """Raised when a source/model gate is not approved for the requested use."""


class OutOfDomainError(ValueError):
    """Raised when a request falls outside a documented evidence domain."""


_VALID_ENERGY_SYSTEMS = {"ME", "AME", "AMEn", "NE"}
_NASEM_14_3_SCOPE = "male_pooled_ross_cobb_13_datasets"
_NASEM_14_3_SEX = "male"


def _require_finite(**values: float) -> None:
    bad = [name for name, value in values.items() if not math.isfinite(float(value))]
    if bad:
        raise ValueError(f"Non-finite input(s): {', '.join(bad)}")


def _gompertz_q(t_d: float, B_per_d: float, tstar_d: float) -> float:
    """Return q=exp(-B(t-t*)) with safe handling of floating-point extremes."""
    z = -B_per_d * (t_d - tstar_d)
    if z > math.log(float.fromhex("0x1.fffffffffffffp+1023")):
        return math.inf
    if z < math.log(float.fromhex("0x0.0000000000001p-1022")):
        return 0.0
    return math.exp(z)


def gompertz_body_protein_kg(t_d: float, BPm_kg: float,
                              B_per_d: float, tstar_d: float) -> float:
    """Gompertz potential body-protein mass, kg; not realized farm growth."""
    _require_finite(t_d=t_d, BPm_kg=BPm_kg, B_per_d=B_per_d, tstar_d=tstar_d)
    if BPm_kg <= 0 or B_per_d <= 0:
        raise ValueError("BPm_kg and B_per_d must be positive")
    q = _gompertz_q(t_d, B_per_d, tstar_d)
    if math.isinf(q) or q > 745.0:
        return 0.0
    return BPm_kg * math.exp(-q)


def gompertz_protein_deposition_g_d(t_d: float, BPm_kg: float,
                                    B_per_d: float, tstar_d: float) -> float:
    """Analytic derivative converted to g/day because BPm and BP are in kg."""
    _require_finite(t_d=t_d, BPm_kg=BPm_kg, B_per_d=B_per_d, tstar_d=tstar_d)
    if BPm_kg <= 0 or B_per_d <= 0:
        raise ValueError("BPm_kg and B_per_d must be positive")
    q = _gompertz_q(t_d, B_per_d, tstar_d)
    if q == 0.0 or math.isinf(q) or q > 745.0:
        return 0.0
    # dBP/dt = B * BPm * q * exp(-q); multiply kg/day by 1000 g/kg.
    return 1000.0 * B_per_d * BPm_kg * q * math.exp(-q)


def derive_tstar_from_observation(Wi_kg: float, Wm_kg: float,
                                  B_per_d: float, observation_age_d: float) -> float:
    """Infer t* from one observed mass at a known age; calibration helper only."""
    _require_finite(Wi_kg=Wi_kg, Wm_kg=Wm_kg, B_per_d=B_per_d,
                    observation_age_d=observation_age_d)
    if not (0 < Wi_kg < Wm_kg and B_per_d > 0 and observation_age_d >= 0):
        raise ValueError("Require 0 < Wi_kg < Wm_kg, B_per_d > 0 and age >= 0")
    return observation_age_d + math.log(-math.log(Wi_kg / Wm_kg)) / B_per_d


def allometry_log_intercept_kernel(x_value: float, log_intercept_a: float, exponent_b: float) -> float:
    """Evaluate ln(Y)=a+b*ln(X) as a dimension-preserving math kernel.

    The input/output units are whatever exact units the coefficient source used;
    this function performs NO unit conversion and does not approve any biological
    parameter set. The 2026 review's printed ln(a) form conflicts with negative
    tabulated a values, so this log-intercept interpretation remains a candidate
    until original Gonçalves/Alves data and their unit basis are pinned.
    """
    _require_finite(x_value=x_value, log_intercept_a=log_intercept_a, exponent_b=exponent_b)
    if x_value <= 0 or exponent_b <= 0:
        raise ValueError("X must be positive and exponent must be positive")
    log_y = log_intercept_a + exponent_b * math.log(x_value)
    if log_y > math.log(float.fromhex("0x1.fffffffffffffp+1023")):
        raise OverflowError("Allometric output exceeds floating-point range")
    y = math.exp(log_y)
    if y <= 0 or not math.isfinite(y):
        raise ValueError("Allometric output underflowed or is not finite")
    return y


# Sakomura 2026 Table 7 coefficients. BWG unit is g/day, as explicitly defined
# by the underlying Sakomura et al. 2015 paper; the 2026 Table 7 footnote says
# kg, which conflicts with the article's own AAD(g/day) definition and 2015 source.
_SAKOMURA_2026_M1 = {
    "Lys": (45.0, -23.14, 13.39, 0.77),
    "Met_Cys": (26.0, -8.45, 4.58, 0.78),
    "Thr": (22.0, -11.15, 9.13, 0.73),
    "Val": (59.0, -22.03, 9.54, 0.73),
    "Ile": (32.0, -17.62, 7.51, 0.69),
    "Trp": (9.0, -3.52, 2.38, 0.71),
}



def growth_parameter_lookup(strain_code: str, sex: str, component: str, *, allow_proxy: bool = False) -> dict:
    """Lookup published Sakomura 2026 Table 1 parameters with exact strain scope."""
    if sex not in {"male", "female"}:
        raise ValueError("sex must be male or female")
    if component not in {"whole_body", "body_protein", "feather", "feather_protein"}:
        raise ValueError("Unknown growth component")
    proxy_requested = strain_code == "ARIAN_PROXY_ROSS308"
    if proxy_requested:
        if not allow_proxy:
            raise ModelBlockedError("Arian has no source-specific Gompertz profile; explicit Ross 308 proxy approval required")
        source_strain_code = "ROSS308"
    else:
        source_strain_code = strain_code
    if source_strain_code not in {"COBB500", "ROSS308", "HUBBARD_UNSPECIFIED"}:
        raise ModelBlockedError("No source-specific Sakomura 2026 Table 1 profile for this strain")
    path = Path(__file__).parent / "data" / "Sakomura2026_Gompertz_Parameters.csv"
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if row["strain_code"] == source_strain_code and row["sex"] == sex and row["component"] == component:
                return {
                    "strain_code": strain_code, "source_strain_code": source_strain_code,
                    "sex": sex, "component": component,
                    "Wi_g": float(row["Wi_g"]), "Wm_value": float(row["Wm_value"]),
                    "Wm_unit": row["Wm_unit"], "B_per_day": float(row["B_per_day"]),
                    "tstar_day": float(row["tstar_day"]), "source_id": row["source_id"],
                    "scope_note": row["scope_note"], "is_proxy": proxy_requested,
                    "proxy_warning": ("Ross 308 values are a proxy, not official Arian specifications" if proxy_requested else None),
                }
    raise RuntimeError("Growth parameter row missing")


def growth_component_mass(t_day: float, strain_code: str, sex: str, component: str, *, allow_proxy: bool = False) -> float:
    """Potential mass in the source unit (kg for whole/body protein; g for feather)."""
    _require_finite(t_day=t_day)
    p = growth_parameter_lookup(strain_code, sex, component, allow_proxy=allow_proxy)
    q = _gompertz_q(t_day, p["B_per_day"], p["tstar_day"])
    if math.isinf(q) or q > 745.0:
        return 0.0
    return p["Wm_value"] * math.exp(-q)


def growth_component_deposition_g_d(t_day: float, strain_code: str, sex: str, component: str, *, allow_proxy: bool = False) -> float:
    """Potential deposition in g/day using source component units and conversion."""
    _require_finite(t_day=t_day)
    p = growth_parameter_lookup(strain_code, sex, component, allow_proxy=allow_proxy)
    q = _gompertz_q(t_day, p["B_per_day"], p["tstar_day"])
    if q == 0.0 or math.isinf(q) or q > 745.0:
        return 0.0
    value = p["B_per_day"] * p["Wm_value"] * q * math.exp(-q)
    return value * (1000.0 if p["Wm_unit"] == "kg" else 1.0)


_SAKOMURA_2026_M2 = {
    "Lys": {"AAm":151.0,"AAf":18.0,"AAb":75.0,"k":0.77},
    "Met+Cys": {"AAm":87.0,"AAf":76.0,"AAb":36.0,"k":0.78},
    "Thr": {"AAm":76.0,"AAf":44.0,"AAb":42.0,"k":0.73},
    "Val": {"AAm":247.0,"AAf":60.0,"AAb":44.0,"k":0.73},
    "Ile": {"AAm":134.0,"AAf":44.0,"AAb":37.0,"k":0.69},
    "Trp": {"AAm":37.0,"AAf":5.4,"AAb":11.0,"k":0.71},
}

def sakomura_2026_model2_candidate_mg_d(
    amino_acid: str, *, body_protein_kg: float, body_protein_mature_kg: float,
    feather_protein_g: float, body_protein_deposition_g_d: float,
    feather_protein_deposition_g_d: float, feather_loss_per_day: float = 0.01,
) -> dict:
    """Sakomura 2026 Table 7 Model 2 candidate; never a production recommendation.

    Implemented interpretation: BP in kg, u=BP/BPm, FP in g, PD and FPD in g/day.
    This matches the 2026 Table 7 displayed equation and Table 1 parameter units.
    The article's surrounding prose/footnotes and the 2021 paper's main-text M2
    expression contain differing BP unit/exponent descriptions. Table 9 golden
    reproduction is therefore still a release gate.
    """
    if amino_acid not in _SAKOMURA_2026_M2:
        raise ValueError(f"Unsupported amino acid: {amino_acid}")
    _require_finite(body_protein_kg=body_protein_kg, body_protein_mature_kg=body_protein_mature_kg,
                    feather_protein_g=feather_protein_g,
                    body_protein_deposition_g_d=body_protein_deposition_g_d,
                    feather_protein_deposition_g_d=feather_protein_deposition_g_d,
                    feather_loss_per_day=feather_loss_per_day)
    if body_protein_mature_kg <= 0 or body_protein_kg <= 0:
        raise ValueError("Body protein and mature body protein must be positive")
    if body_protein_kg > body_protein_mature_kg:
        raise ValueError("Body protein cannot exceed the mature asymptote in potential-growth Model 2")
    if min(feather_protein_g, body_protein_deposition_g_d, feather_protein_deposition_g_d, feather_loss_per_day) < 0:
        raise ValueError("Feather/protein masses, deposition and loss rate must be non-negative")
    c=_SAKOMURA_2026_M2[amino_acid]
    u=body_protein_kg/body_protein_mature_kg
    maintenance=c["AAm"]*(body_protein_kg**0.73)*u
    feather_loss=feather_loss_per_day*feather_protein_g*c["AAf"]
    growth=(c["AAb"]*body_protein_deposition_g_d + c["AAf"]*feather_protein_deposition_g_d)/c["k"]
    total=maintenance+feather_loss+growth
    return {
        "amino_acid":amino_acid,"requirement_mg_bird_day":total,
        "components_mg_day":{"maintenance":maintenance,"feather_loss":feather_loss,"growth":growth},
        "maturity_degree_u":u,"status":"RESEARCH_CANDIDATE_NOT_PRODUCTION_APPROVED",
        "model_id":"SAKOMURA_2026_TABLE7_MODEL2",
        "unit_interpretation":"BP_kg; BPm_kg; FP_g; PD_g_day; FPD_g_day",
        "golden_validation":"OPEN_TABLE9_REPRODUCTION_GATE",
    }

def sakomura_2026_model1_candidate_mg_d(
    amino_acid: str, BW_kg: float, BWG_g_d: float, *,
    allow_research_candidate: bool = False
) -> dict:
    """Research candidate only; not a production requirement recommendation.

    Formula: AAI = AAm * BW_kg**0.75 + (a + b*BWG_g_d)/k.
    The published 2026 review's Table 7 footnote labels BWG as kg, but its
    equation text and the underlying 2015 paper define BWG in g/day. This
    implementation follows the primary 2015 unit convention and returns a
    clearly marked candidate result. Domain/back-testing and local validation
    are still required before use in a production Requirement Engine.
    """
    if not allow_research_candidate:
        raise ModelBlockedError("Sakomura Model 1 is a research candidate; explicit opt-in required")
    _require_finite(BW_kg=BW_kg, BWG_g_d=BWG_g_d)
    if amino_acid not in _SAKOMURA_2026_M1:
        raise ValueError(f"Unsupported amino acid code: {amino_acid}")
    if BW_kg <= 0 or BWG_g_d < 0:
        raise ValueError("Require BW_kg > 0 and BWG_g_d >= 0")
    AAm, a, b, k = _SAKOMURA_2026_M1[amino_acid]
    AAD_mg_d = a + b * BWG_g_d
    if AAD_mg_d < 0:
        raise OutOfDomainError("Model 1 predicts negative AA deposition at this BWG; input is outside usable domain")
    maintenance_mg_d = AAm * BW_kg ** 0.75
    growth_mg_d = AAD_mg_d / k
    return {
        "status": "RESEARCH_CANDIDATE_NOT_PRODUCTION_APPROVED",
        "amino_acid": amino_acid,
        "requirement_mg_d": maintenance_mg_d + growth_mg_d,
        "maintenance_mg_d": maintenance_mg_d,
        "AAD_mg_d": AAD_mg_d,
        "growth_requirement_mg_d": growth_mg_d,
        "BW_unit": "kg",
        "BWG_unit": "g/day",
        "source_note": "Sakomura 2026 Table 7 coefficients; BWG unit resolved from Sakomura et al. 2015 primary source",
    }


def sakomura_model2_requirement_mg_d(*args: Any, **kwargs: Any) -> float:
    raise ModelBlockedError(
        "Model 2 remains blocked: the 2026 review's BP term/units conflict with "
        "the 2021 implementation (BPm^0.73 * u), and feather/body inputs and "
        "coefficients must be reconciled to Martin 1994 and the original source data."
    )


def feed_intake_g_d_from_energy(
    energy_requirement_kcal_d: float, diet_energy_Mcal_kg: float, *,
    requirement_energy_system: str, diet_energy_system: str
) -> float:
    """Return g feed/day; exact energy-system labels must match (no conversion)."""
    _require_finite(energy_requirement_kcal_d=energy_requirement_kcal_d,
                    diet_energy_Mcal_kg=diet_energy_Mcal_kg)
    if requirement_energy_system not in _VALID_ENERGY_SYSTEMS or diet_energy_system not in _VALID_ENERGY_SYSTEMS:
        raise ValueError("Unknown energy-system identifier")
    if requirement_energy_system != diet_energy_system:
        raise ValueError("ENERGY_SYSTEM_MISMATCH: no implicit ME/AME/AMEn/NE conversion")
    if energy_requirement_kcal_d < 0 or diet_energy_Mcal_kg <= 0:
        raise ValueError("Invalid energy requirement or diet energy density")
    # 1 Mcal/kg = 1 kcal/g.
    return energy_requirement_kcal_d / diet_energy_Mcal_kg


def feed_intake_kg_d_from_energy(
    energy_requirement_kcal_d: float, diet_energy_Mcal_kg: float, *,
    requirement_energy_system: str, diet_energy_system: str
) -> float:
    return feed_intake_g_d_from_energy(
        energy_requirement_kcal_d, diet_energy_Mcal_kg,
        requirement_energy_system=requirement_energy_system,
        diet_energy_system=diet_energy_system,
    ) / 1000.0


def requirement_percent_from_mg_d(req_mg_d: float, FI_kg_asfed_d: float,
                                  *, feed_basis: str) -> float:
    _require_finite(req_mg_d=req_mg_d, FI_kg_asfed_d=FI_kg_asfed_d)
    if feed_basis != "as_fed":
        raise ValueError("This conversion requires feed intake on an as-fed basis")
    if req_mg_d < 0 or FI_kg_asfed_d <= 0:
        raise ValueError("Invalid requirement/intake")
    return req_mg_d / (FI_kg_asfed_d * 10000.0)


def requirement_gkg_from_mg_d(req_mg_d: float, FI_kg_asfed_d: float,
                              *, feed_basis: str) -> float:
    _require_finite(req_mg_d=req_mg_d, FI_kg_asfed_d=FI_kg_asfed_d)
    if feed_basis != "as_fed":
        raise ValueError("This conversion requires feed intake on an as-fed basis")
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


def deb_mEq_kg(Na_pct: float, K_pct: float, Cl_pct: float, *, basis: str) -> float:
    """DEB on the same mass basis as supplied percentages; no basis conversion."""
    _require_finite(Na_pct=Na_pct, K_pct=K_pct, Cl_pct=Cl_pct)
    if basis not in {"as_fed", "dry_matter"}:
        raise ValueError("basis must be as_fed or dry_matter")
    if min(Na_pct, K_pct, Cl_pct) < 0:
        raise ValueError("Electrolyte percentages cannot be negative")
    return 10000.0 * (Na_pct / 22.989769 + K_pct / 39.0983 - Cl_pct / 35.45)



def nasem14_1_lys_lookup(age_day: int, sex: str, *, profile_scope: str) -> dict:
    """Lookup the printed NASEM 2026 Table 14-1 values (not a reimplementation).

    Scope is only the book's early-developing Cobb 500 factorial profile, days
    1-56, sex male/female. The source's underlying feather-protein equation has
    a unit inconsistency, so this safe lookup returns the published table values
    without recalculating the underlying factorial equation.
    """
    if profile_scope != "NASEM2026_COBB500_EARLY_DEVELOPING":
        raise ModelBlockedError("NASEM Table 14-1 is a Cobb 500 early-developing profile only")
    if not isinstance(age_day, int) or isinstance(age_day, bool) or not 1 <= age_day <= 56:
        raise OutOfDomainError("NASEM Table 14-1 lookup is limited to integer days 1-56")
    if sex not in {"male", "female"}:
        raise ValueError("sex must be male or female")
    csv_path = Path(__file__).parent / "data" / "NASEM_14-1_Lys_lookup.csv"
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if int(row["Age_day"]) == age_day:
                prefix = "Male" if sex == "male" else "Female"
                return {
                    "profile_scope": profile_scope,
                    "age_day": age_day,
                    "sex": sex,
                    "body_weight_g": int(row[f"{prefix}_BW_g"]),
                    "ME_kcal_bird_day": int(row[f"{prefix}_ME_kcal_bird_day"]),
                    "feed_intake_g_day": int(row[f"{prefix}_FI_g_day"]),
                    "SID_Lys_percent_diet": float(row[f"{prefix}_SID_Lys_pct_diet"]),
                    "SID_Lys_mg_bird_day": int(row[f"{prefix}_SID_Lys_mg_day"]),
                    "source": "NASEM 2026 Table 14-1; PDF pp.381-382",
                    "method": "published_table_lookup_not_equation_recalculation",
                }
    raise RuntimeError("NASEM Table 14-1 lookup row missing")


def nasem14_1_lys_factorial_recalculation(*args: Any, **kwargs: Any) -> float:
    raise ModelBlockedError(
        "Do not recalculate NASEM Table 14-1 factorial equation until the FP "
        "feather-protein mass unit in 0.01*FP*18 is resolved against its primary source; "
        "the printed footnote labels FP as kg while the coefficient is mg/g. "
        "Use the published 1-56 day table lookup in the meantime."
    )

def nasem14_3_sid_lys_percent(
    BW_g: float, *, sex_basis: str, population_scope: str
) -> float:
    """NASEM 2026 Table 14-3 SID Lys % equation; male pooled Ross/Cobb only."""
    _require_finite(BW_g=BW_g)
    if sex_basis != _NASEM_14_3_SEX or population_scope != _NASEM_14_3_SCOPE:
        raise ModelBlockedError("NASEM Table 14-3 is male pooled Ross/Cobb evidence; scope mismatch")
    if not 108 <= BW_g <= 4306:
        raise OutOfDomainError("NASEM Table 14-3 equation domain is 108–4,306 g midpoint BW")
    return 1.265 - 0.000167 * BW_g + 0.0000000178 * BW_g ** 2


def nasem14_3_sid_lys_mg_d(
    BW_g: float, *, sex_basis: str, population_scope: str
) -> float:
    _require_finite(BW_g=BW_g)
    if sex_basis != _NASEM_14_3_SEX or population_scope != _NASEM_14_3_SCOPE:
        raise ModelBlockedError("NASEM Table 14-3 is male pooled Ross/Cobb evidence; scope mismatch")
    if not 108 <= BW_g <= 4306:
        raise OutOfDomainError("NASEM Table 14-3 equation domain is 108–4,306 g midpoint BW")
    return 328.1 + 0.979 * BW_g - 0.000133 * BW_g ** 2


def nasem14_3_sid_aa_from_lys(lys_value: float, amino_acid: str, *, basis: str,
                                sex_basis: str, population_scope: str) -> float:
    """Apply male pooled Ross/Cobb Table 14-3 ratios to SID Lys only."""
    _require_finite(lys_value=lys_value)
    if sex_basis != _NASEM_14_3_SEX or population_scope != _NASEM_14_3_SCOPE:
        raise ModelBlockedError("NASEM Table 14-3 AA ratios are male pooled Ross/Cobb evidence only")
    ratios = {
        "SAA": 0.76, "Met": 0.41, "Thr": 0.68, "Val": 0.77,
        "Ile": 0.69, "Arg": 1.07, "Trp": 0.17, "Leu": 1.07,
        "His": 0.37, "Phe": 0.63,
    }
    if basis not in {"SID_percent", "SID_mg_d"}:
        raise ValueError("basis must be SID_percent or SID_mg_d")
    if amino_acid not in ratios:
        raise ValueError("Unsupported Table 14-3 amino acid ratio")
    if lys_value < 0:
        raise ValueError("Lys value cannot be negative")
    return lys_value * ratios[amino_acid]


def assert_same_energy_system(input_system: str, target_system: str) -> bool:
    if input_system not in _VALID_ENERGY_SYSTEMS or target_system not in _VALID_ENERGY_SYSTEMS:
        raise ValueError("Unknown energy-system identifier")
    if input_system != target_system:
        raise ValueError("ENERGY_SYSTEM_MISMATCH")
    return True


def ratio_constraint_slack(numerator: float, denominator: float,
                           minimum_ratio: float, *, denominator_minimum: float) -> float:
    """Linearized A/B >= r; require explicit positive lower bound on B."""
    _require_finite(numerator=numerator, denominator=denominator,
                    minimum_ratio=minimum_ratio, denominator_minimum=denominator_minimum)
    if numerator < 0 or denominator_minimum <= 0 or minimum_ratio < 0:
        raise ValueError("Require numerator >= 0, ratio >= 0, denominator minimum > 0")
    if denominator < denominator_minimum:
        raise OutOfDomainError("Ratio denominator is below the required positive minimum")
    return numerator - minimum_ratio * denominator


def validate_covariance_psd(matrix: Any, tol: float = 1e-10) -> bool:
    M = np.asarray(matrix, dtype=float)
    _require_finite(tol=tol)
    if tol < 0:
        raise ValueError("tol must be nonnegative")
    if M.ndim != 2 or M.shape[0] != M.shape[1] or M.shape[0] == 0:
        raise ValueError("Covariance must be a non-empty square matrix")
    if not np.all(np.isfinite(M)):
        raise ValueError("Covariance must contain only finite values")
    if not np.allclose(M, M.T, atol=tol, rtol=0):
        raise ValueError("Covariance must be symmetric")
    if float(np.min(np.linalg.eigvalsh(M))) < -tol:
        raise ValueError("Covariance must be positive semidefinite")
    return True


# Synthetic toy LP only. It is not a broiler ration or production optimizer.
_LP_COST = np.array([0.30, 0.50, 0.80], dtype=float)

def solve_synthetic_lp():
    c = _LP_COST.copy()
    A_ub = np.array([[-8, -46, 0], [-0.25, -2.90, 0],
                     [-13.5, -10.5, -35], [0, 0, 1]], dtype=float)
    b_ub = np.array([-18, -0.90, -12.5, 0.08], dtype=float)
    A_eq = np.array([[1.0, 1.0, 1.0]])
    b_eq = np.array([1.0])
    bounds = [(0, None), (0.15, 0.35), (0, 0.08)]
    return linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq,
                   bounds=bounds, method="highs")


def independent_validate_synthetic_lp(x: Any, tol: float = 1e-8) -> dict:
    _require_finite(tol=tol)
    if tol <= 0:
        raise ValueError("tol must be positive")
    x = np.asarray(x, dtype=float)
    if x.shape != (3,) or not np.all(np.isfinite(x)):
        raise ValueError("Expected exactly three finite ingredient fractions")
    cp = 8 * x[0] + 46 * x[1]
    lys = 0.25 * x[0] + 2.90 * x[1]
    energy = 13.5 * x[0] + 10.5 * x[1] + 35 * x[2]
    objective = 0.30 * x[0] + 0.50 * x[1] + 0.80 * x[2]
    return {
        "mass_balance": abs(float(np.sum(x)) - 1.0) <= tol,
        "cp_min": cp + tol >= 18.0,
        "lys_min": lys + tol >= 0.90,
        "energy_min": energy + tol >= 12.5,
        "soy_bounds": 0.15 - tol <= x[1] <= 0.35 + tol,
        "oil_max": x[2] <= 0.08 + tol,
        "nonnegative": bool(np.all(x >= -tol)),
        "objective_value": float(objective),
        "cp_value": float(cp),
        "lys_value": float(lys),
        "energy_value": float(energy),
    }


def validate_solver_output(result: Any, tol: float = 1e-8) -> dict:
    if result is None or not getattr(result, "success", False):
        raise ValueError("Solver did not return a successful solution")
    if getattr(result, "status", None) != 0:
        raise ValueError("Solver status is not optimal")
    if getattr(result, "x", None) is None or getattr(result, "fun", None) is None:
        raise ValueError("Solver result is missing primal solution or objective")
    _require_finite(solver_objective=result.fun, tol=tol)
    checks = independent_validate_synthetic_lp(result.x, tol=tol)
    flags = [checks[k] for k in (
        "mass_balance", "cp_min", "lys_min", "energy_min",
        "soy_bounds", "oil_max", "nonnegative"
    )]
    if not all(flags):
        raise ValueError("Independent synthetic-fixture validation failed")
    if abs(checks["objective_value"] - float(result.fun)) > tol * max(1.0, abs(float(result.fun))):
        raise ValueError("Independent objective recomputation does not match solver objective")
    return checks


def validate_rounded_synthetic_solution(x: Any, decimals: int = 3,
                                        tol: float = 1e-8) -> dict:
    if not isinstance(decimals, int) or decimals < 0 or decimals > 8:
        raise ValueError("decimals must be an integer in [0,8]")
    rounded = np.round(np.asarray(x, dtype=float), decimals)
    checks = independent_validate_synthetic_lp(rounded, tol=tol)
    flags = [checks[k] for k in (
        "mass_balance", "cp_min", "lys_min", "energy_min",
        "soy_bounds", "oil_max", "nonnegative"
    )]
    if not all(flags):
        raise ValueError("Rounded solution violates synthetic fixture constraints")
    return checks
