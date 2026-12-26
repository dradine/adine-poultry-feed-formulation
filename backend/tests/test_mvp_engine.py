from __future__ import annotations

import hashlib
import os
from datetime import date
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from adineh.engine import analyze, formulate, independently_validate
from adineh.errors import InputValidationError, MissingNutrientError, MetadataMismatchError
from adineh.main import app
import adineh.main as main_module
from adineh.provenance import sha256_snapshot
from pydantic import ValidationError

from adineh.schemas import (
    FormulationRequest, NutrientRequirement, RationAnalysisRequest, IngredientAnalysisPayload
)


HASH = hashlib.sha256(b"test-source").hexdigest()


def source(evidence="synthetic", locator="fixture row 1"):
    return {
        "source_id": "TEST-FIXTURE",
        "source_version": "1",
        "source_hash": HASH,
        "locator": locator,
        "evidence_class": evidence,
        "license_status": "public_domain",
    }


def ingredient(iid, name, cp, me, cost, lo=0.0, hi=1.0):
    return {
        "ingredient_id": iid,
        "canonical_name": name,
        "nutrients": {
            "CP": {"value": cp, "unit": "g/kg", "basis": "as_fed",
                   "digestibility_system": "not_applicable", "energy_system": None,
                   "provenance": source()},
            "ME": {"value": me, "unit": "Mcal/kg", "basis": "as_fed",
                   "digestibility_system": "not_applicable", "energy_system": "ME",
                   "provenance": source()},
        },
        "cost_per_kg": cost,
        "cost_currency": "IRR",
        "cost_basis": "per_kg_as_fed",
        "min_inclusion": lo,
        "max_inclusion": hi,
        "provenance": source(),
        "cost_provenance": source("price_quote"),
    }


def requirement(nid, unit, energy=None, lower=None, upper=None):
    return {
        "nutrient_id": nid, "unit": unit, "basis": "as_fed",
        "digestibility_system": "not_applicable", "energy_system": energy,
        "lower": lower, "upper": upper, "provenance": source("synthetic"),
    }


def sample_analysis_payload():
    return {
        "strain_profile_id": "ROSS_308",
        "profile_version": "TEST-1", "profile_provenance": source("synthetic"),
        "phase_code": "TEST_PHASE", "age_day": 21, "sex_basis": "as_hatched",
        "target_weight_g": 900, "requirement_policy": "synthetic",
        "inclusions": {"maize": 0.5, "soy": 0.5},
        "ingredients": [
            ingredient("maize", "Maize", 80, 12.5, 0.4),
            ingredient("soy", "Soybean meal", 440, 10.5, 0.8),
        ],
        "requirements": [
            requirement("CP", "g/kg", lower=250),
            requirement("ME", "Mcal/kg", "ME", lower=11.0),
        ],
    }


def sample_formulation_payload():
    p = sample_analysis_payload()
    p.pop("inclusions")
    p["currency"] = "IRR"
    p["decimals"] = 5
    return p


def test_analysis_returns_supply_without_modifying_input():
    payload = sample_analysis_payload()
    before = dict(payload["inclusions"])
    result = analyze(RationAnalysisRequest.model_validate(payload))
    assert result["status"] == "ANALYSIS_ONLY_NO_FORMULA_CHANGE"
    assert result["mass_balance"] == pytest.approx(1.0)
    assert payload["inclusions"] == before
    assert {x["nutrient_id"]: x["supply"] for x in result["nutrients"]} == {
        "CP": pytest.approx(260.0), "ME": pytest.approx(11.5)
    }


def test_analysis_rejects_mass_imbalance():
    payload = sample_analysis_payload()
    payload["inclusions"]["maize"] = 0.4
    with pytest.raises(InputValidationError, match="Mass balance"):
        analyze(RationAnalysisRequest.model_validate(payload))


def test_analysis_rejects_missing_nutrient_not_zero():
    payload = sample_analysis_payload()
    payload["ingredients"][0]["nutrients"].pop("CP")
    with pytest.raises(MissingNutrientError, match="unknown is not zero"):
        analyze(RationAnalysisRequest.model_validate(payload))


def test_analysis_rejects_null_nutrient():
    payload = sample_analysis_payload()
    payload["ingredients"][0]["nutrients"]["CP"]["value"] = None
    with pytest.raises(MissingNutrientError):
        analyze(RationAnalysisRequest.model_validate(payload))


def test_analysis_rejects_basis_mismatch():
    payload = sample_analysis_payload()
    payload["ingredients"][0]["nutrients"]["CP"]["basis"] = "dry_matter"
    with pytest.raises(MetadataMismatchError):
        analyze(RationAnalysisRequest.model_validate(payload))


def test_analysis_rejects_digestibility_mismatch():
    payload = sample_analysis_payload()
    payload["ingredients"][0]["nutrients"]["CP"]["digestibility_system"] = "SID"
    with pytest.raises(MetadataMismatchError):
        analyze(RationAnalysisRequest.model_validate(payload))


def test_analysis_rejects_energy_system_mismatch():
    payload = sample_analysis_payload()
    payload["ingredients"][0]["nutrients"]["ME"]["energy_system"] = "AMEn"
    with pytest.raises(MetadataMismatchError):
        analyze(RationAnalysisRequest.model_validate(payload))


def test_analysis_rejects_duplicate_ingredient_ids():
    payload = sample_analysis_payload()
    payload["ingredients"][1]["ingredient_id"] = "maize"
    with pytest.raises(Exception):
        analyze(RationAnalysisRequest.model_validate(payload))


def test_analysis_rejects_unknown_inclusion_id():
    payload = sample_analysis_payload()
    payload["inclusions"]["unknown"] = 0
    with pytest.raises(InputValidationError, match="Unknown ingredient"):
        analyze(RationAnalysisRequest.model_validate(payload))


def test_analysis_rejects_negative_fraction():
    payload = sample_analysis_payload()
    payload["inclusions"]["maize"] = -0.1
    with pytest.raises(InputValidationError, match=r"within \[0,1\]"):
        analyze(RationAnalysisRequest.model_validate(payload))


def test_analysis_rejects_inclusion_below_declared_ingredient_minimum():
    payload = sample_analysis_payload()
    payload["inclusions"] = {"maize": 0.05, "soy": 0.95}
    payload["ingredients"][0]["min_inclusion"] = 0.10
    with pytest.raises(InputValidationError, match="outside its declared ingredient bounds"):
        analyze(RationAnalysisRequest.model_validate(payload))


def test_analysis_rejects_inclusion_above_declared_ingredient_maximum():
    payload = sample_analysis_payload()
    payload["inclusions"] = {"maize": 0.80, "soy": 0.20}
    payload["ingredients"][0]["max_inclusion"] = 0.70
    with pytest.raises(InputValidationError, match="outside its declared ingredient bounds"):
        analyze(RationAnalysisRequest.model_validate(payload))


def test_analysis_rejects_duplicate_requirement_ids():
    payload = sample_analysis_payload()
    payload["requirements"].append(payload["requirements"][0].copy())
    with pytest.raises(Exception):
        analyze(RationAnalysisRequest.model_validate(payload))


def test_arian_requires_explicit_proxy_declaration():
    payload = sample_analysis_payload()
    payload["strain_profile_id"] = "ARIAN"
    payload["profile_provenance"] = source("owner_proxy")
    with pytest.raises(Exception, match="explicit Ross 308 proxy"):
        RationAnalysisRequest.model_validate(payload)


def test_arian_proxy_is_disclosed_in_analysis():
    payload = sample_analysis_payload()
    payload["strain_profile_id"] = "ARIAN"
    payload["profile_provenance"] = source("owner_proxy")
    payload["requirement_policy"] = "breeder_recommendation"
    for req in payload["requirements"]:
        req["provenance"]["evidence_class"] = "breeder_recommendation"
    payload["proxy_declaration"] = {
        "is_proxy": True, "requested_profile": "ARIAN", "proxy_profile": "ROSS_308",
        "source_version": "1", "source_hash": HASH,
        "user_acknowledgement": True,
    }
    result = analyze(RationAnalysisRequest.model_validate(payload))
    assert any("ARIAN_PROXY_WARNING" in w for w in result["warnings"])


def test_arian_proxy_requires_acknowledgement():
    payload = sample_analysis_payload()
    payload["strain_profile_id"] = "ARIAN"
    payload["profile_provenance"] = source("owner_proxy")
    payload["proxy_declaration"] = {
        "is_proxy": True, "requested_profile": "ARIAN", "proxy_profile": "ROSS_308",
        "source_version": "1", "source_hash": HASH,
        "user_acknowledgement": False,
    }
    with pytest.raises(Exception):
        RationAnalysisRequest.model_validate(payload)


def test_provenance_hash_must_be_sha256():
    payload = sample_analysis_payload()
    payload["ingredients"][0]["provenance"]["source_hash"] = "bad"
    with pytest.raises(Exception):
        RationAnalysisRequest.model_validate(payload)


def test_formulation_returns_candidate_only():
    result = formulate(FormulationRequest.model_validate(sample_formulation_payload()))
    assert result["result_class"] == "candidate_only"
    assert result["approval_required"] is True
    assert result["status"] in {
        "CANDIDATE_NOT_APPROVED", "CANDIDATE_REQUIRES_PRECISION_OR_REFORMULATION"
    }


def test_formulation_candidate_passes_independent_validator():
    req = FormulationRequest.model_validate(sample_formulation_payload())
    result = formulate(req)
    assert result["candidate"] if "candidate" in result else result["inclusions"]
    candidate = {
        "currency": result["currency"],
        "inclusions": result["inclusions"],
        "cost_per_kg_as_fed": result["cost_per_kg_as_fed"],
    }
    validation = independently_validate(
        candidate, req.ingredients, req.requirements, currency="IRR"
    )
    assert validation["valid"] is True


def test_formulation_reports_plant_not_assessed():
    result = formulate(FormulationRequest.model_validate(sample_formulation_payload()))
    assert result["plant_feasibility"] == "NOT_ASSESSED"


def test_formulation_rejects_currency_mismatch():
    payload = sample_formulation_payload()
    payload["ingredients"][0]["cost_currency"] = "USD"
    with pytest.raises(InputValidationError, match="requested currency"):
        formulate(FormulationRequest.model_validate(payload))


def test_formulation_infeasible_returns_no_candidate():
    payload = sample_formulation_payload()
    payload["requirements"][0]["lower"] = 500
    result = formulate(FormulationRequest.model_validate(payload))
    assert result["status"] == "NO_CANDIDATE"
    assert result["candidate"] is None


def test_formulation_rejects_missing_nutrient():
    payload = sample_formulation_payload()
    payload["ingredients"][1]["nutrients"].pop("ME")
    with pytest.raises(MissingNutrientError):
        formulate(FormulationRequest.model_validate(payload))



def cobb500_2026_published_starter_analysis_payload():
    paper = source("literature_prior", "Khairunnesa et al. 2026, Table 1, starter")
    profile = source("breeder_recommendation", "Cobb500 2022, medium/large, starter")
    nutrients = {}

    def n(value, digestibility="not_applicable", energy=None):
        return {
            "value": value, "unit": "%", "basis": "as_fed",
            "digestibility_system": digestibility, "energy_system": energy,
            "provenance": paper,
        }

    nutrients["CRUDE_PROTEIN"] = n(22.5)
    for key, value in {
        "DIG_LYS": 1.26, "DIG_MET": 0.636, "DIG_MET_CYS": 0.940,
        "DIG_THR": 0.867, "DIG_ARG": 1.36, "DIG_TRP": 0.286,
        "DIG_VAL": 0.959, "DIG_ILE": 0.855,
    }.items():
        nutrients[key] = n(value, "digestible_unspecified")
    nutrients["TOTAL_CA"] = n(0.960)
    nutrients["AVAILABLE_P"] = n(0.540, "available_unspecified")
    nutrients["NA"] = n(0.170)
    nutrients["CL"] = n(0.243)
    nutrients["K"] = n(1.041)
    nutrients["ME"] = {
        "value": 2920, "unit": "kcal/kg", "basis": "as_fed",
        "digestibility_system": "not_applicable", "energy_system": "AME",
        "provenance": paper,
    }

    def req(nid, lower=None, upper=None, digestibility="not_applicable", energy=None):
        return {
            "nutrient_id": nid, "unit": "kcal/kg" if nid == "ME" else "%",
            "basis": "as_fed", "digestibility_system": digestibility,
            "energy_system": energy, "lower": lower, "upper": upper,
            "provenance": profile,
        }

    requirements = [
        req("CRUDE_PROTEIN", 21.0, 22.0),
        req("DIG_LYS", 1.26, digestibility="digestible_unspecified"),
        req("DIG_MET", 0.48, digestibility="digestible_unspecified"),
        req("DIG_MET_CYS", 0.94, digestibility="digestible_unspecified"),
        req("DIG_THR", 0.86, digestibility="digestible_unspecified"),
        req("DIG_ARG", 1.36, digestibility="digestible_unspecified"),
        req("DIG_TRP", 0.21, digestibility="digestible_unspecified"),
        req("DIG_VAL", 0.96, digestibility="digestible_unspecified"),
        req("DIG_ILE", 0.81, digestibility="digestible_unspecified"),
        req("TOTAL_CA", 0.96),
        req("NA", 0.16, 0.23),
        req("CL", 0.16, 0.30),
        req("K", 0.60, 0.95),
    ]
    return {
        "strain_profile_id": "COBB_500",
        "profile_version": "2022",
        "profile_provenance": profile,
        "phase_code": "STARTER",
        "age_day": 5,
        "sex_basis": "mixed",
        "market_class": "MEDIUM_LARGE",
        "requirement_policy": "breeder_recommendation",
        "inclusions": {"cobb500_2026_starter_diet": 1.0},
        "ingredients": [{
            "ingredient_id": "cobb500_2026_starter_diet",
            "canonical_name": "Published Cobb 500 2026 complete starter diet",
            "nutrients": nutrients,
            "cost_per_kg": 1.0,
            "cost_currency": "IRR",
            "cost_basis": "per_kg_as_fed",
            "min_inclusion": 0.0,
            "max_inclusion": 1.0,
            "provenance": paper,
            "cost_provenance": source("synthetic", "analysis-only placeholder; no price claim"),
        }],
        "requirements": requirements,
    }


def test_cobb500_2026_published_diet_analysis_exposes_catalogue_deviations():
    payload = cobb500_2026_published_starter_analysis_payload()
    result = analyze(RationAnalysisRequest.model_validate(payload))
    status = {x["nutrient_id"]: x["status"] for x in result["nutrients"]}
    assert result["status"] == "ANALYSIS_ONLY_NO_FORMULA_CHANGE"
    assert result["mass_balance"] == pytest.approx(1.0)
    assert status["DIG_LYS"] == "WITHIN_RANGE"
    assert status["DIG_MET_CYS"] == "WITHIN_RANGE"
    assert status["DIG_ARG"] == "WITHIN_RANGE"
    assert status["TOTAL_CA"] == "WITHIN_RANGE"
    assert status["NA"] == "WITHIN_RANGE"
    assert status["CL"] == "WITHIN_RANGE"
    # Deviations in the published NIRS table must not be hidden by the analyser.
    assert status["CRUDE_PROTEIN"] == "HIGH"
    assert status["K"] == "HIGH"
    assert status["DIG_VAL"] == "LOW"



def test_available_phosphorus_method_is_not_assumed_from_nirs_value():
    payload = cobb500_2026_published_starter_analysis_payload()
    payload["requirements"].append({
        "nutrient_id": "AVAILABLE_P", "unit": "%", "basis": "as_fed",
        "digestibility_system": "available_classical", "energy_system": None,
        "lower": 0.58, "upper": None, "provenance": source("breeder_recommendation"),
    })
    with pytest.raises(MetadataMismatchError, match="Metadata mismatch"):
        analyze(RationAnalysisRequest.model_validate(payload))


def test_cobb_digestible_unspecified_is_not_silently_treated_as_sid():
    payload = cobb500_2026_published_starter_analysis_payload()
    payload["ingredients"][0]["nutrients"]["DIG_LYS"]["digestibility_system"] = "SID"
    with pytest.raises(MetadataMismatchError, match="Metadata mismatch"):
        analyze(RationAnalysisRequest.model_validate(payload))


def test_ame_published_diet_is_not_compared_as_cobb_amen():
    payload = cobb500_2026_published_starter_analysis_payload()
    payload["requirements"].append({
        "nutrient_id": "ME", "unit": "kcal/kg", "basis": "as_fed",
        "digestibility_system": "not_applicable", "energy_system": "AMEn",
        "lower": 2900, "upper": None, "provenance": source("breeder_recommendation"),
    })
    with pytest.raises(MetadataMismatchError, match="Metadata mismatch"):
        analyze(RationAnalysisRequest.model_validate(payload))


def test_total_amino_acid_cannot_satisfy_sid_requirement():
    payload = cobb500_2026_published_starter_analysis_payload()
    payload["ingredients"][0]["nutrients"]["DIG_LYS"]["digestibility_system"] = "total"
    for requirement in payload["requirements"]:
        if requirement["nutrient_id"] == "DIG_LYS":
            requirement["digestibility_system"] = "SID"
    with pytest.raises(MetadataMismatchError, match="Metadata mismatch"):
        analyze(RationAnalysisRequest.model_validate(payload))



def test_me_wpsa_cannot_be_compared_as_ame():
    payload = sample_analysis_payload()
    for ingredient in payload["ingredients"]:
        ingredient["nutrients"]["ME"]["energy_system"] = "ME_WPSA"
    payload["requirements"][1]["energy_system"] = "AME"
    with pytest.raises(MetadataMismatchError, match="Metadata mismatch"):
        analyze(RationAnalysisRequest.model_validate(payload))


def test_nirs_sid_provenance_is_not_silently_collapsed_to_sid():
    payload = cobb500_2026_published_starter_analysis_payload()
    payload["ingredients"][0]["nutrients"]["DIG_LYS"]["digestibility_system"] = "SID_NIRS_REPORTED"
    with pytest.raises(MetadataMismatchError, match="Metadata mismatch"):
        analyze(RationAnalysisRequest.model_validate(payload))


def test_source_snapshot_hash_is_stable():
    value = {"b": 2, "a": 1}
    assert sha256_snapshot(value) == sha256_snapshot({"a": 1, "b": 2})


def test_health_endpoint_is_public():
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_analysis_endpoint_requires_api_key(monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("API_KEY", "unit-test-key")
    client = TestClient(app)
    response = client.post("/v1/rations/analyze", json=sample_analysis_payload())
    assert response.status_code == 401


def test_analysis_endpoint_accepts_valid_api_key(monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("API_KEY", "unit-test-key")
    client = TestClient(app)
    response = client.post(
        "/v1/rations/analyze",
        headers={"X-API-Key": "unit-test-key"},
        json=sample_analysis_payload(),
    )
    assert response.status_code == 200
    assert response.json()["result_class"] == "analysis"
    assert len(response.json()["source_snapshot_hash"]) == 64


def test_formulation_endpoint_returns_candidate_only(monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("API_KEY", "unit-test-key")
    client = TestClient(app)
    response = client.post(
        "/v1/rations/formulate",
        headers={"X-API-Key": "unit-test-key"},
        json=sample_formulation_payload(),
    )
    assert response.status_code == 200
    assert response.json()["result_class"] == "candidate_only"


def test_api_validation_rejects_unknown_fields():
    payload = sample_analysis_payload()
    payload["unexpected"] = True
    with pytest.raises(Exception):
        RationAnalysisRequest.model_validate(payload)


def test_synthetic_requirement_policy_is_blocked_in_production(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    with pytest.raises(Exception, match="forbidden in production"):
        RationAnalysisRequest.model_validate(sample_analysis_payload())


def test_requirement_evidence_classes_cannot_be_blended():
    payload = sample_analysis_payload()
    payload["requirements"][0]["provenance"]["evidence_class"] = "NASEM_minimum"
    with pytest.raises(Exception, match="must match requirement_policy"):
        RationAnalysisRequest.model_validate(payload)


def test_integer_grid_rounding_repair_remains_unapproved():
    payload = sample_formulation_payload()
    payload["requirements"][0]["lower"] = 250.0
    payload["decimals"] = 5
    result = formulate(FormulationRequest.model_validate(payload))
    assert result["status"] == "CANDIDATE_NOT_APPROVED"
    assert result["rounded_validation"]["valid"] is True
    assert result["rounding_decimals_used"] == 5
    assert result["rounding_repair_used"] is True
    assert result["approval_required"] is True


def test_more_precision_can_pass_rounded_independent_validation():
    payload = sample_formulation_payload()
    payload["requirements"][0]["lower"] = 79.0
    payload["decimals"] = 8
    result = formulate(FormulationRequest.model_validate(payload))
    assert result["rounded_validation"]["valid"] is True
    assert result["status"] == "CANDIDATE_NOT_APPROVED"


def test_independent_validator_detects_tampered_objective():
    req = FormulationRequest.model_validate(sample_formulation_payload())
    result = formulate(req)
    candidate = {
        "currency": result["currency"],
        "inclusions": result["inclusions"],
        "cost_per_kg_as_fed": result["cost_per_kg_as_fed"] + 1.0,
    }
    with pytest.raises(InputValidationError, match="cost recomputation"):
        independently_validate(candidate, req.ingredients, req.requirements, currency="IRR")


def test_arian_proxy_cannot_use_nasem_policy():
    payload = sample_analysis_payload()
    payload["strain_profile_id"] = "ARIAN"
    payload["profile_provenance"] = source("owner_proxy")
    payload["proxy_declaration"] = {
        "is_proxy": True, "requested_profile": "ARIAN", "proxy_profile": "ROSS_308",
        "source_version": "1", "source_hash": HASH,
        "user_acknowledgement": True,
    }
    with pytest.raises(Exception, match="requires breeder_recommendation"):
        RationAnalysisRequest.model_validate(payload)


def test_cli_analyze_command_runs(tmp_path, monkeypatch, capsys):
    import json
    import sys
    from adineh.cli import main as cli_main
    payload_path = tmp_path / "input.json"
    payload_path.write_text(json.dumps(sample_analysis_payload()), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["adineh", "analyze", str(payload_path)])
    cli_main()
    output = json.loads(capsys.readouterr().out)
    assert output["status"] == "ANALYSIS_ONLY_NO_FORMULA_CHANGE"


def test_cli_formulate_command_runs(tmp_path, monkeypatch, capsys):
    import json
    import sys
    from adineh.cli import main as cli_main
    payload_path = tmp_path / "input.json"
    payload_path.write_text(json.dumps(sample_formulation_payload()), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["adineh", "formulate", str(payload_path)])
    cli_main()
    output = json.loads(capsys.readouterr().out)
    assert output["result_class"] == "candidate_only"


def test_provenance_hash_validation():
    from adineh.provenance import validate_sha256
    assert validate_sha256(HASH) is True
    assert validate_sha256("bad") is False


def test_canonical_json_rejects_nonfinite_values():
    with pytest.raises(ValueError):
        sha256_snapshot({"not_a_number": float("nan")})


def test_production_requires_configured_api_key(monkeypatch):
    from fastapi import HTTPException
    from adineh.security import require_api_key
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("API_KEY", raising=False)
    with pytest.raises(HTTPException) as exc:
        require_api_key(x_api_key=None)
    assert exc.value.status_code == 503


def test_analysis_and_formulation_requests_preserve_digestibility_preference():
    analysis = sample_analysis_payload()
    analysis["digestibility_preference"] = "SID"
    assert RationAnalysisRequest.model_validate(analysis).digestibility_preference == "SID"
    formulation = sample_formulation_payload()
    formulation["digestibility_preference"] = "digestible"
    assert FormulationRequest.model_validate(formulation).digestibility_preference == "digestible"


def test_backend_ratio_fixture_matches_offline_highs_reference():
    payload = sample_formulation_payload()
    def ratio_ingredient(iid, name, lysine, amen, cost):
        return {
            "ingredient_id": iid,
            "canonical_name": name,
            "nutrients": {
                "SID_LYS": {
                    "value": lysine, "unit": "g/kg", "basis": "as_fed",
                    "digestibility_system": "SID", "energy_system": None,
                    "provenance": source("laboratory"),
                },
                "AMEn": {
                    "value": amen, "unit": "kcal/kg", "basis": "as_fed",
                    "digestibility_system": "not_applicable", "energy_system": "AMEn",
                    "provenance": source("laboratory"),
                },
            },
            "cost_per_kg": cost, "cost_currency": "IRR",
            "cost_basis": "per_kg_as_fed", "min_inclusion": 0.0, "max_inclusion": 1.0,
            "provenance": source("laboratory"), "cost_provenance": source("price_quote"),
        }
    payload["ingredients"] = [
        ratio_ingredient("corn", "Corn", 2.0, 3000.0, 100.0),
        ratio_ingredient("soy", "Soybean meal", 20.0, 2800.0, 200.0),
    ]
    payload["requirements"] = [{
        "nutrient_id": "SID_LYS", "unit": "g/1000kcal", "basis": "as_fed",
        "digestibility_system": "SID", "energy_system": "AMEn",
        "lower": 5.0, "upper": 6.5,
        "ratio_energy_nutrient_id": "AMEn",
        "ratio_numerator_unit": "g/kg", "ratio_denominator_unit": "kcal/kg",
        "provenance": source("breeder_recommendation"),
    }]
    payload["profile_provenance"] = source("breeder_recommendation")
    payload["requirement_policy"] = "breeder_recommendation"
    payload["decimals"] = 8
    request = FormulationRequest.model_validate(payload)
    result = formulate(request)
    assert result["status"] == "CANDIDATE_NOT_APPROVED"
    assert result["inclusions"]["soy"] == pytest.approx(13 / 19, abs=1e-7)
    assert result["cost_per_kg_as_fed"] == pytest.approx(168.4210526, abs=1e-5)
    validation = independently_validate(
        {"currency": "IRR", "inclusions": result["inclusions"],
         "cost_per_kg_as_fed": result["cost_per_kg_as_fed"]},
        request.ingredients, request.requirements, currency="IRR",
    )
    assert validation["valid"] is True


def test_source_review_queue_is_owner_only_and_hides_numeric_values(monkeypatch):
    async def fake_profiles(*, include_draft=False, include_blocked=False):
        assert include_draft is True
        assert include_blocked is True
        return [{
            "requirement_profile_id": "profile-1",
            "approval_status": "draft",
            "source_selection_note": "Review pending",
            "values": [{"nutrient_id": "CP", "target_value": 210}],
        }]

    monkeypatch.setattr(main_module, "fetch_requirement_profiles", fake_profiles)

    async def fake_reviewer(_user_id):
        return False

    monkeypatch.setattr(main_module, "is_platform_source_reviewer", fake_reviewer)
    dependency = main_module.require_tenant_context
    previous = app.dependency_overrides.get(dependency)
    app.dependency_overrides[dependency] = lambda: SimpleNamespace(role="owner", user_id="11111111-1111-4111-8111-111111111111")
    try:
        with TestClient(app) as client:
            response = client.get("/v1/requirements/profiles/review")
        assert response.status_code == 200
        profile = response.json()["profiles"][0]
        assert profile["approval_status"] == "draft"
        assert profile["source_selection_note"] == "Review pending"
        assert "values" not in profile
        assert response.json()["can_review"] is False
    finally:
        if previous is None:
            app.dependency_overrides.pop(dependency, None)
        else:
            app.dependency_overrides[dependency] = previous

    app.dependency_overrides[dependency] = lambda: SimpleNamespace(role="nutritionist")
    try:
        with TestClient(app) as client:
            response = client.get("/v1/requirements/profiles/review")
        assert response.status_code == 403
    finally:
        if previous is None:
            app.dependency_overrides.pop(dependency, None)
        else:
            app.dependency_overrides[dependency] = previous


def test_formulation_rejects_client_supplied_ingredient_policy_manifest():
    payload = sample_formulation_payload()
    payload["ingredient_use_policy_manifest"] = [{"policy_id": "forged"}]
    with pytest.raises(Exception, match="Client-supplied ingredient-use policy manifests are forbidden"):
        FormulationRequest.model_validate(payload)


def test_formulation_guard_blocks_when_no_approved_ingredient_policy(monkeypatch):
    import adineh.engine_guard as engine_guard
    from fastapi import HTTPException

    payload = sample_formulation_payload()
    # Use an operationally mapped strain so this test reaches the ingredient-policy gate.
    payload["strain_profile_id"] = "COBB500"
    payload["digestibility_preference"] = "digestible"
    payload["requirement_policy"] = "breeder_recommendation"
    payload["profile_provenance"] = source("breeder_recommendation")
    for row in payload["requirements"]:
        row["provenance"] = source("breeder_recommendation")
    request = FormulationRequest.model_validate(payload)

    async def fake_lots(*, tenant_id, supplied_ingredients, currency=None):
        return supplied_ingredients

    async def no_policies(ingredient_ids=None):
        return []

    async def approved_profiles(**_kwargs):
        return [{
            "requirement_profile_id": "TEST_COBB500_PROFILE",
            "evidence_class": "breeder_recommendation",
            "strain_profile_id": "COBB500",
            "scope": {
                "bird_class": "broiler",
                "sex_basis": request.sex_basis,
                "age_day_min": 0,
                "age_day_max": 56,
                "coverage_status": "complete",
            },
            "strain_profile_versions": {
                "version_label": request.profile_version,
                "approval_status": "approved",
            },
            "values": [{
                "nutrient_id": item.nutrient_id,
                "lower_value": item.lower,
                "target_value": None,
                "upper_value": item.upper,
                "age_day_min": 0,
                "age_day_max": 56,
                "bw_g_min": None,
                "bw_g_max": None,
                "unit": item.unit,
                "basis": item.basis,
                "digestibility_system": item.digestibility_system,
                "energy_system": item.energy_system,
                "source_locator": "test fixture",
            } for item in request.requirements],
            "source_id": request.profile_provenance.source_id,
            "source_version": request.profile_provenance.source_version,
            "source_hash": request.profile_provenance.source_hash,
            "approval_status": "approved",
            "source_version_approval_status": "approved",
            "strain_profile_approval_status": "approved",
            "license_status": "commercial_permitted",
            "priority": 10,
            "policy_label": "Test fixture",
        }]

    monkeypatch.setattr(engine_guard, "fetch_approved_lot_inputs", fake_lots)
    monkeypatch.setattr(engine_guard, "fetch_ingredient_use_policies", no_policies)
    monkeypatch.setattr(engine_guard, "fetch_requirement_profiles", approved_profiles)

    import asyncio

    with pytest.raises(HTTPException) as exc:
        asyncio.run(engine_guard.resolve_request_requirements(
            request, "11111111-1111-4111-8111-111111111111"
        ))
    assert exc.value.status_code == 422
    assert exc.value.detail["code"] == "BLOCKED_NO_APPROVED_INGREDIENT_USE_POLICY"


def test_formulation_rejects_zero_cost_instead_of_treating_it_as_a_real_price():
    payload = sample_formulation_payload()
    payload["ingredients"][0]["cost_per_kg"] = 0
    with pytest.raises(ValidationError):
        FormulationRequest.model_validate(payload)


def test_lot_price_create_api_enforces_role_and_returns_atomic_record(monkeypatch):
    tenant_id = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    user_id = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
    lot_id = "cccccccc-cccc-4ccc-8ccc-cccccccccccc"
    operation_id = "dddddddd-dddd-4ddd-8ddd-dddddddddddd"
    calls = []

    async def fake_record(**kwargs):
        calls.append(kwargs)
        return {
            "price_id": "eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee",
            "tenant_id": kwargs["tenant_id"],
            "lot_id": kwargs["lot_id"],
            "operation_id": kwargs["operation_id"],
            "price_per_kg_as_fed": kwargs["price_per_kg_as_fed"],
            "currency": kwargs["currency"],
            "valid_from": "2026-12-06T10:00:00Z",
            "valid_until": None,
        }

    monkeypatch.setattr(main_module, "record_ingredient_lot_price", fake_record)
    dependency = main_module.require_tenant_context
    previous = app.dependency_overrides.get(dependency)
    app.dependency_overrides[dependency] = lambda: SimpleNamespace(
        role="owner", user_id=user_id, tenant_id=tenant_id
    )
    try:
        with TestClient(app) as client:
            response = client.post(
                f"/v1/ingredients/lots/{lot_id}/price",
                json={"operation_id": operation_id, "price_per_kg_as_fed": 12500.5, "currency": "IRR"},
            )
        assert response.status_code == 200
        assert response.json()["price_id"] == "eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee"
        assert calls[0]["tenant_id"] == tenant_id
        assert calls[0]["actor_user_id"] == user_id
        assert calls[0]["lot_id"] == lot_id
    finally:
        if previous is None:
            app.dependency_overrides.pop(dependency, None)
        else:
            app.dependency_overrides[dependency] = previous

    app.dependency_overrides[dependency] = lambda: SimpleNamespace(
        role="viewer", user_id=user_id, tenant_id=tenant_id
    )
    try:
        with TestClient(app) as client:
            denied = client.post(
                f"/v1/ingredients/lots/{lot_id}/price",
                json={"operation_id": operation_id, "price_per_kg_as_fed": 12500.5, "currency": "IRR"},
            )
        assert denied.status_code == 403
    finally:
        if previous is None:
            app.dependency_overrides.pop(dependency, None)
        else:
            app.dependency_overrides[dependency] = previous


def test_lot_price_history_api_returns_tenant_scoped_rows(monkeypatch):
    tenant_id = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    user_id = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
    lot_id = "cccccccc-cccc-4ccc-8ccc-cccccccccccc"

    async def fake_history(**kwargs):
        assert kwargs == {"tenant_id": tenant_id, "lot_id": lot_id}
        return [{"price_id": "price-1", "price_per_kg_as_fed": 12000, "currency": "IRR"}]

    monkeypatch.setattr(main_module, "fetch_ingredient_lot_price_history", fake_history)
    dependency = main_module.require_tenant_context
    previous = app.dependency_overrides.get(dependency)
    app.dependency_overrides[dependency] = lambda: SimpleNamespace(
        role="owner", user_id=user_id, tenant_id=tenant_id
    )
    try:
        with TestClient(app) as client:
            response = client.get(f"/v1/ingredients/lots/{lot_id}/price-history")
        assert response.status_code == 200
        assert response.json()["prices"][0]["price_id"] == "price-1"
    finally:
        if previous is None:
            app.dependency_overrides.pop(dependency, None)
        else:
            app.dependency_overrides[dependency] = previous


def test_lot_assay_sync_requires_explicit_laboratory_identity():
    base = {
        "lot_id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
        "nutrient_id": "CRUDE_PROTEIN",
        "value": 21.5,
        "unit": "%",
        "basis": "as_fed",
        "digestibility_system": "not_applicable",
        "energy_system": None,
        "method": "wet_chemistry",
        "sample_date": date(2026, 12, 5),
    }
    with pytest.raises(ValidationError):
        IngredientAnalysisPayload.model_validate(base)
    valid = IngredientAnalysisPayload.model_validate({**base, "lab_name": "Feed Laboratory"})
    assert valid.lab_name == "Feed Laboratory"



def test_multi_scenario_endpoint_uses_server_resolved_inputs_and_persists_candidate_run(monkeypatch):
    import adineh.engine_v163_adapter as adapter
    import adineh_v163.multi_scenario as multi_scenario

    payload = sample_formulation_payload()
    payload["requirement_policy"] = "breeder_recommendation"
    payload["profile_provenance"] = source("breeder_recommendation")
    for row in payload["requirements"]:
        row["provenance"] = source("breeder_recommendation")
    payload["target_price_per_kg"] = 500
    payload["total_budget"] = 2500000
    payload["batch_size_kg"] = 5000
    payload["unavailable_ingredient_ids"] = ["soy"]

    async def resolve(_payload, _tenant_id):
        return {"status": "READY", "decisions": []}

    async def persist(_payload, result, _principal, **_kwargs):
        return {**result, "persistence": {"persisted": True}}

    def scenarios(ingredients, constraints, **kwargs):
        assert ingredients == ["server-resolved-ingredient"]
        assert kwargs["run_mode"] == "OPERATIONAL"
        assert kwargs["target_price_per_kg"] == 500
        assert kwargs["total_budget"] == 2500000
        assert kwargs["batch_size_kg"] == 5000
        assert kwargs["unavailable_ingredient_ids"] == ["soy"]
        return {"status": "ECONOMIC_OPTION_READY", "alternatives": [], "warnings": []}

    monkeypatch.setattr(main_module, "resolve_request_requirements", resolve)
    monkeypatch.setattr(main_module, "_v163_runtime", lambda: (None, object, object, object, object, None, None))
    monkeypatch.setattr(main_module, "_v163_build_ingredients", lambda *_args: ["server-resolved-ingredient"])
    monkeypatch.setattr(main_module, "_v163_build_constraints", lambda *_args: ([object()], []))
    monkeypatch.setattr(adapter, "_validate_active_metadata", lambda _payload: None)
    monkeypatch.setattr(multi_scenario, "generate_multi_scenario_formulations", scenarios)
    monkeypatch.setattr(main_module, "_persist_response", persist)

    principal = SimpleNamespace(user_id="22222222-2222-4222-8222-222222222222",
                                tenant_id="11111111-1111-4111-8111-111111111111",
                                role="owner")
    dependency = main_module.require_tenant_context
    previous = app.dependency_overrides.get(dependency)
    app.dependency_overrides[dependency] = lambda: principal
    try:
        with TestClient(app) as client:
            response = client.post("/v1/rations/formulate/multi-scenario", json=payload)
    finally:
        if previous is None:
            app.dependency_overrides.pop(dependency, None)
        else:
            app.dependency_overrides[dependency] = previous

    assert response.status_code == 200
    body = response.json()
    assert body["engine_id"] == "multi_scenario_v163"
    assert body["production_eligible"] is False
    assert body["persistence"]["persisted"] is True



def test_manual_workbench_endpoint_records_exact_base_and_reoptimization_audit(monkeypatch):
    import adineh.engine_v163_adapter as adapter
    import adineh_v163.manual_workbench as manual_workbench

    payload = sample_formulation_payload()
    payload["requirement_policy"] = "breeder_recommendation"
    payload["profile_provenance"] = source("breeder_recommendation")
    for row in payload["requirements"]:
        row["provenance"] = source("breeder_recommendation")
    ingredient_ids = [item["ingredient_id"] for item in payload["ingredients"]]
    payload["base_inclusions"] = {
        ingredient_id: 1.0 / len(ingredient_ids) for ingredient_id in ingredient_ids
    }
    payload["remove_ingredient_ids"] = [ingredient_ids[-1]]
    payload["change_reason"] = "حذف ماده ناموجود و بازبهینه‌سازی کل فرمول"
    payload["manual_price_overrides"] = {ingredient_ids[0]: 450}
    payload["max_cost_per_kg"] = 600
    payload["total_budget"] = 2500000
    payload["batch_size_kg"] = 5000

    async def resolve(_payload, _tenant_id):
        return {"status": "READY", "decisions": []}

    async def persist(_payload, result, _principal, **_kwargs):
        return {**result, "persistence": {"persisted": True}}

    def prepare(base_ingredients, constraints, **kwargs):
        assert len(base_ingredients) == len(ingredient_ids)
        assert kwargs["remove_ingredient_ids"] == [ingredient_ids[-1]]
        assert kwargs["requested_run_mode"] == "SCENARIO"
        assert kwargs["authorized_expert_override"] is True
        assert kwargs["ingredient_overrides"] == {ingredient_ids[0]: {"cost_per_kg": 450}}
        return {
            "status": "DRAFT_READY",
            "ingredients": base_ingredients[:-1],
            "audit_log": [{"action": "REMOVE_INGREDIENT", "ingredient_id": ingredient_ids[-1]}],
            "warnings": ["MANUAL_EDITS_OR_EXPERT_OVERRIDES_FORCE_SCENARIO_MODE"],
        }

    def optimize(workbench, **kwargs):
        assert workbench["status"] == "DRAFT_READY"
        assert kwargs["max_cost_per_kg"] == 500
        return {
            "status": "OPTIMIZED_MANUAL_DRAFT",
            "inclusion_fraction": {ingredient_ids[0]: 1.0},
            "cost_per_kg": 400,
            "cost_currency": "IRR",
            "production_eligible": False,
        }

    monkeypatch.setattr(main_module, "resolve_request_requirements", resolve)
    monkeypatch.setattr(main_module, "_v163_runtime", lambda: (None, object, object, object, object, None, None))
    monkeypatch.setattr(main_module, "_v163_build_ingredients", lambda *_args: [SimpleNamespace(ingredient_id=ingredient_id) for ingredient_id in ingredient_ids])
    monkeypatch.setattr(main_module, "_v163_build_constraints", lambda *_args: ([object()], []))
    monkeypatch.setattr(adapter, "_validate_active_metadata", lambda _payload: None)
    monkeypatch.setattr(manual_workbench, "analyze_manual_formula", lambda *_args, **_kwargs: {"status": "NON_COMPLIANT"})
    monkeypatch.setattr(manual_workbench, "prepare_manual_workbench", prepare)
    monkeypatch.setattr(manual_workbench, "optimize_manual_workbench", optimize)
    monkeypatch.setattr(main_module, "_persist_response", persist)

    principal = SimpleNamespace(user_id="22222222-2222-4222-8222-222222222222",
                                tenant_id="11111111-1111-4111-8111-111111111111",
                                role="nutritionist")
    dependency = main_module.require_tenant_context
    previous = app.dependency_overrides.get(dependency)
    app.dependency_overrides[dependency] = lambda: principal
    try:
        with TestClient(app) as client:
            response = client.post("/v1/rations/manual-workbench/reoptimize", json=payload)
    finally:
        if previous is None:
            app.dependency_overrides.pop(dependency, None)
        else:
            app.dependency_overrides[dependency] = previous

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "OPTIMIZED_MANUAL_DRAFT"
    assert body["production_eligible"] is False
    assert body["base_formula_analysis"]["status"] == "NON_COMPLIANT"
    assert body["workbench_audit_log"][0]["action"] == "REMOVE_INGREDIENT"
    assert body["batch_cost"] == 2000000
    assert body["persistence"]["persisted"] is True
