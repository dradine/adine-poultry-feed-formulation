from __future__ import annotations

import pytest

from adineh.engine import analyze, formulate
from adineh.schemas import (
    FormulationRequest,
    RationAnalysisRequest,
    RationAnalysisIngredient,
    MultiScenarioFormulationRequest,
    ManualWorkbenchRequest,
    Ingredient,
    NutrientRequirement,
    NutrientValue,
    SourceProvenance,
)

HASH = "0" * 64
SOURCE = SourceProvenance(
    source_id="SYNTHETIC_MANUAL_QA",
    source_version="2026-12-10",
    source_hash=HASH,
    locator="backend/tests/test_manual_ration_scenarios.py",
    evidence_class="synthetic",
    license_status="unknown",
)

# Deliberately synthetic, approximate as-fed nutrient matrix for software QA only.
# Values are g/kg except AMEn (kcal/kg). They are not approved ingredient specifications.
RAW_INGREDIENTS = [
    ("MAIZE", "Maize grain", 595_000, 0.350, 0.750, {"CP":85, "AMEn":3350, "LYS":2.0, "MC":3.2, "THR":2.8, "CA":0.3, "AVP":0.8, "NA":0.2}),
    ("SOY46", "Soybean meal 46%", 866_000, 0.150, 0.450, {"CP":460, "AMEn":2450, "LYS":25.5, "MC":11.5, "THR":16.5, "CA":3.0, "AVP":2.2, "NA":0.2}),
    ("OIL", "Vegetable oil", 1_400_000, 0.010, 0.060, {"CP":0, "AMEn":8800, "LYS":0, "MC":0, "THR":0, "CA":0, "AVP":0, "NA":0}),
    ("LIMESTONE", "Limestone", 10_750, 0.005, 0.020, {"CP":0, "AMEn":0, "LYS":0, "MC":0, "THR":0, "CA":380, "AVP":0, "NA":0}),
    ("MCP", "Monocalcium phosphate", 3_052_000, 0.005, 0.030, {"CP":0, "AMEn":0, "LYS":0, "MC":0, "THR":0, "CA":165, "AVP":215, "NA":0}),
    ("SALT", "Salt", 150_000, 0.005, 0.006, {"CP":0, "AMEn":0, "LYS":0, "MC":0, "THR":0, "CA":0, "AVP":0, "NA":393}),
    ("DL_MET", "DL-methionine", 18_400_000, 0.000, 0.005, {"CP":0, "AMEn":0, "LYS":0, "MC":990, "THR":0, "CA":0, "AVP":0, "NA":0}),
    ("LYS_HCL", "L-lysine HCl", 9_150_000, 0.000, 0.005, {"CP":0, "AMEn":0, "LYS":780, "MC":0, "THR":0, "CA":0, "AVP":0, "NA":0}),
    ("L_THR", "L-threonine", 17_750_000, 0.000, 0.005, {"CP":0, "AMEn":0, "LYS":0, "MC":0, "THR":980, "CA":0, "AVP":0, "NA":0}),
    ("PREMIX", "Vitamin-mineral premix", 2_500_000, 0.002, 0.005, {"CP":0, "AMEn":0, "LYS":0, "MC":0, "THR":0, "CA":0, "AVP":0, "NA":0}),
]

PHASES = {
    "pre_starter": {"age": 7, "cp": (220, 235), "energy": 2900, "lys": 4.4, "mc": 2.8, "thr": 2.8, "ca": 9.0, "avp": 4.5, "na": 1.8},
    "starter": {"age": 10, "cp": (220, 235), "energy": 2950, "lys": 4.2, "mc": 2.6, "thr": 2.6, "ca": 9.0, "avp": 4.5, "na": 1.8},
    "grower": {"age": 24, "cp": (205, 220), "energy": 3050, "lys": 3.8, "mc": 2.4, "thr": 2.4, "ca": 8.0, "avp": 4.0, "na": 1.8},
    "finisher": {"age": 35, "cp": (190, 205), "energy": 3150, "lys": 3.4, "mc": 2.2, "thr": 2.2, "ca": 7.5, "avp": 3.5, "na": 1.8},
}


def _nutrient(value: float, unit: str, *, digestibility: str = "not_applicable", energy: str | None = None):
    return NutrientValue(
        value=float(value), unit=unit, basis="as_fed",
        digestibility_system=digestibility, energy_system=energy, provenance=SOURCE,
    )


def _scenario(phase: str) -> FormulationRequest:
    spec = PHASES[phase]
    ingredients = []
    for ingredient_id, name, price_irr, min_inc, max_inc, values in RAW_INGREDIENTS:
        nutrients = {
            "CRUDE_PROTEIN": _nutrient(values["CP"], "g/kg"),
            "AMEn": _nutrient(values["AMEn"], "kcal/kg", energy="AMEn"),
            "AA_LYS_SID": _nutrient(values["LYS"], "g/kg", digestibility="SID"),
            "AA_MET_CYS_SID": _nutrient(values["MC"], "g/kg", digestibility="SID"),
            "AA_THR_SID": _nutrient(values["THR"], "g/kg", digestibility="SID"),
            "CALCIUM_TOTAL": _nutrient(values["CA"], "g/kg"),
            "AVAILABLE_P_BROILER": _nutrient(values["AVP"], "g/kg", digestibility="available_classical"),
            "SODIUM": _nutrient(values["NA"], "g/kg"),
        }
        ingredients.append(Ingredient(
            ingredient_id=ingredient_id, canonical_name=name, nutrients=nutrients,
            cost_per_kg=float(price_irr), cost_currency="IRR",
            min_inclusion=min_inc, max_inclusion=max_inc,
            provenance=SOURCE, cost_provenance=SOURCE,
        ))

    # Small numerical guard bands keep the 5-decimal displayed formula away from LP boundaries.
    cp_lower, cp_upper = spec["cp"]
    requirements = [
        NutrientRequirement(nutrient_id="CRUDE_PROTEIN", unit="g/kg", basis="as_fed", lower=cp_lower, upper=cp_upper - 0.5, provenance=SOURCE),
        NutrientRequirement(nutrient_id="AMEn", unit="kcal/kg", basis="as_fed", energy_system="AMEn", lower=spec["energy"] + 1.0, provenance=SOURCE),
        NutrientRequirement(nutrient_id="AA_LYS_SID", unit="g/1000kcal", basis="as_fed", digestibility_system="SID", ratio_energy_nutrient_id="AMEn", ratio_numerator_unit="g/kg", ratio_denominator_unit="kcal/kg", energy_system="AMEn", lower=spec["lys"] + 0.01, provenance=SOURCE),
        NutrientRequirement(nutrient_id="AA_MET_CYS_SID", unit="g/1000kcal", basis="as_fed", digestibility_system="SID", ratio_energy_nutrient_id="AMEn", ratio_numerator_unit="g/kg", ratio_denominator_unit="kcal/kg", energy_system="AMEn", lower=spec["mc"] + 0.01, provenance=SOURCE),
        NutrientRequirement(nutrient_id="AA_THR_SID", unit="g/1000kcal", basis="as_fed", digestibility_system="SID", ratio_energy_nutrient_id="AMEn", ratio_numerator_unit="g/kg", ratio_denominator_unit="kcal/kg", energy_system="AMEn", lower=spec["thr"] + 0.01, provenance=SOURCE),
        NutrientRequirement(nutrient_id="CALCIUM_TOTAL", unit="g/kg", basis="as_fed", lower=spec["ca"] + 0.02, provenance=SOURCE),
        NutrientRequirement(nutrient_id="AVAILABLE_P_BROILER", unit="g/kg", basis="as_fed", digestibility_system="available_classical", lower=spec["avp"] + 0.02, provenance=SOURCE),
        NutrientRequirement(nutrient_id="SODIUM", unit="g/kg", basis="as_fed", lower=spec["na"] + 0.02, provenance=SOURCE),
    ]
    return FormulationRequest(
        strain_profile_id="ROSS_308", profile_version="synthetic-qa",
        profile_provenance=SOURCE, phase_code=phase.upper(), age_day=spec["age"],
        sex_basis="as_hatched", requirement_policy="synthetic",
        ingredients=ingredients, requirements=requirements, currency="IRR", decimals=5,
    )


@pytest.mark.parametrize("phase", ["pre_starter", "starter", "grower", "finisher"])
def test_manual_broiler_phase_scenarios_generate_independently_validated_candidates(phase: str):
    result = formulate(_scenario(phase))
    # Keep the requested 5-decimal output when feasible; otherwise the engine
    # must increase precision (up to 8 decimals) and independently revalidate.
    assert result["status"] == "CANDIDATE_NOT_APPROVED"
    assert result["result_class"] == "candidate_only"
    assert result["independent_validation"]["valid"] is True
    assert result["rounded_validation"]["valid"] is True
    assert result["rounding_decimals_used"] == 5
    assert result["rounding_repair_used"] is True
    assert result["rounding_policy"]["nutrient_tolerance_relaxed"] is False
    assert result["rounding_policy"]["independent_validation_tolerance"] == 1e-8
    assert result["rounding_policy"]["grid_step_percentage_points"] == pytest.approx(0.001)
    impact = result["rounding_impact"]
    assert impact["method"] == "independent_before_after_recalculation"
    assert impact["nutrient_tolerance_relaxed"] is False
    assert len(impact["ingredient_changes"]) == len(_scenario(phase).ingredients)
    assert impact["newly_introduced_ingredient_count"] == sum(
        1 for row in impact["ingredient_changes"]
        if row["newly_introduced_by_rounding"]
    )
    assert impact["small_inclusion_warning_count"] == sum(
        1 for row in impact["ingredient_changes"]
        if row["small_inclusion_warning"]
    )
    assert {row["nutrient_id"] for row in impact["nutrient_changes"]} == {
        requirement.nutrient_id for requirement in _scenario(phase).requirements
    }
    assert all(
        row["nearest_bound_margin_after_rounding"] >= -1e-8
        for row in impact["nutrient_changes"]
    )
    assert abs(sum(result["inclusions"].values()) - 1.0) <= 1e-8
    assert abs(sum(result["rounded_inclusions"].values()) - 1.0) <= 1e-8
    assert result["cost_per_kg_as_fed"] > 0
    assert result["rounded_cost_per_kg_as_fed"] > 0
    assert result["approval_required"] is True
    assert result["plant_feasibility"] == "NOT_ASSESSED"
    assert all(row["status"] == "WITHIN_RANGE" for row in result["analysis"]["nutrients"])


def test_manual_scenario_prices_are_synthetic_and_not_operational_records():
    request = _scenario("starter")
    assert all(item.provenance.evidence_class == "synthetic" for item in request.ingredients)
    assert all(item.cost_provenance.evidence_class == "synthetic" for item in request.ingredients)
    assert request.requirement_policy == "synthetic"


def test_exact_manual_ration_analysis_preserves_inclusions_and_reports_cost():
    formulation = _scenario("starter")
    candidate = formulate(formulation)
    exact_inclusions = candidate["rounded_inclusions"]
    request = RationAnalysisRequest(
        strain_profile_id=formulation.strain_profile_id,
        profile_version=formulation.profile_version,
        profile_provenance=formulation.profile_provenance,
        phase_code=formulation.phase_code,
        age_day=formulation.age_day,
        sex_basis=formulation.sex_basis,
        requirement_policy="synthetic",
        inclusions=exact_inclusions,
        ingredients=[RationAnalysisIngredient.model_validate(item.model_dump()) for item in formulation.ingredients],
        requirements=formulation.requirements,
    )
    result = analyze(request)
    assert result["status"] == "ANALYSIS_ONLY_NO_FORMULA_CHANGE"
    assert result["inclusions"] == exact_inclusions
    assert result["mass_balance"] == pytest.approx(1.0, abs=1e-8)
    expected_cost = sum(
        exact_inclusions[item.ingredient_id] * item.cost_per_kg
        for item in formulation.ingredients
    )
    assert result["cost_per_kg_as_fed"] == pytest.approx(expected_cost)
    assert result["currency"] == "IRR"
    assert len(result["cost_contributions"]) == len(formulation.ingredients)


def test_exact_manual_ration_analysis_rejects_mass_imbalance_without_normalizing():
    formulation = _scenario("starter")
    candidate = formulate(formulation)
    exact_inclusions = candidate["rounded_inclusions"]
    ingredients = [
        RationAnalysisIngredient.model_validate(
            item.model_copy(update={"min_inclusion": 0.0, "max_inclusion": 1.0}).model_dump()
        )
        for item in formulation.ingredients
    ]
    first_id = next(iter(exact_inclusions))
    exact_inclusions[first_id] += 0.01
    request = RationAnalysisRequest(
        strain_profile_id=formulation.strain_profile_id,
        profile_version=formulation.profile_version,
        profile_provenance=formulation.profile_provenance,
        phase_code=formulation.phase_code,
        age_day=formulation.age_day,
        sex_basis=formulation.sex_basis,
        requirement_policy="synthetic",
        inclusions=exact_inclusions,
        ingredients=ingredients,
        requirements=formulation.requirements,
    )
    with pytest.raises(Exception, match="Mass balance must equal 1.0"):
        analyze(request)



def _multi_scenario_schema_payload():
    formulation = _scenario("starter")
    breeder_source = SOURCE.model_copy(update={"evidence_class": "breeder_recommendation"})
    ingredients = formulation.ingredients
    requirements = [
        item.model_copy(update={"provenance": breeder_source})
        for item in formulation.requirements
    ]
    return {
        **formulation.model_dump(mode="python"),
        "profile_provenance": breeder_source,
        "requirement_policy": "breeder_recommendation",
        "requirements": requirements,
        "ingredients": ingredients,
    }


def test_multi_scenario_request_accepts_price_and_batch_budget_caps():
    payload = MultiScenarioFormulationRequest.model_validate({
        **_multi_scenario_schema_payload(),
        "target_price_per_kg": 450000,
        "total_budget": 2250000000,
        "batch_size_kg": 5000,
        "unavailable_ingredient_ids": [],
    })
    assert payload.target_price_per_kg == 450000
    assert payload.total_budget == 2250000000
    assert payload.batch_size_kg == 5000


def test_multi_scenario_request_requires_batch_size_for_total_budget():
    with pytest.raises(Exception, match="batch_size_kg is required"):
        MultiScenarioFormulationRequest.model_validate({
            **_multi_scenario_schema_payload(),
            "total_budget": 2250000000,
        })


def test_multi_scenario_request_rejects_unselected_unavailable_ingredients():
    with pytest.raises(Exception, match="Unavailable ingredient IDs must be selected"):
        MultiScenarioFormulationRequest.model_validate({
            **_multi_scenario_schema_payload(),
            "unavailable_ingredient_ids": ["NOT_SELECTED"],
        })


def test_multi_scenario_request_rejects_synthetic_requirements():
    formulation = _scenario("starter")
    with pytest.raises(Exception, match="requires source-resolved requirements"):
        MultiScenarioFormulationRequest.model_validate(formulation.model_dump(mode="python"))



def test_manual_workbench_request_requires_exact_base_mass_and_reasoned_edit():
    payload = _multi_scenario_schema_payload()
    ingredient_ids = [item.ingredient_id for item in payload["ingredients"]]
    request = ManualWorkbenchRequest.model_validate({
        **payload,
        "base_inclusions": {ingredient_id: 1.0 / len(ingredient_ids) for ingredient_id in ingredient_ids},
        "remove_ingredient_ids": [ingredient_ids[-1]],
        "change_reason": "Remove unavailable ingredient and re-optimize",
    })
    assert request.remove_ingredient_ids == [ingredient_ids[-1]]


def test_manual_workbench_request_rejects_mass_imbalance_and_missing_reason():
    payload = _multi_scenario_schema_payload()
    ingredient_ids = [item.ingredient_id for item in payload["ingredients"]]
    with pytest.raises(Exception, match="mass balance must equal 1.0"):
        ManualWorkbenchRequest.model_validate({
            **payload,
            "base_inclusions": {ingredient_id: 0.5 / len(ingredient_ids) for ingredient_id in ingredient_ids},
            "remove_ingredient_ids": [ingredient_ids[-1]],
            "change_reason": "Test edit",
        })
    with pytest.raises(Exception, match="change_reason"):
        ManualWorkbenchRequest.model_validate({
            **payload,
            "base_inclusions": {ingredient_id: 1.0 / len(ingredient_ids) for ingredient_id in ingredient_ids},
            "remove_ingredient_ids": [ingredient_ids[-1]],
        })


def test_manual_workbench_request_rejects_addition_of_an_existing_base_ingredient():
    payload = _multi_scenario_schema_payload()
    ingredient_ids = [item.ingredient_id for item in payload["ingredients"]]
    with pytest.raises(Exception, match="cannot also be listed as additions"):
        ManualWorkbenchRequest.model_validate({
            **payload,
            "base_inclusions": {ingredient_id: 1.0 / len(ingredient_ids) for ingredient_id in ingredient_ids},
            "add_ingredient_ids": [ingredient_ids[0]],
            "change_reason": "Test edit",
        })
