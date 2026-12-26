import asyncio
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from adineh import engine_guard
from adineh.engine_guard import validate_formulation_coverage, validate_source_license
from adineh.schemas import FormulationRequest, RationAnalysisRequest, RationAnalysisIngredient, NutrientRequirement, SourceProvenance


def decision(*, license_status="commercial_permitted", coverage_status="complete", nutrient_id="CP", source_id="ROSS"):
    return SimpleNamespace(
        license_status=license_status,
        coverage_status=coverage_status,
        nutrient_id=nutrient_id,
        source_id=source_id,
    )


@pytest.mark.parametrize("license_status", ["commercial_permitted", "public_domain", "unknown", "research_only", "non_commercial"])
def test_license_metadata_is_not_a_formulation_gate(license_status):
    validate_source_license([decision(license_status=license_status)])


def test_formulation_gate_blocks_partial_source_profiles():
    with pytest.raises(HTTPException) as exc:
        validate_formulation_coverage([
            decision(coverage_status="complete", nutrient_id="CP"),
            decision(coverage_status="partial", nutrient_id="VITAMIN_A"),
        ])
    assert exc.value.status_code == 422
    assert exc.value.detail["code"] == "BLOCKED_INCOMPLETE_PROFILE"
    assert exc.value.detail["nutrients"] == ["VITAMIN_A"]


def test_formulation_gate_accepts_complete_source_profiles():
    validate_formulation_coverage([
        decision(coverage_status="complete", nutrient_id="CP"),
        decision(coverage_status="complete", nutrient_id="SID_LYS"),
    ])


def test_explicit_nasem_minimum_policy_resolves_scoped_nasem_profile(monkeypatch):
    digest = "a" * 64
    requirement = SimpleNamespace(
        nutrient_id="SID_LYSINE", unit="%", basis="as_fed",
        digestibility_system="SID", energy_system=None,
        ratio_energy_nutrient_id=None, ratio_numerator_unit=None,
        ratio_denominator_unit=None, lower=1.09, upper=None,
        provenance=SimpleNamespace(
            evidence_class="NASEM_minimum", source_id="NASEM14_3",
            source_version="2026", source_hash=digest,
            locator="Table 14-3, SID lysine",
        ),
    )
    ingredient = SimpleNamespace(nutrients={
        "SID_LYSINE": SimpleNamespace(
            value=1.2, unit="%", basis="as_fed",
            digestibility_system="SID", energy_system=None,
        )
    })
    request = SimpleNamespace(
        requirement_policy="NASEM_minimum", ingredients=[ingredient],
        strain_profile_id="COBB500", profile_version="2026-Table14-3-male-pooled",
        profile_provenance=SimpleNamespace(source_id="NASEM14_3", source_version="2026", source_hash=digest, license_status="commercial_permitted", evidence_class="NASEM_minimum", locator="Table 14-3"), sex_basis="male", age_day=28,
        target_market_weight_g=None, live_weight_g=1800, market_class=None,
        early_developing=False, proxy_declaration=None,
        digestibility_preference="SID", requirements=[requirement],
    )
    nasem_profile = {
        "requirement_profile_id": "NASEM_14_3_MALE",
        "evidence_class": "NASEM_minimum",
        "strain_profile_id": "ROSS_308",
        "strain_profile_versions": {"strain_profile_id": "ROSS_308", "version_label": "2026-Table14-3-male-pooled", "approval_status": "approved"},
        "scope": {
            "strain_profile_ids": ["ROSS_308", "COBB500"],
            "sex_basis": ["male"], "requires_live_weight": True,
            "bw_g_min": 108, "bw_g_max": 4300, "coverage_status": "complete",
        },
        "values": [{
            "nutrient_id": "SID_LYSINE", "lower_value": 1.09,
            "target_value": None, "upper_value": None,
            "age_day_min": None, "age_day_max": None,
            "bw_g_min": 1601, "bw_g_max": 2800,
            "unit": "%", "basis": "as_fed",
            "digestibility_system": "SID", "energy_system": None,
            "source_locator": "Table 14-3, SID lysine",
        }],
        "source_id": "NASEM14_3", "source_version": "2026",
        "source_hash": digest, "approval_status": "approved",
        "source_version_approval_status": "approved",
        "strain_profile_approval_status": "approved",
        "license_status": "commercial_permitted",
        "priority": 20, "policy_label": "NASEM Table 14-3",
    }

    async def approved_lots(**kwargs):
        return kwargs["supplied_ingredients"]

    async def approved_profiles(**_kwargs):
        return [nasem_profile]

    monkeypatch.setattr(engine_guard, "fetch_approved_lot_inputs", approved_lots)
    monkeypatch.setattr(engine_guard, "fetch_requirement_profiles", approved_profiles)

    result = asyncio.run(engine_guard.resolve_request_requirements(request, "tenant-test"))

    assert result["status"].startswith("READY")
    assert result["selection_policy"] == "NASEM_minimum"
    assert result["decisions"][0]["source_id"] == "NASEM14_3"
    assert result["decisions"][0]["value"] == 1.09

    request.profile_provenance = SimpleNamespace(
        source_id="NASEM14_3", source_version="2026", source_hash="b" * 64,
        license_status="commercial_permitted", evidence_class="NASEM_minimum",
        locator="Table 14-3",
    )
    with pytest.raises(HTTPException) as exc:
        asyncio.run(engine_guard.resolve_request_requirements(request, "tenant-test"))
    assert exc.value.status_code == 422
    assert exc.value.detail["code"] == "PROFILE_PROVENANCE_MISMATCH"

    request.profile_provenance = SimpleNamespace(
        source_id="NASEM14_3", source_version="2026", source_hash=digest,
        license_status="commercial_permitted", evidence_class="NASEM_minimum",
        locator="Table 14-3",
    )
    request.strain_profile_id = "ARBOR_ACRES_PLUS"
    with pytest.raises(HTTPException) as out_of_scope:
        asyncio.run(engine_guard.resolve_request_requirements(request, "tenant-test"))
    assert out_of_scope.value.status_code == 422
    assert out_of_scope.value.detail["code"] == "STRAIN_PROFILE_NOT_OPERATIONALLY_CONNECTED"


def test_auto_policy_does_not_bypass_pending_breeder_profile_with_nasem(monkeypatch):
    digest = "a" * 64
    requirement = SimpleNamespace(
        nutrient_id="SID_LYSINE", unit="%", basis="as_fed",
        digestibility_system="SID", energy_system=None,
        ratio_energy_nutrient_id=None, ratio_numerator_unit=None,
        ratio_denominator_unit=None, lower=1.09, upper=None,
        provenance=SimpleNamespace(
            evidence_class="NASEM_minimum", source_id="NASEM14_3",
            source_version="2026", source_hash=digest, locator="Table 14-3",
        ),
    )
    ingredient = SimpleNamespace(nutrients={
        "SID_LYSINE": SimpleNamespace(
            value=1.2, unit="%", basis="as_fed",
            digestibility_system="SID", energy_system=None,
        )
    })
    request = SimpleNamespace(
        requirement_policy="auto", ingredients=[ingredient],
        strain_profile_id="COBB500", profile_version="2026-Table14-3-male-pooled",
        profile_provenance=SimpleNamespace(
            source_id="NASEM14_3", source_version="2026", source_hash=digest,
            license_status="commercial_permitted", evidence_class="NASEM_minimum",
            locator="Table 14-3",
        ),
        sex_basis="male", age_day=28, target_market_weight_g=None,
        live_weight_g=1800, market_class=None, early_developing=False,
        proxy_declaration=None, digestibility_preference="digestible", requirements=[requirement],
    )
    nasem_profile = {
        "requirement_profile_id": "NASEM_14_3_MALE",
        "evidence_class": "NASEM_minimum", "strain_profile_id": "ROSS_308",
        "scope": {
            "strain_profile_ids": ["ROSS_308", "COBB500"], "sex_basis": ["male"],
            "requires_live_weight": True, "bw_g_min": 108, "bw_g_max": 4300,
            "coverage_status": "complete",
        },
        "strain_profile_versions": {"strain_profile_id": "ROSS_308", "version_label": "2026-Table14-3-male-pooled", "approval_status": "approved"},
        "values": [{
            "nutrient_id": "SID_LYSINE", "lower_value": 1.09, "target_value": None,
            "upper_value": None, "age_day_min": None, "age_day_max": None,
            "bw_g_min": 1601, "bw_g_max": 2800, "unit": "%", "basis": "as_fed",
            "digestibility_system": "SID", "energy_system": None,
            "source_locator": "Table 14-3, SID lysine",
        }],
        "source_id": "NASEM14_3", "source_version": "2026", "source_hash": digest,
        "approval_status": "approved", "source_version_approval_status": "approved",
        "strain_profile_approval_status": "approved", "license_status": "commercial_permitted",
        "priority": 20, "policy_label": "NASEM Table 14-3",
    }
    draft_breeder_profile = {
        "requirement_profile_id": "COBB500_DRAFT_PROFILE",
        "evidence_class": "breeder_recommendation", "strain_profile_id": "COBB500",
        "scope": {
            "strain_profile_ids": ["COBB500"], "sex_basis": "male",
            "age_day_min": 1, "age_day_max": 56, "coverage_status": "complete",
        },
        "strain_profile_versions": {"strain_profile_id": "COBB500", "version_label": "2022-01", "approval_status": "draft"},
        "values": [{
            "nutrient_id": "SID_LYSINE", "lower_value": 1.12, "target_value": None,
            "upper_value": None, "age_day_min": 1, "age_day_max": 56,
            "bw_g_min": None, "bw_g_max": None, "unit": "%", "basis": "as_fed",
            "digestibility_system": "SID", "energy_system": None,
            "source_locator": "Cobb guide, nutrient table",
        }],
        "source_id": "COBB500_GUIDE", "source_version": "2022", "source_hash": "b" * 64,
        "approval_status": "draft", "source_version_approval_status": "approved",
        "strain_profile_approval_status": "draft", "license_status": "commercial_permitted",
        "priority": 10, "policy_label": "Cobb500 breeder recommendation",
    }

    async def approved_lots(**kwargs):
        return kwargs["supplied_ingredients"]

    async def profiles(**_kwargs):
        return [draft_breeder_profile, nasem_profile]

    monkeypatch.setattr(engine_guard, "fetch_approved_lot_inputs", approved_lots)
    monkeypatch.setattr(engine_guard, "fetch_requirement_profiles", profiles)

    with pytest.raises(HTTPException) as exc:
        asyncio.run(engine_guard.resolve_request_requirements(request, "tenant-test"))

    assert exc.value.status_code == 422
    assert isinstance(exc.value.detail, dict), repr(exc.value.detail)
    assert exc.value.detail["code"] == "SOURCE_PROFILE_NOT_APPROVED"
    assert exc.value.detail["source_ids"] == ["COBB500_GUIDE"]


def test_all_registered_exact_broiler_profiles_are_connected_without_weakening_coverage_gate():
    assert engine_guard.OPERATIONAL_STRAIN_PROFILE_IDS == {
        "ARBOR_ACRES_BROILER_2022",
        "ARBOR_ACRES_PLUS",
        "ARBOR_ACRES_PLUS_S",
        "ARIAN",
        "COBB_700",
        "COBB_800",
        "COBB500",
        "HUBBARD_EFFICIENCY_PLUS",
        "ROSS_308",
        "ROSS_308_AP",
        "ROSS_708",
        "ROSS_BROILER_2022",
    }


def test_arian_resolver_requires_explicit_proxy_acknowledgement_before_source_resolution():
    request = SimpleNamespace(requirement_policy="auto", strain_profile_id="ARIAN", proxy_declaration=None)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(engine_guard.resolve_request_requirements(request, "tenant-test"))
    assert exc.value.status_code == 422
    assert "explicit acknowledgement" in str(exc.value.detail).lower()


@pytest.mark.parametrize("strain", [
    "INDIAN_RIVER",
    "ARIAN_BROILER",
    "COBB700",
    "COBB_MVx500",
    "HUBBARD_EDGE",
    "HUBBARD_REDBRO",
    "HUBBARD_MINI",
    "UNREGISTERED_FUTURE_STRAIN",
])
def test_strains_without_exact_approved_source_mapping_remain_blocked(strain):
    request = SimpleNamespace(requirement_policy="auto", strain_profile_id=strain)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(engine_guard.resolve_request_requirements(request, "tenant-test"))
    assert exc.value.status_code == 422
    assert exc.value.detail["code"] == "STRAIN_PROFILE_NOT_OPERATIONALLY_CONNECTED"
    assert exc.value.detail["strain_profile_id"] == strain


@pytest.mark.parametrize("strain,preference,expected_code", [
    ("COBB500", None, "BLOCKED_DIGESTIBILITY_SYSTEM_MISMATCH"),
    ("COBB500", "SID", "BLOCKED_DIGESTIBILITY_SYSTEM_MISMATCH"),
    ("COBB500", "total", "BLOCKED_DIGESTIBILITY_SYSTEM_MISMATCH"),
    ("HUBBARD_EFFICIENCY_PLUS", None, "BLOCKED_DIGESTIBILITY_SYSTEM_SELECTION_REQUIRED"),
    ("HUBBARD_EFFICIENCY_PLUS", "SID", "BLOCKED_DIGESTIBILITY_SYSTEM_SELECTION_REQUIRED"),
])
def test_operational_profiles_reject_ambiguous_or_incompatible_digestibility_system(
    strain, preference, expected_code
):
    request = SimpleNamespace(
        requirement_policy="auto",
        strain_profile_id=strain,
        digestibility_preference=preference,
    )
    with pytest.raises(HTTPException) as exc:
        asyncio.run(engine_guard.resolve_request_requirements(request, "tenant-test"))
    assert exc.value.status_code == 422
    assert exc.value.detail["code"] == expected_code


def test_existing_ration_analysis_resolves_profile_without_solver_lot_price_gate(monkeypatch):
    digest = "c" * 64
    profile_source = SourceProvenance(
        source_id="ROSS_GUIDE_2026",
        source_version="2026",
        source_hash=digest,
        locator="Ross guide / starter / CP",
        evidence_class="breeder_recommendation",
    )
    request = RationAnalysisRequest(
        strain_profile_id="ROSS_308",
        profile_version="ROSS-2026-v1",
        profile_provenance=profile_source,
        phase_code="STARTER",
        age_day=14,
        sex_basis="as_hatched",
        requirement_policy="breeder_recommendation",
        inclusions={"CORN": 1.0},
        ingredients=[
            RationAnalysisIngredient(
                ingredient_id="CORN",
                lot_id="lot-corn",
                canonical_name="Corn",
            )
        ],
        requirements=[
            NutrientRequirement(
                nutrient_id="CP",
                unit="g/kg",
                basis="as_fed",
                digestibility_system="total",
                lower=150,
                upper=300,
                provenance=profile_source,
            )
        ],
    )
    profile = {
        "requirement_profile_id": "ROSS_308_STARTER_2026",
        "evidence_class": "breeder_recommendation",
        "strain_profile_id": "ROSS_308",
        "strain_profile_versions": {
            "strain_profile_id": "ROSS_308",
            "version_label": "ROSS-2026-v1",
            "approval_status": "approved",
        },
        "scope": {
            "bird_class": "broiler",
            "sex_basis": "as_hatched",
            "age_day_min": 0,
            "age_day_max": 21,
            "coverage_status": "complete",
        },
        "values": [{
            "nutrient_id": "CP",
            "lower_value": 150,
            "target_value": None,
            "upper_value": 300,
            "age_day_min": 0,
            "age_day_max": 21,
            "bw_g_min": None,
            "bw_g_max": None,
            "unit": "g/kg",
            "basis": "as_fed",
            "digestibility_system": "total",
            "energy_system": None,
            "source_locator": "Ross guide / starter / CP",
        }],
        "source_id": "ROSS_GUIDE_2026",
        "source_version": "2026",
        "source_hash": digest,
        "approval_status": "approved",
        "source_version_approval_status": "approved",
        "strain_profile_approval_status": "approved",
        "license_status": "unknown",
        "priority": 10,
        "policy_label": "Ross 308 starter",
    }

    async def forbidden_lot_solver_gate(**_kwargs):
        raise AssertionError("analysis must not call the solver-only mandatory-price lot resolver")

    async def approved_profiles(**_kwargs):
        return [profile]

    monkeypatch.setattr(engine_guard, "fetch_approved_lot_inputs", forbidden_lot_solver_gate)
    monkeypatch.setattr(engine_guard, "fetch_requirement_profiles", approved_profiles)

    result = asyncio.run(engine_guard.resolve_request_requirements(request, "tenant-test"))

    assert result["status"] == "READY_BREEDER_PROFILE"
    assert result["decisions"][0]["nutrient_id"] == "CP"
    assert result["decisions"][0]["source_id"] == "ROSS_GUIDE_2026"
    assert result["warnings"] == []


def test_server_requirement_contract_rejects_duplicate_nutrients():
    with pytest.raises(HTTPException) as exc:
        engine_guard.validate_server_requirement_contract(
            {"CP", "SID_LYSINE"},
            ["CP", "SID_LYSINE", "CP"],
        )
    assert exc.value.status_code == 422
    assert exc.value.detail["code"] == "BLOCKED_DUPLICATE_REQUIREMENT_IDS"
    assert exc.value.detail["duplicate_nutrients"] == ["CP"]


def test_server_requirement_contract_rejects_missing_nutrients():
    with pytest.raises(HTTPException) as exc:
        engine_guard.validate_server_requirement_contract(
            {"CP", "SID_LYSINE"},
            ["CP"],
        )
    assert exc.value.detail["code"] == "BLOCKED_INCOMPLETE_REQUIREMENT_SET"
    assert exc.value.detail["missing_nutrients"] == ["SID_LYSINE"]


def test_server_requirement_contract_rejects_client_only_nutrients():
    with pytest.raises(HTTPException) as exc:
        engine_guard.validate_server_requirement_contract(
            {"CP", "SID_LYSINE"},
            ["CP", "SID_LYSINE", "UNSUPPORTED"],
        )
    assert exc.value.detail["code"] == "BLOCKED_INCOMPLETE_REQUIREMENT_SET"
    assert exc.value.detail["unsupported_nutrients"] == ["UNSUPPORTED"]


def test_server_requirement_contract_rejects_empty_server_contract():
    with pytest.raises(HTTPException) as exc:
        engine_guard.validate_server_requirement_contract(set(), ["CP"])
    assert exc.value.detail["code"] == "BLOCKED_INCOMPLETE_REQUIREMENT_SET"


def test_server_requirement_contract_accepts_exact_unique_set():
    engine_guard.validate_server_requirement_contract(
        {"CP", "SID_LYSINE"},
        ["SID_LYSINE", "CP"],
    )


def test_incomplete_server_requirement_contract_blocks_before_lot_or_policy_lookup(monkeypatch):
    digest = "a" * 64
    profile = {
        "requirement_profile_id": "COBB500_TEST",
        "evidence_class": "breeder_recommendation",
        "strain_profile_id": "COBB500",
        "scope": {
            "bird_class": "broiler",
            "sex_basis": "male",
            "age_day_min": 1,
            "age_day_max": 56,
            "coverage_status": "complete",
        },
        "strain_profile_versions": {
            "strain_profile_id": "COBB500",
            "version_label": "2022-01",
            "approval_status": "approved",
        },
        "values": [
            {
                "nutrient_id": "CP", "lower_value": 20.0, "target_value": None,
                "upper_value": None, "age_day_min": 1, "age_day_max": 56,
                "bw_g_min": None, "bw_g_max": None, "unit": "%", "basis": "as_fed",
                "digestibility_system": "not_applicable", "energy_system": None,
                "source_locator": "Table 1, CP",
            },
            {
                "nutrient_id": "SID_LYSINE", "lower_value": 1.1, "target_value": None,
                "upper_value": None, "age_day_min": 1, "age_day_max": 56,
                "bw_g_min": None, "bw_g_max": None, "unit": "%", "basis": "as_fed",
                "digestibility_system": "digestible", "energy_system": None,
                "source_locator": "Table 1, lysine",
            },
        ],
        "source_id": "COBB500_GUIDE",
        "source_version": "2022",
        "source_hash": digest,
        "approval_status": "approved",
        "source_version_approval_status": "approved",
        "strain_profile_approval_status": "approved",
        "license_status": "commercial_permitted",
        "priority": 10,
        "policy_label": "Cobb500 test",
    }

    async def approved_profiles(**_kwargs):
        return [profile]

    async def forbidden_lot_lookup(**_kwargs):
        raise AssertionError("incomplete requirement contract must block before lot lookup")

    async def forbidden_policy_lookup(*_args, **_kwargs):
        raise AssertionError("incomplete requirement contract must block before ingredient-policy lookup")

    monkeypatch.setattr(engine_guard, "fetch_requirement_profiles", approved_profiles)
    monkeypatch.setattr(engine_guard, "fetch_approved_lot_inputs", forbidden_lot_lookup)
    monkeypatch.setattr(engine_guard, "fetch_ingredient_use_policies", forbidden_policy_lookup)

    request = FormulationRequest.model_construct(
        requirement_policy="breeder_recommendation",
        ingredients=[SimpleNamespace(ingredient_id="CORN")],
        strain_profile_id="COBB500",
        profile_version="2022-01",
        profile_provenance=SimpleNamespace(
            source_id="COBB500_GUIDE",
            source_version="2022",
            source_hash=digest,
            evidence_class="breeder_recommendation",
        ),
        sex_basis="male",
        age_day=7,
        target_market_weight_g=None,
        live_weight_g=None,
        market_class=None,
        early_developing=False,
        proxy_declaration=None,
        digestibility_preference="digestible",
        requirements=[SimpleNamespace(nutrient_id="CP")],
        currency="IRR",
        ingredient_use_policy_manifest=[],
    )

    with pytest.raises(HTTPException) as exc:
        asyncio.run(engine_guard.resolve_request_requirements(request, "tenant-test"))

    assert exc.value.status_code == 422
    assert exc.value.detail["code"] == "BLOCKED_INCOMPLETE_REQUIREMENT_SET"
    assert exc.value.detail["missing_nutrients"] == ["SID_LYSINE"]

    request.requirements = [
        SimpleNamespace(nutrient_id="CP"),
        SimpleNamespace(nutrient_id="SID_LYSINE"),
        SimpleNamespace(nutrient_id="CP"),
    ]
    with pytest.raises(HTTPException) as duplicate:
        asyncio.run(engine_guard.resolve_request_requirements(request, "tenant-test"))
    assert duplicate.value.detail["code"] == "BLOCKED_DUPLICATE_REQUIREMENT_IDS"
    assert duplicate.value.detail["duplicate_nutrients"] == ["CP"]
