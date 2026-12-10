"""Dated user-supplied price scenarios and contract-price locks (not prediction)."""
from __future__ import annotations

from datetime import date
from typing import Mapping, Sequence
import math

from .formulation import Ingredient, NutrientConstraint, RatioConstraint
from .price_sensitivity import run_price_sensitivity


def run_dated_price_scenarios(
    ingredients: Sequence[Ingredient],
    constraints: Sequence[NutrientConstraint],
    base_price_snapshot: Mapping,
    dated_price_scenarios: Mapping[str, Mapping[str, float]],
    *,
    contract_price_locks: Mapping[str, Mapping] | None = None,
    ratio_constraints: Sequence[RatioConstraint] = (),
    **solver_kwargs,
) -> dict:
    if not dated_price_scenarios:
        raise ValueError("dated_price_scenarios must be non-empty")
    locks = contract_price_locks or {}
    known = set(base_price_snapshot.get("selected_prices_irr_per_kg", {}))
    if set(locks) - known:
        raise ValueError("contract price locks contain ingredients outside the base price snapshot")
    dated = {}
    lock_events = []
    for date_text, scenario in dated_price_scenarios.items():
        try:
            scenario_date = date.fromisoformat(date_text)
        except Exception as exc:
            raise ValueError(f"invalid scenario date {date_text}") from exc
        if not isinstance(scenario, Mapping) or set(scenario) - known:
            raise ValueError(f"{date_text}: price scenario must map known ingredient IDs")
        effective = dict(base_price_snapshot["selected_prices_irr_per_kg"])
        for ingredient_id, price in scenario.items():
            if isinstance(price, bool) or not isinstance(price, (int, float)) or not math.isfinite(price) or price <= 0:
                raise ValueError(f"{date_text}/{ingredient_id}: price must be finite and >0 IRR/kg")
            effective[ingredient_id] = float(price)
        for ingredient_id, lock in locks.items():
            if not isinstance(lock, Mapping):
                raise ValueError(f"{ingredient_id}: contract lock must be a mapping")
            price = lock.get("price_irr_per_kg")
            valid_until = lock.get("valid_until")
            quote_id = lock.get("quote_id")
            if isinstance(price, bool) or not isinstance(price, (int, float)) or not math.isfinite(price) or price <= 0:
                raise ValueError(f"{ingredient_id}: contract price must be finite and >0")
            if not isinstance(valid_until, str) or not quote_id:
                raise ValueError(f"{ingredient_id}: contract lock requires valid_until and quote_id")
            expiry = date.fromisoformat(valid_until)
            if scenario_date <= expiry:
                effective[ingredient_id] = float(price)
                lock_events.append({"date": date_text, "ingredient_id": ingredient_id,
                                    "quote_id": quote_id, "price_irr_per_kg": float(price),
                                    "valid_until": valid_until, "applied": True})
            else:
                lock_events.append({"date": date_text, "ingredient_id": ingredient_id,
                                    "quote_id": quote_id, "valid_until": valid_until,
                                    "applied": False, "reason": "CONTRACT_PRICE_EXPIRED"})
        dated[date_text] = effective
    result = run_price_sensitivity(
        ingredients, constraints, base_price_snapshot,
        scenarios=dated, scenario_kind="OVERRIDE",
        ratio_constraints=ratio_constraints, **solver_kwargs,
    )
    result["forecast_type"] = "USER_DEFINED_DATED_PRICE_SCENARIOS_NOT_STATISTICAL_FORECAST"
    result["contract_price_lock_events"] = lock_events
    result["warnings"] = list(result.get("warnings", [])) + [
        "No statistical price prediction is generated; every future price is user-supplied.",
        "After a contract expires, no replacement price is inferred; the dated scenario/base price must be reviewed.",
    ]
    return result
