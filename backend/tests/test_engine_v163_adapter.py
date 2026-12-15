import asyncio
from dataclasses import replace

import pytest

import adineh.engine_v163_adapter as adapter_module
from fastapi.testclient import TestClient

from adineh.main import app
import adineh.main as main_module
from adineh.security import TenantPrincipal, require_tenant_context

from adineh.engine_v163_adapter import V163AdapterError, formulate_v163_preview
from adineh.engine import formulate
from adineh.schemas import (
    FormulationRequest,
    Ingredient,
    NutrientRequirement,
    NutrientValue,
    SourceProvenance,
)


async def _registered_engine(engine_id, semantic_version):
    return {
        "engine_id": engine_id,
        "semantic_version": semantic_version,
        "approval_status": "test_passed",
        "code_commit": "a" * 40,
        "test_report_hash": "b" * 64,
    }


def provenance(evidence_class, source_id="SYNTHETIC", locator="fixtures/source"):
    return SourceProvenance(
        source_id=source_id,
        source_version="fixture-v1",
        source_hash="a" * 64,
        locator=locator,
        evidence_class=evidence_class,
    )


def ingredient(ingredient_id, cp, me, cost, *, operational=False, source_id="APPROVED_LOT_ANALYSIS_SET"):
    if operational:
        matrix_provenance = provenance(
            "laboratory", source_id, f"ingredient_lots/lot-{ingredient_id}/approved-analyses"
        )
        price_provenance = provenance(
            "price_quote", "FARM_PRICE", f"ingredient_lot_prices/price-{ingredient_id}"
        )
        lot_id = f"lot-{ingredient_id}"
    else:
        matrix_provenance = provenance("synthetic")
        price_provenance = provenance("synthetic", "SYNTHETIC_PRICE", "fixtures/price")
        lot_id = None
    nutrient_provenance = matrix_provenance
    nutrients = {
        "CP": NutrientValue(
            value=cp, unit="g/kg", basis="as_fed", digestibility_system="total",
            provenance=nutrient_provenance,
        ),
        "ME": NutrientValue(
            value=me, unit="kcal/kg", basis="as_fed", digestibility_system="not_applicable",
            energy_system="ME", provenance=nutrient_provenance,
        ),
    }
    return Ingredient(
        ingredient_id=ingredient_id,
        lot_id=lot_id,
        canonical_name=f"Ingredient {ingredient_id}",
        nutrients=nutrients,
        cost_per_kg=cost,
        cost_currency="IRR",
        cost_basis="per_kg_as_fed",
        min_inclusion=0,
        max_inclusion=1,
        provenance=matrix_provenance,
        cost_provenance=price_provenance,
    )


def request(*, operational=False, source_id="APPROVED_LOT_ANALYSIS_SET", ratio=True, max_cost_per_kg_as_fed=None):
    evidence = "NASEM_minimum" if operational else "synthetic"
    profile = provenance(evidence, "NASEM2026" if operational else "SYNTHETIC_PROFILE", "profiles/starter")
    requirement_source = provenance(evidence, "NASEM2026" if operational else "SYNTHETIC_REQUIREMENT", "requirements/starter")
    requirements = [
        NutrientRequirement(
            nutrient_id="CP",
            unit="g/1000 kcal ME" if ratio else "g/kg",
            basis="as_fed",
            digestibility_system="total",
            energy_system="ME" if ratio else None,
            ratio_energy_nutrient_id="ME" if ratio else None,
            ratio_numerator_unit="g/kg" if ratio else None,
            ratio_denominator_unit="kcal/kg" if ratio else None,
            lower=100 if ratio else 150,
            upper=150 if ratio else None,
            provenance=requirement_source,
        )
    ]
    return FormulationRequest(
        strain_profile_id="ROSS_308",
        profile_version="NASEM2026-v1" if operational else "synthetic-v1",
        profile_provenance=profile,
        phase_code="starter",
        age_day=14,
        sex_basis="as_hatched",
        requirement_policy="NASEM_minimum" if operational else "synthetic",
        ingredients=[
            ingredient("A", 200, 3000, 1.0, operational=operational, source_id=source_id),
            ingredient("B", 400, 2800, 2.0, operational=operational, source_id=source_id),
        ],
        requirements=requirements,
        currency="IRR",
        decimals=5,
        max_cost_per_kg_as_fed=max_cost_per_kg_as_fed,
    )


def test_v163_synthetic_ratio_preview_is_candidate_only_and_double_validated(monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    payload = formulate_v163_preview(request())
    assert payload["status"] == "CANDIDATE_NOT_APPROVED"
    assert payload["production_eligible"] is False
    assert payload["approval_required"] is True
    assert 100 - 1e-6 <= payload["ratio_values"]["CP/ME"] <= 150 + 1e-6
    assert payload["independent_validation"]["valid"] is True
    assert payload["rounded_validation"]["valid"] is True
    assert payload["rounding_impact"]["nutrient_tolerance_relaxed"] is False
    assert payload["rounding_policy"]["independent_validation_tolerance"] == 1e-8
    assert payload["rounding_decimals_used"] >= 5
    assert "nutrient_changes" in payload["rounding_impact"]


def test_legacy_and_v163_engines_are_numerically_comparable_on_same_synthetic_case(monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    payload_request = request(max_cost_per_kg_as_fed=1.5)
    legacy = formulate(payload_request)
    v163 = formulate_v163_preview(payload_request)

    assert legacy["status"] == "CANDIDATE_NOT_APPROVED"
    assert v163["status"] == "CANDIDATE_NOT_APPROVED"
    assert legacy["independent_validation"]["valid"] is True
    assert v163["independent_validation"]["valid"] is True
    assert legacy["rounded_validation"]["valid"] is True
    assert v163["rounded_validation"]["valid"] is True

    assert legacy["cost_per_kg_as_fed"] == pytest.approx(v163["cost_per_kg_as_fed"], abs=1e-8)
    assert legacy["rounded_cost_per_kg_as_fed"] == pytest.approx(
        v163["rounded_cost_per_kg_as_fed"], abs=1e-8
    )
    assert legacy["cost_cap_per_kg_as_fed"] == pytest.approx(1.5)
    assert v163["cost_cap_per_kg_as_fed"] == pytest.approx(1.5)
    assert legacy["rounded_validation"]["cost_cap_validation"]["passed"] is True
    assert v163["rounded_validation"]["cost_cap_validation"]["passed"] is True
    legacy_unrounded_ratio = next(
        row["supply"] for row in legacy["unrounded_analysis"]["nutrients"] if row["nutrient_id"] == "CP"
    )
    assert legacy_unrounded_ratio == pytest.approx(v163["unrounded_ratio_values"]["CP/ME"], abs=1e-8)
    legacy_rounded_ratio = next(
        row["supply"] for row in legacy["analysis"]["nutrients"] if row["nutrient_id"] == "CP"
    )
    assert legacy_rounded_ratio == pytest.approx(legacy["ratio_values"]["CP/ME"], abs=1e-8)
    assert legacy["final_inclusions"] == legacy["rounded_inclusions"]
    assert legacy["final_cost_per_kg_as_fed"] == legacy["rounded_cost_per_kg_as_fed"]
    assert legacy["rounded_inclusions"] == pytest.approx(v163["rounded_inclusions"], abs=1e-8)


def test_candidate_persistence_uses_rounded_final_inclusions_and_hash(monkeypatch):
    payload_request = request()
    payload_request = payload_request.model_copy(update={
        "ingredients": [
            item.model_copy(update={"lot_id": f"lot-{item.ingredient_id}"})
            for item in payload_request.ingredients
        ]
    })
    result = formulate(payload_request)
    captured = {}

    async def fake_persist_engine_run(**kwargs):
        captured.update(kwargs)
        return {"persisted": True, "ration_draft_id": "draft-test"}

    monkeypatch.setattr(main_module, "persist_engine_run", fake_persist_engine_run)
    principal = TenantPrincipal(
        user_id="user-test",
        tenant_id="tenant-test",
        role="owner",
        auth_mode="development_api_key",
    )

    async def run():
        await main_module._persist_response(
            payload_request,
            result,
            principal,
            engine_id="ration_lp",
            result_class="candidate_only",
        )

    asyncio.run(run())
    candidate = captured["candidate"]
    expected = result["rounded_inclusions"]
    persisted_lines = {
        row["ingredient_id"]: row["inclusion_fraction"]
        for row in candidate["lines"]
    }
    assert persisted_lines == expected
    assert candidate["final_inclusions"] == expected
    assert candidate["cost_per_kg_as_fed"] == pytest.approx(result["rounded_cost_per_kg_as_fed"])
    assert candidate["candidate_hash"] == main_module.sha256_snapshot({
        "source_snapshot_hash": main_module.request_snapshot_hash(payload_request),
        "inclusions": expected,
        "lines": candidate["lines"],
    })


def test_legacy_engine_analysis_and_nutrient_totals_match_rounded_final_formula():
    payload_request = request()
    payload = formulate(payload_request)
    rounded = payload["rounded_inclusions"]
    expected_ratio = 1000 * (
        rounded["A"] * 200 + rounded["B"] * 400
    ) / (
        rounded["A"] * 3000 + rounded["B"] * 2800
    )
    assert payload["analysis"]["nutrients"][0]["supply"] == pytest.approx(expected_ratio, abs=1e-8)
    assert payload["ratio_values"]["CP/ME"] == pytest.approx(expected_ratio, abs=1e-8)
    assert payload["nutrient_totals"]["CP"] == pytest.approx(
        rounded["A"] * 200 + rounded["B"] * 400, abs=1e-8
    )
    assert payload["unrounded_analysis"]["nutrients"][0]["supply"] == pytest.approx(
        payload["unrounded_ratio_values"]["CP/ME"], abs=1e-8
    )


def test_legacy_engine_target_cost_ceiling_is_enforced_and_reported():
    payload = formulate(request(max_cost_per_kg_as_fed=1.5))
    assert payload["status"] == "CANDIDATE_NOT_APPROVED"
    assert payload["cost_cap_per_kg_as_fed"] == pytest.approx(1.5)
    assert payload["rounded_cost_per_kg_as_fed"] <= 1.5 + 1e-8
    assert payload["rounded_validation"]["cost_cap_validation"]["passed"] is True


def test_legacy_engine_returns_no_candidate_when_target_cost_is_unreachable():
    payload = formulate(request(max_cost_per_kg_as_fed=1.2))
    assert payload["status"] == "NO_CANDIDATE"
    assert payload["cost_cap_per_kg_as_fed"] == pytest.approx(1.2)


def test_v163_target_cost_ceiling_is_enforced_before_and_after_rounding():
    payload = formulate_v163_preview(request(max_cost_per_kg_as_fed=1.5))
    assert payload["status"] == "CANDIDATE_NOT_APPROVED"
    assert payload["cost_cap_per_kg_as_fed"] == pytest.approx(1.5)
    assert payload["cost_per_kg_as_fed"] <= 1.5 + 1e-8
    assert payload["rounded_cost_per_kg_as_fed"] <= 1.5 + 1e-8
    assert payload["independent_validation"]["cost_cap_validation"]["passed"] is True
    assert payload["rounded_validation"]["cost_cap_validation"]["passed"] is True


def test_v163_target_cost_ceiling_below_minimum_cost_returns_no_candidate():
    payload = formulate_v163_preview(request(max_cost_per_kg_as_fed=1.2))
    assert payload["status"] == "NO_CANDIDATE"
    assert payload["solver_status"] == "INFEASIBLE"
    assert payload["cost_cap_per_kg_as_fed"] == pytest.approx(1.2)


def test_v163_rounding_increases_precision_to_preserve_cost_ceiling():
    payload = formulate_v163_preview(request(max_cost_per_kg_as_fed=1.454548))
    assert payload["status"] == "CANDIDATE_NOT_APPROVED"
    assert payload["rounding_decimals_used"] >= 6
    assert payload["rounded_cost_per_kg_as_fed"] <= 1.454548 + 1e-8
    assert payload["rounded_validation"]["cost_cap_validation"]["passed"] is True


def test_v163_preview_increases_precision_when_initial_rounding_is_not_feasible(monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    original_rounder = adapter_module.round_inclusions_with_mass_balance
    attempted = []

    def force_first_precision_to_fail(fractions, ingredients, decimals):
        attempted.append(decimals)
        if decimals == 5:
            return {"A": 1.0, "B": 0.0}
        return original_rounder(fractions, ingredients, decimals)

    monkeypatch.setattr(
        adapter_module, "round_inclusions_with_mass_balance",
        force_first_precision_to_fail,
    )
    monkeypatch.setattr(adapter_module, "_milp_rounding_repair", lambda *_args: None)
    payload_request = request()
    payload_request.requirements[0].lower = 90
    payload = formulate_v163_preview(payload_request)
    assert attempted == [5, 6]
    assert payload["rounding_decimals_used"] == 6
    assert payload["rounding_repair_used"] is False
    assert payload["rounded_validation"]["valid"] is True
    assert payload["rounding_policy"]["grid_step_percentage_points"] == pytest.approx(0.0001)


def test_v163_operational_mode_accepts_only_server_validated_active_lot_provenance():
    payload = formulate_v163_preview(request(operational=True))
    assert payload["run_mode"] == "OPERATIONAL"
    assert payload["status"] == "CANDIDATE_NOT_APPROVED"
    assert payload["production_eligible"] is False


def test_v163_rejects_untrusted_client_supplied_lot_source_id():
    payload = request(operational=True, source_id="CLIENT_SUPPLIED_COA")
    with pytest.raises(V163AdapterError) as error:
        formulate_v163_preview(payload)
    assert error.value.code == "V163_UNVERIFIED_LOT_OR_PRICE_PROVENANCE"


def test_v163_blocks_dry_matter_basis_until_explicit_conversion_is_implemented():
    payload = request(ratio=False)
    payload.requirements[0].basis = "dry_matter"
    with pytest.raises(V163AdapterError) as error:
        formulate_v163_preview(payload)
    assert error.value.code == "V163_UNSUPPORTED_BASIS"


def test_v163_blocks_missing_energy_denominator_instead_of_treating_it_as_zero():
    payload = request()
    del payload.ingredients[1].nutrients["ME"]
    with pytest.raises(V163AdapterError) as error:
        formulate_v163_preview(payload)
    assert error.value.code == "V163_MISSING_RATIO_DENOMINATOR"


def test_v163_preview_api_route_is_connected_and_candidate_only(monkeypatch):
    monkeypatch.setattr(main_module, "fetch_engine_version", _registered_engine)
    monkeypatch.setenv("APP_ENV", "development")

    async def resolve_dev_requirements(payload, tenant_id):
        assert tenant_id is None
        return {"status": "DEVELOPMENT_SYNTHETIC", "decisions": [], "warnings": ["fixture only"]}

    monkeypatch.setattr("adineh.main.resolve_request_requirements", resolve_dev_requirements)
    app.dependency_overrides[require_tenant_context] = lambda: TenantPrincipal(
        user_id=None, tenant_id=None, role="developer", auth_mode="development_api_key"
    )
    try:
        response = TestClient(app).post(
            "/v1/rations/formulate/v1.6.3-preview",
            json=request().model_dump(mode="json"),
        )
    finally:
        app.dependency_overrides.pop(require_tenant_context, None)

    assert response.status_code == 200
    body = response.json()
    assert body["engine_id"] == "ration_lp_v163_preview"
    assert body["engine_version"] == "1.6.3+adapter.1"
    assert body["result_class"] == "candidate_only"
    assert body["production_eligible"] is False
    assert body["approval_required"] is True
    assert body["independent_validation"]["valid"] is True
    assert body["rounded_validation"]["valid"] is True


def test_v163_adapter_preserves_all_explicit_digestibility_and_availability_systems():
    from adineh.engine_v163_adapter import _system_id

    assert _system_id("SID", None, "SID nutrient") == "SID"
    assert _system_id("digestible_unspecified", None, "Arian/Hubbard digestible nutrient") == "DIGESTIBLE_UNSPECIFIED"
    assert _system_id("available_unspecified", None, "unspecified available phosphorus") == "AVAILABLE_UNSPECIFIED"
    assert _system_id("available_cobb_unspecified", None, "Cobb available phosphorus") == "AVAILABLE_COBB_UNSPECIFIED"
    assert _system_id("available_hubbard_unspecified", None, "Hubbard available phosphorus") == "AVAILABLE_HUBBARD_UNSPECIFIED"
    assert _system_id("available_classical", None, "classical available phosphorus") == "AVAILABLE_CLASSICAL"
    assert _system_id("not_applicable", "AMEn", "energy") == "AMEn"
    with pytest.raises(V163AdapterError) as error:
        _system_id("available", None, "ambiguous available phosphorus")
    assert error.value.code == "V163_UNSUPPORTED_DIGESTIBILITY_SYSTEM"


def test_v163_preview_uses_real_integer_grid_repair_when_rounding_crosses_ratio_boundary(monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    payload_request = request()
    payload_request.requirements[0].lower = 100.0005
    payload = formulate_v163_preview(payload_request)
    assert payload["status"] == "CANDIDATE_NOT_APPROVED"
    assert payload["rounding_repair_used"] is True
    assert payload["rounded_validation"]["valid"] is True
    assert payload["rounding_policy"]["nutrient_tolerance_relaxed"] is False
    assert payload["rounding_decimals_used"] == 5
    rounded = payload["rounded_inclusions"]
    ratio = 1000 * (
        rounded["A"] * 200 + rounded["B"] * 400
    ) / (
        rounded["A"] * 3000 + rounded["B"] * 2800
    )
    assert ratio >= 100.0005 - 1e-8
    assert payload["ratio_values"]["CP/ME"] == pytest.approx(ratio)
    assert payload["analysis"][0]["supply"] == pytest.approx(ratio)
    assert payload["final_inclusions"] == payload["rounded_inclusions"]
    assert payload["final_cost_per_kg_as_fed"] == payload["rounded_cost_per_kg_as_fed"]


def test_v163_digestible_aa_per_1000_kcal_ratio_uses_explicit_me_denominator_and_both_bounds():
    """Exercise the ratio contract without relabelling digestible-AA as SID."""
    payload = request()
    payload.requirements = [
        NutrientRequirement(
            nutrient_id="DIG_LYS",
            unit="g/1000 kcal ME",
            basis="as_fed",
            digestibility_system="digestible_unspecified",
            energy_system="ME",
            ratio_energy_nutrient_id="ME",
            ratio_numerator_unit="g/kg",
            ratio_denominator_unit="kcal/kg",
            lower=4.3,
            upper=4.4,
            provenance=provenance("synthetic", "SYNTHETIC_HUBBARD_RATIO_FIXTURE", "fixtures/digestible-aa-energy-ratio"),
        )
    ]
    for item, lysine in zip(payload.ingredients, (12.6, 12.6)):
        item.nutrients["DIG_LYS"] = NutrientValue(
            value=lysine,
            unit="g/kg",
            basis="as_fed",
            digestibility_system="digestible_unspecified",
            provenance=item.provenance,
        )

    result = formulate_v163_preview(payload)

    assert result["status"] == "CANDIDATE_NOT_APPROVED"
    assert result["production_eligible"] is False
    assert result["independent_validation"]["valid"] is True
    assert result["rounded_validation"]["valid"] is True
    ratio = result["ratio_values"]["DIG_LYS/ME"]
    assert 4.3 - 1e-8 <= ratio <= 4.4 + 1e-8
    assert result["analysis"][0]["supply"] == pytest.approx(ratio, abs=1e-8)


def test_v163_ratio_unit_rejects_printed_me_label_when_denominator_is_amen():
    payload = request()
    payload.requirements[0].energy_system = "AMEn"
    payload.requirements[0].ratio_energy_nutrient_id = "AMEn"
    # The denominator nutrient and its metadata both identify AMEn; only the
    # printed unit suffix says ME. This must fail before LP construction.
    for item in payload.ingredients:
        item.nutrients["AMEn"] = item.nutrients.pop("ME").model_copy(
            update={"energy_system": "AMEn"}
        )

    with pytest.raises(V163AdapterError) as error:
        formulate_v163_preview(payload)

    assert error.value.code == "V163_UNSUPPORTED_RATIO_UNIT"


@pytest.mark.parametrize(
    "malformed_unit",
    [
        "g/1000 kcal ME/kg",
        "g/1000 kcal ME_extra",
        "g/1000 kcal MEfoo",
        "g/1000 kcal AMEn/1000",
    ],
)
def test_v163_ratio_unit_rejects_trailing_or_extra_unit_tokens(malformed_unit):
    payload = request()
    payload.requirements[0].unit = malformed_unit

    with pytest.raises(V163AdapterError) as error:
        formulate_v163_preview(payload)

    assert error.value.code == "V163_UNSUPPORTED_RATIO_UNIT"


@pytest.mark.parametrize("valid_unit", ["g/1000 kcal ME", "g/1000kcal_ME", "g/1000kcal"])
def test_v163_ratio_unit_accepts_only_canonical_me_ratio_forms(valid_unit):
    payload = request()
    payload.requirements[0].unit = valid_unit

    result = formulate_v163_preview(payload)

    assert result["status"] in {
        "CANDIDATE_NOT_APPROVED",
        "CANDIDATE_REQUIRES_PRECISION_OR_REFORMULATION",
    }



def test_v163_adapter_rejects_solver_reported_cost_that_differs_from_recomputed_cost(monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    runtime = list(adapter_module._runtime())
    original_solver = runtime[5]

    def tampered_solver(*args, **kwargs):
        result = original_solver(*args, **kwargs)
        return replace(
            result,
            objective_cost_per_kg=float(result.objective_cost_per_kg) + 0.01,
        )

    runtime[5] = tampered_solver
    monkeypatch.setattr(adapter_module, "_runtime", lambda: tuple(runtime))

    with pytest.raises(V163AdapterError) as error:
        formulate_v163_preview(request())

    assert error.value.code == "V163_OBJECTIVE_COST_MISMATCH"


def test_v163_cost_cap_validation_uses_scale_aware_floating_point_tolerance():
    report = adapter_module._attach_cost_cap_validation(
        {"valid": True},
        cost=100_000_000.0000001,
        cap=100_000_000.0,
    )
    assert report["cost_cap_validation"]["passed"] is True
    assert report["cost_cap_validation"]["tolerance_per_kg"] > 1e-8
