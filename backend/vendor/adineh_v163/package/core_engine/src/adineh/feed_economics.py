"""Finished-feed cost accounting, bag costing and configurable selling-price calculations.

Tax, margins and manufacturing overheads are explicit user inputs. No Iranian tax rate,
margin, freight, overhead or packaging cost is hard-coded.
"""
from __future__ import annotations

from typing import Mapping
import math


def _number(value, label: str, *, minimum: float = 0.0, allow_none: bool = False):
    if value is None and allow_none:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < minimum:
        raise ValueError(f"{label} must be finite and >= {minimum}")
    return float(value)


def calculate_finished_feed_costing(
    inclusion_fraction: Mapping[str, float],
    ingredient_prices_per_kg: Mapping[str, float],
    *,
    currency: str,
    batch_kg: float,
    manufacturing_overhead_per_kg: float = 0.0,
    freight_in_per_kg: float = 0.0,
    other_cost_per_kg: float = 0.0,
    shrink_loss_fraction: float = 0.0,
    packaging_cost_per_bag: float = 0.0,
    bag_weight_kg: float | None = None,
    sales_margin_percent: float | None = None,
    margin_basis: str = "MARKUP_ON_COST",
    tax_percent: float = 0.0,
    mass_tolerance: float = 1e-6,
) -> dict:
    if not isinstance(inclusion_fraction, Mapping) or not inclusion_fraction:
        raise ValueError("inclusion_fraction must be a non-empty mapping")
    if not isinstance(ingredient_prices_per_kg, Mapping):
        raise ValueError("ingredient_prices_per_kg must be a mapping")
    if not isinstance(currency, str) or not currency.strip():
        raise ValueError("currency is required")
    batch_kg = _number(batch_kg, "batch_kg", minimum=1e-12)
    manufacturing_overhead_per_kg = _number(manufacturing_overhead_per_kg, "manufacturing_overhead_per_kg")
    freight_in_per_kg = _number(freight_in_per_kg, "freight_in_per_kg")
    other_cost_per_kg = _number(other_cost_per_kg, "other_cost_per_kg")
    shrink_loss_fraction = _number(shrink_loss_fraction, "shrink_loss_fraction")
    if shrink_loss_fraction >= 1:
        raise ValueError("shrink_loss_fraction must be <1")
    packaging_cost_per_bag = _number(packaging_cost_per_bag, "packaging_cost_per_bag")
    tax_percent = _number(tax_percent, "tax_percent")
    if tax_percent > 100:
        raise ValueError("tax_percent must be <=100")
    mass_tolerance = _number(mass_tolerance, "mass_tolerance")
    if margin_basis not in {"MARKUP_ON_COST", "GROSS_MARGIN_ON_SALE"}:
        raise ValueError("margin_basis must be MARKUP_ON_COST or GROSS_MARGIN_ON_SALE")
    if sales_margin_percent is not None:
        sales_margin_percent = _number(sales_margin_percent, "sales_margin_percent")
        if margin_basis == "GROSS_MARGIN_ON_SALE" and sales_margin_percent >= 100:
            raise ValueError("gross margin percentage must be <100")
    if bag_weight_kg is not None:
        bag_weight_kg = _number(bag_weight_kg, "bag_weight_kg", minimum=1e-12)
    if packaging_cost_per_bag > 0 and bag_weight_kg is None:
        raise ValueError("bag_weight_kg is required when packaging_cost_per_bag is non-zero")

    ids = set(inclusion_fraction)
    if set(ingredient_prices_per_kg) - ids:
        raise ValueError("ingredient price map contains ingredients not used in the formula")
    values = {}
    for ingredient_id, fraction in inclusion_fraction.items():
        if not isinstance(ingredient_id, str) or not ingredient_id:
            raise ValueError("ingredient IDs must be non-empty strings")
        fraction = _number(fraction, f"{ingredient_id}/inclusion")
        if fraction > 1:
            raise ValueError(f"{ingredient_id}: inclusion fraction must be <=1")
        if fraction > 0 and ingredient_id not in ingredient_prices_per_kg:
            raise ValueError(f"{ingredient_id}: missing price; complete cost cannot be reported")
        values[ingredient_id] = fraction
    total_fraction = sum(values.values())
    if abs(total_fraction - 1.0) > mass_tolerance:
        raise ValueError(f"formula mass balance is {total_fraction:.9f}, expected 1.0 within tolerance")

    material_cost = 0.0
    material_rows = []
    for ingredient_id, fraction in sorted(values.items()):
        if fraction <= 0:
            continue
        price = _number(ingredient_prices_per_kg[ingredient_id], f"{ingredient_id}/price", minimum=0)
        contribution = fraction * price
        material_cost += contribution
        material_rows.append({
            "ingredient_id": ingredient_id,
            "inclusion_fraction": fraction,
            "inclusion_percent": fraction * 100,
            "price_per_kg": price,
            "cost_contribution_per_kg_feed": contribution,
        })

    # Shrink is applied to input raw-material requirement; conversion costs are
    # treated as costs per kg of saleable output. Packaging is separately costed.
    material_cost_after_shrink = material_cost / (1.0 - shrink_loss_fraction)
    conversion_cost = manufacturing_overhead_per_kg + freight_in_per_kg + other_cost_per_kg
    packaging_cost_per_kg = 0.0 if bag_weight_kg is None else packaging_cost_per_bag / bag_weight_kg
    unit_cost_excluding_packaging = material_cost_after_shrink + conversion_cost
    unit_cost = unit_cost_excluding_packaging + packaging_cost_per_kg

    bags_required = None
    actual_batch_packaging_cost = 0.0
    if bag_weight_kg is not None:
        bags_required = int(math.ceil(batch_kg / bag_weight_kg - 1e-12))
        actual_batch_packaging_cost = bags_required * packaging_cost_per_bag
    batch_material_cost = material_cost_after_shrink * batch_kg
    batch_conversion_cost = conversion_cost * batch_kg
    batch_cost = batch_material_cost + batch_conversion_cost + actual_batch_packaging_cost
    batch_effective_cost_per_kg = batch_cost / batch_kg

    selling_price_per_kg_ex_tax = None
    selling_price_per_kg_including_tax = None
    selling_price_per_bag_ex_tax = None
    selling_price_per_bag_including_tax = None
    if sales_margin_percent is not None:
        if margin_basis == "MARKUP_ON_COST":
            selling_price_per_kg_ex_tax = unit_cost * (1.0 + sales_margin_percent / 100.0)
        else:
            selling_price_per_kg_ex_tax = unit_cost / (1.0 - sales_margin_percent / 100.0)
        selling_price_per_kg_including_tax = selling_price_per_kg_ex_tax * (1.0 + tax_percent / 100.0)
        if bag_weight_kg is not None:
            selling_price_per_bag_ex_tax = selling_price_per_kg_ex_tax * bag_weight_kg
            selling_price_per_bag_including_tax = selling_price_per_kg_including_tax * bag_weight_kg

    return {
        "status": "COSTING_COMPLETE",
        "currency": currency,
        "batch_kg": batch_kg,
        "mass_balance_fraction": total_fraction,
        "ingredient_cost_rows": material_rows,
        "raw_material_cost_per_kg_feed": material_cost,
        "raw_material_cost_after_shrink_per_kg": material_cost_after_shrink,
        "manufacturing_overhead_per_kg": manufacturing_overhead_per_kg,
        "freight_in_per_kg": freight_in_per_kg,
        "other_cost_per_kg": other_cost_per_kg,
        "packaging_cost_per_kg_theoretical": packaging_cost_per_kg,
        "unit_cost_excluding_packaging_per_kg": unit_cost_excluding_packaging,
        "finished_feed_cost_per_kg_theoretical": unit_cost,
        "finished_feed_cost_per_tonne_theoretical": unit_cost * 1000.0,
        "bags_required": bags_required,
        "packaging_cost_for_batch": actual_batch_packaging_cost,
        "batch_raw_material_cost": batch_material_cost,
        "batch_conversion_cost": batch_conversion_cost,
        "batch_total_cost": batch_cost,
        "batch_effective_cost_per_kg": batch_effective_cost_per_kg,
        "margin_basis": margin_basis if sales_margin_percent is not None else None,
        "sales_margin_percent": sales_margin_percent,
        "tax_percent": tax_percent if sales_margin_percent is not None else None,
        "selling_price_per_kg_ex_tax": selling_price_per_kg_ex_tax,
        "selling_price_per_kg_including_tax": selling_price_per_kg_including_tax,
        "selling_price_per_bag_ex_tax": selling_price_per_bag_ex_tax,
        "selling_price_per_bag_including_tax": selling_price_per_bag_including_tax,
        "production_eligible": False,
        "warnings": [
            "All overhead, freight, packaging, shrink, margin and tax inputs are user-supplied assumptions.",
            "Tax is shown as a separate selling-price add-on; confirm applicable tax treatment before invoicing.",
            "Batch packaging uses a whole-bag ceiling; theoretical unit costing may differ for partial bags.",
        ],
    }
