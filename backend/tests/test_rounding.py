from types import SimpleNamespace

import pytest

from adineh.errors import InputValidationError
from adineh.rounding import round_inclusions_with_mass_balance


def ingredient(iid: str, cost: float, minimum: float = 0.0, maximum: float = 1.0):
    return SimpleNamespace(
        ingredient_id=iid,
        cost_per_kg=cost,
        min_inclusion=minimum,
        max_inclusion=maximum,
    )


def test_positive_rounding_residual_goes_to_cheapest_feasible_ingredient():
    ingredients = [ingredient("a", 100), ingredient("b", 200), ingredient("c", 300)]
    rounded = round_inclusions_with_mass_balance(
        {"a": 0.333333, "b": 0.333333, "c": 0.333334},
        ingredients,
        2,
    )
    assert rounded == {"a": 0.34, "b": 0.33, "c": 0.33}
    assert sum(rounded.values()) == pytest.approx(1.0, abs=1e-10)


def test_negative_rounding_residual_is_removed_from_most_expensive_feasible_ingredient():
    ingredients = [ingredient("a", 100), ingredient("b", 200), ingredient("c", 300)]
    rounded = round_inclusions_with_mass_balance(
        {"a": 0.335, "b": 0.335, "c": 0.33},
        ingredients,
        2,
    )
    assert rounded == {"a": 0.34, "b": 0.34, "c": 0.32}
    assert sum(rounded.values()) == pytest.approx(1.0, abs=1e-10)


def test_rounding_does_not_break_inclusion_bounds_to_force_mass_balance():
    ingredients = [
        ingredient("a", 100, 0, 0.333333),
        ingredient("b", 200, 0, 0.333333),
        ingredient("c", 300, 0, 0.333334),
    ]
    rounded = round_inclusions_with_mass_balance(
        {"a": 0.333333, "b": 0.333333, "c": 0.333334},
        ingredients,
        2,
    )
    assert rounded == {"a": 0.33, "b": 0.33, "c": 0.33}
    assert sum(rounded.values()) == pytest.approx(0.99)


def test_rounding_rejects_duplicate_ingredient_identifiers():
    ingredients = [ingredient("a", 100), ingredient("a", 200)]
    with pytest.raises(InputValidationError, match="unique ingredient identifiers"):
        round_inclusions_with_mass_balance({"a": 0.5}, ingredients, 2)


def test_rounding_clamps_tiny_negative_solver_noise():
    ingredients = [ingredient("a", 100), ingredient("b", 200), ingredient("c", 300)]
    rounded = round_inclusions_with_mass_balance(
        {"a": -1e-10, "b": 0.5, "c": 0.5000000001},
        ingredients,
        2,
    )
    assert rounded == {"a": 0.0, "b": 0.5, "c": 0.5}
    assert sum(rounded.values()) == pytest.approx(1.0, abs=1e-10)


def test_unpriced_rounding_uses_capacity_and_stable_id_without_dummy_cost():
    ingredients = [
        SimpleNamespace(ingredient_id="b", cost_per_kg=None, min_inclusion=0.0, max_inclusion=1.0),
        SimpleNamespace(ingredient_id="a", cost_per_kg=None, min_inclusion=0.0, max_inclusion=1.0),
    ]
    rounded = round_inclusions_with_mass_balance(
        {"a": 0.333333, "b": 0.666667}, ingredients, 5, prefer_low_cost=False
    )
    assert rounded == {"b": 0.66667, "a": 0.33333}
    assert sum(rounded.values()) == pytest.approx(1.0, abs=1e-10)


def test_cost_aware_rounding_rejects_missing_price():
    ingredients = [ingredient("a", 100), SimpleNamespace(
        ingredient_id="b", cost_per_kg=None, min_inclusion=0.0, max_inclusion=1.0
    )]
    with pytest.raises(InputValidationError, match="numeric price"):
        round_inclusions_with_mass_balance(
            {"a": 0.335, "b": 0.665}, ingredients, 2, prefer_low_cost=True
        )
