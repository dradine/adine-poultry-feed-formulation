import asyncio
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from adineh import engine_guard
from adineh.engine_guard import validate_formulation_coverage, validate_source_license


def decision(*, license_status="commercial_permitted", coverage_status="complete", nutrient_id="CP", source_id="ROSS"):
    return SimpleNamespace(
        license_status=license_status,
        coverage_status=coverage_status,
        nutrient_id=nutrient_id,
        source_id=source_id,
    )


@pytest.mark.parametrize("license_status", ["commercial_permitted", "public_domain"])
def test_source_license_gate_accepts_only_cleared_commercial_sources(license_status):
    validate_source_license([decision(license_status=license_status)])


@pytest.mark.parametrize("license_status", ["unknown", "research_only", "non_commercial"])
def test_source_license_gate_blocks_unverified_or_noncommercial_sources(license_status):
    with pytest.raises(HTTPException) as exc:
        validate_source_license([decision(license_status=license_status)])
    assert exc.value.status_code == 422
    assert exc.value.detail["code"] == "SOURCE_LICENSE_NOT_CLEARED"
    assert exc.value.detail["license_statuses"] == [license_status]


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
