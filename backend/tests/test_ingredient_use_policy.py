from __future__ import annotations

import pytest
from fastapi import HTTPException

from adineh.engine_guard import (
    ingredient_policy_scope_matches,
    ingredient_use_policy_preview,
    resolve_ingredient_use_policy_map,
)
from adineh.provenance import sha256_snapshot
from adineh.requirements import RequirementContext
from adineh.schemas import IngredientUsePolicyCreateRequest, IngredientUsePolicyReviewRequest
from types import SimpleNamespace
import json


def context(**overrides):
    values = {
        "strain_profile_id": "ROSS_308_AP",
        "sex_basis": "male",
        "age_day": 21,
        "target_market_weight_g": 2500.0,
        "market_class": "standard",
    }
    values.update(overrides)
    return RequirementContext(**values)


def policy(**overrides):
    scope = {
        "species": "chicken",
        "production_class": "broiler",
        "strain_profile_ids": ["ROSS_308_AP"],
        "sex_basis": ["male"],
        "age_day_min": 1,
        "age_day_max": 35,
        "market_class": "standard",
        "target_market_weight_min_g": 2000,
        "target_market_weight_max_g": 3000,
    }
    row = {
        "policy_id": "policy-1",
        "ingredient_id": "MAIZE_GRAIN",
        "policy_version": "1.0.0",
        "source_version_id": "source-version-1",
        "approval_status": "approved",
        "source_version_approval_status": "approved",
        "license_status": "commercial_permitted",
        "scope": scope,
        "scope_fingerprint": sha256_snapshot(scope),
        "min_inclusion": 0.05,
        "max_inclusion": 0.65,
        "source_id": "BREEDER-GUIDE",
        "source_version": "2026",
        "source_hash": "a" * 64,
        "evidence_locator": "Table 4, page 18",
    }
    row.update(overrides)
    return row


def test_policy_scope_matches_exact_strain_sex_age_market_and_weight():
    assert ingredient_policy_scope_matches(policy()["scope"], context())
    assert not ingredient_policy_scope_matches(policy()["scope"], context(strain_profile_id="ROSS_308"))
    assert not ingredient_policy_scope_matches(policy()["scope"], context(sex_basis="female"))
    assert not ingredient_policy_scope_matches(policy()["scope"], context(age_day=40))
    assert not ingredient_policy_scope_matches(policy()["scope"], context(market_class="heavy"))
    assert not ingredient_policy_scope_matches(policy()["scope"], context(target_market_weight_g=3500))


def test_any_sex_policy_is_explicitly_supported():
    row = policy()
    row["scope"]["sex_basis"] = ["any"]
    assert ingredient_policy_scope_matches(row["scope"], context(sex_basis="female"))


def test_mixed_and_as_hatched_scope_are_equivalent():
    row = policy()
    row["scope"]["sex_basis"] = ["mixed"]
    assert ingredient_policy_scope_matches(row["scope"], context(sex_basis="as_hatched"))
    row["scope"]["sex_basis"] = ["as_hatched"]
    assert ingredient_policy_scope_matches(row["scope"], context(sex_basis="mixed"))


def test_resolver_returns_server_owned_bounds_and_provenance():
    result = resolve_ingredient_use_policy_map([policy()], ["MAIZE_GRAIN"], context())
    assert result["MAIZE_GRAIN"]["min_inclusion"] == pytest.approx(0.05)
    assert result["MAIZE_GRAIN"]["max_inclusion"] == pytest.approx(0.65)
    assert result["MAIZE_GRAIN"]["source_hash"] == "a" * 64
    assert result["MAIZE_GRAIN"]["scope_fingerprint"] == sha256_snapshot(policy()["scope"])


def test_missing_policy_fails_closed():
    with pytest.raises(HTTPException) as exc:
        resolve_ingredient_use_policy_map([], ["MAIZE_GRAIN"], context())
    assert exc.value.status_code == 422
    assert exc.value.detail["code"] == "BLOCKED_NO_APPROVED_INGREDIENT_USE_POLICY"


def test_duplicate_matching_policies_are_ambiguous():
    with pytest.raises(HTTPException) as exc:
        resolve_ingredient_use_policy_map([policy(), policy(policy_id="policy-2")], ["MAIZE_GRAIN"], context())
    assert exc.value.detail["code"] == "BLOCKED_AMBIGUOUS_INGREDIENT_USE_POLICY"


@pytest.mark.parametrize("changes", [
    {"approval_status": "draft"},
    {"source_version_approval_status": "draft"},
    {"license_status": "unknown"},
])
def test_unapproved_or_unlicensed_policy_is_not_eligible(changes):
    with pytest.raises(HTTPException) as exc:
        resolve_ingredient_use_policy_map([policy(**changes)], ["MAIZE_GRAIN"], context())
    assert exc.value.detail["code"] == "BLOCKED_NO_APPROVED_INGREDIENT_USE_POLICY"


def test_tampered_scope_fingerprint_is_rejected():
    row = policy(scope_fingerprint="0" * 64)
    with pytest.raises(HTTPException) as exc:
        resolve_ingredient_use_policy_map([row], ["MAIZE_GRAIN"], context())
    assert exc.value.detail["code"] == "BLOCKED_INVALID_INGREDIENT_POLICY_PROVENANCE"


@pytest.mark.parametrize("minimum,maximum", [(-0.1, 0.5), (0.2, 1.1), (0.8, 0.2)])
def test_invalid_policy_bounds_are_rejected(minimum, maximum):
    with pytest.raises(HTTPException) as exc:
        resolve_ingredient_use_policy_map(
            [policy(min_inclusion=minimum, max_inclusion=maximum)],
            ["MAIZE_GRAIN"], context()
        )
    assert exc.value.detail["code"] == "BLOCKED_INVALID_INGREDIENT_POLICY_BOUNDS"


def test_preview_only_returns_scope_matched_approved_policy_rows():
    rows = [policy(), policy(policy_id="wrong-strain", scope={
        **policy()["scope"], "strain_profile_ids": ["COBB500"]
    })]
    visible = ingredient_use_policy_preview(rows, context())
    assert len(visible) == 1
    assert visible[0]["policy_id"] == "policy-1"
    assert visible[0]["scope_match"] is True


def create_payload(**overrides):
    payload = {
        "ingredient_id": "MAIZE_GRAIN",
        "policy_version": "1.0.0",
        "source_version_id": "11111111-1111-4111-8111-111111111111",
        "scope": {
            "species": "chicken",
            "production_class": "broiler",
            "strain_profile_ids": ["ROSS_308_AP"],
            "sex_basis": ["male", "female"],
            "age_day_min": 1,
            "age_day_max": 35,
            "market_class": "standard",
        },
        "min_inclusion": 0.05,
        "max_inclusion": 0.65,
        "evidence_locator": "Table 4, page 18",
        "policy_label": "Maize maximum for broiler grower",
        "creation_note": "Draft for specialist review against the cited source.",
    }
    payload.update(overrides)
    return payload


def test_policy_create_request_accepts_explicit_scope_and_fraction_bounds():
    request = IngredientUsePolicyCreateRequest.model_validate(create_payload())
    json_request = IngredientUsePolicyCreateRequest.model_validate_json(json.dumps(create_payload()))
    assert request.source_version_id == json_request.source_version_id
    assert request.min_inclusion == pytest.approx(0.05)
    assert request.max_inclusion == pytest.approx(0.65)


@pytest.mark.parametrize("changes", [
    {"min_inclusion": 0.7, "max_inclusion": 0.6},
    {"scope": {"species": "turkey", "production_class": "broiler"}},
    {"scope": {"species": "chicken", "production_class": "layer"}},
    {"scope": {"species": "chicken", "production_class": "broiler", "strain_profile_ids": [], "sex_basis": ["any"], "age_day_min": 1, "age_day_max": 35}},
    {"scope": {"species": "chicken", "production_class": "broiler", "strain_profile_ids": ["ROSS_308_AP"], "sex_basis": ["unknown"], "age_day_min": 1, "age_day_max": 35}},
    {"scope": {"species": "chicken", "production_class": "broiler", "strain_profile_ids": ["ROSS_308_AP"], "sex_basis": [{}], "age_day_min": 1, "age_day_max": 35}},
    {"scope": {"species": "chicken", "production_class": "broiler", "strain_profile_ids": ["ROSS_308_AP"], "sex_basis": ["any"], "age_day_min": 1, "age_day_max": 35, "target_market_weight_min_g": -100}},
    {"scope": {"species": "chicken", "production_class": "broiler", "strain_profile_ids": ["ROSS_308_AP"], "sex_basis": ["any"], "age_day_min": 1, "age_day_max": 35, "target_market_weight_min_g": 3500, "target_market_weight_max_g": 2500}},
])
def test_policy_create_request_rejects_unsafe_scope_or_bounds(changes):
    with pytest.raises(Exception):
        IngredientUsePolicyCreateRequest.model_validate_json(json.dumps(create_payload(**changes)))


def test_policy_review_request_requires_auditable_decision_and_note():
    request = IngredientUsePolicyReviewRequest(decision="approved", review_note="Reviewed against source table and scope.")
    assert request.decision == "approved"
    with pytest.raises(Exception):
        IngredientUsePolicyReviewRequest(decision="rejected", review_note="No")


def test_policy_authoring_and_review_routes_require_platform_reviewer(monkeypatch):
    import asyncio
    from adineh import main

    async def not_a_reviewer(_user_id):
        return False

    monkeypatch.setattr(main, "is_platform_source_reviewer", not_a_reviewer)
    principal = SimpleNamespace(
        user_id="11111111-1111-4111-8111-111111111111",
        tenant_id="22222222-2222-4222-8222-222222222222",
        role="owner",
    )
    with pytest.raises(HTTPException) as create_error:
        asyncio.run(main.create_ingredient_use_policy_route(
            IngredientUsePolicyCreateRequest.model_validate_json(json.dumps(create_payload())), principal
        ))
    assert create_error.value.status_code == 403

    with pytest.raises(HTTPException) as queue_error:
        asyncio.run(main.ingredient_use_policy_review_queue(principal))
    assert queue_error.value.status_code == 403

    with pytest.raises(HTTPException) as review_error:
        asyncio.run(main.review_ingredient_use_policy_route(
            "33333333-3333-4333-8333-333333333333",
            IngredientUsePolicyReviewRequest(decision="approved", review_note="Review completed."),
            principal,
        ))
    assert review_error.value.status_code == 403
