import asyncio
from fastapi.testclient import TestClient
import pytest
from pydantic import ValidationError

import adineh.main as main_module
from adineh.engine_v163_adapter import V163AdapterError
from adineh.main import app
from adineh.schemas import FormulationRequest, Ingredient, NutrientRequirement, NutrientValue, SourceProvenance
from adineh.security import TenantPrincipal, require_tenant_context


def _principal(role="owner", tenant_id="tenant-1"):
    return TenantPrincipal(
        user_id="00000000-0000-0000-0000-000000000010",
        tenant_id=tenant_id,
        role=role,
        auth_mode="supabase_jwt",
    )


def _provenance(source_id="SYNTHETIC", evidence_class="synthetic", locator="fixtures/source"):
    return SourceProvenance(
        source_id=source_id,
        source_version="fixture-v1",
        source_hash="a" * 64,
        locator=locator,
        evidence_class=evidence_class,
    )


async def _registered_engine(engine_id, semantic_version):
    return {
        "engine_id": engine_id,
        "semantic_version": semantic_version,
        "approval_status": "test_passed",
        "code_commit": "a" * 40,
        "test_report_hash": "b" * 64,
    }


def _payload():
    p = _provenance()
    nutrients = {
        "CP": NutrientValue(value=200, unit="g/kg", basis="as_fed", digestibility_system="total", provenance=p),
    }
    ingredients = [
        Ingredient(
            ingredient_id="A", canonical_name="Ingredient A", nutrients=nutrients,
            cost_per_kg=1, cost_currency="IRR", cost_basis="per_kg_as_fed",
            min_inclusion=0, max_inclusion=1, provenance=p, cost_provenance=p,
        )
    ]
    requirement = NutrientRequirement(
        nutrient_id="CP", lower=150, upper=None, unit="g/kg", basis="as_fed",
        digestibility_system="total", energy_system=None, provenance=p,
    )
    return FormulationRequest(
        strain_profile_id="ROSS_308", profile_version="fixture-v1", profile_provenance=p,
        phase_code="starter", age_day=14, sex_basis="as_hatched", requirement_policy="synthetic",
        ingredients=ingredients, requirements=[requirement], currency="IRR", decimals=5,
    )


def test_v163_preview_requires_owner_or_nutritionist(monkeypatch):
    monkeypatch.setitem(app.dependency_overrides, require_tenant_context, lambda: _principal("viewer"))
    response = TestClient(app).post(
        "/v1/rations/formulate/v1.6.3-preview",
        json=_payload().model_dump(mode="json"),
    )
    assert response.status_code == 403


def test_existing_formulation_endpoint_also_restricts_viewers(monkeypatch):
    monkeypatch.setitem(app.dependency_overrides, require_tenant_context, lambda: _principal("viewer"))
    response = TestClient(app).post(
        "/v1/rations/formulate",
        json=_payload().model_dump(mode="json"),
    )
    assert response.status_code == 403


def test_v163_preview_resolves_tenant_data_and_persists_candidate_only(monkeypatch):
    monkeypatch.setattr(main_module, "fetch_engine_version", _registered_engine)
    async def fake_resolve(payload, tenant_id):
        assert tenant_id == "tenant-1"
        return {"status": "RESOLVED"}

    def fake_formulate(_payload):
        return {
            "status": "CANDIDATE_NOT_APPROVED",
            "inclusions": {"A": 1.0},
            "cost_per_kg_as_fed": 1.0,
            "independent_validation": {"valid": True},
            "rounded_validation": {"valid": True},
            "production_eligible": False,
            "approval_required": True,
        }

    async def fake_persist(payload, result, principal, **kwargs):
        assert principal.tenant_id == "tenant-1"
        assert kwargs["engine_id"] == "ration_lp_v163_preview"
        assert kwargs["result_class"] == "candidate_only"
        assert kwargs["semantic_version"] == "1.6.3+adapter.1"
        return result

    monkeypatch.setitem(app.dependency_overrides, require_tenant_context, lambda: _principal())
    monkeypatch.setattr(main_module, "resolve_request_requirements", fake_resolve)
    monkeypatch.setattr(main_module, "formulate_v163_preview", fake_formulate)
    monkeypatch.setattr(main_module, "_persist_response", fake_persist)
    monkeypatch.setattr(main_module, "request_snapshot_hash", lambda _payload: "f" * 64)
    response = TestClient(app).post(
        "/v1/rations/formulate/v1.6.3-preview",
        json=_payload().model_dump(mode="json"),
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["engine_id"] == "ration_lp_v163_preview"
    assert payload["engine_version"] == "1.6.3+adapter.1"
    assert payload["tenant_id"] == "tenant-1"
    assert payload["production_eligible"] is False
    assert payload["status"] == "CANDIDATE_NOT_APPROVED"


def test_v163_persistence_uses_registered_semver_and_rounded_cost(monkeypatch):
    captured = {}

    async def fake_persist_engine_run(**kwargs):
        captured.update(kwargs)
        return {"persisted": True, "engine_run_id": "run-test", "formula_candidate_id": "candidate-test"}

    monkeypatch.setattr(main_module, "persist_engine_run", fake_persist_engine_run)
    result = {
        "status": "CANDIDATE_NOT_APPROVED",
        "inclusions": {"A": 1.0},
        "currency": "IRR",
        "cost_per_kg_as_fed": 1.0,
        "rounded_cost_per_kg_as_fed": 0.98,
        "independent_validation": {"valid": True},
        "rounded_validation": {"valid": True},
        "warnings": [],
    }
    persisted = asyncio.run(
        main_module._persist_response(
            _payload().model_copy(update={
                "ingredients": [_payload().ingredients[0].model_copy(update={"lot_id": "lot-A"})]
            }),
            result,
            _principal(),
            engine_id="ration_lp_v163_preview",
            result_class="candidate_only",
            semantic_version="1.6.3+adapter.1",
        )
    )
    assert captured["engine_id"] == "ration_lp_v163_preview"
    assert captured["semantic_version"] == "1.6.3+adapter.1"
    assert captured["candidate"]["cost_per_kg_as_fed"] == pytest.approx(0.98)
    assert persisted["persistence"]["persisted"] is True


def test_formulation_request_accepts_only_positive_target_cost_ceiling():
    valid_payload = {**_payload().model_dump(mode="json"), "max_cost_per_kg_as_fed": 1.5}
    parsed = FormulationRequest.model_validate(valid_payload)
    assert parsed.max_cost_per_kg_as_fed == 1.5

    invalid_payload = {**_payload().model_dump(mode="json"), "max_cost_per_kg_as_fed": 0}
    with pytest.raises(ValidationError):
        FormulationRequest.model_validate(invalid_payload)


def test_v163_preview_maps_adapter_failures_to_safe_http_errors(monkeypatch):
    monkeypatch.setattr(main_module, "fetch_engine_version", _registered_engine)
    async def fake_resolve(_payload, _tenant_id):
        return {"status": "RESOLVED"}

    def fake_formulate(_payload):
        raise V163AdapterError("V163_UNSUPPORTED_BASIS", "dry-matter basis is not supported")

    monkeypatch.setitem(app.dependency_overrides, require_tenant_context, lambda: _principal())
    monkeypatch.setattr(main_module, "resolve_request_requirements", fake_resolve)
    monkeypatch.setattr(main_module, "formulate_v163_preview", fake_formulate)
    response = TestClient(app).post(
        "/v1/rations/formulate/v1.6.3-preview",
        json=_payload().model_dump(mode="json"),
    )
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "V163_UNSUPPORTED_BASIS"


def test_v163_preview_route_is_in_openapi():
    assert "/v1/rations/formulate/v1.6.3-preview" in app.openapi()["paths"]


def test_v163_preview_api_executes_real_synthetic_resolver_and_adapter(monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setattr(main_module, "fetch_engine_version", _registered_engine)
    captured = {}

    async def persist(**kwargs):
        captured.update(kwargs)
        return {
            "persisted": True,
            "engine_run_id": "run-e2e",
            "formula_candidate_id": "candidate-e2e",
        }

    monkeypatch.setattr(main_module, "persist_engine_run", persist)
    monkeypatch.setitem(app.dependency_overrides, require_tenant_context, lambda: _principal())

    response = TestClient(app).post(
        "/v1/rations/formulate/v1.6.3-preview",
        json=_payload().model_copy(update={"ingredients": [_payload().ingredients[0].model_copy(update={"lot_id": "lot-A"})]}).model_dump(mode="json"),
    )

    assert response.status_code == 200, response.text
    result = response.json()
    assert result["engine_id"] == "ration_lp_v163_preview"
    assert result["engine_version"] == "1.6.3+adapter.1"
    assert result["requirement_resolution"]["status"] == "DEVELOPMENT_SYNTHETIC"
    assert result["status"] == "CANDIDATE_NOT_APPROVED"
    assert result["production_eligible"] is False
    assert result["independent_validation"]["valid"] is True
    assert result["rounded_validation"]["valid"] is True
    assert captured["engine_id"] == "ration_lp_v163_preview"
    assert captured["candidate"]["final_inclusions"] == {"A": 1.0}
    assert captured["tenant_id"] == "tenant-1"
    assert captured["actor_user_id"] == _principal().user_id


def test_requirement_resolve_api_filters_profiles_by_phase_code(monkeypatch):
    digest = "c" * 64

    def profile(profile_id, phase, value, age_max):
        return {
            "requirement_profile_id": profile_id,
            "evidence_class": "breeder_recommendation",
            "strain_profile_id": "ROSS_308",
            "scope": {
                "bird_class": "broiler",
                "sex_basis": "any",
                "age_day_min": 1,
                "age_day_max": age_max,
                "phase_code": phase,
                "coverage_status": "complete",
            },
            "values": [{
                "nutrient_id": "CP",
                "lower_value": value,
                "target_value": None,
                "upper_value": None,
                "age_day_min": 1,
                "age_day_max": age_max,
                "bw_g_min": None,
                "bw_g_max": None,
                "phase_code": phase,
                "unit": "g/kg",
                "basis": "as_fed",
                "digestibility_system": "total",
                "energy_system": None,
                "source_locator": f"{phase} CP table",
            }],
            "source_id": "ROSS_SOURCE",
            "source_version": "2026",
            "source_hash": digest,
            "approval_status": "approved",
            "source_version_approval_status": "approved",
            "strain_profile_approval_status": "approved",
            "license_status": "unknown",
            "priority": 10,
            "policy_label": profile_id,
        }

    async def profiles(**_kwargs):
        return [
            profile("starter-profile", "starter", 20.0, 21),
            profile("grower-profile", "grower", 19.0, 35),
        ]

    async def no_policies(_context):
        return []

    monkeypatch.setattr(main_module, "fetch_requirement_profiles", profiles)
    monkeypatch.setattr(main_module, "preview_ingredient_use_policies", no_policies)
    monkeypatch.setitem(app.dependency_overrides, require_tenant_context, lambda: _principal())

    response = TestClient(app).post(
        "/v1/requirements/resolve",
        json={
            "strain_profile_id": "ROSS_308",
            "sex_basis": "as_hatched",
            "age_day": 14,
            "phase_code": "STARTER",
            "allow_nasem_fallback": False,
            "required_nutrients": ["CP"],
        },
    )

    assert response.status_code == 200, response.text
    result = response.json()
    assert result["status"] == "READY_BREEDER_PROFILE"
    assert result["source_gates_passed"] is True
    assert len(result["decisions"]) == 1
    assert result["decisions"][0]["profile_id"] == "starter-profile"
    assert result["decisions"][0]["lower_value"] == 20.0


def test_v163_preview_api_runs_operational_resolver_adapter_and_engine_end_to_end(monkeypatch):
    import adineh.engine_guard as engine_guard
    from adineh.provenance import sha256_snapshot

    monkeypatch.setenv("APP_ENV", "development")
    matrix_provenance = SourceProvenance(
        source_id="APPROVED_LOT_ANALYSIS_SET",
        source_version="lot-analysis-v1",
        source_hash="d" * 64,
        locator="ingredient_lots/lot-A/approved-analyses",
        evidence_class="laboratory",
    )
    price_provenance = SourceProvenance(
        source_id="FARM_PRICE",
        source_version="price-quote-v1",
        source_hash="e" * 64,
        locator="ingredient_lot_prices/price-A",
        evidence_class="price_quote",
    )
    ingredient = Ingredient(
        ingredient_id="A",
        lot_id="lot-A",
        canonical_name="Approved test ingredient",
        nutrients={
            "CP": NutrientValue(
                value=200.0, unit="g/kg", basis="as_fed",
                digestibility_system="total", provenance=matrix_provenance,
            )
        },
        cost_per_kg=1.0,
        cost_currency="IRR",
        cost_basis="per_kg_as_fed",
        min_inclusion=0.0,
        max_inclusion=1.0,
        provenance=matrix_provenance,
        cost_provenance=price_provenance,
    )
    profile_provenance = SourceProvenance(
        source_id="NASEM2026",
        source_version="2026",
        source_hash="b" * 64,
        locator="NASEM2026/Table14.3",
        evidence_class="NASEM_minimum",
    )
    requirement = NutrientRequirement(
        nutrient_id="CP",
        lower=150.0,
        upper=None,
        unit="g/kg",
        basis="as_fed",
        digestibility_system="total",
        energy_system=None,
        provenance=profile_provenance,
    )
    payload = _payload().model_copy(update={
        "requirement_policy": "NASEM_minimum",
        "profile_version": "NASEM2026-v1",
        "profile_provenance": profile_provenance,
        "ingredients": [ingredient],
        "requirements": [requirement],
    })

    profile = {
        "requirement_profile_id": "nasem-profile",
        "profile_version_id": "nasem-version-2026",
        "evidence_class": "NASEM_minimum",
        "strain_profile_id": "ROSS_308",
        "scope": {
            "strain_profile_ids": ["ROSS_308"],
            "sex_basis": ["as_hatched"],
            "age_day_min": 1,
            "age_day_max": 35,
            "phase_code": "starter",
            "coverage_status": "complete",
        },
        "strain_profile_versions": {
            "strain_profile_id": "ROSS_308",
            "version_label": "NASEM2026-v1",
            "approval_status": "approved",
        },
        "values": [{
            "nutrient_id": "CP",
            "lower_value": 150.0,
            "target_value": None,
            "upper_value": None,
            "age_day_min": 1,
            "age_day_max": 35,
            "bw_g_min": None,
            "bw_g_max": None,
            "phase_code": "starter",
            "unit": "g/kg",
            "basis": "as_fed",
            "digestibility_system": "total",
            "energy_system": None,
            "source_locator": "NASEM2026/Table14.3",
        }],
        "source_id": "NASEM2026",
        "source_version": "2026",
        "source_hash": "b" * 64,
        "approval_status": "approved",
        "source_version_approval_status": "approved",
        "strain_profile_approval_status": "approved",
        "license_status": "unknown",
        "priority": 10,
        "policy_label": "NASEM 2026 Table 14.3",
    }

    policy_scope = {
        "species": "chicken",
        "production_class": "broiler",
        "strain_profile_ids": ["ROSS_308"],
        "sex_basis": ["as_hatched"],
        "age_day_min": 1,
        "age_day_max": 35,
        "phase_code": "starter",
    }
    policy = {
        "policy_id": "policy-A",
        "ingredient_id": "A",
        "policy_version": "policy-v1",
        "source_version_id": "policy-source-version-1",
        "approval_status": "approved",
        "source_version_approval_status": "approved",
        "min_inclusion": 0.0,
        "max_inclusion": 1.0,
        "source_id": "APPROVED_INGREDIENT_USE_POLICY",
        "source_version": "2026",
        "source_hash": "f" * 64,
        "license_status": "unknown",
        "evidence_locator": "ingredient_use_policies/policy-A",
        "scope": policy_scope,
        "scope_fingerprint": sha256_snapshot(policy_scope),
    }

    async def approved_lots(supplied_ingredients, tenant_id, **kwargs):
        assert tenant_id == "tenant-1"
        assert kwargs["currency"] == "IRR"
        return [ingredient]

    async def profiles(**_kwargs):
        return [profile]

    async def policies(*_args, **_kwargs):
        return [policy]

    async def no_added_supplements(*_args, **_kwargs):
        return []

    captured = {}

    async def persist(**kwargs):
        captured.update(kwargs)
        return {
            "persisted": True,
            "engine_run_id": "run-operational-e2e",
            "formula_candidate_id": "candidate-operational-e2e",
        }

    monkeypatch.setattr(engine_guard, "fetch_approved_lot_inputs", approved_lots)
    monkeypatch.setattr(engine_guard, "fetch_requirement_profiles", profiles)
    monkeypatch.setattr(engine_guard, "fetch_ingredient_use_policies", policies)
    monkeypatch.setattr(engine_guard, "fetch_added_supplement_specs", no_added_supplements)
    monkeypatch.setattr(main_module, "fetch_engine_version", _registered_engine)
    monkeypatch.setattr(main_module, "persist_engine_run", persist)
    monkeypatch.setitem(app.dependency_overrides, require_tenant_context, lambda: _principal())

    response = TestClient(app).post(
        "/v1/rations/formulate/v1.6.3-preview",
        json=payload.model_dump(mode="json"),
    )

    assert response.status_code == 200, response.text
    result = response.json()
    assert result["requirement_resolution"]["status"] == "READY_SCOPED_NASEM"
    assert result["requirement_resolution"]["decisions"][0]["profile_id"] == "nasem-profile"
    assert result["run_mode"] == "OPERATIONAL"
    assert result["status"] == "CANDIDATE_NOT_APPROVED"
    assert result["production_eligible"] is False
    assert result["independent_validation"]["valid"] is True
    assert result["rounded_validation"]["valid"] is True
    assert captured["input_snapshot"]["ingredient_use_policy_manifest"][0]["policy_id"] == "policy-A"
    assert captured["candidate"]["lines"][0]["lot_id"] == "lot-A"
    assert captured["candidate"]["final_inclusions"] == {"A": 1.0}


def test_v163_preview_rejects_client_supplied_tenant_id(monkeypatch):
    monkeypatch.setitem(app.dependency_overrides, require_tenant_context, lambda: _principal())
    payload = _payload().model_dump(mode="json")
    payload["tenant_id"] = "99999999-9999-4999-8999-999999999999"

    response = TestClient(app).post(
        "/v1/rations/formulate/v1.6.3-preview",
        json=payload,
    )

    assert response.status_code == 422


def test_v163_candidate_without_tenant_lot_is_saved_as_run_but_not_candidate(monkeypatch):
    captured = {}

    async def fake_persist_engine_run(**kwargs):
        captured.update(kwargs)
        return {"persisted": True, "engine_run_id": "run-analysis-only"}

    monkeypatch.setattr(main_module, "persist_engine_run", fake_persist_engine_run)
    result = {
        "status": "CANDIDATE_NOT_APPROVED",
        "inclusions": {"A": 1.0},
        "currency": "IRR",
        "cost_per_kg_as_fed": 1.0,
        "independent_validation": {"valid": True},
        "rounded_validation": {"valid": True},
        "warnings": [],
    }

    response = asyncio.run(
        main_module._persist_response(
            _payload(),
            result,
            _principal(),
            engine_id="ration_lp_v163_preview",
            result_class="candidate_only",
        )
    )

    assert response["persistence"]["persisted"] is True
    assert response["candidate_persistence_blocked_reason"]
    assert captured["candidate"] is None
