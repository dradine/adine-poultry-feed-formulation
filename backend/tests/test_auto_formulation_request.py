import pytest
from pydantic import ValidationError

from adineh.schemas import AutoFormulationRequest


def test_auto_formulation_accepts_only_required_flock_inputs():
    payload = AutoFormulationRequest(
        strain_profile_id="COBB500",
        age_day=21,
        live_weight_g=850,
    )
    assert payload.strain_profile_id == "COBB500"
    assert payload.age_day == 21
    assert payload.live_weight_g == 850
    assert payload.target_price_per_kg is None
    assert payload.preferred_ingredient_ids == []
    assert payload.ingredient_price_hints_per_kg == {}


def test_price_target_and_ingredient_hints_are_optional_additions():
    payload = AutoFormulationRequest(
        strain_profile_id="COBB500",
        age_day=21,
        live_weight_g=850,
        target_price_per_kg=450000,
        preferred_ingredient_ids=["MAIZE_GRAIN"],
        ingredient_price_hints_per_kg={"MAIZE_GRAIN": 120000},
    )
    assert payload.target_price_per_kg == 450000
    assert payload.preferred_ingredient_ids == ["MAIZE_GRAIN"]
    assert payload.ingredient_price_hints_per_kg["MAIZE_GRAIN"] == 120000


@pytest.mark.parametrize("price", [0, -1, float("inf"), float("nan")])
def test_auto_formulation_rejects_invalid_optional_price_hints(price):
    with pytest.raises(ValidationError):
        AutoFormulationRequest(
            strain_profile_id="COBB500",
            age_day=21,
            live_weight_g=850,
            ingredient_price_hints_per_kg={"MAIZE_GRAIN": price},
        )


def test_preferred_ingredients_are_hints_not_required_input():
    payload = AutoFormulationRequest(
        strain_profile_id="COBB500",
        age_day=21,
        live_weight_g=850,
        preferred_ingredient_ids=["MAIZE_GRAIN"],
    )
    assert payload.preferred_ingredient_ids == ["MAIZE_GRAIN"]
    assert "ingredients" not in payload.model_dump()
    assert "requirements" not in payload.model_dump()


def test_auto_formulation_rejects_duplicate_preference_ids():
    with pytest.raises(ValidationError):
        AutoFormulationRequest(
            strain_profile_id="COBB500",
            age_day=21,
            live_weight_g=850,
            preferred_ingredient_ids=["MAIZE_GRAIN", "MAIZE_GRAIN"],
        )

def test_auto_formulation_accepts_optional_market_scope_and_digestibility():
    payload = AutoFormulationRequest(
        strain_profile_id="COBB500",
        age_day=21,
        live_weight_g=850,
        target_market_weight_g=3000,
        market_class="medium_large",
        digestibility_preference="digestible",
    )
    assert payload.target_market_weight_g == 3000
    assert payload.market_class == "medium_large"
    assert payload.digestibility_preference == "digestible"


def test_auto_formulation_api_fails_closed_when_approved_sources_and_lots_are_missing(monkeypatch):
    from fastapi.testclient import TestClient
    import adineh.main as main_module
    from adineh.main import app
    from adineh.security import TenantPrincipal, require_tenant_context

    async def no_profiles():
        return []

    async def no_pool(*, tenant_id):
        assert tenant_id == "tenant-1"
        return {
            "ingredients": [],
            "excluded_lots": [],
            "price_pool_complete": False,
            "price_currency": None,
            "candidate_lot_count": 0,
            "eligible_ingredient_count": 0,
        }

    monkeypatch.setattr(main_module, "fetch_requirement_profiles", no_profiles)
    monkeypatch.setattr(main_module, "fetch_auto_ingredient_pool", no_pool)
    app.dependency_overrides[require_tenant_context] = lambda: TenantPrincipal(
        user_id="00000000-0000-0000-0000-000000000010",
        tenant_id="tenant-1",
        role="owner",
        auth_mode="supabase_jwt",
    )
    try:
        response = TestClient(app).post(
            "/v1/rations/formulate/auto",
            json={
                "strain_profile_id": "COBB500",
                "age_day": 21,
                "live_weight_g": 850,
                "target_market_weight_g": 3000,
                "market_class": "medium_large",
            },
        )
    finally:
        app.dependency_overrides.pop(require_tenant_context, None)

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "BLOCKED"
    assert body["production_eligible"] is False
    codes = {item["code"] for item in body["blockers"]}
    assert "NO_APPROVED_STRAIN_REQUIREMENT_PROFILE" in codes
    assert "BLOCKED_INSUFFICIENT_APPROVED_INGREDIENT_POOL" in codes

def test_auto_formulation_persists_candidate_only_after_all_gates(monkeypatch):
    from types import SimpleNamespace
    from fastapi.testclient import TestClient
    import adineh.main as main_module
    from adineh.main import app
    from adineh.schemas import RationAnalysisIngredient, NutrientValue, SourceProvenance
    from adineh.requirements import RequirementDecision
    from adineh.security import TenantPrincipal, require_tenant_context

    matrix = SourceProvenance(
        source_id="APPROVED_LOT_ANALYSIS_SET",
        source_version="lab-v1",
        source_hash="a" * 64,
        locator="ingredient_lots/lot/approved-analyses",
        evidence_class="laboratory",
    )
    decision = RequirementDecision(
        nutrient_id="CP", value=200.0, unit="g/kg", basis="as_fed",
        digestibility_system="total", energy_system=None,
        evidence_class="breeder_recommendation", source_id="BREEDER_SPEC",
        source_version="v1", source_hash="b" * 64, source_locator="table/CP",
        profile_id="profile-1", explanation="breeder", lower_value=150.0,
        target_value=None, upper_value=None, constraint_role="constraint",
        ratio_energy_nutrient_id=None, ratio_numerator_unit=None,
        ratio_denominator_unit=None, coverage_status="complete",
        approval_status="approved", source_version_approval_status="approved",
        strain_profile_approval_status="approved", license_status="unknown",
        source_version_id="source-version-1",
    )
    profile = {
        "scope": {"strain_profile_ids": ["COBB500"]},
        "evidence_class": "breeder_recommendation",
    }
    ingredients = [
        RationAnalysisIngredient(
            ingredient_id="A", variant_id="variant-A", lot_id="lot-A",
            canonical_name="Ingredient A",
            nutrients={"CP": NutrientValue(
                value=200, unit="g/kg", basis="as_fed",
                digestibility_system="total", provenance=matrix,
            )},
            provenance=matrix,
        ),
        RationAnalysisIngredient(
            ingredient_id="B", variant_id="variant-B", lot_id="lot-B",
            canonical_name="Ingredient B",
            nutrients={"CP": NutrientValue(
                value=400, unit="g/kg", basis="as_fed",
                digestibility_system="total", provenance=matrix,
            )},
            provenance=matrix,
        ),
    ]

    async def fake_profiles():
        return [profile]

    async def fake_pool(*, tenant_id):
        return {
            "ingredients": ingredients,
            "excluded_lots": [],
            "price_pool_complete": False,
            "price_currency": None,
            "candidate_lot_count": 2,
            "eligible_ingredient_count": 2,
        }

    async def fake_policies(_ids=None):
        return []

    def fake_policy_map(_rows, ingredient_ids, _context):
        return {
            item: {"ingredient_id": item, "policy_id": "policy-" + item,
                   "min_inclusion": 0.0, "max_inclusion": 1.0,
                   "source_id": "POLICY_SOURCE", "source_version": "v1",
                   "source_hash": "c" * 64, "source_locator": "policy/table"}
            for item in ingredient_ids
        }

    def fake_build_ingredients(_request, _mode, _ingredient_type, _meta_type):
        return [
            SimpleNamespace(ingredient_id="A", nutrients_per_kg={"CP": 200.0},
                            min_inclusion=0.0, max_inclusion=1.0),
            SimpleNamespace(ingredient_id="B", nutrients_per_kg={"CP": 400.0},
                            min_inclusion=0.0, max_inclusion=1.0),
        ]

    def fake_build_constraints(_request, _constraint_type, _ratio_type):
        return [SimpleNamespace(nutrient_id="CP", minimum_per_kg=150.0, maximum_per_kg=None)], []

    def fake_solver(*_args, **_kwargs):
        return SimpleNamespace(
            status="OPTIMAL", message="optimal fixture",
            inclusion_fraction={"A": 0.5, "B": 0.5},
            nutrient_totals={"CP": 300.0}, ratio_values={},
            objective_cost_per_kg=None, objective_value=1.0,
        )

    async def fake_persist(**kwargs):
        assert kwargs["engine_id"] == "ration_auto_v163"
        assert kwargs["semantic_version"] == "1.6.3+auto.2"
        assert kwargs["result_class"] == "candidate_only"
        assert len(kwargs["source_manifest"]) >= 5
        candidate = kwargs["candidate"]
        assert candidate["validation_status"] == "valid"
        assert len(candidate["candidate_hash"]) == 64
        assert len(candidate["lines"]) == 2
        assert all(line["lot_id"] and line["inclusion_fraction"] > 0 for line in candidate["lines"])
        assert candidate["cost_per_kg_as_fed"] is None
        assert kwargs["validation_snapshot"]["rounded_validation"]["valid"] is True
        assert kwargs["output_snapshot"]["rounding_decimals_used"] == 5
        assert sum(kwargs["output_snapshot"]["inclusions"].values()) == pytest.approx(1.0)
        return {"engine_run_id": "00000000-0000-0000-0000-000000000099"}

    monkeypatch.setattr(main_module, "fetch_requirement_profiles", fake_profiles)
    monkeypatch.setattr(main_module, "eligible_requirement_ids", lambda **_kwargs: ("CP",))
    monkeypatch.setattr(main_module, "resolve_requirements", lambda **_kwargs: SimpleNamespace(
        status="READY_BREEDER_PROFILE", decisions=[decision], warnings=[],
        missing_nutrients=(), ambiguous_nutrients=(),
    ))
    monkeypatch.setattr(main_module, "fetch_auto_ingredient_pool", fake_pool)
    monkeypatch.setattr(main_module, "fetch_ingredient_use_policies", fake_policies)
    monkeypatch.setattr(main_module, "resolve_ingredient_use_policy_map", fake_policy_map)
    monkeypatch.setattr(main_module, "_validate_active_metadata", lambda _request: None)
    monkeypatch.setattr(main_module, "_v163_runtime", lambda: (
        ValueError, object, object, object, object, fake_solver, object
    ))
    monkeypatch.setattr(main_module, "_v163_build_ingredients", fake_build_ingredients)
    monkeypatch.setattr(main_module, "_v163_build_constraints", fake_build_constraints)
    monkeypatch.setattr(main_module, "_v163_validate", lambda *_args: SimpleNamespace(
        passed=True, errors=[], mass_fraction=1.0
    ))
    monkeypatch.setattr(main_module, "persist_engine_run", fake_persist)
    app.dependency_overrides[require_tenant_context] = lambda: TenantPrincipal(
        user_id="00000000-0000-0000-0000-000000000010",
        tenant_id="tenant-1", role="owner", auth_mode="supabase_jwt",
    )
    try:
        response = TestClient(app).post(
            "/v1/rations/formulate/auto",
            json={
                "strain_profile_id": "COBB500",
                "age_day": 21,
                "live_weight_g": 850,
                "target_market_weight_g": 3000,
                "market_class": "medium_large",
            },
        )
    finally:
        app.dependency_overrides.pop(require_tenant_context, None)

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "CANDIDATE_NOT_APPROVED"
    assert body["production_eligible"] is False
    assert body["objective_name"] == "MIN_NORMALIZED_NUTRIENT_SUPPLY"
    assert body["independent_validation"]["passed"] is True
    assert body["persistence"]["persisted"] is True
    assert body["persistence"]["engine_run_id"] == "00000000-0000-0000-0000-000000000099"

