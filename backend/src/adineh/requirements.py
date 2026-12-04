from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable


@dataclass(frozen=True)
class RequirementContext:
    strain_profile_id: str
    sex_basis: str
    age_day: int
    target_market_weight_g: float | None = None
    live_weight_g: float | None = None
    market_class: str | None = None
    early_developing: bool = False
    allow_nasem_fallback: bool = True
    proxy_acknowledged: bool = False
    digestibility_preference: str | None = None


@dataclass(frozen=True)
class RequirementDecision:
    nutrient_id: str
    value: float
    unit: str
    basis: str
    digestibility_system: str
    energy_system: str | None
    evidence_class: str
    source_id: str
    source_version: str
    source_hash: str
    source_locator: str
    profile_id: str
    explanation: str
    lower_value: float | None
    target_value: float | None
    upper_value: float | None
    constraint_role: str
    ratio_energy_nutrient_id: str | None
    ratio_numerator_unit: str | None
    ratio_denominator_unit: str | None
    coverage_status: str
    approval_status: str
    source_version_approval_status: str
    strain_profile_approval_status: str
    license_status: str


@dataclass(frozen=True)
class RequirementResolution:
    status: str
    decisions: tuple[RequirementDecision, ...]
    missing_nutrients: tuple[str, ...]
    warnings: tuple[str, ...]
    profile_id: str | None


def _in_range(value: float | None, low: float | None, high: float | None) -> bool:
    if value is None:
        return low is None and high is None
    return (low is None or value >= low) and (high is None or value <= high)


def _sex_matches(requested: str, supported: str) -> bool:
    if supported == "any":
        return requested in {"male", "female", "as_hatched", "mixed"}
    if supported == "as_hatched":
        return requested in {"as_hatched", "mixed"}
    return requested == supported


def _scope_matches(profile: dict[str, Any], ctx: RequirementContext) -> bool:
    scope = profile.get("scope") or {}
    if profile.get("strain_profile_id") != ctx.strain_profile_id:
        return False
    if scope.get("bird_class", "broiler") != "broiler":
        return False
    if not _sex_matches(ctx.sex_basis, scope.get("sex_basis", "as_hatched")):
        return False
    if not _in_range(ctx.age_day, scope.get("age_day_min"), scope.get("age_day_max")):
        return False
    if scope.get("market_class") and scope["market_class"] != ctx.market_class:
        return False
    if not _in_range(
        ctx.target_market_weight_g,
        scope.get("market_weight_min_g"),
        scope.get("market_weight_max_g"),
    ):
        return False
    return True


def _row_matches(row: dict[str, Any], ctx: RequirementContext) -> bool:
    amino_acids = {"LYSINE", "MET_CYS", "METHIONINE", "THREONINE", "VALINE", "ISOLEUCINE", "ARGININE", "TRYPTOPHAN", "LEUCINE", "HISTIDINE", "PHENYLALANINE"}
    digestibility_ok = (
        ctx.digestibility_preference is None
        or row.get("nutrient_id") not in amino_acids
        or row.get("digestibility_system") == ctx.digestibility_preference
    )
    return (
        _in_range(ctx.age_day, row.get("age_day_min"), row.get("age_day_max"))
        and _in_range(ctx.live_weight_g, row.get("bw_g_min"), row.get("bw_g_max"))
        and digestibility_ok
    )


def _decision(profile: dict[str, Any], row: dict[str, Any]) -> RequirementDecision:
    value = row.get("lower_value")
    if value is None:
        value = row.get("target_value")
    if value is None:
        raise ValueError("A requirement row needs lower_value or target_value")
    return RequirementDecision(
        nutrient_id=str(row["nutrient_id"]),
        value=float(value),
        unit=str(row["unit"]),
        basis=str(row["basis"]),
        digestibility_system=str(row.get("digestibility_system") or "not_applicable"),
        energy_system=row.get("energy_system"),
        evidence_class=str(profile["evidence_class"]),
        source_id=str(profile["source_id"]),
        source_version=str(profile["source_version"]),
        source_hash=str(profile["source_hash"]),
        source_locator=str(row["source_locator"]),
        profile_id=str(profile["requirement_profile_id"]),
        explanation=str(profile.get("policy_label") or profile["evidence_class"]),
        lower_value=float(row["lower_value"]) if row.get("lower_value") is not None else None,
        target_value=float(row["target_value"]) if row.get("target_value") is not None else None,
        upper_value=float(row["upper_value"]) if row.get("upper_value") is not None else None,
        constraint_role=str(row.get("constraint_role") or "constraint"),
        ratio_energy_nutrient_id=row.get("ratio_energy_nutrient_id"),
        ratio_numerator_unit=row.get("ratio_numerator_unit"),
        ratio_denominator_unit=row.get("ratio_denominator_unit"),
        coverage_status=str((profile.get("scope") or {}).get("coverage_status", "partial")),
        approval_status=str(profile.get("approval_status", "draft")),
        source_version_approval_status=str(profile.get("source_version_approval_status", "draft")),
        strain_profile_approval_status=str(profile.get("strain_profile_approval_status", "draft")),
        license_status=str(profile.get("license_status", "unknown")),
    )


def _nasem_eligible(profile: dict[str, Any], ctx: RequirementContext) -> bool:
    if profile.get("evidence_class") != "NASEM_minimum":
        return False
    scope = profile.get("scope") or {}
    if ctx.strain_profile_id not in scope.get("strain_profile_ids", []):
        return False
    if ctx.sex_basis not in scope.get("sex_basis", []):
        return False
    if not _in_range(ctx.age_day, scope.get("age_day_min"), scope.get("age_day_max")):
        return False
    if scope.get("requires_early_developing") and not ctx.early_developing:
        return False
    if scope.get("requires_live_weight") and ctx.live_weight_g is None:
        return False
    if not _in_range(ctx.live_weight_g, scope.get("bw_g_min"), scope.get("bw_g_max")):
        return False
    if scope.get("proxy_allowed") is False and ctx.strain_profile_id == "ARIAN":
        return False
    return True


def resolve_requirements(
    *,
    context: RequirementContext,
    required_nutrients: Iterable[str],
    breeder_profiles: Iterable[dict[str, Any]],
    nasem_profiles: Iterable[dict[str, Any]] = (),
    nutrient_compatibility: dict[str, set[tuple[str, str, str, str | None, str | None, str | None, str | None]]] | None = None,
) -> RequirementResolution:
    """Resolve each nutrient independently, breeder first and NASEM only as a scoped fallback.

    Only approved, versioned rows can be selected. No interpolation, cross-strain alias,
    unit conversion, digestibility conversion, or extrapolation occurs here.
    """
    required = tuple(dict.fromkeys(str(n) for n in required_nutrients))
    if not required:
        return RequirementResolution("BLOCKED_NO_NUTRIENTS", (), (), ("No nutrients requested.",), None)

    if context.strain_profile_id == "ARIAN" and not context.proxy_acknowledged:
        return RequirementResolution(
            "BLOCKED_PROXY_ACK_REQUIRED", (), required,
            ("Arian has no approved Arian-specific nutrition profile; Ross 308 proxy requires explicit acknowledgement.",),
            None,
        )

    breeder = [p for p in breeder_profiles if _scope_matches(p, context)]
    breeder.sort(key=lambda p: (int(p.get("priority", 100)), str(p.get("source_version", ""))), reverse=False)
    nasem = [p for p in nasem_profiles if _nasem_eligible(p, context)]

    decisions: list[RequirementDecision] = []
    missing: list[str] = []
    warnings: list[str] = []

    for nutrient in required:
        selected = None
        for profile in breeder:
            rows = [
                row for row in profile.get("values", [])
                if row.get("nutrient_id") == nutrient
                and row.get("constraint_role", "constraint") != "reference_only"
                and _row_matches(row, context)
                and (nutrient_compatibility is None or (str(row["unit"]), str(row["basis"]), str(row.get("digestibility_system") or "not_applicable"), row.get("energy_system"), row.get("ratio_energy_nutrient_id"), row.get("ratio_numerator_unit"), row.get("ratio_denominator_unit")) in nutrient_compatibility.get(nutrient, set()))
            ]
            if len(rows) == 1:
                selected = _decision(profile, rows[0])
                break
            if len(rows) > 1:
                raise ValueError(f"Ambiguous breeder rows for {nutrient} in {profile.get('requirement_profile_id')}")

        if selected is None and context.allow_nasem_fallback:
            candidates: list[RequirementDecision] = []
            for profile in nasem:
                for row in profile.get("values", []):
                    if (
                        row.get("nutrient_id") == nutrient
                        and row.get("constraint_role", "constraint") != "reference_only"
                        and _row_matches(row, context)
                        and (nutrient_compatibility is None or (str(row["unit"]), str(row["basis"]), str(row.get("digestibility_system") or "not_applicable"), row.get("energy_system"), row.get("ratio_energy_nutrient_id"), row.get("ratio_numerator_unit"), row.get("ratio_denominator_unit")) in nutrient_compatibility.get(nutrient, set()))
                    ):
                        candidates.append(_decision(profile, row))
            if len(candidates) == 1:
                selected = candidates[0]
                warnings.append(
                    f"{nutrient}: no approved in-scope breeder value; used scoped NASEM fallback {selected.source_id}."
                )
            elif len(candidates) > 1:
                raise ValueError(f"Ambiguous NASEM fallback for {nutrient}")

        if selected is None:
            missing.append(nutrient)
        else:
            decisions.append(selected)

    if missing:
        status = "BLOCKED_MISSING_REQUIREMENTS"
        warnings.append("No eligible source was found for every requested nutrient; optimizer must remain blocked.")
    elif all(d.evidence_class == "breeder_recommendation" for d in decisions):
        status = "READY_BREEDER_PROFILE"
    elif all(d.evidence_class == "NASEM_minimum" for d in decisions):
        status = "READY_SCOPED_NASEM"
    else:
        status = "READY_MIXED_WITH_PROVENANCE"
        warnings.append("This set combines breeder and NASEM values nutrient-by-nutrient; inspect source badges before optimization.")

    profile_ids = {d.profile_id for d in decisions}
    return RequirementResolution(
        status=status,
        decisions=tuple(decisions),
        missing_nutrients=tuple(missing),
        warnings=tuple(warnings),
        profile_id=next(iter(profile_ids)) if len(profile_ids) == 1 else None,
    )
