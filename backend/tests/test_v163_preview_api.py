from fastapi.testclient import TestClient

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


def test_v163_preview_maps_adapter_failures_to_safe_http_errors(monkeypatch):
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


def test_catalogue_strains_without_operational_profiles_fail_closed(monkeypatch):
    monkeypatch.setitem(app.dependency_overrides, require_tenant_context, lambda: _principal())
    client = TestClient(app)
    for strain in (
        "INDIAN_RIVER", "ARIAN_BROILER", "COBB700",
        "ROSS_BROILER_2022", "ROSS_308", "ROSS_308_AP",
        "ARBOR_ACRES_BROILER_2022", "ARBOR_ACRES_PLUS",
        "ROSS_708", "COBB_800", "HUBBARD_EDGE", "HUBBARD_REDBRO", "HUBBARD_MINI", "COBB_MVx500", "COBB_700",
    ):
        response = client.post(
            "/v1/requirements/resolve",
            json={
                "strain_profile_id": strain,
                "sex_basis": "as_hatched",
                "age_day": 10,
                "target_market_weight_g": 2800,
                "required_nutrients": ["AMEn", "SID_LYS"],
            },
        )
        assert response.status_code == 409
        detail = response.json()["detail"]
        assert detail["code"] == "STRAIN_PROFILE_NOT_OPERATIONALLY_CONNECTED"
        assert detail["strain_profile_id"] == strain
        assert detail["production_eligible"] is False
        assert detail["proxy_applied"] is False
        expected_catalogue_status = (
            "SOURCE_BACKED_PENDING_OPERATIONAL_CONNECTION"
            if strain in {"INDIAN_RIVER", "ARIAN_BROILER", "COBB700", "COBB_700", "COBB_800"}
            else "GENERIC_SOURCE_EXACT_PRODUCT_MAPPING_PENDING"
            if strain in {"ROSS_BROILER_2022", "ROSS_308", "ROSS_308_AP", "ARBOR_ACRES_BROILER_2022", "ARBOR_ACRES_PLUS"}
            else "NO_EXACT_APPROVED_NUMERIC_PROFILE"
        )
        assert detail["catalogue_status"] == expected_catalogue_status
        assert detail["message"]
