"""Read-only nutrient supply and target comparison with strict unit/basis/system matching."""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Mapping

from .formulation import NutrientMeta


@dataclass(frozen=True)
class Target:
    minimum: float | None = None
    maximum: float | None = None
    unit: str = "g/kg"
    basis: str = "as-fed"
    system_id: str = "NA"


def analyze_ration(
    inclusions: dict[str, float],
    matrix: dict[str, dict[str, float]],
    targets: dict[str, Target],
    prices_per_kg: dict[str, float] | None = None,
    tolerance: float = 1e-8,
    matrix_metadata: Mapping[str, Mapping[str, NutrientMeta]] | None = None,
) -> dict:
    if not inclusions or set(inclusions) != set(matrix):
        raise ValueError("formula and matrix ingredient keys differ or are empty")
    if matrix_metadata is None or set(matrix_metadata) != set(inclusions):
        raise ValueError("matrix nutrient metadata is mandatory for unit/basis/system-safe analysis")
    if isinstance(tolerance, bool) or not isinstance(tolerance, (int, float)) or not math.isfinite(tolerance) or tolerance < 0:
        raise ValueError("tolerance must be finite and >=0")
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0 for v in inclusions.values()):
        raise ValueError("invalid inclusion fraction")
    total = sum(inclusions.values())
    if abs(total - 1) > tolerance:
        raise ValueError("formula must sum to 1.0")
    if not targets:
        raise ValueError("at least one nutrient target is required")

    supply = {}
    for nutrient, target in targets.items():
        if not isinstance(target, Target):
            raise ValueError(f"{nutrient}: target must be a Target object")
        if target.minimum is None and target.maximum is None:
            raise ValueError(f"{nutrient}: at least one minimum/maximum is required")
        for label, value in (("minimum", target.minimum), ("maximum", target.maximum)):
            if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0):
                raise ValueError(f"{nutrient}: {label} must be finite and >=0")
        if target.minimum is not None and target.maximum is not None and target.minimum > target.maximum:
            raise ValueError(f"{nutrient}: minimum exceeds maximum")
        if not all([target.unit, target.basis, target.system_id]):
            raise ValueError(f"{nutrient}: target unit/basis/system_id are mandatory")

        value = 0.0
        for ing, frac in inclusions.items():
            if nutrient not in matrix[ing]:
                raise ValueError(f"missing {nutrient} for {ing}")
            if nutrient not in matrix_metadata[ing]:
                raise ValueError(f"missing metadata for {nutrient} in {ing}")
            meta = matrix_metadata[ing][nutrient]
            if not isinstance(meta, NutrientMeta):
                raise ValueError(f"invalid metadata object for {nutrient} in {ing}")
            meta.validate()
            if (meta.unit, meta.basis, meta.system_id) != (target.unit, target.basis, target.system_id):
                raise ValueError(
                    f"{ing}/{nutrient}: metadata mismatch "
                    f"{(meta.unit, meta.basis, meta.system_id)} != "
                    f"{(target.unit, target.basis, target.system_id)}"
                )
            v = matrix[ing][nutrient]
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0:
                raise ValueError(f"invalid {nutrient} for {ing}")
            value += frac * v
        status = "MEETS"
        if target.minimum is not None and value < target.minimum - tolerance:
            status = "DEFICIT"
        if target.maximum is not None and value > target.maximum + tolerance:
            status = "EXCESS"
        supply[nutrient] = {
            "supply": value, "unit": target.unit, "basis": target.basis,
            "system_id": target.system_id, "minimum": target.minimum,
            "maximum": target.maximum, "status": status,
            "deviation_from_min": None if target.minimum is None else value - target.minimum,
            "deviation_from_max": None if target.maximum is None else value - target.maximum,
        }

    cost = None
    if prices_per_kg is not None:
        if set(prices_per_kg) != set(inclusions):
            raise ValueError("price map must cover exact formula ingredients")
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0 for v in prices_per_kg.values()):
            raise ValueError("invalid price")
        cost = sum(inclusions[k] * prices_per_kg[k] for k in inclusions)
    return {
        "mass_fraction": total, "nutrient_supply": supply,
        "ingredient_cost_per_kg_feed": cost,
        "status": "PASS" if all(x["status"] == "MEETS" for x in supply.values()) else "NUTRIENT_WARNING",
        "read_only": True, "production_eligible": False,
    }


def analyze_ration_with_price_snapshot(
    inclusions: dict[str, float],
    ingredients,
    targets: dict[str, Target],
    price_snapshot: Mapping,
    tolerance: float = 1e-8,
) -> dict:
    """Analyze a given ration and attach costs only when every formula ingredient is priced.

    Nutrient analysis remains available when a price is missing, but the cost is explicitly
    INCOMPLETE; a missing price is never replaced with zero or a market average.
    """
    by_id = {i.ingredient_id: i for i in ingredients}
    if set(inclusions) - set(by_id):
        raise ValueError("ingredient objects are missing for one or more formula ingredients")
    formula_ids = set(inclusions)
    selected_prices = dict(price_snapshot.get("selected_prices_irr_per_kg", {}))
    missing = sorted(formula_ids - set(selected_prices))
    matrix = {k: dict(by_id[k].nutrients_per_kg) for k in inclusions}
    metadata = {k: dict(by_id[k].nutrient_metadata or {}) for k in inclusions}
    if missing:
        report = analyze_ration(inclusions, matrix, targets, prices_per_kg=None,
                                tolerance=tolerance, matrix_metadata=metadata)
        report.update({
            "ingredient_cost_per_kg_feed": None,
            "cost_status": "INCOMPLETE",
            "missing_price_ingredient_ids": missing,
            "cost_currency": "IRR",
            "price_snapshot_as_of": price_snapshot.get("as_of_date"),
            "price_provenance": {},
            "warnings": ["MISSING_PRICE_NOT_IMPUTED; nutrient analysis is complete but total feed cost is unavailable."],
        })
        return report
    prices = {k: float(selected_prices[k]) for k in inclusions}
    report = analyze_ration(inclusions, matrix, targets, prices_per_kg=prices,
                            tolerance=tolerance, matrix_metadata=metadata)
    report.update({
        "cost_status": "COMPLETE",
        "missing_price_ingredient_ids": [],
        "cost_currency": "IRR",
        "price_snapshot_as_of": price_snapshot.get("as_of_date"),
        "price_provenance": {k: price_snapshot.get("provenance", {}).get(k) for k in inclusions},
        "warnings": list(price_snapshot.get("warnings", [])),
    })
    return report
