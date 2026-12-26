import pytest
from fastapi.testclient import TestClient

import adineh.main as main_module
from adineh.main import app
from adineh.schemas import RationAnalysisRequest
from adineh.security import TenantPrincipal, require_tenant_context


def _prov(source_id="SYNTHETIC", evidence="synthetic", locator="tests/exact-analysis"):
    return {
        "source_id": source_id,
        "source_version": "fixture-v1",
        "source_hash": "a" * 64,
        "locator": locator,
        "evidence_class": evidence,
    }


def _payload():
    p = _prov()
    return RationAnalysisRequest.model_validate({
        "strain_profile_id": "ROSS_308",
        "profile_version": "fixture-v1",
        "profile_provenance": p,
        "phase_code": "STARTER",
        "age_day": 14,
        "sex_basis": "as_hatched",
        "requirement_policy": "synthetic",
        "currency": "IRR",
        "inclusions": {"A": 0.65, "B": 0.35},
        "ingredients": [
            {
                "ingredient_id": key,
                "canonical_name": f"Ingredient {key}",
                "nutrients": {
                    "CP": {
                        "value": value,
                        "unit": "g/kg",
                        "basis": "as_fed",
                        "digestibility_system": "total",
                        "provenance": p,
                    }
                },
                "cost_per_kg": price,
                "cost_currency": "IRR",
                "cost_basis": "per_kg_as_fed",
                "provenance": p,
                "cost_provenance": p,
            }
            for key, value, price in (("A", 200, 1000), ("B", 400, 2000))
        ],
        "requirements": [{
            "nutrient_id": "CP",
            "lower": 150,
            "upper": 300,
            "unit": "g/kg",
            "basis": "as_fed",
            "digestibility_system": "total",
            "provenance": p,
        }],
    })


def test_exact_analysis_uses_v163_and_preserves_input_inclusions(monkeypatch):
    captured = {}

    async def resolve(payload, tenant_id):
        assert tenant_id == "tenant-1"
        return {"status": "DEVELOPMENT_SYNTHETIC", "decisions": [], "warnings": []}

    async def policy_preview(_context):
        return []

    def build_ingredients(payload, run_mode, ingredient_type, nutrient_meta):
        assert run_mode == "SCENARIO"
        return ["resolved-v163-ingredients"]

    def build_constraints(payload, nutrient_type, ratio_type):
        return (["resolved-constraints"], [])

    def exact_analysis(inclusions, ingredients, constraints, **kwargs):
        captured["inclusions"] = dict(inclusions)
        captured["kwargs"] = kwargs
        assert ingredients == ["resolved-v163-ingredients"]
        assert constraints == ["resolved-constraints"]
        return {
            "status": "PASS",
            "active_profile_validation": {"passed": True, "mass_fraction": 1.0, "nutrient_totals": {"CP": 270}},
            "ingredient_breakdown": {"A": {"inclusion_fraction": 0.65}, "B": {"inclusion_fraction": 0.35}},
            "nutrient_totals": {"CP": 270},
            "ingredient_cost_per_kg_feed": 1350,
            "cost_status": "COMPLETE",
            "cost_currency": "IRR",
            "production_eligible": False,
        }

    async def persist(payload, result, principal, **kwargs):
        assert kwargs["engine_id"] == "manual_formula_analysis_v163"
        assert kwargs["result_class"] == "analysis"
        return result

    monkeypatch.setitem(app.dependency_overrides, require_tenant_context, lambda: TenantPrincipal(
        user_id="00000000-0000-0000-0000-000000000010",
        tenant_id="tenant-1",
        role="owner",
        auth_mode="supabase_jwt",
    ))
    monkeypatch.setattr(main_module, "resolve_request_requirements", resolve)
    monkeypatch.setattr(main_module, "preview_ingredient_use_policies", policy_preview)
    monkeypatch.setattr(main_module, "_validate_active_metadata", lambda _payload: None)
    monkeypatch.setattr(main_module, "_v163_runtime", lambda: (None, object, object, object, object, None, None))
    monkeypatch.setattr(main_module, "_v163_build_ingredients", build_ingredients)
    monkeypatch.setattr(main_module, "_v163_build_constraints", build_constraints)
    monkeypatch.setattr(main_module, "_persist_response", persist)
    monkeypatch.setattr(main_module, "request_snapshot_hash", lambda _payload: "f" * 64)
    monkeypatch.setattr("adineh_v163.manual_workbench.analyze_manual_formula", exact_analysis)

    try:
        response = TestClient(app).post("/v1/rations/analyze/v1.6.3", json=_payload().model_dump(mode="json"))
    finally:
        app.dependency_overrides.pop(require_tenant_context, None)

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "ANALYSIS_ONLY_NO_FORMULA_CHANGE"
    assert body["result_class"] == "analysis"
    assert body["engine_id"] == "manual_formula_analysis_v163"
    assert body["engine_version"] == "1.6.3"
    assert body["formula_changed"] is False
    assert body["optimization_performed"] is False
    assert body["inclusions"] == {"A": 0.65, "B": 0.35}
    assert body["mass_balance"] == 1.0
    assert body["cost_per_kg_as_fed"] == 1350
    assert body["currency"] == "IRR"
    assert body["nutrients"][0]["supply"] == 270
    assert body["nutrients"][0]["status"] == "WITHIN_RANGE"
    assert captured["inclusions"] == {"A": 0.65, "B": 0.35}
    assert captured["kwargs"]["input_unit"] == "FRACTION"


def test_exact_analysis_rejects_mass_imbalance_without_normalizing(monkeypatch):
    payload = _payload().model_dump(mode="json")
    payload["inclusions"] = {"A": 0.60, "B": 0.35}
    monkeypatch.setitem(app.dependency_overrides, require_tenant_context, lambda: TenantPrincipal(
        user_id="00000000-0000-0000-0000-000000000010",
        tenant_id="tenant-1",
        role="owner",
        auth_mode="supabase_jwt",
    ))

    async def resolve(_payload, _tenant_id):
        return {"status": "DEVELOPMENT_SYNTHETIC", "decisions": [], "warnings": []}

    monkeypatch.setattr(main_module, "resolve_request_requirements", resolve)
    try:
        response = TestClient(app).post("/v1/rations/analyze/v1.6.3", json=payload)
    finally:
        app.dependency_overrides.pop(require_tenant_context, None)

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "FORMULA_MASS_BALANCE_INVALID"


def test_exact_analysis_resolves_server_lot_assays_and_does_not_require_price(monkeypatch):
    payload = _payload().model_dump(mode="json")
    payload["requirement_policy"] = "breeder_recommendation"
    payload["inclusions"] = {"MAIZE_GRAIN": 0.65, "SOYBEAN_MEAL_46": 0.35}
    payload["profile_provenance"]["evidence_class"] = "breeder_recommendation"
    base_ingredient = payload["ingredients"][0]
    payload["ingredients"] = []
    payload["inclusions"] = {}
    for index in range(20):
        ingredient_id = f"ING_{index + 1:02d}"
        ingredient = {
            "ingredient_id": ingredient_id,
            "lot_id": f"lot-{ingredient_id}",
            "canonical_name": f"Ingredient {index + 1}",
            "nutrients": {
                "CP": {
                    **base_ingredient["nutrients"]["CP"],
                    "value": 9999,
                    "provenance": {
                        **base_ingredient["nutrients"]["CP"]["provenance"],
                        "evidence_class": "user_entered",
                    },
                }
            },
            "min_inclusion": 0,
            "max_inclusion": 1,
        }
        payload["ingredients"].append(ingredient)
        payload["inclusions"][ingredient_id] = 0.05
    for requirement in payload["requirements"]:
        requirement["provenance"]["evidence_class"] = "breeder_recommendation"
    payload["requirements"].append({
        **payload["requirements"][0],
        "nutrient_id": "EE",
        "lower": 20,
        "upper": 100,
    })

    def snapshot(lot_id, ingredient_id, cp):
        return {
            "lot": {
                "lot_id": lot_id,
                "tenant_id": "tenant-1",
                "ingredient_id": ingredient_id,
                "status": "verified",
                "deleted_at": None,
                "coa_document_ref": f"coa-{ingredient_id}",
                "coa_review_status": "approved",
            },
            "catalog": {
                "ingredient_id": ingredient_id,
                "canonical_name": f"Ingredient {ingredient_id}",
                "is_active": True,
            },
            "analyses": [{
                "analysis_id": f"analysis-{ingredient_id}",
                "tenant_id": "tenant-1",
                "lot_id": lot_id,
                "nutrient_id": "CP",
                "value": cp,
                "unit": "g/kg",
                "basis": "as_fed",
                "digestibility_system": "total",
                "energy_system": None,
                "method": "NIR",
                "lab_name": "Accredited Feed Lab",
                "uncertainty": None,
                "sample_date": "2026-01-01",
                "source_version_id": f"source-version-{ingredient_id}",
                "review_status": "approved",
                "reviewed_by": "reviewer-1",
                "reviewed_at": "2026-01-02T00:00:00Z",
                "superseded_at": None,
                "created_at": "2026-01-02T00:00:00Z",
            }],
            "cost_per_kg": None,
            "cost_currency": None,
            "price": None,
        }

    async def resolve(_payload, tenant_id):
        assert tenant_id == "tenant-1"
        return {"status": "RESOLVED", "resolved_strain_profile_id": "ROSS_308", "warnings": []}

    async def policy_preview(_context):
        return []

    async def fetch_snapshot(*, tenant_id, lot_id, require_price=True):
        assert tenant_id == "tenant-1"
        assert require_price is False
        ingredient_id = lot_id.removeprefix("lot-")
        return snapshot(lot_id, ingredient_id, 100)

    async def persist(request, result, principal, **kwargs):
        assert len(request.ingredients) == 20
        assert all(item.nutrients["CP"].value == 100 for item in request.ingredients)
        assert all(item.cost_per_kg is None for item in request.ingredients)
        assert kwargs["engine_id"] == "manual_formula_analysis_v163"
        return result

    monkeypatch.setitem(app.dependency_overrides, require_tenant_context, lambda: TenantPrincipal(
        user_id="00000000-0000-0000-0000-000000000010",
        tenant_id="tenant-1",
        role="owner",
        auth_mode="supabase_jwt",
    ))
    monkeypatch.setattr(main_module, "resolve_request_requirements", resolve)
    monkeypatch.setattr(main_module, "preview_ingredient_use_policies", policy_preview)
    monkeypatch.setattr(main_module, "fetch_v1_1_lot_matrix_snapshot", fetch_snapshot)
    monkeypatch.setattr(main_module, "_persist_response", persist)

    try:
        response = TestClient(app).post("/v1/rations/analyze/v1.6.3", json=payload)
    finally:
        app.dependency_overrides.pop(require_tenant_context, None)

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "ANALYSIS_ONLY_NO_FORMULA_CHANGE"
    assert len(body["inclusions"]) == 20
    assert abs(sum(body["inclusions"].values()) - 1.0) < 1e-12
    assert body["nutrients"][0]["supply"] == 100
    assert body["nutrients"][0]["status"] == "OUT_OF_RANGE"
    assert body["nutrients"][0]["margin_to_lower"] == -50
    assert body["nutrients"][0]["coverage_pct_of_lower"] == pytest.approx(100 * 100 / 150)
    assert body["analysis_suggestions"][0]["issue"] == "DEFICIT"
    assert body["analysis_suggestions"][0]["automatic_change"] is False
    assert body["nutrients"][1]["status"] == "MISSING"
    assert body["nutrients"][1]["coverage_issue"]["code"] == "V163_MISSING_NUTRIENT"
    assert body["cost_status"] == "INCOMPLETE"
    assert body["cost_per_kg_as_fed"] is None
    assert body["currency"] is None
    assert body["formula_changed"] is False
    assert body["optimization_performed"] is False


def test_exact_analysis_accepts_user_entered_profile_without_inventory_lot(monkeypatch):
    payload = _payload().model_dump(mode="json")
    payload["requirement_policy"] = "breeder_recommendation"
    payload["profile_provenance"]["evidence_class"] = "breeder_recommendation"
    for requirement in payload["requirements"]:
        requirement["provenance"]["evidence_class"] = "breeder_recommendation"
    for ingredient in payload["ingredients"]:
        ingredient.pop("lot_id", None)
        ingredient["provenance"] = {
            **_prov(evidence="user_entered"),
            "source_version": "user-entered-v1",
        }
        for nutrient in ingredient["nutrients"].values():
            nutrient["provenance"] = {
                **_prov(evidence="user_entered"),
                "source_version": "user-entered-v1",
            }

    async def resolve(_payload, tenant_id):
        assert tenant_id == "tenant-1"
        return {"status": "READY", "resolved_strain_profile_id": "ROSS_308", "warnings": []}

    async def policy_preview(_context):
        return []

    def build_ingredients(_payload, run_mode, _ingredient_type, _nutrient_meta):
        assert run_mode == "RESEARCH_PREVIEW"
        return ["direct-user-entered-ingredients"]

    def build_constraints(_payload, _nutrient_type, _ratio_type):
        return (["constraints"], [])

    def exact_analysis(inclusions, ingredients, constraints, **kwargs):
        assert inclusions == {"A": 0.65, "B": 0.35}
        assert ingredients == ["direct-user-entered-ingredients"]
        assert constraints == ["constraints"]
        return {
            "status": "PASS",
            "active_profile_validation": {"passed": True, "mass_fraction": 1.0, "nutrient_totals": {"CP": 270}},
            "ingredient_breakdown": {"A": {"inclusion_fraction": 0.65}, "B": {"inclusion_fraction": 0.35}},
            "nutrient_totals": {"CP": 270},
            "ingredient_cost_per_kg_feed": None,
            "cost_status": "INCOMPLETE",
            "cost_currency": None,
            "production_eligible": False,
        }

    async def persist(_payload, result, _principal, **kwargs):
        assert kwargs["engine_id"] == "manual_formula_analysis_v163"
        assert kwargs["result_class"] == "analysis"
        return result

    monkeypatch.setitem(app.dependency_overrides, require_tenant_context, lambda: TenantPrincipal(
        user_id="00000000-0000-0000-0000-000000000010",
        tenant_id="tenant-1",
        role="owner",
        auth_mode="supabase_jwt",
    ))
    monkeypatch.setattr(main_module, "resolve_request_requirements", resolve)
    monkeypatch.setattr(main_module, "preview_ingredient_use_policies", policy_preview)
    monkeypatch.setattr(main_module, "_validate_active_metadata", lambda _payload: None)
    monkeypatch.setattr(main_module, "_v163_runtime", lambda: (None, object, object, object, object, None, None))
    monkeypatch.setattr(main_module, "_v163_build_ingredients", build_ingredients)
    monkeypatch.setattr(main_module, "_v163_build_constraints", build_constraints)
    monkeypatch.setattr(main_module, "_persist_response", persist)
    monkeypatch.setattr("adineh_v163.manual_workbench.analyze_manual_formula", exact_analysis)

    try:
        response = TestClient(app).post("/v1/rations/analyze/v1.6.3", json=payload)
    finally:
        app.dependency_overrides.pop(require_tenant_context, None)

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "ANALYSIS_ONLY_NO_FORMULA_CHANGE"
    assert body["inclusions"] == {"A": 0.65, "B": 0.35}
    assert body["formula_changed"] is False
    assert body["optimization_performed"] is False
    assert body["cost_status"] == "INCOMPLETE"
    assert any("USER_ENTERED_INGREDIENT_PROFILE" in warning for warning in body["warnings"])


def test_exact_analysis_returns_partial_report_for_missing_ingredient_profile(monkeypatch):
    from adineh.engine_v163_adapter import V163AdapterError

    payload = _payload().model_dump(mode="json")
    payload["requirement_policy"] = "breeder_recommendation"
    payload["inclusions"] = {"MAIZE_GRAIN": 0.65, "SOYBEAN_MEAL_46": 0.35}
    payload["profile_provenance"]["evidence_class"] = "breeder_recommendation"
    for requirement in payload["requirements"]:
        requirement["provenance"]["evidence_class"] = "breeder_recommendation"

    literature_provenance = {
        "source_id": "FEEDTABLES_TEST",
        "source_version": "feedtables-test-v1",
        "source_hash": "b" * 64,
        "locator": "ingredient_reference_profiles/profile-1",
        "evidence_class": "literature_prior",
        "license_status": "unknown",
    }
    payload["ingredients"][0]["ingredient_id"] = "MAIZE_GRAIN"
    payload["ingredients"][0]["canonical_name"] = "ذرت دانه‌ای"
    payload["ingredients"][0]["provenance"] = literature_provenance
    payload["ingredients"][0]["nutrients"]["CP"] = {
        "value": 200,
        "unit": "g/kg",
        "basis": "as_fed",
        "digestibility_system": "total",
        "provenance": {
            **literature_provenance,
            "locator": "ingredient_reference_values/value-1",
        },
    }
    payload["ingredients"][1]["ingredient_id"] = "SOYBEAN_MEAL_46"
    payload["ingredients"][1]["canonical_name"] = "کنجاله سویا ۴۶٪"
    payload["ingredients"][1]["nutrients"] = {}
    payload["ingredients"][1]["provenance"] = None

    async def resolve(_payload, tenant_id):
        assert tenant_id == "tenant-1"
        return {"status": "READY", "resolved_strain_profile_id": "ROSS_308", "warnings": []}

    async def policy_preview(_context):
        return []

    async def fetch_reference_library():
        return {
            "profiles": [{
                "profile_id": "profile-1",
                "ingredient_id": "MAIZE_GRAIN",
                "profile_code": "MAIZE_GRAIN_GLOBAL",
                "basis": "as_fed",
                "profile_status": "partial",
                "source_versions": {
                    "version_label": "feedtables-test-v1",
                    "sha256": "b" * 64,
                    "approval_status": "draft",
                    "source_documents": {
                        "source_id": "FEEDTABLES_TEST",
                        "license_status": "unknown",
                    },
                },
                "values": [{
                    "reference_value_id": "value-1",
                    "nutrient_id": "CRUDE_PROTEIN",
                    "mean_value": "20",
                    "unit": "%",
                    "basis": "as_fed",
                }],
            }]
        }

    def reject_incomplete(_payload):
        raise V163AdapterError("V163_MISSING_NUTRIENT", "ingredient SOYBEAN_MEAL_46 has no CP value")

    async def persist(_payload, result, _principal, **kwargs):
        assert kwargs["engine_id"] == "manual_formula_analysis_v163"
        assert kwargs["result_class"] == "analysis"
        return result

    monkeypatch.setitem(app.dependency_overrides, require_tenant_context, lambda: TenantPrincipal(
        user_id="00000000-0000-0000-0000-000000000010",
        tenant_id="tenant-1",
        role="owner",
        auth_mode="supabase_jwt",
    ))
    monkeypatch.setattr(main_module, "resolve_request_requirements", resolve)
    monkeypatch.setattr(main_module, "preview_ingredient_use_policies", policy_preview)
    monkeypatch.setattr(main_module, "fetch_ingredient_reference_library", fetch_reference_library)
    monkeypatch.setattr(main_module, "_validate_active_metadata", reject_incomplete)
    monkeypatch.setattr(main_module, "_persist_response", persist)
    monkeypatch.setattr(main_module, "request_snapshot_hash", lambda _payload: "f" * 64)

    try:
        response = TestClient(app).post("/v1/rations/analyze/v1.6.3", json=payload)
    finally:
        app.dependency_overrides.pop(require_tenant_context, None)

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "ANALYSIS_ONLY_NO_FORMULA_CHANGE"
    assert body["result_class"] == "analysis"
    assert body["partial_data_only"] is True
    assert body["production_eligible"] is False
    assert body["formula_changed"] is False
    assert body["optimization_performed"] is False
    assert body["mass_balance"] == pytest.approx(1.0)
    assert body["nutrients"][0]["status"] == "MISSING"
    assert body["nutrients"][0]["supply"] is None
    assert body["nutrients"][0]["known_subtotal"] == pytest.approx(130.0)
    assert body["nutrients"][0]["missing_ingredients"] == ["SOYBEAN_MEAL_46"]
    assert any("REFERENCE_LITERATURE_PRIOR" in warning for warning in body["warnings"])
