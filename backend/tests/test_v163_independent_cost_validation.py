from __future__ import annotations

from dataclasses import replace

from adineh_v163.formulation import (
    Ingredient,
    NutrientConstraint,
    NutrientMeta,
    solve_least_cost,
)
from adineh_v163.phase_formulation import _independent_validate


def ingredients():
    meta = NutrientMeta("g/kg", "as-fed", "NA")
    return [
        Ingredient(
            "A", 1.0, {"CP": 200.0}, 0.0, 1.0,
            matrix_status="MANUAL_SCENARIO",
            nutrient_metadata={"CP": meta},
            cost_currency="IRR",
        ),
        Ingredient(
            "B", 2.0, {"CP": 500.0}, 0.0, 1.0,
            matrix_status="MANUAL_SCENARIO",
            nutrient_metadata={"CP": meta},
            cost_currency="IRR",
        ),
    ]


def solved_case():
    items = ingredients()
    constraints = [
        NutrientConstraint(
            "CP",
            minimum_per_kg=300.0,
            unit="g/kg",
            basis="as-fed",
            system_id="NA",
        )
    ]
    result = solve_least_cost(items, constraints, run_mode="SCENARIO")
    return result, items, constraints


def test_independent_phase_validator_recomputes_actual_feed_cost():
    result, items, constraints = solved_case()
    report = _independent_validate(result, items, constraints, [])
    assert report.passed is True


def test_independent_phase_validator_rejects_tampered_reported_feed_cost():
    result, items, constraints = solved_case()
    tampered = replace(
        result,
        objective_cost_per_kg=result.objective_cost_per_kg + 1.0,
    )
    report = _independent_validate(tampered, items, constraints, [])
    assert report.passed is False
    assert any("differs from recomputed cost" in error for error in report.errors)


def test_independent_phase_validator_rejects_cost_above_configured_cap():
    result, items, constraints = solved_case()
    tampered = replace(
        result,
        cost_cap_per_kg=result.objective_cost_per_kg - 0.1,
    )
    report = _independent_validate(tampered, items, constraints, [])
    assert report.passed is False
    assert any("exceeds configured cost cap" in error for error in report.errors)


def test_independent_phase_validator_rejects_tampered_min_cost_objective_value():
    result, items, constraints = solved_case()
    tampered = replace(result, objective_value=result.objective_value + 1.0)
    report = _independent_validate(tampered, items, constraints, [])
    assert report.passed is False
    assert any("MIN_COST objective" in error for error in report.errors)


def test_independent_phase_validator_rejects_currency_mismatch():
    result, items, constraints = solved_case()
    tampered = replace(result, cost_currency="USD")
    report = _independent_validate(tampered, items, constraints, [])
    assert report.passed is False
    assert any("currency mismatch" in error for error in report.errors)


def test_independent_phase_validator_rejects_blank_currency():
    result, items, constraints = solved_case()
    blank_items = [replace(item, cost_currency="   ") for item in items]
    tampered = replace(result, cost_currency="   ")
    report = _independent_validate(tampered, blank_items, constraints, [])
    assert report.passed is False
    assert any("blank currency" in error for error in report.errors)
