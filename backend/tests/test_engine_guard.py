from types import SimpleNamespace

import pytest
from fastapi import HTTPException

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
