from __future__ import annotations

import pytest

from adineh.engine import formulate
from adineh.errors import MetadataMismatchError
from adineh.schemas import (
    FormulationRequest,
    Ingredient,
    NutrientRequirement,
    NutrientValue,
    SourceProvenance,
)
from adineh.validation import independently_validate

HASH = "c" * 64


def make_request(unit: str, *, energy_system: str = "AMEn", denominator_unit: str = "kcal/kg"):
    source = SourceProvenance(
        source_id="RATIO_UNIT_FIXTURE",
        source_version="1",
        source_hash=HASH,
        locator="tests/test_ratio_unit_semantics.py",
        evidence_class="synthetic",
        license_status="public_domain",
    )
    ingredient = Ingredient(
        ingredient_id="only",
        canonical_name="Synthetic ratio ingredient",
        nutrients={
            "SID_LYS": NutrientValue(
                value=1.5,
                unit="g/kg",
                basis="as_fed",
                digestibility_system="SID",
                energy_system=None,
                provenance=source,
            ),
            "AMEn": NutrientValue(
                value=3000.0,
                unit="kcal/kg",
                basis="as_fed",
                digestibility_system="not_applicable",
                energy_system=energy_system,
                provenance=source,
            ),
        },
        cost_per_kg=100.0,
        cost_currency="IRR",
        cost_basis="per_kg_as_fed",
        provenance=source,
        cost_provenance=source,
    )
    requirement = NutrientRequirement(
        nutrient_id="SID_LYS",
        unit=unit,
        basis="as_fed",
        digestibility_system="SID",
        energy_system=energy_system,
        ratio_energy_nutrient_id="AMEn",
        ratio_numerator_unit="g/kg",
        ratio_denominator_unit=denominator_unit,
        lower=0.5,
        upper=0.5,
        provenance=source,
    )
    return FormulationRequest(
        strain_profile_id="ROSS_308",
        profile_version="synthetic-ratio-unit-v1",
        profile_provenance=source,
        phase_code="STARTER",
        age_day=14,
        sex_basis="as_hatched",
        requirement_policy="synthetic",
        ingredients=[ingredient],
        requirements=[requirement],
        currency="IRR",
        decimals=5,
    )


@pytest.mark.parametrize("unit", ["g/1000kcal", "g/1000 kcal AMEn", "g/1000kcal_amen"])
def test_documented_ratio_unit_forms_are_accepted(unit):
    result = formulate(make_request(unit))
    assert result["status"] == "CANDIDATE_NOT_APPROVED"
    assert result["independent_validation"]["valid"] is True
    assert result["rounded_validation"]["valid"] is True


@pytest.mark.parametrize(
    "unit,energy_system,denominator_unit",
    [
        ("g/kg", "AMEn", "kcal/kg"),
        ("g/1000kcal ME", "AMEn", "kcal/kg"),
        ("g/1000kcal AMEn/kg", "AMEn", "kcal/kg"),
        ("g/1000kcal AMEn", "AMEn", "Mcal/kg"),
    ],
)
def test_mislabeled_or_malformed_ratio_units_fail_closed(unit, energy_system, denominator_unit):
    request = make_request(
        unit,
        energy_system=energy_system,
        denominator_unit=denominator_unit,
    )
    with pytest.raises(MetadataMismatchError, match="ratio unit"):
        formulate(request)

    candidate = {
        "currency": "IRR",
        "inclusions": {"only": 1.0},
        "cost_per_kg_as_fed": 100.0,
    }
    with pytest.raises(MetadataMismatchError, match="ratio unit"):
        independently_validate(
            candidate,
            request.ingredients,
            request.requirements,
            currency="IRR",
        )
