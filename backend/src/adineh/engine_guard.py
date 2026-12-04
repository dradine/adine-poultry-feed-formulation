from __future__ import annotations

import os
from dataclasses import asdict
from typing import Any

from fastapi import HTTPException

from .database import fetch_approved_lot_inputs, fetch_requirement_profiles
from .requirements import RequirementContext, resolve_requirements
from .schemas import FormulationRequest


def validate_source_license(decisions: list[Any]) -> None:
    blocked = [item for item in decisions if item.license_status not in {"commercial_permitted", "public_domain"}]
    if blocked:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "SOURCE_LICENSE_NOT_CLEARED",
                "license_statuses": sorted({item.license_status for item in blocked}),
                "source_ids": sorted({item.source_id for item in blocked}),
            },
        )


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


async def resolve_request_requirements(request: Any, tenant_id: str) -> dict[str, Any]:
    """Validate all client-supplied requirements against approved, versioned database rows."""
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

    request.ingredients = await fetch_approved_lot_inputs(
        tenant_id=tenant_id,
        supplied_ingredients=request.ingredients,
        currency=getattr(request, "currency", None),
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

    profiles = await fetch_requirement_profiles(include_draft=True)
    profile_provenance = request.profile_provenance
    profile_matches = [
        profile for profile in profiles
        if resolved_strain in (profile.get("scope") or {}).get("strain_profile_ids", [profile.get("strain_profile_id")])
        and (profile.get("strain_profile_versions") or {}).get("version_label") == request.profile_version
        and profile.get("source_id") == profile_provenance.source_id
        and profile.get("source_version") == profile_provenance.source_version
        and str(profile.get("source_hash", "")).lower() == profile_provenance.source_hash.lower()
        and profile.get("license_status") == profile_provenance.license_status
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
                "message": "Strain profile version, source ID, source version, hash and license must match the approved registry record.",
            },
        )
    validate_source_license([
        type("ProfileLicense", (), {
            "license_status": profile_provenance.license_status,
            "source_id": profile_provenance.source_id,
        })()
    ])
    breeder_profiles = [p for p in profiles if p["evidence_class"] == "breeder_recommendation"]
    nasem_profiles = [p for p in profiles if p["evidence_class"] == "NASEM_minimum"]
    if policy == "NASEM_minimum":
        breeder_profiles = []
    elif policy == "breeder_recommendation" or is_arian_proxy:
        nasem_profiles = []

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

    validate_source_license(resolution.decisions)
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
        "warnings": warnings,
    }
