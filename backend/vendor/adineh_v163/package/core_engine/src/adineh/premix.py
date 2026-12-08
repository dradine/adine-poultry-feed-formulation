"""Reusable premix creation, nutrient/cost roll-up and raw-material expansion."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence
import math

from .formulation import Ingredient


@dataclass(frozen=True)
class PremixDefinition:
    premix_ingredient: Ingredient
    raw_composition_fraction: Mapping[str, float]
    premix_version: str
    source_formula_id: str


def build_reusable_premix(
    premix_id: str,
    inclusion_fraction: Mapping[str, float],
    ingredients: Sequence[Ingredient],
    *,
    premix_version: str,
    source_formula_id: str,
    name: str | None = None,
    min_inclusion: float = 0.0,
    max_inclusion: float = 1.0,
) -> PremixDefinition:
    if not premix_id or not premix_version or not source_formula_id:
        raise ValueError("premix_id, premix_version and source_formula_id are required")
    if not inclusion_fraction or abs(sum(inclusion_fraction.values()) - 1.0) > 1e-8:
        raise ValueError("premix composition must sum to 1.0")
    by_id = {i.ingredient_id: i for i in ingredients}
    if set(inclusion_fraction) - set(by_id):
        raise ValueError("premix composition contains unknown ingredient IDs")
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0 for v in inclusion_fraction.values()):
        raise ValueError("premix fractions must be finite and >=0")
    used = {k: v for k, v in inclusion_fraction.items() if v > 1e-12}
    selected = [by_id[k] for k in used]
    currencies = {i.cost_currency for i in selected}
    if len(currencies) != 1 or None in currencies:
        raise ValueError("premix ingredients must share one explicit currency")
    nutrient_sets = {tuple(sorted(i.nutrients_per_kg)) for i in selected}
    if len(nutrient_sets) != 1:
        raise ValueError("premix ingredients must share a complete nutrient matrix; missing is not zero")
    nutrient_ids = next(iter(nutrient_sets))
    metadata_sets = {tuple(sorted((k, v.unit, v.basis, v.system_id) for k, v in (i.nutrient_metadata or {}).items())) for i in selected}
    if len(metadata_sets) != 1:
        raise ValueError("premix nutrient metadata must be consistent")
    nutrient_totals = {
        n: sum(used[i.ingredient_id] * i.nutrients_per_kg[n] for i in selected)
        for n in nutrient_ids
    }
    metadata = dict(selected[0].nutrient_metadata or {})
    cost = sum(used[i.ingredient_id] * float(i.cost_per_kg) for i in selected)
    # A calculated blend is not an assayed finished premix lot. Keep it scenario-only
    # until the manufactured premix itself has a reviewed COA.
    premix = Ingredient(
        ingredient_id=premix_id, cost_per_kg=cost,
        nutrients_per_kg=nutrient_totals,
        min_inclusion=min_inclusion, max_inclusion=max_inclusion,
        matrix_status="MANUAL_SCENARIO",
        nutrient_metadata=metadata, cost_currency=next(iter(currencies)),
        evidence_class="PREMIX_CALCULATED_FROM_INPUTS_REQUIRES_FINISHED_PREMIX_COA",
        source_id="PREMIX_ROLLUP", source_version=premix_version,
        source_locator=f"premix/{source_formula_id}/{premix_version}",
    )
    return PremixDefinition(premix, dict(used), premix_version, source_formula_id)


def expand_formula_with_premixes(
    inclusion_fraction: Mapping[str, float],
    premixes: Mapping[str, PremixDefinition],
    *,
    max_depth: int = 20,
) -> dict:
    if not inclusion_fraction or abs(sum(inclusion_fraction.values()) - 1.0) > 1e-8:
        raise ValueError("formula inclusion must sum to 1.0")
    if isinstance(max_depth, bool) or not isinstance(max_depth, int) or max_depth < 1:
        raise ValueError("max_depth must be a positive integer")
    expanded: dict[str, float] = {}
    lineage: dict[str, list[str]] = {}

    def expand(item_id: str, amount: float, stack: tuple[str, ...], depth: int):
        if depth > max_depth:
            raise ValueError("premix expansion exceeded max_depth")
        if item_id in stack:
            raise ValueError("circular premix dependency: " + " -> ".join(stack + (item_id,)))
        definition = premixes.get(item_id)
        if definition is None:
            expanded[item_id] = expanded.get(item_id, 0.0) + amount
            lineage.setdefault(item_id, []).append("RAW")
            return
        if abs(sum(definition.raw_composition_fraction.values()) - 1.0) > 1e-8:
            raise ValueError(f"{item_id}: premix definition mass balance failed")
        for child_id, child_fraction in definition.raw_composition_fraction.items():
            expand(child_id, amount * child_fraction, stack + (item_id,), depth + 1)

    for item_id, fraction in inclusion_fraction.items():
        if isinstance(fraction, bool) or not isinstance(fraction, (int, float)) or not math.isfinite(fraction) or fraction < 0:
            raise ValueError(f"invalid inclusion for {item_id}")
        expand(item_id, float(fraction), (), 0)
    total = sum(expanded.values())
    if not math.isclose(total, 1.0, rel_tol=0.0, abs_tol=1e-8):
        raise ValueError(f"expanded raw material formula does not sum to 1.0: {total}")
    return {"raw_ingredient_inclusion_fraction": expanded,
            "raw_ingredient_inclusion_percent": {k: v * 100 for k, v in expanded.items()},
            "premix_lineage": lineage,
            "mass_fraction": total,
            "production_eligible": False}
