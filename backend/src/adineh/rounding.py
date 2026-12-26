from __future__ import annotations

"""Deterministic, bound-aware rounding for candidate inclusion fractions."""

import math
from decimal import Decimal, ROUND_HALF_UP
from typing import Mapping, Sequence

from .errors import InputValidationError
from .schemas import Ingredient


def round_inclusions_with_mass_balance(
    fractions: Mapping[str, float],
    ingredients: Sequence[Ingredient],
    decimals: int,
    *,
    prefer_low_cost: bool = True,
) -> dict[str, float]:
    if not isinstance(decimals, int) or decimals < 0 or decimals > 8:
        raise InputValidationError("Rounding decimals must be an integer from 0 to 8")

    ingredient_ids = [item.ingredient_id for item in ingredients]
    if len(ingredient_ids) != len(set(ingredient_ids)):
        raise InputValidationError("Rounding requires unique ingredient identifiers")
    if set(fractions) != set(ingredient_ids):
        # Preserve the rounded values; the independent validator will reject
        # missing or unexpected identifiers rather than silently repairing them.
        return {
            iid: round(float(value), decimals)
            for iid, value in fractions.items()
        }

    scale = 10 ** decimals
    quantum = Decimal("1")
    rounded_ticks: dict[str, int] = {}
    for iid in ingredient_ids:
        try:
            value = float(fractions[iid])
        except (TypeError, ValueError, OverflowError) as exc:
            raise InputValidationError(f"Invalid inclusion fraction for {iid}") from exc
        if not math.isfinite(value) or value < -1e-8:
            raise InputValidationError(f"Invalid inclusion fraction for {iid}")
        value = max(0.0, value)
        rounded_ticks[iid] = int(
            (Decimal(str(value)) * scale).quantize(quantum, rounding=ROUND_HALF_UP)
        )

    residual_ticks = scale - sum(rounded_ticks.values())
    if residual_ticks == 0:
        return {iid: rounded_ticks[iid] / scale for iid in ingredient_ids}

    direction = 1 if residual_ticks > 0 else -1
    candidates: list[tuple[float | None, int, str]] = []
    for item in ingredients:
        iid = item.ingredient_id
        minimum = float(item.min_inclusion)
        maximum = float(item.max_inclusion)
        try:
            cost = float(item.cost_per_kg) if prefer_low_cost else None
        except (TypeError, ValueError, OverflowError) as exc:
            raise InputValidationError(f"Cost-aware rounding requires a numeric price for {iid}") from exc
        if not all(math.isfinite(value) for value in (minimum, maximum)):
            raise InputValidationError(f"Non-finite rounding metadata for {iid}")
        if prefer_low_cost and (cost is None or not math.isfinite(cost) or cost < 0):
            raise InputValidationError(f"Invalid price metadata for cost-aware rounding of {iid}")
        if minimum < 0 or maximum > 1 or minimum > maximum:
            raise InputValidationError(f"Invalid rounding metadata for {iid}")

        minimum_ticks = math.ceil(minimum * scale - 1e-9)
        maximum_ticks = math.floor(maximum * scale + 1e-9)
        current_ticks = rounded_ticks[iid]
        capacity = (
            maximum_ticks - current_ticks
            if direction > 0
            else current_ticks - minimum_ticks
        )
        if capacity > 0:
            candidates.append((cost, capacity, iid))

    if prefer_low_cost:
        if direction > 0:
            candidates.sort(key=lambda item: (float(item[0]), -item[1], item[2]))
        else:
            candidates.sort(key=lambda item: (-float(item[0]), -item[1], item[2]))
    else:
        # Without prices, rounding residuals are assigned by available grid
        # capacity and stable ingredient ID; no synthetic price is introduced.
        candidates.sort(key=lambda item: (-item[1], item[2]))

    remaining = abs(residual_ticks)
    adjusted = dict(rounded_ticks)
    for _cost, capacity, iid in candidates:
        delta = min(remaining, capacity)
        adjusted[iid] += direction * delta
        remaining -= delta
        if remaining == 0:
            break

    if remaining != 0:
        # No precision-preserving adjustment satisfies all ingredient bounds.
        # Return the original rounded vector; independent validation will mark
        # it as requiring more precision or reformulation.
        return {iid: rounded_ticks[iid] / scale for iid in ingredient_ids}

    return {iid: adjusted[iid] / scale for iid in ingredient_ids}
