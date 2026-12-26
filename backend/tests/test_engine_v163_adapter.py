import pytest

import adineh.engine_v163_adapter as adapter_module
from fastapi.testclient import TestClient

from adineh.main import app
from adineh.security import TenantPrincipal, require_tenant_context

from adineh.engine_v163_adapter import V163AdapterError, formulate_v163_preview
from adineh.schemas import (
    FormulationRequest,
    Ingredient,
    NutrientRequirement,
    NutrientValue,
    SourceProvenance,
)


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


def request(*, operational=False, source_id="APPROVED_LOT_ANALYSIS_SET", ratio=True):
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


def test_adapter_marks_verified_unpriced_lot_matrix_without_inventing_currency():
    from types import SimpleNamespace
    from adineh.engine_v163_adapter import _build_ingredients, _runtime
    from adineh.schemas import RationAnalysisIngredient

    matrix = provenance(
        "laboratory", "APPROVED_LOT_ANALYSIS_SET",
        "ingredient_lots/lot-A/approved-analyses",
    )
    item = RationAnalysisIngredient(
        ingredient_id="A",
        lot_id="lot-A",
        canonical_name="Ingredient A",
        nutrients={
            "CP": NutrientValue(
                value=200, unit="g/kg", basis="as_fed",
                digestibility_system="total", provenance=matrix,
            ),
            "ME": NutrientValue(
                value=3000, unit="kcal/kg", basis="as_fed",
                energy_system="ME", provenance=matrix,
            ),
        },
        provenance=matrix,
    )
    request_payload = SimpleNamespace(ingredients=[item], currency="IRR")
    _, V163Ingredient, _, NutrientMeta, _, _, _ = _runtime()
    built = _build_ingredients(
        request_payload, "OPERATIONAL_ANALYSIS", V163Ingredient, NutrientMeta
    )

    assert len(built) == 1
    assert built[0].price_available is False
    assert built[0].cost_per_kg == 0.0
    assert built[0].cost_currency is None

def test_adapter_builds_variant_bound_unpriced_operational_ingredient():
    from types import SimpleNamespace
    from adineh.engine_v163_adapter import _build_ingredients, _runtime
    from adineh.schemas import RationAnalysisIngredient

    matrix = provenance(
        "laboratory", "APPROVED_LOT_ANALYSIS_SET",
        "ingredient_lots/lot-A/approved-analyses",
    )
    item = RationAnalysisIngredient(
        ingredient_id="A",
        lot_id="lot-A",
        variant_id="variant-A",
        canonical_name="Ingredient A",
        nutrients={
            "CP": NutrientValue(
                value=200, unit="g/kg", basis="as_fed",
                digestibility_system="total", provenance=matrix,
            ),
            "ME": NutrientValue(
                value=3000, unit="kcal/kg", basis="as_fed",
                energy_system="ME", provenance=matrix,
            ),
        },
        provenance=matrix,
    )
    request_payload = SimpleNamespace(ingredients=[item], currency="IRR")
    _, V163Ingredient, _, NutrientMeta, _, _, _ = _runtime()
    built = _build_ingredients(
        request_payload, "OPERATIONAL_UNPRICED", V163Ingredient, NutrientMeta
    )
    assert len(built) == 1
    assert built[0].variant_id == "variant-A"
    assert built[0].lot_id == "lot-A"
    assert built[0].matrix_status == "APPROVED_LOT_ASSAY"
    assert built[0].price_available is False
    assert built[0].cost_per_kg == 0.0
    assert built[0].cost_currency is None


def test_adapter_rejects_unpriced_auto_formulation_without_exact_variant():
    from types import SimpleNamespace
    from adineh.engine_v163_adapter import _build_ingredients, _runtime
    from adineh.schemas import RationAnalysisIngredient

    matrix = provenance(
        "laboratory", "APPROVED_LOT_ANALYSIS_SET",
        "ingredient_lots/lot-A/approved-analyses",
    )
    item = RationAnalysisIngredient(
        ingredient_id="A",
        lot_id="lot-A",
        canonical_name="Ingredient A",
        nutrients={
            "CP": NutrientValue(
                value=200, unit="g/kg", basis="as_fed",
                digestibility_system="total", provenance=matrix,
            ),
        },
        provenance=matrix,
    )
    request_payload = SimpleNamespace(ingredients=[item], currency="IRR")
    _, V163Ingredient, _, NutrientMeta, _, _, _ = _runtime()
    with pytest.raises(V163AdapterError) as error:
        _build_ingredients(
            request_payload, "OPERATIONAL_UNPRICED", V163Ingredient, NutrientMeta
        )
    assert error.value.code == "V163_UNVERIFIED_VARIANT_BOUND_LOT_ASSAY"


def test_existing_lp_solver_accepts_explicit_non_economic_objective_without_dummy_prices():
    from adineh_v163.formulation import Ingredient as EngineIngredient
    from adineh_v163.formulation import NutrientConstraint, NutrientMeta, solve_least_cost

    matrix = {
        "matrix_status": "APPROVED_LOT_ASSAY",
        "evidence_class": "APPROVED_SAME_LOT_ASSAY",
        "source_id": "APPROVED_LOT_ANALYSIS_SET",
        "source_version": "lab-v1",
        "source_locator": "ingredient_lots/lot/approved-analyses",
        "cost_per_kg": 0.0,
        "cost_currency": None,
        "price_available": False,
    }
    ingredients = [
        EngineIngredient(
            ingredient_id="A", nutrients_per_kg={"CP": 200},
            nutrient_metadata={"CP": NutrientMeta("g/kg", "as-fed", "total")},
            variant_id="variant-A", lot_id="lot-A", **matrix,
        ),
        EngineIngredient(
            ingredient_id="B", nutrients_per_kg={"CP": 400},
            nutrient_metadata={"CP": NutrientMeta("g/kg", "as-fed", "total")},
            variant_id="variant-B", lot_id="lot-B", **matrix,
        ),
    ]
    result = solve_least_cost(
        ingredients,
        [NutrientConstraint("CP", minimum_per_kg=150, unit="g/kg", basis="as-fed", system_id="total")],
        run_mode="OPERATIONAL",
        objective_coefficients={"A": 1.0, "B": 2.0},
        objective_name="MIN_NORMALIZED_NUTRIENT_SUPPLY",
    )
    assert result.status == "OPTIMAL"
    assert result.objective_cost_per_kg is None
    assert result.production_eligible is False
    assert result.objective_name == "MIN_NORMALIZED_NUTRIENT_SUPPLY"

def test_lp_target_price_is_a_soft_absolute_deviation_objective():
    from adineh_v163.formulation import Ingredient as EngineIngredient
    from adineh_v163.formulation import NutrientConstraint, NutrientMeta, solve_least_cost

    shared = {
        "matrix_status": "APPROVED_LOT_ASSAY",
        "evidence_class": "APPROVED_SAME_LOT_ASSAY",
        "source_id": "APPROVED_LOT_ANALYSIS_SET",
        "source_version": "lab-v1",
        "source_locator": "ingredient_lots/lot/approved-analyses",
        "cost_currency": "IRR",
        "price_available": True,
    }
    ingredients = [
        EngineIngredient(
            ingredient_id="A", cost_per_kg=100, nutrients_per_kg={"CP": 200},
            nutrient_metadata={"CP": NutrientMeta("g/kg", "as-fed", "total")},
            variant_id="variant-A", lot_id="lot-A", **shared,
        ),
        EngineIngredient(
            ingredient_id="B", cost_per_kg=200, nutrients_per_kg={"CP": 400},
            nutrient_metadata={"CP": NutrientMeta("g/kg", "as-fed", "total")},
            variant_id="variant-B", lot_id="lot-B", **shared,
        ),
    ]
    result = solve_least_cost(
        ingredients,
        [NutrientConstraint("CP", minimum_per_kg=150, unit="g/kg", basis="as-fed", system_id="total")],
        run_mode="OPERATIONAL",
        objective_name="MIN_TARGET_PRICE_GAP",
        target_cost_per_kg=160,
    )
    assert result.status == "OPTIMAL"
    assert result.objective_name == "MIN_TARGET_PRICE_GAP"
    assert result.objective_cost_per_kg == pytest.approx(160, abs=1e-6)
    assert result.inclusion_fraction["A"] == pytest.approx(0.4, abs=1e-6)
    assert result.inclusion_fraction["B"] == pytest.approx(0.6, abs=1e-6)
    assert result.sensitivity_report["objective_is_feed_cost"] is False


def test_lp_target_price_is_soft_when_target_is_outside_feasible_cost_range():
    from adineh_v163.formulation import Ingredient as EngineIngredient
    from adineh_v163.formulation import NutrientConstraint, NutrientMeta, solve_least_cost

    shared = {
        "matrix_status": "APPROVED_LOT_ASSAY",
        "evidence_class": "APPROVED_SAME_LOT_ASSAY",
        "source_id": "APPROVED_LOT_ANALYSIS_SET",
        "source_version": "lab-v1",
        "source_locator": "ingredient_lots/lot/approved-analyses",
        "cost_currency": "IRR",
        "price_available": True,
    }
    ingredients = [
        EngineIngredient(
            ingredient_id="A", cost_per_kg=100, nutrients_per_kg={"CP": 200},
            nutrient_metadata={"CP": NutrientMeta("g/kg", "as-fed", "total")},
            max_inclusion=1.0, variant_id="variant-A", lot_id="lot-A", **shared,
        ),
        EngineIngredient(
            ingredient_id="B", cost_per_kg=200, nutrients_per_kg={"CP": 400},
            nutrient_metadata={"CP": NutrientMeta("g/kg", "as-fed", "total")},
            max_inclusion=0.5, variant_id="variant-B", lot_id="lot-B", **shared,
        ),
    ]
    result = solve_least_cost(
        ingredients,
        [NutrientConstraint("CP", minimum_per_kg=150, unit="g/kg", basis="as-fed", system_id="total")],
        run_mode="OPERATIONAL",
        objective_name="MIN_TARGET_PRICE_GAP",
        target_cost_per_kg=250,
    )
    assert result.status == "OPTIMAL"
    assert result.objective_cost_per_kg == pytest.approx(150, abs=1e-6)
    assert result.objective_value == pytest.approx(100, abs=1e-6)

