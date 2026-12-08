"""Deterministic scenario robustness; no probability claims without empirical distributions."""
from __future__ import annotations

import math


def scenario_robustness(
    inclusions: dict[str, float],
    scenarios: dict[str, dict],
    targets: dict[str, tuple[float | None, float | None]],
) -> dict:
    if not inclusions or not scenarios or not targets:
        raise ValueError("inclusions, scenarios and targets must be non-empty")
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0 for v in inclusions.values()):
        raise ValueError("invalid inclusion fractions")
    if abs(sum(inclusions.values()) - 1) > 1e-8:
        raise ValueError("formula mass balance must equal 1")
    for nutrient, bounds in targets.items():
        if len(bounds) != 2:
            raise ValueError(f"{nutrient}: target must contain min and max")
        lo, hi = bounds
        for label, value in (("minimum", lo), ("maximum", hi)):
            if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0):
                raise ValueError(f"{nutrient}: invalid {label}")
        if lo is None and hi is None:
            raise ValueError(f"{nutrient}: at least one target bound is required")
        if lo is not None and hi is not None and lo > hi:
            raise ValueError(f"{nutrient}: minimum exceeds maximum")

    results = []
    for scenario_id, scenario in scenarios.items():
        if not scenario_id or not isinstance(scenario, dict) or "nutrients_per_kg" not in scenario:
            raise ValueError("each scenario needs an ID and nutrients_per_kg")
        matrix = scenario["nutrients_per_kg"]
        costs = scenario.get("cost_per_kg", {})
        supply, violations = {}, []
        for nutrient, (lo, hi) in targets.items():
            value = 0.0
            for ing, frac in inclusions.items():
                if ing not in matrix or nutrient not in matrix[ing]:
                    raise ValueError(f"{scenario_id}: missing {nutrient} for {ing}")
                v = matrix[ing][nutrient]
                if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0:
                    raise ValueError(f"{scenario_id}: invalid {nutrient} for {ing}")
                value += frac * v
            supply[nutrient] = value
            if lo is not None and value < lo:
                violations.append(f"{nutrient}:DEFICIT")
            if hi is not None and value > hi:
                violations.append(f"{nutrient}:EXCESS")
        cost = None
        if costs:
            if set(costs) != set(inclusions):
                raise ValueError("scenario costs must cover all formula ingredients")
            if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0 for v in costs.values()):
                raise ValueError("invalid scenario cost")
            cost = sum(inclusions[i] * costs[i] for i in inclusions)
        results.append({
            "scenario_id": scenario_id, "nutrient_supply": supply,
            "violations": violations, "cost_per_kg_feed": cost,
        })
    return {
        "scenarios": results,
        "all_scenarios_meet_targets": all(not x["violations"] for x in results),
        "probability_statement": None,
        "policy": "Scenario analysis only; no probability/chance constraint without validated lot distributions and covariance.",
        "production_eligible": False,
    }
