from adineh.main import _v163_runtime
from adineh.engine_v163_adapter import _build_constraints, _build_ingredients
from adineh_v163.manual_workbench import analyze_manual_formula
from adineh.schemas import RationAnalysisRequest


def test_research_preview_exact_analysis_accepts_user_entered_values_without_price():
    source = {
        "source_id": "USER_PROFILE",
        "source_version": "user-v1",
        "source_hash": "a" * 64,
        "locator": "tenant_ingredients/test/nutrients",
        "evidence_class": "user_entered",
    }
    payload = RationAnalysisRequest.model_validate({
        "strain_profile_id": "ROSS_308",
        "profile_version": "fixture-v1",
        "profile_provenance": {**source, "evidence_class": "breeder_recommendation"},
        "phase_code": "STARTER",
        "age_day": 14,
        "sex_basis": "as_hatched",
        "requirement_policy": "breeder_recommendation",
        "currency": "IRR",
        "inclusions": {"A": 0.65, "B": 0.35},
        "ingredients": [
            {
                "ingredient_id": key,
                "canonical_name": key,
                "nutrients": {
                    "CP": {
                        "value": value,
                        "unit": "g/kg",
                        "basis": "as_fed",
                        "digestibility_system": "total",
                        "provenance": source,
                    }
                },
                "provenance": source,
            }
            for key, value in (("A", 200), ("B", 400))
        ],
        "requirements": [{
            "nutrient_id": "CP",
            "lower": 150,
            "upper": 300,
            "unit": "g/kg",
            "basis": "as_fed",
            "digestibility_system": "total",
            "provenance": {**source, "evidence_class": "breeder_recommendation"},
        }],
    })
    _, V163Ingredient, NutrientConstraint, NutrientMeta, RatioConstraint, _, _ = _v163_runtime()

    ingredients = _build_ingredients(payload, "RESEARCH_PREVIEW", V163Ingredient, NutrientMeta)
    constraints, ratios = _build_constraints(payload, NutrientConstraint, RatioConstraint)
    result = analyze_manual_formula(
        payload.inclusions,
        ingredients,
        constraints,
        ratio_constraints=ratios,
        input_unit="FRACTION",
    )

    assert len(ingredients) == 2
    assert ingredients[0].cost_per_kg == 0.0
    assert ingredients[0].nutrients_per_kg["CP"] == 200
    assert ingredients[0].evidence_class == "MANUAL_EXPERT_OVERRIDE"
    assert result["nutrient_totals"]["CP"] == 270
    assert result["cost_status"] == "INCOMPLETE"
    assert result["ingredient_cost_per_kg_feed"] is None
