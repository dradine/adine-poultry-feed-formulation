import pytest
from fastapi.testclient import TestClient

from adineh.main import app
from adineh.security import TenantPrincipal, require_tenant_context
from adineh.indian_river_analysis import analyze_indian_river_reference_formula


def _prov():
    return {
        "source_id": "USER_ENTERED_TENANT_INGREDIENT_PROFILE",
        "source_version": "user-entered-v1",
        "source_hash": "0" * 64,
        "locator": "tenant_ingredients/test/nutrient_profile",
        "evidence_class": "user_entered",
    }


def _ingredient(ingredient_id, *, amen=2975, lys=1.32, cp=23.0):
    p = _prov()
    return {
        "ingredient_id": ingredient_id,
        "canonical_name": ingredient_id,
        "nutrients": {
            "AMEn": {"value": amen, "unit": "kcal/kg", "basis": "as_fed",
                     "digestibility_system": "not_applicable", "energy_system": "AMEn", "provenance": p},
            "LYSINE": {"value": lys, "unit": "%", "basis": "as_fed",
                       "digestibility_system": "SID", "energy_system": None, "provenance": p},
            "CRUDE_PROTEIN": {"value": cp, "unit": "%", "basis": "as_fed",
                              "digestibility_system": "not_applicable", "energy_system": None, "provenance": p},
        },
    }


def test_indian_river_reference_analysis_compares_exact_formula_without_claiming_deficiency():
    result = analyze_indian_river_reference_formula(
        inclusions={"A": 0.6, "B": 0.4},
        ingredients=[_ingredient("A"), _ingredient("B")],
        target_market_weight_kg=1.9,
        age_day=5,
    )
    by_code = {row["nutrient_id"]: row for row in result["nutrients"]}
    assert result["profile_code"] == "IR_STD_LE_2KG"
    assert result["phase"]["phase"] == "STARTER"
    assert len(result["nutrients"]) == 37
    assert by_code["AMEn"]["supply"] == pytest.approx(2975)
    assert by_code["AMEn"]["status"] == "AT_REFERENCE"
    assert by_code["SID_LYS"]["status"] == "AT_REFERENCE"
    assert by_code["CRUDE_PROTEIN"]["status"] == "GUIDANCE_AT_REFERENCE"
    assert by_code["ADDED_COPPER"]["status"] == "ADDED_AMOUNT_REFERENCE_ONLY"
    assert result["production_eligible"] is False
    assert result["solver_eligible"] is False
    assert result["formula_changed"] is False
    assert result["optimization_performed"] is False


def test_indian_river_reference_analysis_keeps_missing_supply_unknown():
    ingredient_a = _ingredient("A")
    ingredient_b = {"ingredient_id": "B", "canonical_name": "B", "nutrients": {}}
    result = analyze_indian_river_reference_formula(
        inclusions={"A": 0.5, "B": 0.5},
        ingredients=[ingredient_a, ingredient_b],
        target_market_weight_kg=1.9,
        age_day=5,
    )
    row = next(item for item in result["nutrients"] if item["nutrient_id"] == "AMEn")
    assert row["supply"] is None
    assert row["known_subtotal"] if "known_subtotal" in row else True
    assert row["status"] == "MISSING_INPUT_DATA"
    assert row["missing_ingredients"] == ["B"]


def test_indian_river_classical_available_phosphorus_does_not_accept_generic_available_system():
    p = _prov()
    ingredient = _ingredient("A")
    ingredient["nutrients"]["AVAILABLE_P_BROILER"] = {
        "value": 0.5, "unit": "%", "basis": "as_fed",
        "digestibility_system": "available", "energy_system": None, "provenance": p,
    }
    result = analyze_indian_river_reference_formula(
        inclusions={"A": 1.0}, ingredients=[ingredient],
        target_market_weight_kg=1.9, age_day=5,
    )
    row = next(item for item in result["nutrients"] if item["nutrient_id"] == "AVAILABLE_PHOSPHORUS_CLASSICAL")
    assert row["status"] == "MISSING_INPUT_DATA"
    assert row["supply"] is None


def test_indian_river_day14_starter_extension_requires_explicit_override_and_day15_review():
    standard = analyze_indian_river_reference_formula(
        inclusions={"A": 1.0}, ingredients=[_ingredient("A")],
        target_market_weight_kg=2.4, age_day=14,
    )
    assert standard["phase"]["phase"] == "GROWER"
    extended = analyze_indian_river_reference_formula(
        inclusions={"A": 1.0}, ingredients=[_ingredient("A")],
        target_market_weight_kg=2.4, age_day=14, starter_extension_end_day=14,
    )
    assert extended["phase"]["phase"] == "STARTER_EXTENDED"
    assert extended["source_phase_code"] == "STARTER"
    day15 = analyze_indian_river_reference_formula(
        inclusions={"A": 1.0}, ingredients=[_ingredient("A")],
        target_market_weight_kg=2.4, age_day=15, starter_extension_end_day=14,
    )
    assert day15["phase"]["phase"] == "GROWER"
    assert day15["source_phase_code"] == "GROWER"
    assert "STARTER_EXTENSION_TRANSITION_REQUIRES_REVIEW" in day15["release_gate"]["issues"]


def test_indian_river_all_plant_reference_profile_keeps_its_own_ratio_schedule():
    result = analyze_indian_river_reference_formula(
        inclusions={"A": 1.0}, ingredients=[_ingredient("A")],
        target_market_weight_kg=2.4, age_day=52,
        profile_kind="all_plant_protein_based",
    )
    assert result["profile_code"] == "IR_ALL_PLANT_1_7_TO_3_5KG"
    assert result["source"]["source_id"] == "IR_NUTR_2022_AP"
    assert len(result["ideal_aa_ratio_reference"]) == 9
    assert "STANDARD_IDEAL_AA_RATIO_DAY_52_GAP" not in result["release_gate"]["issues"]
    assert result["sex_basis"] == "as_hatched"


def test_indian_river_reference_analysis_rejects_mass_imbalance():
    with pytest.raises(ValueError, match="FORMULA_MASS_BALANCE_INVALID"):
        analyze_indian_river_reference_formula(
            inclusions={"A": 0.6, "B": 0.3},
            ingredients=[_ingredient("A"), _ingredient("B")],
            target_market_weight_kg=1.9, age_day=5,
        )


def test_indian_river_reference_analysis_api_is_separate_and_preview_only(monkeypatch):
    monkeypatch.setitem(app.dependency_overrides, require_tenant_context, lambda: TenantPrincipal(
        user_id="00000000-0000-0000-0000-000000000010",
        tenant_id="tenant-1", role="owner", auth_mode="supabase_jwt",
    ))
    response = TestClient(app).post(
        "/v1/rations/analyze/indian-river-reference",
        json={
            "age_day": 5,
            "target_market_weight_kg": 1.9,
            "inclusions": {"A": 0.6, "B": 0.4},
            "ingredients": [_ingredient("A"), _ingredient("B")],
        },
    )
    app.dependency_overrides.pop(require_tenant_context, None)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["result_class"] == "analysis"
    assert body["engine_id"] == "indian_river_reference_analysis"
    assert body["compliance_status"] == "REFERENCE_COMPARISON_ONLY"
    assert body["production_eligible"] is False
    assert body["solver_eligible"] is False
    assert body["formula_changed"] is False
    assert body["optimization_performed"] is False
    assert body["persisted"] is False


def test_indian_river_reference_analysis_api_rejects_lot_claims_and_bad_mass_balance(monkeypatch):
    monkeypatch.setitem(app.dependency_overrides, require_tenant_context, lambda: TenantPrincipal(
        user_id="00000000-0000-0000-0000-000000000010",
        tenant_id="tenant-1", role="owner", auth_mode="supabase_jwt",
    ))
    payload = {
        "age_day": 5, "target_market_weight_kg": 1.9,
        "inclusions": {"A": 0.6, "B": 0.4},
        "ingredients": [_ingredient("A"), _ingredient("B")],
    }
    payload["ingredients"][0]["lot_id"] = "pretend-approved-lot"
    response = TestClient(app).post("/v1/rations/analyze/indian-river-reference", json=payload)
    assert response.status_code == 422

    payload["ingredients"][0].pop("lot_id")
    payload["inclusions"] = {"A": 0.6, "B": 0.3}
    response = TestClient(app).post("/v1/rations/analyze/indian-river-reference", json=payload)
    app.dependency_overrides.pop(require_tenant_context, None)
    assert response.status_code == 422
