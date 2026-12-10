"""Fail-closed feed safety gate. Research MTL values are never treated as law."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Iterable
import math


@dataclass(frozen=True)
class SafetyRule:
    rule_id: str
    analyte_id: str
    max_value: float
    unit: str
    jurisdiction: str
    legal_source_id: str
    legal_source_version: str
    effective_date: str
    mandatory: bool = True
    approved: bool = False
    min_value: float | None = None
    effective_until: str | None = None


@dataclass(frozen=True)
class SafetyObservation:
    analyte_id: str
    value: float
    unit: str
    sample_or_formula_id: str


@dataclass(frozen=True)
class SafetyResult:
    status: str
    violations: tuple[str, ...]
    missing_rules: tuple[str, ...]
    warnings: tuple[str, ...]
    missing_observations: tuple[str, ...] = ()


def _parse_iso_date(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"invalid ISO date: {value!r}") from exc


def evaluate_safe_form(
    observations: Iterable[SafetyObservation],
    rules: Iterable[SafetyRule],
    required_analytes: Iterable[str],
    jurisdiction: str = "IR",
    as_of_date: date | None = None,
) -> SafetyResult:
    obs = list(observations)
    rs = list(rules)
    required = set(required_analytes)
    warnings: list[str] = []
    violations: list[str] = []

    if not jurisdiction:
        return SafetyResult("NOT_CONFIGURED", (), tuple(sorted(required)), ("jurisdiction is required",), ())
    if not required:
        return SafetyResult(
            "NOT_CONFIGURED", (), ("No mandatory safety analytes configured",),
            ("A safety profile must declare required analytes before certification",), (),
        )
    as_of = as_of_date or date.today()
    if not isinstance(as_of, date):
        return SafetyResult("NOT_CONFIGURED", (), tuple(sorted(required)), ("as_of_date must be a date",), ())

    obs_by = {}
    for o in obs:
        if not all([o.analyte_id, o.unit, o.sample_or_formula_id]):
            violations.append("observation missing analyte/unit/sample-or-formula ID")
            continue
        if isinstance(o.value, bool) or not isinstance(o.value, (int, float)) or not math.isfinite(o.value) or o.value < 0:
            violations.append(f"{o.analyte_id}: observation must be finite and >=0")
            continue
        if o.analyte_id in obs_by:
            violations.append(f"{o.analyte_id}: duplicate safety observation; explicit QC resolution required")
            continue
        obs_by[o.analyte_id] = o

    current_approved = []
    for r in rs:
        if not r.approved or r.jurisdiction != jurisdiction:
            continue
        if not all([r.rule_id, r.analyte_id, r.unit, r.legal_source_id, r.legal_source_version, r.effective_date]):
            warnings.append(f"{r.analyte_id or 'unknown'}: approved rule has incomplete provenance")
            continue
        try:
            start = _parse_iso_date(r.effective_date)
            end = _parse_iso_date(r.effective_until) if r.effective_until else None
        except ValueError:
            warnings.append(f"{r.analyte_id}: invalid rule date; rule excluded")
            continue
        if start > as_of or (end is not None and end < as_of):
            warnings.append(f"{r.analyte_id}: rule is not effective on {as_of.isoformat()}")
            continue
        if isinstance(r.max_value, bool) or not isinstance(r.max_value, (int, float)) or not math.isfinite(r.max_value) or r.max_value < 0:
            warnings.append(f"{r.analyte_id}: invalid maximum; rule excluded")
            continue
        if r.min_value is not None and (
            isinstance(r.min_value, bool) or not isinstance(r.min_value, (int, float)) or not math.isfinite(r.min_value) or r.min_value < 0 or r.min_value > r.max_value
        ):
            warnings.append(f"{r.analyte_id}: invalid minimum; rule excluded")
            continue
        current_approved.append(r)

    by_analyte = {}
    for r in current_approved:
        by_analyte.setdefault(r.analyte_id, []).append(r)
    ambiguous = sorted(a for a, entries in by_analyte.items() if len(entries) > 1)
    missing_rules = tuple(sorted(a for a in required if a not in by_analyte))
    missing_observations = tuple(sorted(a for a in required if a in by_analyte and a not in obs_by))

    for analyte in required:
        rules_for_analyte = by_analyte.get(analyte, [])
        if len(rules_for_analyte) != 1:
            continue
        r = rules_for_analyte[0]
        o = obs_by.get(analyte)
        if o is None:
            continue
        if o.unit != r.unit:
            violations.append(f"{analyte}: unit mismatch {o.unit} vs {r.unit}")
            continue
        if r.min_value is not None and o.value < r.min_value:
            violations.append(f"{analyte}: {o.value} {o.unit} below {r.min_value} {r.unit}")
        if o.value > r.max_value:
            violations.append(f"{analyte}: {o.value} {o.unit} exceeds {r.max_value} {r.unit}")

    if ambiguous:
        status = "BLOCKED_RULES_AMBIGUOUS"
        warnings.append(f"Multiple current approved rules exist for: {', '.join(ambiguous)}")
    elif missing_rules:
        status = "BLOCKED_RULES_MISSING"
    elif missing_observations:
        status = "BLOCKED_OBSERVATIONS_MISSING"
    elif violations:
        status = "FAIL"
    else:
        status = "PASS_WITHIN_CONFIGURED_RULES"
    return SafetyResult(status, tuple(violations), missing_rules, tuple(warnings), missing_observations)


# NASEM Table 6-6 chronic maximum tolerable levels are research references only.
# This module intentionally refuses to import them as Iranian legal limits.
