from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from typing import Iterable
import math


class Status(str, Enum):
    RESOLVED = "RESOLVED"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"
    OUT_OF_DOMAIN = "OUT_OF_DOMAIN"
    SOURCE_CONFLICT = "SOURCE_CONFLICT"
    NOT_CONFIGURED = "NOT_CONFIGURED"
    PROXY_REQUIRES_EXPLICIT_TARGET = "PROXY_REQUIRES_EXPLICIT_TARGET"


class ProfileClass(str, Enum):
    NASEM_MINIMUM_REFERENCE = "NASEM_MINIMUM_REFERENCE"
    BREEDER_COMMERCIAL_TARGET = "BREEDER_COMMERCIAL_TARGET"
    FARM_VALIDATED_TARGET = "FARM_VALIDATED_TARGET"
    EXPERT_OVERRIDE = "EXPERT_OVERRIDE"


@dataclass(frozen=True)
class Candidate:
    nutrient_id: str
    value: Decimal | None
    unit: str
    basis: str
    profile_class: ProfileClass
    profile_id: str
    profile_version: str
    source_id: str
    source_version: str
    source_page: str
    source_status: str
    strain_product_id: str
    sex_basis: str
    age_min_day: int | None = None
    age_max_day: int | None = None
    bw_min_g: Decimal | None = None
    bw_max_g: Decimal | None = None
    energy_system: str | None = None
    aa_system: str | None = None
    phosphorus_system: str | None = None
    is_proxy: bool = False
    proxy_for_strain_product_id: str | None = None


@dataclass(frozen=True)
class ResolveRequest:
    nutrient_id: str
    selected_class: ProfileClass
    strain_product_id: str
    sex_basis: str
    age_day: int
    body_weight_g: Decimal
    unit: str
    basis: str
    energy_system: str | None = None
    aa_system: str | None = None
    phosphorus_system: str | None = None
    allow_proxy: bool = False


@dataclass(frozen=True)
class ResolveResult:
    status: Status
    candidate: Candidate | None = None
    reason: str = ""


class RequirementResolver:
    """Exact resolver: no averaging, max selection, interpolation, or undeclared cross-strain proxy."""

    @staticmethod
    def _decimal_is_finite(value: Decimal | None) -> bool:
        return value is None or (isinstance(value, Decimal) and value.is_finite())

    def resolve(self, request: ResolveRequest, candidates: Iterable[Candidate]) -> ResolveResult:
        if not isinstance(request, ResolveRequest):
            return ResolveResult(Status.NOT_CONFIGURED, reason="request must be a ResolveRequest")
        if not all([
            request.nutrient_id, request.strain_product_id, request.sex_basis,
            request.unit, request.basis,
        ]):
            return ResolveResult(Status.NOT_CONFIGURED, reason="required request identity/unit/basis fields are missing")
        if isinstance(request.age_day, bool) or not isinstance(request.age_day, int) or request.age_day < 0:
            return ResolveResult(Status.OUT_OF_DOMAIN, reason="age_day must be a non-negative integer")
        if not self._decimal_is_finite(request.body_weight_g) or request.body_weight_g is None or request.body_weight_g <= 0:
            return ResolveResult(Status.OUT_OF_DOMAIN, reason="body_weight_g must be a finite Decimal > 0")

        pool = [
            c for c in candidates
            if c.nutrient_id == request.nutrient_id and c.profile_class == request.selected_class
        ]
        if not pool:
            return ResolveResult(Status.INSUFFICIENT_DATA, reason="No candidate for explicitly selected profile class")

        applicable: list[Candidate] = []
        outside: list[Candidate] = []
        proxy_seen = False
        for c in pool:
            if c.source_status != "APPROVED":
                continue
            if not all([c.profile_id, c.profile_version, c.source_id, c.source_version, c.source_page,
                        c.strain_product_id, c.sex_basis, c.unit, c.basis]):
                continue
            if not self._decimal_is_finite(c.value) or (c.value is not None and c.value < 0):
                continue
            if c.age_min_day is not None and (isinstance(c.age_min_day, bool) or c.age_min_day < 0):
                continue
            if c.age_max_day is not None and (isinstance(c.age_max_day, bool) or c.age_max_day < 0):
                continue
            if c.age_min_day is not None and c.age_max_day is not None and c.age_min_day > c.age_max_day:
                continue
            if c.bw_min_g is not None and not self._decimal_is_finite(c.bw_min_g):
                continue
            if c.bw_max_g is not None and not self._decimal_is_finite(c.bw_max_g):
                continue
            if c.bw_min_g is not None and c.bw_max_g is not None and c.bw_min_g > c.bw_max_g:
                continue

            # A record marked as proxy always needs explicit permission, even if its stored strain ID matches.
            if c.is_proxy:
                if c.proxy_for_strain_product_id != request.strain_product_id:
                    proxy_seen = True
                    continue
                if not request.allow_proxy:
                    return ResolveResult(
                        Status.PROXY_REQUIRES_EXPLICIT_TARGET,
                        reason="Proxy record exists but explicit proxy permission is false",
                    )
            elif c.strain_product_id != request.strain_product_id:
                continue

            if c.sex_basis != request.sex_basis or c.unit != request.unit or c.basis != request.basis:
                continue
            if (c.energy_system, c.aa_system, c.phosphorus_system) != (
                request.energy_system, request.aa_system, request.phosphorus_system
            ):
                continue
            in_age = (
                (c.age_min_day is None or request.age_day >= c.age_min_day)
                and (c.age_max_day is None or request.age_day <= c.age_max_day)
            )
            in_bw = (
                (c.bw_min_g is None or request.body_weight_g >= c.bw_min_g)
                and (c.bw_max_g is None or request.body_weight_g <= c.bw_max_g)
            )
            if in_age and in_bw:
                applicable.append(c)
            else:
                outside.append(c)

        if not applicable:
            if outside:
                return ResolveResult(Status.OUT_OF_DOMAIN, reason="Approved source exists but requested age/BW is outside its domain")
            if proxy_seen:
                return ResolveResult(Status.PROXY_REQUIRES_EXPLICIT_TARGET, reason="Proxy destination does not match requested strain/product")
            return ResolveResult(Status.INSUFFICIENT_DATA, reason="No exact approved match for strain/product, sex, systems, unit and basis")
        if any(c.value is None for c in applicable):
            return ResolveResult(Status.INSUFFICIENT_DATA, reason="A required value is NULL/unknown")
        if len(applicable) != 1:
            return ResolveResult(Status.SOURCE_CONFLICT, reason="Multiple approved applicable records; explicit reconciliation required")
        return ResolveResult(Status.RESOLVED, applicable[0], "Exact approved source/profile match")
