from __future__ import annotations

import hashlib

import pytest

from adineh.engine import analyze, formulate, independently_validate
from adineh.schemas import FormulationRequest, RationAnalysisRequest


HASH = hashlib.sha256(b"ratio-test").hexdigest()


def source(evidence="synthetic"):
    return {
        "source_id": "HUBBARD-RATIO-TEST",
        "source_version": "2022",
        "source_hash": HASH,
        "locator": "Table 5.2, page 8",
        "evidence_class": evidence,
        "license_status": "unknown",
    }


def ingredient(iid, lysine, me, cost):
    return {
        "ingredient_id": iid,
        "canonical_name": iid,
        "nutrients": {
            "LYSINE": {
                "value": lysine, "unit": "g/kg", "basis": "as_fed",
                "digestibility_system": "digestible", "energy_system": None,
                "provenance": source(),
            },
            "ME": {
                "value": me, "unit": "kcal/kg", "basis": "as_fed",
                "digestibility_system": "not_applicable", "energy_system": "ME",
                "provenance": source(),
            },
        },
        "cost_per_kg": cost, "cost_currency": "IRR", "cost_basis": "per_kg_as_fed",
        "min_inclusion": 0.0, "max_inclusion": 1.0,
        "provenance": source(), "cost_provenance": source("price_quote"),
    }


def req():
    return {
        "nutrient_id": "LYSINE",
        "unit": "g/1000kcal_ME",
        "basis": "as_fed",
        "digestibility_system": "digestible",
        "energy_system": "ME",
        "ratio_energy_nutrient_id": "ME",
        "ratio_numerator_unit": "g/kg",
        "ratio_denominator_unit": "kcal/kg",
        "lower": 1.5,
        "upper": 1.8,
        "provenance": source("breeder_recommendation"),
    }


def payload():
    return {
        "strain_profile_id": "HUBBARD_EFFICIENCY_PLUS",
        "profile_version": "HUBBARD-2022",
        "profile_provenance": source("breeder_recommendation"),
        "phase_code": "STARTER",
        "age_day": 5,
        "sex_basis": "as_hatched",
        "target_weight_g": 100,
        "target_market_weight_g": 2500,
        "requirement_policy": "breeder_recommendation",
        "inclusions": {"maize": 0.5, "soy": 0.5},
        "ingredients": [
            ingredient("maize", 6.0, 12000.0, 400),
            ingredient("soy", 30.0, 10000.0, 800),
        ],
        "requirements": [req()],
    }


def test_ratio_analysis_uses_weighted_nutrient_over_weighted_energy():
    p = payload()
    result = analyze(RationAnalysisRequest.model_validate(p))
    assert result["nutrients"][0]["supply"] == pytest.approx(1000 * 18 / 11000)
    assert result["nutrients"][0]["status"] == "WITHIN_RANGE"


def test_ratio_solver_and_independent_validator_agree():
    p = payload()
    p.pop("inclusions")
    p["currency"] = "IRR"
    p["decimals"] = 6
    p["ingredients"][1]["min_inclusion"] = 0.45  # Keep the rounded candidate inside the ratio band with margin.
    request = FormulationRequest.model_validate(p)
    result = formulate(request)
    assert result["status"] == "CANDIDATE_NOT_APPROVED"
    check = independently_validate(
        {"currency": "IRR", "inclusions": result["inclusions"], "cost_per_kg_as_fed": result["cost_per_kg_as_fed"]},
        request.ingredients,
        request.requirements,
        currency="IRR",
    )
    assert check["valid"] is True


def test_ratio_requires_energy_denominator_and_exact_metadata():
    p = payload()
    p["ingredients"][0]["nutrients"].pop("ME")
    with pytest.raises(Exception):
        analyze(RationAnalysisRequest.model_validate(p))


def test_ratio_schema_rejects_partial_ratio_metadata():
    p = payload()
    p["requirements"][0]["ratio_denominator_unit"] = None
    with pytest.raises(Exception):
        RationAnalysisRequest.model_validate(p)
