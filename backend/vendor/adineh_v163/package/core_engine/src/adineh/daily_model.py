"""Daily research integration: potential growth -> energy and factorial AA requirements.

This orchestrates independent published adapters. It is not a realized-farm predictor.
"""
from __future__ import annotations

from pathlib import Path
from .growth_profiles import Sakomura2026GrowthProfiles
from .factorial_aa import model1_requirement_mg_day, model2_requirement_mg_day, compare_models, PARAMS
from .energy_requirement import (
    critical_temperature_from_feathering,
    broiler_me_requirement_kcal_day,
    broiler_ne_requirement_kcal_day,
)


class DailyModelError(ValueError):
    pass


def simulate_daily_requirements(
    data_dir: str | Path,
    strain_product_id: str,
    sex: str,
    age_day: float,
    environmental_temperature_c: float,
    feathering_fraction: float | None = None,
) -> dict:
    if feathering_fraction is None:
        raise DailyModelError(
            "feathering_fraction must be supplied explicitly; the source does not provide an age-specific feathering curve"
        )
    gp = Sakomura2026GrowthProfiles(data_dir)
    g = gp.simulate_day(strain_product_id, sex, age_day)
    ct = critical_temperature_from_feathering(feathering_fraction)
    me = broiler_me_requirement_kcal_day(
        g["whole_body_weight_kg"], g["whole_body_gain_g_day"],
        environmental_temperature_c, ct,
    )
    total_protein_deposition = (
        g["body_protein_deposition_g_day"] + g["feather_protein_deposition_g_day"]
    )
    ne = broiler_ne_requirement_kcal_day(
        g["whole_body_weight_kg"], age_day, environmental_temperature_c,
        total_protein_deposition, g["lipid_deposition_g_day"],
    )
    aa = {}
    mature_bp = float(next(
        r["mature_weight_kg"] for r in gp.parameters
        if r["strain_product_id"] == strain_product_id
        and r["sex"] == sex.upper()
        and r["component"] == "body_protein"
    ))
    for nutrient in PARAMS:
        m1 = model1_requirement_mg_day(
            nutrient, g["whole_body_weight_kg"], g["whole_body_gain_g_day"]
        )
        # Model 2 is intentionally not evaluated: the source conflict in feather-loss
        # rate (0.001 vs 0.01 day^-1) remains unresolved. Never inject a silent default.
        aa[nutrient] = {"model1": m1,
            "model2": {"status":"BLOCKED_SOURCE_CONFLICT","production_eligible":False,
                       "reason":"FL feather-loss rate unresolved (0.001 vs 0.01 day^-1)"},
            "comparison": {"status":"NOT_COMPARABLE","policy":"Do not compare or average while Model 2 is blocked."}}
    return {
        "growth": g,
        "energy": {
            "ME": me,
            "NE": ne,
            "protein_deposition_components_g_day": {
                "feather_free_body": g["body_protein_deposition_g_day"],
                "feather": g["feather_protein_deposition_g_day"],
                "total_used_by_NE_model": total_protein_deposition,
            },
        },
        "amino_acids": aa,
        "policy": (
            "Research potential only. Model 1/2 remain separate; do not average or auto-select. "
            "Feathering fraction is an explicit user input because no age-specific feathering curve is supplied. "
            "Feed concentration requires actual or explicitly modeled FI."
        ),
        "production_eligible": False,
    }
