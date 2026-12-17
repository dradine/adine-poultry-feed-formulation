from fastapi.testclient import TestClient

from adineh.main import app
from adineh.security import TenantPrincipal, require_tenant_context


def _principal(role="owner"):
    return TenantPrincipal(
        user_id="00000000-0000-0000-0000-000000000010",
        tenant_id="tenant-1",
        role=role,
        auth_mode="supabase_jwt",
    )


def _client(monkeypatch, role="owner"):
    monkeypatch.setitem(app.dependency_overrides, require_tenant_context, lambda: _principal(role))
    return TestClient(app)


def test_indian_river_native_preview_preserves_day52_source_block(monkeypatch):
    response = _client(monkeypatch).post(
        "/v1/strain-catalogue/preview",
        json={
            "strain_profile_id": "INDIAN_RIVER",
            "age_day": 52,
            "target_market_weight_kg": 3.8,
            "profile_code": "IR_STD_GT_3_5KG",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["profile_code"] == "IR_STD_GT_3_5KG"
    assert data["phase"]["phase"] == "FINISHER_3"
    assert len(data["nutrient_rows"]) == 37
    energy = next(row for row in data["nutrient_rows"] if row["nutrient_code"] == "AMEn")
    assert float(energy["value"]) == 3150
    assert data["source_metadata"]["energy_system"] == "AMEn"
    assert data["release_gate"]["status"] == "BLOCKED"
    assert "STANDARD_IDEAL_AA_RATIO_DAY_52_GAP" in data["release_gate"]["issues"]
    assert data["preview_only"] is True
    assert data["solver_eligible"] is False
    assert data["production_eligible"] is False
    assert data["proxy_applied"] is False


def test_indian_river_exact_2kg_requires_explicit_profile(monkeypatch):
    response = _client(monkeypatch).post(
        "/v1/strain-catalogue/preview",
        json={
            "strain_profile_id": "INDIAN_RIVER",
            "age_day": 10,
            "target_market_weight_kg": 2.0,
        },
    )
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "INDIAN_RIVER_SOURCE_SCOPE_INVALID"


def test_indian_river_standard_day52_has_no_ideal_ratio_rows(monkeypatch):
    response = _client(monkeypatch).post(
        "/v1/strain-catalogue/preview",
        json={
            "strain_profile_id": "INDIAN_RIVER",
            "age_day": 52,
            "target_market_weight_kg": 3.8,
            "profile_code": "IR_STD_GT_3_5KG",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["profile_code"] == "IR_STD_GT_3_5KG"
    assert data["ideal_aa_ratio_reference"] == []
    assert "STANDARD_IDEAL_AA_RATIO_DAY_52_GAP" in data["release_gate"]["issues"]


def test_indian_river_table2_finisher2_energy_conflict_stays_blocked(monkeypatch):
    response = _client(monkeypatch).post(
        "/v1/strain-catalogue/preview",
        json={
            "strain_profile_id": "INDIAN_RIVER",
            "age_day": 45,
            "target_market_weight_kg": 3.0,
            "profile_code": "IR_STD_2_0_TO_3_5KG",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["phase"]["phase"] == "FINISHER_2"
    assert "TABLE2_FINISHER2_ENERGY_SOURCE_CONFLICT" in data["release_gate"]["issues"]
    energy = next(row for row in data["nutrient_rows"] if row["nutrient_code"] == "AMEn")
    assert energy["record_status"] == "SOURCE_CONFLICT_CONVERSION"


def test_indian_river_all_plant_does_not_inherit_standard_day52_ratio_gap(monkeypatch):
    response = _client(monkeypatch).post(
        "/v1/strain-catalogue/preview",
        json={
            "strain_profile_id": "INDIAN_RIVER",
            "age_day": 52,
            "target_market_weight_kg": 2.0,
            "profile_code": "IR_ALL_PLANT_1_7_TO_3_5KG",
            "profile_kind": "all_plant_protein_based",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["profile_code"] == "IR_ALL_PLANT_1_7_TO_3_5KG"
    assert data["profile_kind"] == "all_plant_protein_based"
    assert data["phase"]["phase"] == "FINISHER_2"
    assert "STANDARD_IDEAL_AA_RATIO_DAY_52_GAP" not in data["release_gate"]["issues"]
    assert "ADDITIONAL_FINISHER_REVIEW_REQUIRED" in data["release_gate"]["issues"]
    assert len(data["ideal_aa_ratio_reference"]) == 9
    assert {row["profile_code"] for row in data["ideal_aa_ratio_reference"]} == {"IR_ALL_PLANT"}


def test_arian_native_preview_resolves_table15_and_table17_by_distinct_nutrient(monkeypatch):
    response = _client(monkeypatch).post(
        "/v1/strain-catalogue/preview",
        json={
            "strain_profile_id": "ARIAN_BROILER",
            "age_day": 36,
            "nutrient_ids": ["DIG_LYS", "CRUDE_PROTEIN"],
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SOURCE_CATALOGUE_PREVIEW_ONLY"
    lysine = next(row for row in data["nutrient_rows"] if row["nutrient_id"] == "DIG_LYS")
    protein = next(row for row in data["nutrient_rows"] if row["nutrient_id"] == "CRUDE_PROTEIN")
    assert lysine["source_table"] == "15"
    assert protein["source_table"] == "17"
    assert data["ambiguous_nutrients"] == {}
    assert data["proxy_applied"] is False
    assert data["production_eligible"] is False


def test_arian_native_preview_keeps_digestibility_and_energy_unspecified(monkeypatch):
    response = _client(monkeypatch).post(
        "/v1/strain-catalogue/preview",
        json={
            "strain_profile_id": "ARIAN_BROILER",
            "age_day": 10,
            "nutrient_ids": ["ME"],
            "source_table": "15",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SOURCE_CATALOGUE_PREVIEW_ONLY"
    row = data["nutrient_rows"][0]
    assert row["nutrient_id"] == "ME"
    assert row["parsed_value"] == 2870
    assert row["energy_system"] == "ME_UNSPECIFIED"
    assert row["digestibility_system"] == "not_applicable"
    assert data["source"]["source_version"] == "1399"
    assert data["proxy_applied"] is False
    assert data["solver_eligible"] is False


def test_arian_native_preview_does_not_extrapolate_table17_past_day42(monkeypatch):
    response = _client(monkeypatch).post(
        "/v1/strain-catalogue/preview",
        json={
            "strain_profile_id": "ARIAN_BROILER",
            "age_day": 43,
            "nutrient_ids": ["CRUDE_PROTEIN"],
            "source_table": "17",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "BLOCKED_MISSING_SOURCE_ROWS"
    assert data["missing_nutrients"] == ["CRUDE_PROTEIN"]
    assert data["nutrient_rows"] == []


def test_arian_table19_is_separate_single_stage_premix_and_does_not_apply_multiplier(monkeypatch):
    response = _client(monkeypatch).post(
        "/v1/strain-catalogue/preview",
        json={
            "strain_profile_id": "ARIAN_BROILER",
            "age_day": 10,
            "nutrient_ids": ["ADDED_VIT_A"],
            "source_table": "19",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["premix_mode"] == "SINGLE_STAGE_PREMIX_ALTERNATIVE"
    assert data["source"]["source_locator"].endswith("Table 19.")
    row = data["nutrient_rows"][0]
    assert row["nutrient_id"] == "ADDED_VIT_A"
    assert row["parsed_value"] == 10000
    assert row["early_age_multiplier"] == "1.2"
    assert row["early_age_adjustment_applies"] is True
    assert row["multiplier_applied"] is False
    assert data["solver_eligible"] is False
    assert data["production_eligible"] is False


def test_arian_table19_does_not_apply_early_age_multiplier_after_day14(monkeypatch):
    response = _client(monkeypatch).post(
        "/v1/strain-catalogue/preview",
        json={
            "strain_profile_id": "ARIAN_BROILER",
            "age_day": 15,
            "nutrient_ids": ["ADDED_VIT_A"],
            "source_table": "19",
        },
    )
    assert response.status_code == 200
    row = response.json()["nutrient_rows"][0]
    assert row["early_age_adjustment_applies"] is False
    assert row["multiplier_applied"] is False


def test_native_strain_catalogue_preview_restricts_to_owner_and_nutritionist(monkeypatch):
    response = _client(monkeypatch, role="viewer").post(
        "/v1/strain-catalogue/preview",
        json={
            "strain_profile_id": "ARIAN_BROILER",
            "age_day": 14,
            "nutrient_ids": ["ME"],
            "source_table": "15",
        },
    )
    assert response.status_code == 403


def test_native_strain_catalogue_preview_is_in_openapi():
    assert "/v1/strain-catalogue/preview" in app.openapi()["paths"]
