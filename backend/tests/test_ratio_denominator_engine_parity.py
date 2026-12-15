from __future__ import annotations

import numpy as np
import pytest

from adineh.engine import _analyze_vector, _milp_rounding_repair, _rounding_impact, analyze, formulate
from adineh.errors import InputValidationError
from adineh.schemas import (
    FormulationRequest,
    Ingredient,
    NutrientRequirement,
    NutrientValue,
    RationAnalysisRequest,
    SourceProvenance,
)

HASH = "a" * 64
DENOMINATOR_MINIMUM = 1e-9


def source() -> SourceProvenance:
    return SourceProvenance(
        source_id="RATIO_BOUNDARY_FIXTURE",
        source_version="1",
        source_hash=HASH,
        locator="tests/test_ratio_denominator_engine_parity.py",
        evidence_class="synthetic",
        license_status="public_domain",
    )


def build_request(energy: float) -> FormulationRequest:
    provenance = source()
    ingredient = Ingredient(
        ingredient_id="only",
        canonical_name="Synthetic boundary ingredient",
        nutrients={
            "SID_LYS": NutrientValue(
                value=energy * 0.5,
                unit="g/kg",
                basis="as_fed",
                digestibility_system="SID",
                energy_system=None,
                provenance=provenance,
            ),
            "AMEn": NutrientValue(
                value=energy,
                unit="kcal/kg",
                basis="as_fed",
                digestibility_system="not_applicable",
                energy_system="AMEn",
                provenance=provenance,
            ),
        },
        cost_per_kg=100.0,
        cost_currency="IRR",
        cost_basis="per_kg_as_fed",
        min_inclusion=0.0,
        max_inclusion=1.0,
        provenance=provenance,
        cost_provenance=provenance,
    )
    requirement = NutrientRequirement(
        nutrient_id="SID_LYS",
        unit="g/1000kcal",
        basis="as_fed",
        digestibility_system="SID",
        energy_system="AMEn",
        ratio_energy_nutrient_id="AMEn",
        ratio_numerator_unit="g/kg",
        ratio_denominator_unit="kcal/kg",
        lower=500.0,
        upper=500.0,
        provenance=provenance,
    )
    return FormulationRequest(
        strain_profile_id="ROSS_308",
        profile_version="synthetic-ratio-boundary-v1",
        profile_provenance=provenance,
        phase_code="STARTER",
        age_day=14,
        sex_basis="as_hatched",
        requirement_policy="synthetic",
        ingredients=[ingredient],
        requirements=[requirement],
        currency="IRR",
        decimals=5,
    )


def test_exact_ratio_denominator_minimum_is_feasible_in_lp_and_validator():
    request = build_request(DENOMINATOR_MINIMUM)
    result = formulate(request)
    assert result["status"] == "CANDIDATE_NOT_APPROVED"
    assert result["independent_validation"]["valid"] is True
    assert result["rounded_validation"]["valid"] is True
    assert result["ratio_values"]["SID_LYS/AMEn"] == pytest.approx(500.0)


def test_ratio_denominator_below_minimum_is_infeasible_in_lp():
    result = formulate(build_request(DENOMINATOR_MINIMUM * 0.5))
    assert result["status"] == "NO_CANDIDATE"
    assert result["candidate"] is None


def test_analysis_rejects_positive_ratio_denominator_below_engine_minimum():
    request = build_request(DENOMINATOR_MINIMUM * 0.5)
    analysis = RationAnalysisRequest(
        strain_profile_id=request.strain_profile_id,
        profile_version=request.profile_version,
        profile_provenance=request.profile_provenance,
        phase_code=request.phase_code,
        age_day=request.age_day,
        sex_basis=request.sex_basis,
        requirement_policy=request.requirement_policy,
        inclusions={"only": 1.0},
        ingredients=request.ingredients,
        requirements=request.requirements,
    )
    with pytest.raises(InputValidationError, match="below the engine minimum"):
        analyze(analysis)


def test_milp_rounding_repair_uses_the_same_inclusive_denominator_floor():
    at_boundary = build_request(DENOMINATOR_MINIMUM)
    repaired = _milp_rounding_repair(at_boundary, np.asarray([100.0]), 5)
    assert repaired is not None
    assert repaired[2]["valid"] is True

    below_boundary = build_request(DENOMINATOR_MINIMUM * 0.5)
    rejected = _milp_rounding_repair(below_boundary, np.asarray([100.0]), 5)
    assert rejected is None



def test_invalid_rounded_denominator_is_reported_without_crashing_candidate_display():
    request = build_request(DENOMINATOR_MINIMUM * 0.5)
    vector = {"only": 1.0}

    analysis = _analyze_vector(vector, request.ingredients, request.requirements)
    assert analysis["nutrients"][0]["supply"] is None
    assert analysis["nutrients"][0]["status"] == "INVALID_DENOMINATOR"

    impact = _rounding_impact(
        vector,
        vector,
        request.ingredients,
        request.requirements,
    )
    ratio_impact = impact["nutrient_changes"][0]
    assert ratio_impact["denominator_valid_after_rounding"] is False
    assert ratio_impact["absolute_supply_change"] is None
