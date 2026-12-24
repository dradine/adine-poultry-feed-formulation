from __future__ import annotations

import asyncio
from uuid import uuid4

import pytest

from adineh import main
from adineh.requirements import RequirementDecision, RequirementResolution
from adineh.schemas import RequirementResolutionRequest
from adineh.security import TenantPrincipal


def decision(*, approved: bool, license_status: str, coverage_status: str = "complete") -> RequirementDecision:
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
        coverage_status=coverage_status,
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


def test_approved_partial_profile_allows_exact_analysis_but_not_production(monkeypatch):
    stub_resolution(
        monkeypatch,
        decision(approved=True, license_status="unknown", coverage_status="partial"),
    )
    request = payload().model_copy(update={"include_research_preview_values": True})

    result = asyncio.run(main.resolve_requirement_set(request, principal()))

    assert result["analysis_source_gates_passed"] is True
    assert result["analysis_coverage_status"] == "partial"
    assert result["source_gates_passed"] is False
    assert result["production_eligible"] is False
    assert result["decisions"][0]["value"] == 200.0


def test_approved_partial_resolution_with_missing_nutrients_allows_only_partial_exact_analysis(monkeypatch):
    item = decision(approved=True, license_status="unknown", coverage_status="partial")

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
            status="BLOCKED_MISSING_REQUIREMENTS",
            decisions=(item,),
            missing_nutrients=("LEUCINE",),
            warnings=("One requested nutrient is not covered by the approved source.",),
            profile_id="profile-ross",
        ),
    )
    request = payload().model_copy(update={"include_research_preview_values": True})

    result = asyncio.run(main.resolve_requirement_set(request, principal()))

    assert result["status"] == "PARTIAL_PROFILE_ANALYSIS_ONLY"
    assert result["analysis_source_gates_passed"] is True
    assert result["analysis_coverage_status"] == "partial"
    assert result["missing_nutrients"] == ["LEUCINE"]
    assert result["source_gates_passed"] is False
    assert result["production_eligible"] is False
    assert result["decisions"][0]["value"] == 200.0


def test_ambiguous_partial_resolution_still_blocks_exact_analysis(monkeypatch):
    item = decision(approved=True, license_status="unknown", coverage_status="partial")

    async def fake_fetch_requirement_profiles(*, include_draft: bool):
        return []

    async def fake_preview_ingredient_use_policies(_context):
        return []

    monkeypatch.setattr(main, "preview_ingredient_use_policies", fake_preview_ingredient_use_policies)
    monkeypatch.setattr(main, "fetch_requirement_profiles", fake_fetch_requirement_profiles)
    monkeypatch.setattr(
        main,
        "resolve_requirements",
        lambda **_kwargs: RequirementResolution(
            status="BLOCKED_AMBIGUOUS_SOURCE",
            decisions=(item,),
            missing_nutrients=(),
            warnings=("Ambiguous source match.",),
            profile_id="profile-ross",
            ambiguous_nutrients=("LYSINE",),
        ),
    )
    request = payload().model_copy(update={"include_research_preview_values": True})

    result = asyncio.run(main.resolve_requirement_set(request, principal()))

    assert result["analysis_source_gates_passed"] is False
    assert result["source_gates_passed"] is False
    assert result["production_eligible"] is False
    assert result["ambiguous_nutrients"] == ["LYSINE"]


def test_unapproved_partial_profile_still_blocks_exact_analysis(monkeypatch):
    stub_resolution(
        monkeypatch,
        decision(approved=False, license_status="unknown", coverage_status="partial"),
    )
    request = payload().model_copy(update={"include_research_preview_values": True})

    result = asyncio.run(main.resolve_requirement_set(request, principal()))

    assert result["analysis_source_gates_passed"] is False
    assert result["analysis_coverage_status"] == "partial"
    assert result["source_gates_passed"] is False
    assert result["production_eligible"] is False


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


def test_arian_ross_proxy_never_passes_arian_analysis_gate(monkeypatch):
    stub_resolution(monkeypatch, decision(approved=True, license_status="unknown", coverage_status="partial"))
    request = payload().model_copy(update={
        "strain_profile_id":"ARIAN",
        "proxy_acknowledged":True,
        "include_research_preview_values":True,
    })
    result = asyncio.run(main.resolve_requirement_set(request, principal()))

    assert result["analysis_source_gates_passed"] is False
    assert result["source_gates_passed"] is False
    assert result["production_eligible"] is False
    assert result["status"] == "SOURCE_PROFILE_PENDING_OPERATIONAL_CONNECTION"
    assert any("ARIAN_PROXY_WARNING" in warning for warning in result["warnings"])


def test_approved_partial_source_does_not_claim_research_preview_values(monkeypatch):
    stub_resolution(monkeypatch, decision(approved=True, license_status="unknown", coverage_status="partial"))
    request = payload().model_copy(update={"include_research_preview_values": True})
    result = asyncio.run(main.resolve_requirement_set(request, principal()))

    assert result["analysis_source_gates_passed"] is True
    assert result["source_gates_passed"] is False
    assert result["production_eligible"] is False
    assert result["research_preview_values_included"] is False
    assert result["decisions"][0]["value_redacted"] is False
    assert not any("پیش‌نمایش پژوهشی" in warning for warning in result["warnings"])


@pytest.mark.parametrize(
    ("strain", "expected_digestibility"),
    [
        ("ROSS_308", "SID"),
        ("ROSS_308_AP", "SID"),
        ("ARBOR_ACRES_PLUS", "SID"),
        ("INDIAN_RIVER", "SID"),
        ("COBB500", "digestible"),
        ("COBB_800", "digestible"),
        ("COBB_700", "SID"),
        ("HUBBARD_EFFICIENCY_PLUS", "digestible"),
        ("ARIAN_BROILER", None),
    ],
)
def test_default_amino_acid_digestibility_system_is_strain_specific(monkeypatch, strain, expected_digestibility):
    captured = {}

    async def fake_fetch_requirement_profiles(*, include_draft: bool):
        assert include_draft is True
        return []

    async def fake_preview_ingredient_use_policies(_context):
        return []

    def fake_resolve_requirements(**kwargs):
        captured["context"] = kwargs["context"]
        return RequirementResolution(
            status="BLOCKED_MISSING_REQUIREMENTS",
            decisions=(),
            missing_nutrients=("LYSINE",),
            warnings=(),
            profile_id=None,
        )

    monkeypatch.setattr(main, "preview_ingredient_use_policies", fake_preview_ingredient_use_policies)
    monkeypatch.setattr(main, "fetch_requirement_profiles", fake_fetch_requirement_profiles)
    monkeypatch.setattr(main, "resolve_requirements", fake_resolve_requirements)
    request = RequirementResolutionRequest(
        strain_profile_id=strain,
        sex_basis="as_hatched",
        age_day=14,
        required_nutrients=["LYSINE"],
        include_research_preview_values=True,
    )

    asyncio.run(main.resolve_requirement_set(request, principal()))

    assert captured["context"].digestibility_preference == expected_digestibility


@pytest.mark.parametrize(
    "strain",
    ["ROSS_BROILER_2022", "ROSS_308", "ROSS_308_AP", "ROSS_708", "ARBOR_ACRES_BROILER_2022", "ARBOR_ACRES_PLUS", "ARBOR_ACRES_PLUS_S", "COBB_700", "COBB_800"],
)
def test_approved_analysis_only_strain_profiles_are_not_blocked_by_pending_product_gate(monkeypatch, strain):
    stub_resolution(monkeypatch, decision(approved=True, license_status="unknown", coverage_status="partial"))
    request = payload().model_copy(
        update={
            "strain_profile_id": strain,
            "include_research_preview_values": True,
        }
    )
    result = asyncio.run(main.resolve_requirement_set(request, principal()))

    assert result["status"] == "PARTIAL_PROFILE_ANALYSIS_ONLY"
    assert result["analysis_source_gates_passed"] is True
    assert result["source_gates_passed"] is False
    assert result["production_eligible"] is False


@pytest.mark.parametrize(
    "strain",
    [
        "ARIAN",
        "INDIAN_RIVER",
        "ARIAN_BROILER",
        "COBB700",
        "COBB_MVx500",
        "HUBBARD_EDGE",
        "HUBBARD_REDBRO",
        "HUBBARD_MINI",
    ],
)
def test_pending_strain_profiles_never_pass_source_gate_via_nasem_fallback(monkeypatch, strain):
    # Simulate the most permissive resolver result: all rows and profile metadata approved.
    # Product/source mapping is an independent gate and must still prevent a runnable result.
    stub_resolution(monkeypatch, decision(approved=True, license_status="commercial_permitted"))
    request = payload().model_copy(
        update={
            "strain_profile_id": strain,
            "include_research_preview_values": True,
            "proxy_acknowledged": strain == "ARIAN",
        }
    )
    result = asyncio.run(main.resolve_requirement_set(request, principal()))

    assert result["status"] == "SOURCE_PROFILE_PENDING_OPERATIONAL_CONNECTION"
    assert result["source_gates_passed"] is False
    assert result["production_eligible"] is False
    assert result["research_preview_values_included"] is False
    assert result["decisions"][0]["value"] == 200.0
    assert any("STRAIN_PROFILE_NOT_OPERATIONALLY_CONNECTED" in warning for warning in result["warnings"]) or len(result["warnings"]) >= 1
