import pytest

from adineh_v163.manual_workbench import analyze_manual_formula_partial


def _nutrient(value):
    return {
        "value": value,
        "unit": "g/kg",
        "basis": "as_fed",
        "digestibility_system": "total",
        "energy_system": None,
    }


def _requirement():
    return {
        "nutrient_id": "CRUDE_PROTEIN",
        "unit": "g/kg",
        "basis": "as_fed",
        "digestibility_system": "total",
        "energy_system": None,
        "lower": 150,
        "upper": 300,
        "ratio_energy_nutrient_id": None,
    }


def test_partial_analysis_keeps_missing_supply_unknown_and_reports_known_subtotal():
    result = analyze_manual_formula_partial(
        {"A": 0.65, "B": 0.35},
        [
            {"ingredient_id": "A", "nutrients": {"CRUDE_PROTEIN": _nutrient(200)}},
            {"ingredient_id": "B", "nutrients": {}},
        ],
        [_requirement()],
    )

    row = result["nutrients"][0]
    assert result["status"] == "PARTIAL_DATA_ONLY"
    assert result["active_profile_validation"]["mass_fraction"] == pytest.approx(1.0)
    assert row["supply"] is None
    assert row["known_subtotal"] == pytest.approx(130.0)
    assert row["missing_ingredients"] == ["B"]
    assert result["production_eligible"] is False
    assert result["formula_changed"] is False
    assert result["optimization_performed"] is False


def test_partial_analysis_computes_only_fully_covered_nutrient_totals():
    result = analyze_manual_formula_partial(
        {"A": 0.65, "B": 0.35},
        [
            {"ingredient_id": "A", "nutrients": {"CRUDE_PROTEIN": _nutrient(200)}},
            {"ingredient_id": "B", "nutrients": {"CRUDE_PROTEIN": _nutrient(400)}},
        ],
        [_requirement()],
    )

    row = result["nutrients"][0]
    assert row["supply"] == pytest.approx(270.0)
    assert row["status"] == "WITHIN_RANGE"
    assert row["coverage_complete"] is True
    assert result["nutrient_totals"]["CRUDE_PROTEIN"] == pytest.approx(270.0)


def test_partial_analysis_never_normalizes_an_unbalanced_formula():
    with pytest.raises(ValueError, match="exactly 1.0"):
        analyze_manual_formula_partial(
            {"A": 0.60, "B": 0.35},
            [
                {"ingredient_id": "A", "nutrients": {"CRUDE_PROTEIN": _nutrient(200)}},
                {"ingredient_id": "B", "nutrients": {}},
            ],
            [_requirement()],
        )
