from __future__ import annotations

from types import SimpleNamespace

import pytest

import adineh.engine as engine_module
from adineh.engine import formulate
from adineh.schemas import (
    FormulationRequest,
    Ingredient,
    NutrientRequirement,
    NutrientValue,
    SourceProvenance,
)

HASH = "b" * 64


def provenance(evidence: str) -> SourceProvenance:
    return SourceProvenance(
        source_id="LP_OBJECTIVE_QA",
        source_version="1",
        source_hash=HASH,
        locator="tests/test_lp_objective_scale_and_status.py",
        evidence_class=evidence,
        license_status="public_domain",
    )


def request_for_cost_scale(scale: float) -> FormulationRequest:
    composition = provenance("synthetic")
    price = provenance("synthetic")
    ingredients = []
    for iid, cp, cost in (("A", 200.0, 100.0), ("B", 500.0, 200.0)):
        ingredients.append(
            Ingredient(
                ingredient_id=iid,
                canonical_name=f"Synthetic ingredient {iid}",
                nutrients={
                    "CP": NutrientValue(
                        value=cp,
                        unit="g/kg",
                        basis="as_fed",
                        digestibility_system="not_applicable",
                        energy_system=None,
                        provenance=composition,
                    )
                },
                cost_per_kg=cost * scale,
                cost_currency="IRR",
                cost_basis="per_kg_as_fed",
                min_inclusion=0.0,
                max_inclusion=1.0,
                provenance=composition,
                cost_provenance=price,
            )
        )
    return FormulationRequest(
        strain_profile_id="ROSS_308",
        profile_version="synthetic-lp-scale-v1",
        profile_provenance=composition,
        phase_code="STARTER",
        age_day=14,
        sex_basis="as_hatched",
        requirement_policy="synthetic",
        ingredients=ingredients,
        requirements=[
            NutrientRequirement(
                nutrient_id="CP",
                unit="g/kg",
                basis="as_fed",
                digestibility_system="not_applicable",
                lower=300.0,
                upper=None,
                provenance=composition,
            )
        ],
        currency="IRR",
        decimals=8,
    )


@pytest.mark.parametrize("scale", [1.0, 1e6, 1e12, 1e15])
def test_lp_cost_minimization_is_invariant_to_positive_currency_scale(scale):
    result = formulate(request_for_cost_scale(scale))
    assert result["status"] == "CANDIDATE_NOT_APPROVED"
    assert result["independent_validation"]["valid"] is True
    assert result["rounded_validation"]["valid"] is True
    assert result["inclusions"]["A"] == pytest.approx(2.0 / 3.0, abs=1e-7)
    assert result["inclusions"]["B"] == pytest.approx(1.0 / 3.0, abs=1e-7)
    assert result["cost_per_kg_as_fed"] == pytest.approx((400.0 / 3.0) * scale, rel=1e-8)


def test_solver_failure_status_is_fail_closed_and_preserved(monkeypatch):
    monkeypatch.setattr(
        engine_module,
        "linprog",
        lambda *args, **kwargs: SimpleNamespace(
            success=False,
            status=4,
            x=None,
            message="synthetic numerical difficulty",
        ),
    )
    result = formulate(request_for_cost_scale(1.0))
    assert result["status"] == "NO_CANDIDATE"
    assert result["solver_status"] == 4
    assert result["solver_message"] == "synthetic numerical difficulty"
    assert result["candidate"] is None
