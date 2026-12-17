from __future__ import annotations

import asyncio
from uuid import uuid4

import pytest

from adineh import main
from adineh.requirements import RequirementDecision, RequirementResolution
from adineh.schemas import RequirementResolutionRequest
from adineh.security import TenantPrincipal


def decision(*, approved: bool, license_status: str) -> RequirementDecision:
    status = "approved" if approved else "draft"
    return RequirementDecision(
        nutrient_id="CP",
        value=200.0,
        unit="g/kg",
        basis="as_fed",
        digestibility_system="not_applicable",
        energy_system=None,
        evidence_class="breeder_recommendation",
        source_id="ROSS-MANUAL",
        source_version="2026",
        source_hash="a" * 64,
        source_locator="Table 4",
        profile_id="profile-ross",
        explanation="Scoped breeder recommendation",
        lower_value=180.0,
        target_value=190.0,
        upper_value=200.0,
        constraint_role="total_nutrient",
        ratio_energy_nutrient_id=None,
        ratio_numerator_unit=None,
        ratio_denominator_unit=None,
        coverage_status="complete",
        approval_status=status,
        source_version_approval_status=status,
        strain_profile_approval_status=status,
        license_status=license_status,
    )


def principal() -> TenantPrincipal:
    return TenantPrincipal(
        user_id=str(uuid4()),
        tenant_id=str(uuid4()),
        role="nutritionist",
        auth_mode="supabase_jwt",
    )


def payload() -> RequirementResolutionRequest:
    return RequirementResolutionRequest(
        strain_profile_id="COBB500",
        sex_basis="as_hatched",
        age_day=14,
        required_nutrients=["CP"],
    )


def stub_resolution(monkeypatch, item: RequirementDecision) -> None:
    async def fake_fetch_requirement_profiles(*, include_draft: bool):
        assert include_draft is True
        return []

    async def fake_preview_ingredient_use_policies(_context):
        return []

    monkeypatch.setattr(main, "preview_ingredient_use_policies", fake_preview_ingredient_use_policies)
    monkeypatch.setattr(main, "fetch_requirement_profiles", fake_fetch_requirement_profiles)
    monkeypatch.setattr(
        main,
        "resolve_requirements",
        lambda **_kwargs: RequirementResolution(
            status="READY_BREEDER_PROFILE",
            decisions=(item,),
            missing_nutrients=(),
            warnings=(),
            profile_id="profile-ross",
        ),
    )


@pytest.mark.parametrize(
    ("approved", "license_status"),
    [(False, "unknown"), (False, "research_only"), (False, "non_commercial")],
)
def test_draft_numeric_source_values_are_redacted_but_license_metadata_is_not_a_gate(monkeypatch, approved, license_status):
    stub_resolution(monkeypatch, decision(approved=approved, license_status=license_status))
    result = asyncio.run(main.resolve_requirement_set(payload(), principal()))

    assert result["source_gates_passed"] is False
    assert result["decisions"][0]["value_redacted"] is True
    assert result["decisions"][0]["value"] is None
    assert result["decisions"][0]["lower_value"] is None
    assert result["decisions"][0]["target_value"] is None
    assert result["decisions"][0]["upper_value"] is None


@pytest.mark.parametrize("license_status", ["commercial_permitted", "public_domain", "unknown", "research_only", "non_commercial"])
def test_approved_numeric_source_values_remain_available_regardless_of_license_metadata(monkeypatch, license_status):
    stub_resolution(monkeypatch, decision(approved=True, license_status=license_status))
    result = asyncio.run(main.resolve_requirement_set(payload(), principal()))

    assert result["source_gates_passed"] is True
    assert result["decisions"][0]["value_redacted"] is False
    assert result["decisions"][0]["value"] == 200.0
    assert result["decisions"][0]["lower_value"] == 180.0

def test_draft_numeric_values_are_visible_only_when_explicit_research_preview_is_requested(monkeypatch):
    stub_resolution(monkeypatch, decision(approved=False, license_status="unknown"))
    request = payload().model_copy(update={"include_research_preview_values": True})
    result = asyncio.run(main.resolve_requirement_set(request, principal()))

    assert result["source_gates_passed"] is False
    assert result["production_eligible"] is False
    assert result["research_preview_values_included"] is True
    assert result["decisions"][0]["value_redacted"] is False
    assert result["decisions"][0]["value"] == 200.0
    assert result["decisions"][0]["lower_value"] == 180.0
    assert result["decisions"][0]["target_value"] == 190.0
    assert result["decisions"][0]["upper_value"] == 200.0
    assert any("پیش‌نمایش پژوهشی" in warning for warning in result["warnings"])
