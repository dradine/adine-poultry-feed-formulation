from __future__ import annotations

import math
import os
from dataclasses import asdict
from typing import Any

from fastapi import HTTPException

from .database import fetch_approved_lot_inputs, fetch_ingredient_use_policies, fetch_requirement_profiles
from .provenance import sha256_snapshot
from .requirements import RequirementContext, eligible_requirement_ids, resolve_requirements
from .schemas import FormulationRequest, RationAnalysisRequest

# Exact broiler product identities with an approved, versioned breeder profile in
# the connected requirement registry. Membership only enables exact-source resolution;
# it does NOT waive profile coverage, age/sex/digestibility, ingredient-policy, lot,
# assay, or price gates. Profiles marked partial remain blocked for formulation.
# IDs absent from this registry (e.g. Indian River until its own approved source rows
# are connected) must never borrow another strain's values.
OPERATIONAL_STRAIN_PROFILE_IDS = frozenset({
    "ARBOR_ACRES_BROILER_2022",
    "ARBOR_ACRES_PLUS",
    "ARBOR_ACRES_PLUS_S",
    "ARIAN",  # Explicit Ross 308 proxy only; user acknowledgement remains mandatory.
    "COBB_700",
    "COBB_800",
    "COBB500",
    "HUBBARD_EFFICIENCY_PLUS",
    "ROSS_308",
    "ROSS_308_AP",
    "ROSS_708",
    "ROSS_BROILER_2022",
})


def ingredient_policy_scope_matches(scope: Any, context: RequirementContext) -> bool:
    if not isinstance(scope, dict):
        return False
    if scope.get("species") != "chicken" or scope.get("production_class") != "broiler":
        return False
    strains = scope.get("strain_profile_ids")
    sexes = scope.get("sex_basis")
    if not isinstance(strains, list) or context.strain_profile_id not in strains:
        return False
    if not isinstance(sexes, list) or any(not isinstance(value, str) for value in sexes):
        return False
    sex_values = set(sexes)
    sex_matches = (
        "any" in sex_values
        or context.sex_basis in sex_values
        or (context.sex_basis in {"mixed", "as_hatched"} and bool(sex_values & {"mixed", "as_hatched"}))
    )
    if not sex_matches:
        return False
    age_min, age_max = scope.get("age_day_min"), scope.get("age_day_max")
    if (not isinstance(age_min, (int, float)) or isinstance(age_min, bool)
        or not isinstance(age_max, (int, float)) or isinstance(age_max, bool)
        or not math.isfinite(float(age_min)) or not math.isfinite(float(age_max))):
        return False
    if context.age_day < age_min or context.age_day > age_max:
        return False
    market_class = scope.get("market_class")
    if market_class is not None and market_class != context.market_class:
        return False
    weight_min = scope.get("target_market_weight_min_g")
    weight_max = scope.get("target_market_weight_max_g")
    if weight_min is not None or weight_max is not None:
        weight = context.target_market_weight_g
        if weight is None:
            return False
        if weight_min is not None:
            if (not isinstance(weight_min, (int, float)) or isinstance(weight_min, bool)
                or not math.isfinite(float(weight_min)) or weight < weight_min):
                return False
        if weight_max is not None:
            if (not isinstance(weight_max, (int, float)) or isinstance(weight_max, bool)
                or not math.isfinite(float(weight_max)) or weight > weight_max):
                return False
    return True


def _validated_policy_snapshot(row: dict[str, Any]) -> dict[str, Any]:
    scope = row.get("scope")
    if not isinstance(scope, dict) or sha256_snapshot(scope) != row.get("scope_fingerprint"):
        raise HTTPException(
            status_code=422,
            detail={"code": "BLOCKED_INVALID_INGREDIENT_POLICY_PROVENANCE",
                    "ingredient_id": row.get("ingredient_id")},
        )
    if row.get("approval_status") != "approved" or row.get("source_version_approval_status") != "approved":
        raise HTTPException(status_code=422, detail={"code": "BLOCKED_UNAPPROVED_INGREDIENT_POLICY"})
    minimum, maximum = row.get("min_inclusion"), row.get("max_inclusion")
    if (not isinstance(minimum, (int, float)) or isinstance(minimum, bool)
        or not isinstance(maximum, (int, float)) or isinstance(maximum, bool)
        or not 0 <= minimum <= maximum <= 1):
        raise HTTPException(status_code=422, detail={"code": "BLOCKED_INVALID_INGREDIENT_POLICY_BOUNDS"})
    required = ("policy_id", "ingredient_id", "policy_version", "source_version_id", "source_id",
                "source_version", "source_hash", "evidence_locator", "scope_fingerprint")
    if any(not isinstance(row.get(key), str) or not row[key].strip() for key in required):
        raise HTTPException(status_code=422, detail={"code": "BLOCKED_INCOMPLETE_INGREDIENT_POLICY_PROVENANCE"})
    return {
        "policy_id": row["policy_id"],
        "ingredient_id": row["ingredient_id"],
        "policy_version": row["policy_version"],
        "source_version_id": row["source_version_id"],
        "approval_status": "approved",
        "min_inclusion": float(minimum),
        "max_inclusion": float(maximum),
        "source_id": row["source_id"],
        "source_version": row["source_version"],
        "source_hash": row["source_hash"],
        "license_status": row["license_status"],
        "evidence_locator": row["evidence_locator"],
        "scope": scope,
        "scope_fingerprint": row["scope_fingerprint"],
    }


def resolve_ingredient_use_policy_map(
    rows: list[dict[str, Any]], ingredient_ids: list[str], context: RequirementContext
) -> dict[str, dict[str, Any]]:
    if len(ingredient_ids) != len(set(ingredient_ids)):
        raise HTTPException(status_code=422, detail={"code": "DUPLICATE_INGREDIENT_POLICY_REQUEST"})
    resolved: dict[str, dict[str, Any]] = {}
    for ingredient_id in ingredient_ids:
        matches = [
            row for row in rows
            if row.get("ingredient_id") == ingredient_id
            and ingredient_policy_scope_matches(row.get("scope"), context)
            and row.get("approval_status") == "approved"
            and row.get("source_version_approval_status") == "approved"
        ]
        if not matches:
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "BLOCKED_NO_APPROVED_INGREDIENT_USE_POLICY",
                    "ingredient_id": ingredient_id,
                    "message": "No scientifically approved ingredient inclusion policy matches this species, production class, strain, sex, age and market scope.",
                },
            )
        if len(matches) != 1:
            raise HTTPException(
                status_code=422,
                detail={"code": "BLOCKED_AMBIGUOUS_INGREDIENT_USE_POLICY",
                        "ingredient_id": ingredient_id, "policy_count": len(matches)},
            )
        resolved[ingredient_id] = _validated_policy_snapshot(matches[0])
    return resolved


def ingredient_use_policy_preview(rows: list[dict[str, Any]], context: RequirementContext) -> list[dict[str, Any]]:
    visible = []
    for row in rows:
        if not ingredient_policy_scope_matches(row.get("scope"), context):
            continue
        if (row.get("approval_status") != "approved"
            or row.get("source_version_approval_status") != "approved"
            ):
            continue
        try:
            snapshot = _validated_policy_snapshot(row)
        except HTTPException:
            continue
        snapshot["scope_match"] = True
        visible.append(snapshot)
    return visible


async def preview_ingredient_use_policies(context: RequirementContext) -> list[dict[str, Any]]:
    rows = await fetch_ingredient_use_policies()
    return ingredient_use_policy_preview(rows, context)


def validate_source_license(decisions: list[Any]) -> None:
    """Compatibility no-op: user explicitly directed that license classification is not a gate.

    Source identity, hash, scientific approval, scope and nutrient coverage remain mandatory.
    License metadata is retained only as provenance and is never inferred or rewritten.
    """
    return None


def validate_formulation_coverage(decisions: list[Any]) -> None:
    partial = [item.nutrient_id for item in decisions if item.coverage_status != "complete"]
    if partial:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "BLOCKED_INCOMPLETE_PROFILE",
                "nutrients": partial,
                "message": "The selected source profile is partial; micronutrient, vitamin and other mandatory coverage must be completed before LP candidate generation.",
            },
        )


def validate_server_requirement_contract(expected_ids: set[str], supplied_ids: list[str]) -> None:
    """Fail closed unless the client sends the exact server-derived nutrient set once each."""
    seen: set[str] = set()
    duplicates: set[str] = set()
    for nutrient_id in supplied_ids:
        if nutrient_id in seen:
            duplicates.add(nutrient_id)
        seen.add(nutrient_id)
    if duplicates:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "BLOCKED_DUPLICATE_REQUIREMENT_IDS",
                "duplicate_nutrients": sorted(duplicates),
                "message": "Each server-defined nutrient requirement must be supplied exactly once.",
            },
        )

    supplied = set(supplied_ids)
    missing = sorted(expected_ids - supplied)
    unexpected = sorted(supplied - expected_ids)
    if not expected_ids or missing or unexpected:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "BLOCKED_INCOMPLETE_REQUIREMENT_SET",
                "missing_nutrients": missing,
                "unsupported_nutrients": unexpected,
                "message": "Formulation requirements must exactly match the complete in-scope server source contract; selected client rows cannot define completeness.",
            },
        )


async def resolve_request_requirements(request: Any, tenant_id: str) -> dict[str, Any]:
    """Validate all client-supplied requirements against approved, versioned database rows."""
    if getattr(request, "research_omitted_requirement_ids", None):
        raise HTTPException(status_code=422, detail={
            "code": "RESEARCH_ONLY_OMITTED_REQUIREMENTS",
            "message": "Omitted nutrient requirements are allowed only on the explicitly labelled research-preview endpoint.",
        })
    policy = request.requirement_policy
    if policy == "synthetic":
        if os.getenv("APP_ENV", "production").lower() != "development":
            raise HTTPException(status_code=422, detail="Synthetic requirements are disabled outside development.")
        return {
            "status": "DEVELOPMENT_SYNTHETIC",
            "decisions": [],
            "warnings": ["Synthetic fixture; never a production recommendation."],
        }

    if policy == "farm_target":
        raise HTTPException(status_code=422, detail="Farm targets require a separately approved farm-target record.")

    # Profile approval alone must not promote a generic guide, product variant, or
    # explicitly acknowledged cross-strain proxy into operational use. The product
    # identity-to-source mapping is an independent hard gate at the solver boundary.
    if not isinstance(request, RationAnalysisRequest) and request.strain_profile_id not in OPERATIONAL_STRAIN_PROFILE_IDS:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "STRAIN_PROFILE_NOT_OPERATIONALLY_CONNECTED",
                "strain_profile_id": request.strain_profile_id,
                "message": "This product identity has no approved operational source-to-product mapping. Use the separate research preview or native catalogue preview; no cross-strain alias is permitted.",
            },
        )

    if request.strain_profile_id == "COBB500":
        required_cobb_system = "SID" if policy == "NASEM_minimum" else "digestible"
        if request.digestibility_preference != required_cobb_system:
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "BLOCKED_DIGESTIBILITY_SYSTEM_MISMATCH",
                    "required_system": required_cobb_system,
                    "message": "Cobb500 breeder specifications use the source's digestible AA system; NASEM minimum lookup uses SID. These systems cannot be silently mixed or converted.",
                },
            )
    if request.strain_profile_id == "HUBBARD_EFFICIENCY_PLUS" and request.digestibility_preference not in {"digestible", "total"}:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "BLOCKED_DIGESTIBILITY_SYSTEM_SELECTION_REQUIRED",
                "allowed_systems": ["digestible", "total"],
                "message": "Hubbard Efficiency Plus publishes separate total and digestible amino-acid columns; select one consistent system explicitly.",
            },
        )

    is_arian_proxy = request.strain_profile_id == "ARIAN"
    if is_arian_proxy and (
        request.proxy_declaration is None
        or not request.proxy_declaration.user_acknowledgement
    ):
        raise HTTPException(status_code=422, detail="Arian requires explicit acknowledgement of the Ross 308 proxy.")

    resolved_strain = "ROSS_308" if is_arian_proxy else request.strain_profile_id
    context = RequirementContext(
        strain_profile_id=resolved_strain,
        sex_basis=request.sex_basis,
        age_day=request.age_day,
        target_market_weight_g=request.target_market_weight_g,
        live_weight_g=request.live_weight_g,
        market_class=request.market_class,
        early_developing=request.early_developing,
        allow_nasem_fallback=policy in {"auto", "NASEM_minimum"} and not is_arian_proxy,
        proxy_acknowledged=not is_arian_proxy or bool(request.proxy_declaration and request.proxy_declaration.user_acknowledgement),
        digestibility_preference=getattr(request, "digestibility_preference", None),
    )


    ingredient_policy_manifest: list[dict[str, Any]] = []

    profiles = await fetch_requirement_profiles(include_draft=True)
    profile_provenance = request.profile_provenance
    identity_profiles = [
        profile for profile in profiles
        if resolved_strain in (profile.get("scope") or {}).get(
            "strain_profile_ids", [profile.get("strain_profile_id")]
        )
    ]
    if not identity_profiles:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "STRAIN_PROFILE_NOT_OPERATIONALLY_CONNECTED",
                "strain_profile_id": request.strain_profile_id,
                "message": "No registered source profile is mapped to this exact strain/product identity; no cross-strain source may be substituted.",
            },
        )
    profile_matches = [
        profile for profile in identity_profiles
        if (profile.get("strain_profile_versions") or {}).get("version_label") == request.profile_version
        and profile.get("source_id") == profile_provenance.source_id
        and profile.get("source_version") == profile_provenance.source_version
        and str(profile.get("source_hash", "")).lower() == profile_provenance.source_hash.lower()
    ]
    expected_profile_evidence = "owner_proxy" if is_arian_proxy else None
    if not profile_matches or (
        expected_profile_evidence is not None
        and profile_provenance.evidence_class != expected_profile_evidence
    ) or (
        expected_profile_evidence is None
        and profile_provenance.evidence_class not in {p["evidence_class"] for p in profile_matches}
    ):
        raise HTTPException(
            status_code=422,
            detail={
                "code": "PROFILE_PROVENANCE_MISMATCH",
                "message": "Strain profile version, source ID, source version and hash must match the approved registry record.",
            },
        )
    breeder_profiles = [p for p in profiles if p["evidence_class"] == "breeder_recommendation"]
    nasem_profiles = [p for p in profiles if p["evidence_class"] == "NASEM_minimum"]
    if policy == "NASEM_minimum":
        breeder_profiles = []
    elif policy == "breeder_recommendation" or is_arian_proxy:
        nasem_profiles = []

    # A formulation must contain the complete nutrient set derivable from the
    # server-owned, in-scope source rows. Client payload membership is not proof
    # of completeness. Analysis-only requests may still inspect selected nutrients.
    if isinstance(request, FormulationRequest):
        expected_ids = set(eligible_requirement_ids(
            context=context,
            breeder_profiles=breeder_profiles,
            nasem_profiles=nasem_profiles,
        ))
        validate_server_requirement_contract(
            expected_ids,
            [item.nutrient_id for item in request.requirements],
        )

    # Reject an incomplete client requirement set before any lot/COA/price or policy lookup.
    # This ordering ensures a client cannot trigger operational data access with a partial contract.
    if not isinstance(request, RationAnalysisRequest):
        request.ingredients = await fetch_approved_lot_inputs(
            tenant_id=tenant_id,
            supplied_ingredients=request.ingredients,
            currency=getattr(request, "currency", None),
        )

    if isinstance(request, FormulationRequest):
        policy_rows = await fetch_ingredient_use_policies(
            [ingredient.ingredient_id for ingredient in request.ingredients]
        )
        policy_map = resolve_ingredient_use_policy_map(
            policy_rows,
            [ingredient.ingredient_id for ingredient in request.ingredients],
            context,
        )
        request.ingredients = [
            ingredient.model_copy(update={
                "min_inclusion": policy_map[ingredient.ingredient_id]["min_inclusion"],
                "max_inclusion": policy_map[ingredient.ingredient_id]["max_inclusion"],
            })
            for ingredient in request.ingredients
        ]
        ingredient_policy_manifest = [
            policy_map[ingredient.ingredient_id]
            for ingredient in request.ingredients
        ]
        request.ingredient_use_policy_manifest = ingredient_policy_manifest

    nutrient_compatibility = None
    if not isinstance(request, RationAnalysisRequest):
        nutrient_compatibility = {}
        for requirement in request.requirements:
            compatible = True
            for ingredient in request.ingredients:
                nutrient = ingredient.nutrients.get(requirement.nutrient_id)
                if nutrient is None or nutrient.value is None:
                    compatible = False
                    break
                if requirement.ratio_energy_nutrient_id:
                    numerator_meta = (nutrient.unit, nutrient.basis, nutrient.digestibility_system, nutrient.energy_system)
                    expected_numerator = (requirement.ratio_numerator_unit, requirement.basis, requirement.digestibility_system, None)
                    energy = ingredient.nutrients.get(requirement.ratio_energy_nutrient_id)
                    if energy is None or energy.value is None:
                        compatible = False
                        break
                    energy_meta = (energy.unit, energy.basis, energy.digestibility_system, energy.energy_system)
                    expected_energy = (requirement.ratio_denominator_unit, requirement.basis, "not_applicable", requirement.energy_system)
                    if numerator_meta != expected_numerator or energy_meta != expected_energy:
                        compatible = False
                        break
                else:
                    actual_meta = (nutrient.unit, nutrient.basis, nutrient.digestibility_system, nutrient.energy_system)
                    expected_meta = (requirement.unit, requirement.basis, requirement.digestibility_system, requirement.energy_system)
                    if actual_meta != expected_meta:
                        compatible = False
                        break
            nutrient_compatibility[requirement.nutrient_id] = (
                {(requirement.unit, requirement.basis, requirement.digestibility_system, requirement.energy_system,
                  requirement.ratio_energy_nutrient_id, requirement.ratio_numerator_unit, requirement.ratio_denominator_unit)}
                if compatible else set()
            )

    resolution = resolve_requirements(
        context=context,
        required_nutrients=[item.nutrient_id for item in request.requirements],
        breeder_profiles=breeder_profiles,
        nasem_profiles=nasem_profiles,
        nutrient_compatibility=nutrient_compatibility,
    )
    if not resolution.status.startswith("READY"):
        raise HTTPException(
            status_code=422,
            detail={
                "code": resolution.status,
                "missing_nutrients": list(resolution.missing_nutrients),
                "ambiguous_nutrients": list(resolution.ambiguous_nutrients),
                "warnings": list(resolution.warnings),
            },
        )

    unapproved = [
        item for item in resolution.decisions
        if item.approval_status != "approved"
        or item.source_version_approval_status != "approved"
        or item.strain_profile_approval_status != "approved"
    ]
    if unapproved:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "SOURCE_PROFILE_NOT_APPROVED",
                "nutrients": [item.nutrient_id for item in unapproved],
                "source_ids": sorted({item.source_id for item in unapproved}),
                "message": "A higher-priority source profile exists for this scope but has not passed approval; NASEM fallback is not used to bypass pending breeder-source review.",
            },
        )

    partial = [item.nutrient_id for item in resolution.decisions if item.coverage_status != "complete"]
    if isinstance(request, FormulationRequest):
        validate_formulation_coverage(resolution.decisions)

    by_nutrient = {item.nutrient_id: item for item in resolution.decisions}
    for supplied in request.requirements:
        selected = by_nutrient.get(supplied.nutrient_id)
        if selected is None:
            raise HTTPException(status_code=422, detail=f"No approved source for {supplied.nutrient_id}")
        expected = (
            selected.unit, selected.basis, selected.digestibility_system, selected.energy_system,
            selected.lower_value, selected.upper_value,
            selected.evidence_class, selected.source_id, selected.source_version,
            selected.source_hash, selected.source_locator,
            selected.ratio_energy_nutrient_id, selected.ratio_numerator_unit, selected.ratio_denominator_unit,
        )
        actual = (
            supplied.unit, supplied.basis, supplied.digestibility_system, supplied.energy_system,
            supplied.lower, supplied.upper,
            supplied.provenance.evidence_class, supplied.provenance.source_id,
            supplied.provenance.source_version, supplied.provenance.source_hash,
            supplied.provenance.locator,
            supplied.ratio_energy_nutrient_id, supplied.ratio_numerator_unit, supplied.ratio_denominator_unit,
        )
        if actual != expected:
            raise HTTPException(
                status_code=422,
                detail=f"Requirement {supplied.nutrient_id} does not match the currently approved source profile.",
            )

    warnings = list(resolution.warnings)
    if partial and not isinstance(request, FormulationRequest):
        warnings.append(
            "PARTIAL_SOURCE_PROFILE_ANALYSIS_ONLY: this analysis covers selected nutrients from an incomplete source profile and is not a complete ration adequacy assessment."
        )
    if is_arian_proxy:
        warnings.append(
            "ARIAN_PROXY_WARNING: selected numeric targets are Ross 308 proxy data, not official Arian specifications."
        )
    return {
        "status": resolution.status,
        "selection_policy": "breeder_first_then_scoped_nasem" if policy == "auto" else policy,
        "requested_strain_profile_id": request.strain_profile_id,
        "resolved_strain_profile_id": resolved_strain,
        "decisions": [asdict(item) for item in resolution.decisions],
        "ingredient_use_policy_manifest": ingredient_policy_manifest,
        "warnings": warnings,
    }
