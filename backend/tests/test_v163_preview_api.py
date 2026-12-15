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
            _payload(),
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
        json=_payload().model_dump(mode="json"),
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
    assert captured["candidate"]["inclusions"] == {"A": 1.0}
