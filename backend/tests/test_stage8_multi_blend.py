from types import SimpleNamespace

import pytest

import adineh_v163.multi_blend as multi_blend_module


@pytest.mark.parametrize(
    "stock_kg,max_purchase_kg,missing_fragment",
    [
        ({}, {}, "missing explicit stock_kg"),
        ({"A": 100.0, "B": 100.0}, {}, "missing explicit max_purchase_kg"),
        ({"A": 100.0}, {"A": 0.0, "B": 0.0}, "missing explicit stock_kg"),
        ({"A": 100.0, "B": 100.0}, {"A": 0.0}, "missing explicit max_purchase_kg"),
    ],
)
def test_operational_multi_blend_rejects_missing_stock_or_purchase_caps(
    monkeypatch, stock_kg, max_purchase_kg, missing_fragment
):
    # Isolate the availability gate from the primary solver; incomplete capacity
    # data must be rejected before the joint LP can run.
    monkeypatch.setattr(multi_blend_module, "solve_least_cost", lambda *args, **kwargs: None)
    ingredients = [
        SimpleNamespace(ingredient_id="A", cost_currency="IRR"),
        SimpleNamespace(ingredient_id="B", cost_currency="IRR"),
    ]
    formulas = [
        multi_blend_module.BlendFormula(
            formula_id="starter",
            ingredient_ids=("A", "B"),
            constraints=(object(),),
            batch_kg=1000.0,
            batches=1,
        )
    ]
    with pytest.raises(ValueError, match=missing_fragment):
        multi_blend_module.solve_multi_blend(
            ingredients,
            formulas,
            stock_kg=stock_kg,
            max_purchase_kg=max_purchase_kg,
            run_mode="OPERATIONAL",
        )
