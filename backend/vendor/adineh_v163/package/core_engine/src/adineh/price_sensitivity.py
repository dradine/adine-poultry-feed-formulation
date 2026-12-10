"""Re-solved price what-if analysis; never substitutes for LP dual sensitivity."""
from __future__ import annotations

from dataclasses import replace
from typing import Mapping, Sequence
import math

from .formulation import Ingredient, NutrientConstraint, RatioConstraint
from .multi_scenario import generate_multi_scenario_formulations
from .price_book import prepare_priced_ingredients


def run_price_sensitivity(
    base_ingredients: Sequence[Ingredient],
    constraints: Sequence[NutrientConstraint],
    price_snapshot: Mapping,
    *,
    scenarios: Mapping[str, Mapping[str, float]] | None = None,
    scenario_kind: str = "MULTIPLIER",
    ratio_constraints: Sequence[RatioConstraint] = (),
    optional_ingredient_enabled: Mapping[str, bool] | None = None,
    required_ingredient_ids: Sequence[str] = (),
    **formulation_kwargs,
) -> dict:
    """Re-solve the complete formulation for each supplied price scenario.

    MULTIPLIER scenarios map ingredient IDs to positive multipliers. OVERRIDE scenarios
    map ingredient IDs to replacement IRR/kg prices. Missing IDs retain the base snapshot
    price. The routine reports actual re-optimized formulas, not a linear extrapolation.
    """
    if scenario_kind not in {"MULTIPLIER", "OVERRIDE"}:
        raise ValueError("scenario_kind must be MULTIPLIER or OVERRIDE")
    if not scenarios:
        raise ValueError("at least one named price scenario is required")
    if not isinstance(price_snapshot, Mapping) or price_snapshot.get("currency") != "IRR" or price_snapshot.get("unit") != "per_kg":
        raise ValueError("price_snapshot must be normalized to IRR per kg")
    run_mode = formulation_kwargs.get("run_mode", "SCENARIO")
    if run_mode not in {"SCENARIO", "OPERATIONAL"}:
        raise ValueError("run_mode must be SCENARIO or OPERATIONAL")
    site_id = formulation_kwargs.get("site_id")
    if price_snapshot.get("site_id") != site_id:
        return {"status": "BLOCKED_PRICE_SNAPSHOT_SITE_MISMATCH", "scenarios": {},
                "production_eligible": False}
    base_prices = price_snapshot.get("selected_prices_irr_per_kg", {})
    provenance = price_snapshot.get("provenance", {})
    if not isinstance(base_prices, Mapping) or not isinstance(provenance, Mapping):
        raise ValueError("price snapshot prices and provenance must be mappings")
    prepared = prepare_priced_ingredients(
        base_ingredients, price_snapshot,
        optional_ingredient_enabled=optional_ingredient_enabled,
        required_ingredient_ids=required_ingredient_ids,
        run_mode=run_mode,
        site_id=formulation_kwargs.get("site_id"),
        allow_global_quotes=formulation_kwargs.get("allow_global_quotes", False),
        max_price_age_days=formulation_kwargs.get("max_price_age_days"),
    )
    if prepared["status"] != "PRICED_CANDIDATES_READY":
        return {"status": "BLOCKED_PRICE_COVERAGE", "price_coverage": prepared,
                "scenarios": {}, "production_eligible": False}
    base_ids = {i.ingredient_id for i in prepared["ingredients"]}
    results = {}
    run_mode = formulation_kwargs.get("run_mode", "SCENARIO")
    if run_mode not in {"SCENARIO", "OPERATIONAL"}:
        raise ValueError("run_mode must be SCENARIO or OPERATIONAL")
    for scenario_id, changes in scenarios.items():
        if not isinstance(scenario_id, str) or not scenario_id:
            raise ValueError("scenario IDs must be non-empty strings")
        if not isinstance(changes, Mapping) or set(changes) - base_ids:
            raise ValueError(f"{scenario_id}: price changes must map known ingredient IDs")
        adjusted = []
        for ing in prepared["ingredients"]:
            price = float(ing.cost_per_kg)
            if ing.ingredient_id in changes:
                value = changes[ing.ingredient_id]
                if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
                    raise ValueError(f"{scenario_id}/{ing.ingredient_id}: price change must be finite and >0")
                price = price * float(value) if scenario_kind == "MULTIPLIER" else float(value)
            adjusted.append(replace(ing, cost_per_kg=price, cost_currency="IRR"))
        result = generate_multi_scenario_formulations(
            adjusted, constraints, ratio_constraints=ratio_constraints,
            run_mode=run_mode, **{k: v for k, v in formulation_kwargs.items()
                                   if k not in {"run_mode", "allow_global_quotes", "max_price_age_days"}},
        )
        results[scenario_id] = {
            "status": result.get("status"),
            "alternatives": result.get("alternatives", []),
            "budget_diagnostic": result.get("budget_diagnostic"),
            "warnings": result.get("warnings", []),
            "price_changes": dict(changes),
            "price_sensitivity_case": scenario_id,
            "production_eligible": False,
        }
    all_ready = all(x["status"] in {"MULTI_OPTION_READY", "ECONOMIC_OPTION_READY"} for x in results.values())
    return {
        "status": "PRICE_SENSITIVITY_COMPLETE" if all_ready else "PRICE_SENSITIVITY_PARTIAL",
        "scenario_kind": scenario_kind,
        "base_price_snapshot_as_of": price_snapshot.get("as_of_date"),
        "scenarios": results,
        "production_eligible": False,
        "warnings": [] if all_ready else ["ONE_OR_MORE_PRICE_CASES_NOT_FEASIBLE_OR_BLOCKED"],
        "interpretation": "Each price case is independently re-optimized. LP shadow prices are local derivatives and are not a substitute for these full what-if solves.",
    }


def run_low_base_high_market_sensitivity(
    base_ingredients: Sequence[Ingredient],
    constraints: Sequence[NutrientConstraint],
    price_snapshot: Mapping,
    *,
    ratio_constraints: Sequence[RatioConstraint] = (),
    **formulation_kwargs,
) -> dict:
    """Create LOW/BASE/HIGH cases from reviewed market min/max ranges when available."""
    selected = price_snapshot.get("selected_prices_irr_per_kg", {})
    provenance = price_snapshot.get("provenance", {})
    low, high = {}, {}
    no_range = []
    for ingredient_id, base_price in selected.items():
        p = provenance.get(ingredient_id, {})
        lo, hi = p.get("market_min_irr_per_kg"), p.get("market_max_irr_per_kg")
        if lo is None or hi is None:
            low[ingredient_id] = float(base_price)
            high[ingredient_id] = float(base_price)
            no_range.append(ingredient_id)
        else:
            if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0 for v in (lo, hi)) or lo > hi:
                raise ValueError(f"{ingredient_id}: invalid market min/max price range")
            low[ingredient_id] = float(lo)
            high[ingredient_id] = float(hi)
    result = run_price_sensitivity(
        base_ingredients, constraints, price_snapshot,
        scenarios={"LOW": low, "BASE": dict(selected), "HIGH": high},
        scenario_kind="OVERRIDE", ratio_constraints=ratio_constraints,
        **formulation_kwargs,
    )
    result["market_range_missing_ingredient_ids"] = sorted(no_range)
    if no_range:
        result["warnings"] = list(result.get("warnings", [])) + [
            "LOW_HIGH_CASES_USE_BASE_PRICE_WHERE_NO_REVIEWED_MARKET_RANGE_EXISTS"
        ]
    return result
