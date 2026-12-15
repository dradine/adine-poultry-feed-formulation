from __future__ import annotations

from adineh import engine
from adineh.schemas import RationAnalysisRequest
from test_manual_ration_scenarios import _scenario


def test_exact_manual_analysis_never_calls_optimizer_and_preserves_inclusions(monkeypatch):
    formulation = _scenario("starter")
    fractions = {
        ingredient.ingredient_id: 1.0 / len(formulation.ingredients)
        for ingredient in formulation.ingredients
    }
    # Keep a precisely balanced vector while avoiding any solver dependency.
    fractions["MAIZE"] += 1.0 - sum(fractions.values())
    original = dict(fractions)
    request = RationAnalysisRequest(
        strain_profile_id=formulation.strain_profile_id,
        profile_version=formulation.profile_version,
        profile_provenance=formulation.profile_provenance,
        phase_code=formulation.phase_code,
        age_day=formulation.age_day,
        sex_basis=formulation.sex_basis,
        requirement_policy="synthetic",
        inclusions=fractions,
        ingredients=formulation.ingredients,
        requirements=formulation.requirements,
    )

    def forbidden_solver(*args, **kwargs):
        raise AssertionError("Exact manual analysis must never invoke an optimizer")

    monkeypatch.setattr(engine, "linprog", forbidden_solver)
    monkeypatch.setattr(engine, "milp", forbidden_solver)
    result = engine.analyze(request)

    assert result["status"] == "ANALYSIS_ONLY_NO_FORMULA_CHANGE"
    assert result["result_class"] == "analysis"
    assert result["inclusions"] == original
    assert request.inclusions == original
    assert abs(result["mass_balance"] - 1.0) <= 1e-8
    assert all(row["status"] in {"LOW", "HIGH", "WITHIN_RANGE"} for row in result["nutrients"])
