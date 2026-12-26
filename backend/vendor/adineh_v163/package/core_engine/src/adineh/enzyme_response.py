"""Discrete enzyme dose-tier scenarios using transparent nutrient credits.

Each tier is solved as a separate LP with a fixed dose. This avoids pretending that a
nonlinear enzyme response is linear or silently embedding unverified release values.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Mapping, Sequence
import math

from .formulation import Ingredient, NutrientConstraint, RatioConstraint, solve_least_cost


@dataclass(frozen=True)
class EnzymeDoseTier:
    tier_id: str
    inclusion_fraction: float
    nutrient_credits_per_kg_feed: Mapping[str, float]
    source_id: str
    source_locator: str
    method_version: str


def run_enzyme_dose_tier_scenarios(
    ingredients: Sequence[Ingredient],
    constraints: Sequence[NutrientConstraint],
    enzyme_ingredient_id: str,
    tiers: Sequence[EnzymeDoseTier],
    *,
    ratio_constraints: Sequence[RatioConstraint] = (),
    run_mode: str = "SCENARIO",
) -> dict:
    if run_mode != "SCENARIO":
        raise ValueError("enzyme response tier scenarios are SCENARIO-only until product-specific in-vivo credits and finished-feed release are validated")
    by_id = {i.ingredient_id: i for i in ingredients}
    if enzyme_ingredient_id not in by_id:
        raise ValueError("enzyme_ingredient_id is not in ingredient candidates")
    if not tiers:
        raise ValueError("at least one enzyme dose tier is required")
    if len({t.tier_id for t in tiers}) != len(tiers):
        raise ValueError("enzyme tier IDs must be unique")
    enzyme = by_id[enzyme_ingredient_id]
    nutrient_ids = {c.nutrient_id for c in constraints}
    results = []
    for tier in tiers:
        if not tier.tier_id or not tier.source_id or not tier.source_locator or not tier.method_version:
            raise ValueError("each enzyme tier requires ID and provenance")
        dose = tier.inclusion_fraction
        if isinstance(dose, bool) or not isinstance(dose, (int, float)) or not math.isfinite(dose) or not 0 <= dose <= 1:
            raise ValueError(f"{tier.tier_id}: dose must be a fraction in [0,1]")
        if not isinstance(tier.nutrient_credits_per_kg_feed, Mapping):
            raise ValueError(f"{tier.tier_id}: nutrient_credits_per_kg_feed must be a mapping")
        if set(tier.nutrient_credits_per_kg_feed) - nutrient_ids:
            raise ValueError(f"{tier.tier_id}: nutrient credit references unconstrained nutrients")
        if dose == 0 and any(abs(float(v)) > 1e-12 for v in tier.nutrient_credits_per_kg_feed.values()):
            raise ValueError(f"{tier.tier_id}: zero enzyme dose cannot carry nutrient credits")
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in tier.nutrient_credits_per_kg_feed.values()):
            raise ValueError(f"{tier.tier_id}: nutrient credits must be finite numbers")
        nutrient_matrix = dict(enzyme.nutrients_per_kg)
        if dose > 0:
            for nutrient_id, credit in tier.nutrient_credits_per_kg_feed.items():
                if nutrient_id not in nutrient_matrix:
                    raise ValueError(f"{tier.tier_id}: enzyme ingredient lacks nutrient column {nutrient_id}")
                nutrient_matrix[nutrient_id] += float(credit) / float(dose)
        tier_ingredient = replace(
            enzyme, nutrients_per_kg=nutrient_matrix,
            min_inclusion=float(dose), max_inclusion=float(dose),
            matrix_status="MANUAL_SCENARIO", evidence_class="MANUAL_EXPERT_OVERRIDE",
            source_id=tier.source_id, source_version=tier.method_version,
            source_locator=tier.source_locator,
        )
        tier_candidates = [tier_ingredient if i.ingredient_id == enzyme_ingredient_id else i for i in ingredients]
        try:
            result = solve_least_cost(
                tier_candidates, constraints, ratio_constraints=ratio_constraints,
                run_mode="SCENARIO", objective_name=f"MIN_COST_ENZYME_TIER_{tier.tier_id}",
            )
            results.append({"tier_id": tier.tier_id, "dose_fraction": float(dose),
                            "dose_percent": float(dose) * 100,
                            "status": result.status, "cost_per_kg": result.objective_cost_per_kg,
                            "inclusion_fraction": dict(result.inclusion_fraction),
                            "nutrient_totals": dict(result.nutrient_totals or {}),
                            "sensitivity_report": result.sensitivity_report,
                            "source_id": tier.source_id, "source_locator": tier.source_locator,
                            "method_version": tier.method_version})
        except Exception as exc:
            results.append({"tier_id": tier.tier_id, "dose_fraction": float(dose),
                            "status": "TIER_SOLVE_FAILED", "error": f"{type(exc).__name__}: {exc}"})
    feasible = [r for r in results if r.get("status") in {"OPTIMAL", "OPTIMAL_SCENARIO"}]
    return {
        "status": "ENZYME_TIER_SCENARIOS_COMPLETE" if feasible else "NO_FEASIBLE_ENZYME_TIER",
        "enzyme_ingredient_id": enzyme_ingredient_id,
        "results": results,
        "lowest_cost_feasible_tier": min(feasible, key=lambda x: x["cost_per_kg"]) if feasible else None,
        "method": "DISCRETE_FIXED_DOSE_TIER_ENUMERATION_WITH_EXPLICIT_NUTRIENT_CREDITS",
        "warnings": ["Enzyme nutrient credits must be supported by product-specific validated dose-response evidence.",
                     "This routine compares discrete dose scenarios; it does not estimate an in-vivo enzyme kinetic curve."],
        "production_eligible": False,
    }
