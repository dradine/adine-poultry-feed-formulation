from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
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
    source_version_id: str | None = None


@dataclass(frozen=True)
class RequirementResolution:
    status: str
    decisions: tuple[RequirementDecision, ...]
    missing_nutrients: tuple[str, ...]
    warnings: tuple[str, ...]
    profile_id: str | None
    ambiguous_nutrients: tuple[str, ...] = ()



def profiles_for_exact_analysis(strain_profile_id: str, profiles: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Prefer approved exact-strain profiles over draft research fallbacks.

    If the selected strain has at least one fully approved profile, only its
    approved profiles may participate in exact-formula analysis. Draft/NASEM
    rows must not silently fill missing nutrients in an otherwise approved
    partial profile. If no approved profile exists for the selected strain,
    retain the supplied profiles so the API can expose a clearly blocked
    research preview without opening the operational analysis gate.
    """
    supplied = list(profiles)
    exact = [profile for profile in supplied if profile.get("strain_profile_id") == strain_profile_id]
    approved_exact = [
        profile for profile in exact
        if profile.get("approval_status") == "approved"
        and profile.get("source_version_approval_status") == "approved"
        and profile.get("strain_profile_approval_status") == "approved"
    ]
    return approved_exact if approved_exact else supplied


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
    # Some breeder tables overlap at an exact printed weight boundary. A
    # normalized numeric band must not silently resolve that source ambiguity.
    blocked_weights = scope.get("blocked_market_weight_g_values") or []
    if ctx.target_market_weight_g is not None and any(
        float(ctx.target_market_weight_g) == float(value) for value in blocked_weights
    ):
        return False
    blocked_days = scope.get("blocked_age_day_values") or []
    if ctx.age_day is not None and any(int(ctx.age_day) == int(value) for value in blocked_days):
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
        value = row.get("upper_value")
    if value is None:
        raise ValueError("A requirement row needs at least one lower, target, or upper value")
    for field in ("lower_value", "target_value", "upper_value"):
        raw = row.get(field)
        if raw is not None and (not isfinite(float(raw)) or float(raw) < 0):
            raise ValueError(f"Requirement {field} must be finite and non-negative")
    if row.get("lower_value") is not None and row.get("upper_value") is not None:
        if float(row["lower_value"]) > float(row["upper_value"]):
            raise ValueError("Requirement lower bound exceeds upper bound")
    target = row.get("target_value")
    if target is not None:
        if row.get("lower_value") is not None and float(target) < float(row["lower_value"]):
            raise ValueError("Requirement target is below lower bound")
        if row.get("upper_value") is not None and float(target) > float(row["upper_value"]):
            raise ValueError("Requirement target exceeds upper bound")
    # A row-specific version takes precedence over the profile version.
    # Never silently substitute the profile source for an unresolved explicit FK.
    row_version_id = row.get("source_version_id")
    row_version = row.get("source_versions") or {}
    if row_version_id is not None:
        row_source = row_version.get("source_documents") or {}
        if not all((row_version.get("version_label"), row_version.get("sha256"), row_source.get("source_id"))):
            raise ValueError("Explicit requirement source version metadata is incomplete")
        source_id = row_source["source_id"]
        source_version = row_version["version_label"]
        source_hash = row_version["sha256"]
        source_approval = row_version.get("approval_status", "unknown")
        license_status = row_source.get("license_status", "unknown")
    else:
        source_id = profile["source_id"]
        source_version = profile["source_version"]
        source_hash = profile["source_hash"]
        source_approval = profile.get("source_version_approval_status", "draft")
        license_status = profile.get("license_status", "unknown")
    return RequirementDecision(
        nutrient_id=str(row["nutrient_id"]),
        value=float(value),
        unit=str(row["unit"]),
        basis=str(row["basis"]),
        digestibility_system=str(row.get("digestibility_system") or "not_applicable"),
        energy_system=row.get("energy_system"),
        evidence_class=str(profile["evidence_class"]),
        source_id=str(source_id),
        source_version=str(source_version),
        source_hash=str(source_hash),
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
        source_version_approval_status=str(source_approval),
        strain_profile_approval_status=str(profile.get("strain_profile_approval_status", "draft")),
        license_status=str(license_status),
        source_version_id=str(row_version_id) if row_version_id is not None else None,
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



def eligible_requirement_ids(
    *,
    context: RequirementContext,
    breeder_profiles: Iterable[dict[str, Any]],
    nasem_profiles: Iterable[dict[str, Any]] = (),
) -> tuple[str, ...]:
    """Return the server-source nutrient contract for this exact context.

    The contract is derived only from in-scope source rows that the resolver itself
    treats as constraints. Reference-only rows are excluded. This does not invent
    nutrient values and does not claim that a profile marked partial is complete;
    callers must still enforce the profile coverage gate.
    """
    eligible_profiles = [
        profile for profile in breeder_profiles
        if _scope_matches(profile, context)
    ]
    eligible_profiles.extend(
        profile for profile in nasem_profiles
        if _nasem_eligible(profile, context)
    )
    nutrient_ids: set[str] = set()
    for profile in eligible_profiles:
        for row in profile.get("values", []):
            if (
                row.get("constraint_role", "constraint") != "reference_only"
                and _row_matches(row, context)
            ):
                nutrient_ids.add(str(row["nutrient_id"]))
    return tuple(sorted(nutrient_ids))


def resolve_requirements(
    *,
    context: RequirementContext,
    required_nutrients: Iterable[str],
    breeder_profiles: Iterable[dict[str, Any]],
    nasem_profiles: Iterable[dict[str, Any]] = (),
    nutrient_compatibility: dict[str, set[tuple[str, str, str, str | None, str | None, str | None, str | None]]] | None = None,
) -> RequirementResolution:
    """Resolve each nutrient independently, breeder first and NASEM only as a scoped fallback.

    This resolver is scope/priority aware and can be used for a non-executable draft preview.
    Candidate execution must separately enforce scientific approval and coverage gates. License metadata is retained only as provenance. No
    interpolation, cross-strain alias, unit conversion, digestibility conversion, or extrapolation occurs here.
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
    nasem = [p for p in nasem_profiles if _nasem_eligible(p, context)]

    decisions: list[RequirementDecision] = []
    missing: list[str] = []
    ambiguous: list[str] = []
    warnings: list[str] = []

    def compatible_rows(profile: dict[str, Any], nutrient: str) -> list[dict[str, Any]]:
        return [
            row for row in profile.get("values", [])
            if row.get("nutrient_id") == nutrient
            and row.get("constraint_role", "constraint") != "reference_only"
            and _row_matches(row, context)
            and (nutrient_compatibility is None or (
                str(row["unit"]), str(row["basis"]),
                str(row.get("digestibility_system") or "not_applicable"),
                row.get("energy_system"), row.get("ratio_energy_nutrient_id"),
                row.get("ratio_numerator_unit"), row.get("ratio_denominator_unit")
            ) in nutrient_compatibility.get(nutrient, set()))
        ]

    for nutrient in required:
        selected = None
        breeder_candidates: list[tuple[int, RequirementDecision]] = []
        for profile in breeder:
            rows = compatible_rows(profile, nutrient)
            if len(rows) > 1:
                ambiguous.append(nutrient)
                warnings.append(f"{nutrient}: overlapping rows inside breeder profile {profile.get('requirement_profile_id')}; source selection is blocked.")
                break
            if len(rows) == 1:
                breeder_candidates.append((int(profile.get("priority", 100)), _decision(profile, rows[0])))

        if nutrient not in ambiguous and breeder_candidates:
            best_priority = min(priority for priority, _ in breeder_candidates)
            best = [decision for priority, decision in breeder_candidates if priority == best_priority]
            if len(best) == 1:
                selected = best[0]
            else:
                ambiguous.append(nutrient)
                warnings.append(f"{nutrient}: multiple breeder profiles share the best priority {best_priority}; source selection is blocked.")

        if selected is None and nutrient not in ambiguous and context.allow_nasem_fallback:
            candidates: list[tuple[int, RequirementDecision]] = []
            for profile in nasem:
                rows = compatible_rows(profile, nutrient)
                for row in rows:
                    candidates.append((int(profile.get("priority", 100)), _decision(profile, row)))
            if candidates:
                best_priority = min(priority for priority, _ in candidates)
                best = [decision for priority, decision in candidates if priority == best_priority]
                if len(best) == 1:
                    selected = best[0]
                    warnings.append(
                        f"{nutrient}: no in-scope breeder value; used scoped NASEM fallback {selected.source_id} (priority {best_priority})."
                    )
                else:
                    ambiguous.append(nutrient)
                    source_ids = sorted({decision.source_id for decision in best})
                    warnings.append(f"{nutrient}: multiple scoped NASEM sources share the best priority {best_priority} ({', '.join(source_ids)}); source selection is blocked.")

        if selected is None:
            missing.append(nutrient)
        else:
            decisions.append(selected)

    if ambiguous:
        status = "BLOCKED_AMBIGUOUS_SOURCE"
        warnings.append("More than one equally ranked source row matches the requested nutrient; choose or correct the source priority before optimization.")
    elif missing:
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
        ambiguous_nutrients=tuple(ambiguous),
    )


def validate_research_omitted_requirement_ids(
    included_requirement_ids: list[str],
    omitted_requirement_ids: list[str],
    resolved_requirement_ids: set[str],
) -> list[str]:
    """Validate and normalize research-preview requirements omitted for missing ingredient data."""
    included = [str(value) for value in included_requirement_ids]
    omitted = [str(value) for value in omitted_requirement_ids]
    if len(set(included)) != len(included):
        raise ValueError("Included nutrient requirement IDs must be unique.")
    if len(set(omitted)) != len(omitted):
        raise ValueError("Omitted nutrient requirement IDs must be unique.")
    overlap = set(included) & set(omitted)
    if overlap:
        raise ValueError("A nutrient requirement cannot be both included and omitted.")
    unknown = set(omitted) - set(resolved_requirement_ids)
    if unknown:
        raise ValueError("Omitted nutrient requirement IDs must still resolve to exact source rows for this strain/age/sex context.")
    return sorted(omitted)
