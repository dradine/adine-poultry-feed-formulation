from __future__ import annotations

import os
from dataclasses import asdict
from typing import Any

from fastapi import HTTPException

from .database import fetch_requirement_profiles
from .requirements import RequirementContext, resolve_requirements


async def resolve_request_requirements(request: Any) -> dict[str, Any]:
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
        allow_nasem_fallback=policy == "auto" and not is_arian_proxy,
        proxy_acknowledged=not is_arian_proxy or bool(request.proxy_declaration and request.proxy_declaration.user_acknowledgement),
    )

    profiles = await fetch_requirement_profiles()
    breeder_profiles = [p for p in profiles if p["evidence_class"] == "breeder_recommendation"]
    nasem_profiles = [p for p in profiles if p["evidence_class"] == "NASEM_minimum"]
    if policy == "NASEM_minimum":
        breeder_profiles = []
    elif policy == "breeder_recommendation" or is_arian_proxy:
        nasem_profiles = []

    nutrient_compatibility = {}
    for requirement in request.requirements:
        metadata = set()
        complete = True
        for ingredient in request.ingredients:
            nutrient = ingredient.nutrients.get(requirement.nutrient_id)
            if nutrient is None:
                complete = False
                break
            metadata.add((
                str(nutrient.unit),
                str(nutrient.basis),
                str(nutrient.digestibility_system),
                str(nutrient.energy_system) if nutrient.energy_system is not None else None,
            ))
        nutrient_compatibility[requirement.nutrient_id] = metadata if complete and len(metadata) == 1 else set()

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
                "warnings": list(resolution.warnings),
            },
        )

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
        )
        actual = (
            supplied.unit, supplied.basis, supplied.digestibility_system, supplied.energy_system,
            supplied.lower, supplied.upper,
            supplied.provenance.evidence_class, supplied.provenance.source_id,
            supplied.provenance.source_version, supplied.provenance.source_hash,
            supplied.provenance.locator,
        )
        if actual != expected:
            raise HTTPException(
                status_code=422,
                detail=f"Requirement {supplied.nutrient_id} does not match the currently approved source profile.",
            )

    warnings = list(resolution.warnings)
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
