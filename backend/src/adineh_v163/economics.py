"""Time- and currency-explicit feed economics; no price or performance imputation."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import math


@dataclass(frozen=True)
class Price:
    value: float
    currency: str
    unit: str
    valid_date: date
    supplier_or_market: str


def evaluate_economics(
    feed_cost_per_kg: float,
    feed_intake_kg_bird: float,
    live_weight_gain_kg: float,
    live_bird_price_per_kg: Price | None = None,
    sale_live_weight_kg: float | None = None,
    chick_cost_per_bird: float | None = None,
    other_variable_cost_per_bird: float | None = None,
    currency: str | None = None,
) -> dict:
    vals = [feed_cost_per_kg, feed_intake_kg_bird, live_weight_gain_kg]
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0 for v in vals) or live_weight_gain_kg <= 0:
        raise ValueError("feed cost/intake must be finite and >=0; live weight gain must be >0")
    for name, value in (("chick_cost_per_bird", chick_cost_per_bird), ("other_variable_cost_per_bird", other_variable_cost_per_bird)):
        if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0):
            raise ValueError(f"{name} must be finite and >=0")
    feed_cost = feed_cost_per_kg * feed_intake_kg_bird
    cost_per_kg_gain = feed_cost / live_weight_gain_kg
    result = {
        "feed_cost_per_kg_feed": feed_cost_per_kg,
        "feed_intake_kg_bird": feed_intake_kg_bird,
        "feed_cost_per_bird": feed_cost,
        "feed_cost_per_kg_live_gain": cost_per_kg_gain,
        "currency": currency,
        "revenue_per_bird": None,
        "gross_margin_after_listed_variable_costs": None,
        "status": "FEED_COST_ONLY",
        "production_eligible": False,
    }
    if live_bird_price_per_kg is not None:
        p = live_bird_price_per_kg
        if (
            isinstance(p.value, bool) or not isinstance(p.value, (int, float)) or not math.isfinite(p.value) or p.value <= 0
            or not p.currency or p.unit != "currency/kg liveweight"
            or not isinstance(p.valid_date, date) or not p.supplier_or_market
        ):
            raise ValueError("live bird price requires positive value, currency/kg liveweight, valid date and source")
        if currency is None or p.currency != currency:
            raise ValueError("live price currency must match requested currency")
        if sale_live_weight_kg is None or isinstance(sale_live_weight_kg, bool) or not isinstance(sale_live_weight_kg, (int, float)) or not math.isfinite(sale_live_weight_kg) or sale_live_weight_kg <= 0:
            raise ValueError("sale_live_weight_kg is required and must be >0 when sale price is supplied")
        revenue = sale_live_weight_kg * p.value
        costs = feed_cost + (chick_cost_per_bird or 0) + (other_variable_cost_per_bird or 0)
        result.update(
            revenue_per_bird=revenue,
            gross_margin_after_listed_variable_costs=revenue - costs,
            status="MARGIN_SCENARIO",
            price_valid_date=p.valid_date.isoformat(),
            price_source=p.supplier_or_market,
        )
    return result
