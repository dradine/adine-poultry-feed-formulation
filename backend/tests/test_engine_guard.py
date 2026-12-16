import asyncio
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from adineh import engine_guard
from adineh.schemas import FormulationRequest, RationAnalysisRequest, Ingredient
from adineh.provenance import sha256_snapshot
from adineh.requirements import RequirementContext
from adineh.engine_guard import validate_formulation_coverage, validate_source_license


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
        digestibility_preference=None, requirements=[requirement],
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
        proxy_declaration=None, digestibility_preference=None, requirements=[requirement],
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


def test_formulation_blocks_breeder_added_supplement_specs_until_premix_engine_is_connected():
    specs = [
        {"nutrient_id": "VITAMIN_A_ADDED", "value": 13000, "unit": "IU/kg", "basis": "added_per_kg_feed"},
        {"nutrient_id": "ZINC_ADDED", "value": 120, "unit": "mg/kg", "basis": "added_per_kg_feed"},
    ]
    with pytest.raises(HTTPException) as exc:
        engine_guard.validate_added_supplement_coverage(specs)
    assert exc.value.status_code == 422
    assert exc.value.detail["code"] == "BLOCKED_ADDED_SUPPLEMENT_SPECS_NOT_INTEGRATED"
    assert exc.value.detail["nutrients"] == ["VITAMIN_A_ADDED", "ZINC_ADDED"]


def test_formulation_added_supplement_guard_accepts_profiles_without_added_specs():
    engine_guard.validate_added_supplement_coverage([])


def test_formulation_request_integrates_added_supplement_fail_closed_gate(monkeypatch):
    digest = "a" * 64

    class CopyableIngredient:
        def __init__(self, **values):
            self.__dict__.update(values)

        def model_copy(self, update=None):
            return CopyableIngredient(**{**self.__dict__, **(update or {})})

    ingredient = CopyableIngredient(
        ingredient_id="CORN",
        nutrients={
            "CP": SimpleNamespace(
                value=8.5, unit="%", basis="as_fed",
                digestibility_system="not_applicable", energy_system=None,
            )
        },
        min_inclusion=0.0, max_inclusion=1.0,
    )
    requirement = SimpleNamespace(
        nutrient_id="CP", unit="%", basis="as_fed",
        digestibility_system="not_applicable", energy_system=None,
        ratio_energy_nutrient_id=None, ratio_numerator_unit=None,
        ratio_denominator_unit=None, lower=8.0, upper=None,
        provenance=SimpleNamespace(
            evidence_class="breeder_recommendation", source_id="ROSS_NUTRITION_2022",
            source_version="2022", source_hash=digest, locator="Ross table",
        ),
    )
    request = FormulationRequest.model_construct(
        requirement_policy="breeder_recommendation",
        strain_profile_id="ROSS_308_AP",
        profile_version="2022",
        profile_provenance=SimpleNamespace(
            evidence_class="breeder_recommendation", source_id="ROSS_NUTRITION_2022",
            source_version="2022", source_hash=digest, locator="Ross official page",
        ),
        ingredients=[ingredient], requirements=[requirement],
        sex_basis="as_hatched", age_day=20, target_market_weight_g=2500,
        live_weight_g=None, market_class=None, early_developing=False,
        proxy_declaration=None, digestibility_preference=None,
        ingredient_use_policy_manifest=[], currency="USD",
    )

    profile = {
        "requirement_profile_id": "ROSS_AP_2022_STARTER",
        "profile_version_id": "profile-version-ross-ap-2022",
        "evidence_class": "breeder_recommendation",
        "strain_profile_id": "ROSS_308_AP",
        "strain_profile_versions": {
            "strain_profile_id": "ROSS_308_AP", "version_label": "2022",
            "approval_status": "approved",
        },
        "scope": {
            "strain_profile_ids": ["ROSS_308_AP"], "sex_basis": "as_hatched",
            "age_day_min": 1, "age_day_max": 45, "coverage_status": "complete",
        },
        "values": [{
            "nutrient_id": "CP", "lower_value": 8.0, "target_value": None,
            "upper_value": None, "age_day_min": 1, "age_day_max": 45,
            "bw_g_min": None, "bw_g_max": None, "unit": "%",
            "basis": "as_fed", "digestibility_system": "not_applicable",
            "energy_system": None, "source_locator": "Ross table",
        }],
        "source_id": "ROSS_NUTRITION_2022", "source_version": "2022",
        "source_hash": digest, "approval_status": "approved",
        "source_version_approval_status": "approved",
        "strain_profile_approval_status": "approved",
        "license_status": "unknown", "priority": 10,
    }

    async def approved_lots(**kwargs):
        return kwargs["supplied_ingredients"]

    async def profiles(**_kwargs):
        return [profile]

    async def supplement_specs(_profile_version_id):
        return [{
            "nutrient_id": "VITAMIN_A_ADDED", "value": 13000,
            "unit": "IU/kg", "basis": "added_per_kg_feed",
        }]

    monkeypatch.setattr(engine_guard, "fetch_approved_lot_inputs", approved_lots)
    monkeypatch.setattr(engine_guard, "fetch_ingredient_use_policies", lambda *_a, **_k: asyncio.sleep(0, result=[]))
    monkeypatch.setattr(
        engine_guard, "resolve_ingredient_use_policy_map",
        lambda *_a, **_k: {"CORN": {"min_inclusion": 0.0, "max_inclusion": 1.0}},
    )
    monkeypatch.setattr(engine_guard, "fetch_requirement_profiles", profiles)
    monkeypatch.setattr(engine_guard, "fetch_added_supplement_specs", supplement_specs)

    with pytest.raises(HTTPException) as exc:
        asyncio.run(engine_guard.resolve_request_requirements(request, "tenant-test"))
    assert exc.value.status_code == 422
    assert exc.value.detail["code"] == "BLOCKED_ADDED_SUPPLEMENT_SPECS_NOT_INTEGRATED"



def test_ingredient_use_policy_scope_rejects_mismatched_phase():
    context = RequirementContext(
        strain_profile_id="ROSS_308",
        sex_basis="as_hatched",
        age_day=14,
        phase_code="starter",
    )
    scope = {
        "species": "chicken",
        "production_class": "broiler",
        "strain_profile_ids": ["ROSS_308"],
        "sex_basis": ["as_hatched"],
        "age_day_min": 1,
        "age_day_max": 35,
        "phase_code": "grower",
    }
    assert engine_guard.ingredient_policy_scope_matches(scope, context) is False
    scope["phase_code"] = "STARTER"
    assert engine_guard.ingredient_policy_scope_matches(scope, context) is True


def test_resolver_rejects_approved_profile_from_unrequested_version_even_if_values_match(monkeypatch):
    digest = "a" * 64
    requirement = SimpleNamespace(
        nutrient_id="CP", unit="g/kg", basis="as_fed",
        digestibility_system="total", energy_system=None,
        ratio_energy_nutrient_id=None, ratio_numerator_unit=None,
        ratio_denominator_unit=None, lower=150.0, upper=None,
        provenance=SimpleNamespace(
            evidence_class="breeder_recommendation", source_id="ROSS_SOURCE",
            source_version="2026", source_hash=digest, locator="Ross CP table",
        ),
    )
    ingredient = SimpleNamespace(nutrients={
        "CP": SimpleNamespace(
            value=200.0, unit="g/kg", basis="as_fed",
            digestibility_system="total", energy_system=None,
        )
    })
    request = SimpleNamespace(
        requirement_policy="breeder_recommendation",
        currency="IRR",
        ingredients=[ingredient],
        strain_profile_id="ROSS_308",
        profile_version="2026-v1",
        profile_provenance=SimpleNamespace(
            source_id="ROSS_SOURCE", source_version="2026", source_hash=digest,
            evidence_class="breeder_recommendation", license_status="unknown",
            locator="Ross CP table",
        ),
        phase_code="starter",
        sex_basis="as_hatched",
        age_day=14,
        target_market_weight_g=None,
        live_weight_g=None,
        market_class=None,
        early_developing=False,
        proxy_declaration=None,
        digestibility_preference=None,
        requirements=[requirement],
    )

    def profile(profile_id, version_label, priority):
        return {
            "requirement_profile_id": profile_id,
            "profile_version_id": f"pv-{version_label}",
            "evidence_class": "breeder_recommendation",
            "strain_profile_id": "ROSS_308",
            "scope": {
                "strain_profile_ids": ["ROSS_308"],
                "sex_basis": "as_hatched",
                "age_day_min": 1,
                "age_day_max": 35,
                "phase_code": "starter",
                "coverage_status": "complete",
            },
            "strain_profile_versions": {
                "strain_profile_id": "ROSS_308",
                "version_label": version_label,
                "approval_status": "approved",
            },
            "values": [{
                "nutrient_id": "CP", "lower_value": 150.0,
                "target_value": None, "upper_value": None,
                "age_day_min": 1, "age_day_max": 35,
                "bw_g_min": None, "bw_g_max": None,
                "phase_code": "starter",
                "unit": "g/kg", "basis": "as_fed",
                "digestibility_system": "total", "energy_system": None,
                "source_locator": "Ross CP table",
            }],
            "source_id": "ROSS_SOURCE",
            "source_version": "2026",
            "source_hash": digest,
            "approval_status": "approved",
            "source_version_approval_status": "approved",
            "strain_profile_approval_status": "approved",
            "license_status": "unknown",
            "priority": priority,
            "policy_label": profile_id,
        }

    requested_profile = profile("requested-profile", "2026-v1", 10)
    higher_priority_other_version = profile("other-version-profile", "2025-v1", 1)

    async def approved_lots(**kwargs):
        return kwargs["supplied_ingredients"]

    async def profiles(**_kwargs):
        return [higher_priority_other_version, requested_profile]

    monkeypatch.setattr(engine_guard, "fetch_approved_lot_inputs", approved_lots)
    monkeypatch.setattr(engine_guard, "fetch_requirement_profiles", profiles)

    with pytest.raises(HTTPException) as exc:
        asyncio.run(engine_guard.resolve_request_requirements(request, "tenant-test"))

    assert exc.value.status_code == 422
    assert exc.value.detail["code"] == "PROFILE_VERSION_SELECTION_MISMATCH"
    assert exc.value.detail["profile_ids"] == ["other-version-profile"]


def test_manual_analysis_uses_server_approved_inclusion_bounds(monkeypatch):
    scope = {
        "species": "chicken", "production_class": "broiler",
        "strain_profile_ids": ["ROSS_308"], "sex_basis": ["as_hatched"],
        "phase_code": "STARTER", "age_day_min": 1, "age_day_max": 45,
    }
    policy = {
        "policy_id": "policy-corn", "ingredient_id": "CORN",
        "policy_version": "1", "source_version_id": "policy-source-v1",
        "source_id": "FEED_GUIDE", "source_version": "2026",
        "source_hash": "a" * 64, "evidence_locator": "table-1",
        "scope": scope, "scope_fingerprint": sha256_snapshot(scope),
        "approval_status": "approved", "source_version_approval_status": "approved",
        "license_status": "unknown", "min_inclusion": 0.12, "max_inclusion": 0.55,
    }
    ingredient = Ingredient.model_construct(
        ingredient_id="CORN", min_inclusion=0.0, max_inclusion=1.0,
    )
    request = RationAnalysisRequest.model_construct(
        strain_profile_id="ROSS_308", profile_version="2026",
        profile_provenance=SimpleNamespace(
            source_id="FEED_GUIDE", source_version="2026", source_hash="a" * 64,
            evidence_class="breeder_recommendation", locator="table-1",
        ),
        phase_code="STARTER", age_day=20, sex_basis="as_hatched",
        target_weight_g=None, live_weight_g=None, target_market_weight_g=2500,
        market_class=None, early_developing=False, digestibility_preference="SID",
        requirement_policy="auto", inclusions={"CORN": 1.0},
        ingredients=[ingredient], requirements=[], proxy_declaration=None,
    )

    async def approved_lots(**kwargs):
        return kwargs["supplied_ingredients"]

    async def approved_policies(*_args, **_kwargs):
        return [policy]

    async def stop_after_policy_resolution(**_kwargs):
        raise RuntimeError("stop-after-policy-resolution")

    monkeypatch.setattr(engine_guard, "fetch_approved_lot_inputs", approved_lots)
    monkeypatch.setattr(engine_guard, "fetch_ingredient_use_policies", approved_policies)
    monkeypatch.setattr(engine_guard, "fetch_requirement_profiles", stop_after_policy_resolution)

    with pytest.raises(RuntimeError, match="stop-after-policy-resolution"):
        asyncio.run(engine_guard.resolve_request_requirements(request, "tenant-test"))

    assert request.ingredients[0].min_inclusion == 0.12
    assert request.ingredients[0].max_inclusion == 0.55
