"""Explicit active-candidate selection from the full storage ingredient catalog."""
from __future__ import annotations

from typing import Sequence

from .formulation import Ingredient


def select_active_ingredients(
    storage_ingredients: Sequence[Ingredient],
    selected_ingredient_ids: Sequence[str],
    *,
    required_ingredient_ids: Sequence[str] = (),
    forbidden_ingredient_ids: Sequence[str] = (),
) -> dict:
    """Return the active formulation candidate set and preserve the untouched catalog.

    This mirrors the storage-vs-active composition matrix pattern in WUFFDA. Nothing is
    activated or deleted implicitly; selected IDs are an explicit user decision.
    """
    if not storage_ingredients:
        raise ValueError("storage_ingredients must be non-empty")
    catalog = {i.ingredient_id: i for i in storage_ingredients}
    if len(catalog) != len(storage_ingredients):
        raise ValueError("storage ingredient IDs must be unique")
    if isinstance(selected_ingredient_ids, str) or not selected_ingredient_ids or any(not isinstance(x, str) or not x for x in selected_ingredient_ids):
        raise ValueError("selected_ingredient_ids must be a non-empty sequence of IDs")
    if isinstance(required_ingredient_ids, str) or isinstance(forbidden_ingredient_ids, str):
        raise ValueError("required and forbidden IDs must be sequences, not strings")
    if len(set(selected_ingredient_ids)) != len(selected_ingredient_ids):
        raise ValueError("selected ingredient IDs must be unique")
    selected = set(selected_ingredient_ids)
    required = set(required_ingredient_ids)
    forbidden = set(forbidden_ingredient_ids)
    if selected - set(catalog):
        raise ValueError(f"unknown selected ingredient IDs: {sorted(selected-set(catalog))}")
    if required - set(catalog) or forbidden - set(catalog):
        raise ValueError("required or forbidden ingredient IDs contain unknown IDs")
    if required & forbidden:
        raise ValueError("an ingredient cannot be both required and forbidden")
    if required - selected:
        raise ValueError(f"required ingredients must be selected: {sorted(required-selected)}")
    if selected & forbidden:
        raise ValueError(f"forbidden ingredients cannot be active: {sorted(selected & forbidden)}")
    active = [catalog[k] for k in selected_ingredient_ids]
    storage_only = sorted(set(catalog) - selected)
    return {
        "status": "ACTIVE_INGREDIENT_SET_READY",
        "active_ingredients": active,
        "active_ingredient_ids": list(selected_ingredient_ids),
        "storage_only_ingredient_ids": storage_only,
        "required_ingredient_ids": sorted(required),
        "forbidden_ingredient_ids": sorted(forbidden),
        "catalog_unchanged": True,
        "selection_is_explicit": True,
    }
