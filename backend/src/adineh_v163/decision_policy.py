"""Separate developer handoff readiness from production-release authorization.

Internal software/data readiness can be completed without pretending that laboratory,
farm and feed-mill validation has already occurred.
"""
from __future__ import annotations

DEVELOPER_HANDOFF_GATES = (
    "source_registry_integrity",
    "data_schema_and_provenance_valid",
    "requirements_engine_tests_pass",
    "analysis_engine_tests_pass",
    "formulation_engine_tests_pass",
    "unit_basis_system_checks_pass",
    "independent_validator_tests_pass",
    "manual_workbench_regression_pass",
    "advanced_engine_regression_pass",
    "price_provenance_and_site_isolation_pass",
    "mixing_sheet_and_formula_report_pass",
    "parametric_and_price_sensitivity_pass",
    "sql_migrations_authored_and_static_reviewed",
    "benchmark_and_parity_matrix_complete",
    "internal_regression_tests_pass",
    "bundle_manifest_valid",
    "no_open_critical_software_defects",
)

PRODUCTION_RELEASE_GATES = (
    "iran_raw_material_lab_validation",
    "farm_trial_validation",
    "feed_mill_mixer_validation",
    "iran_feed_safety_rules_verified",
    "veterinary_nutritionist_signoff",
)

# Backwards-compatible name: release_decision means production release, not developer handoff.
REQUIRED_GATES = PRODUCTION_RELEASE_GATES


def _evaluate(gates: dict[str, bool], required: tuple[str, ...], decision_name: str, policy: str) -> dict:
    missing = [g for g in required if g not in gates]
    failed = [g for g in required if g in gates and gates[g] is not True]
    extra = sorted(set(gates) - set(required))
    return {
        "decision": "GO" if not missing and not failed else "NO_GO",
        "decision_type": decision_name,
        "missing_gates": missing,
        "failed_gates": failed,
        "ignored_extra_gates": extra,
        "policy": policy,
    }


def developer_handoff_decision(gates: dict[str, bool]) -> dict:
    """GO permits transfer to implementation; it does not authorize commercial production."""
    return _evaluate(
        gates, DEVELOPER_HANDOFF_GATES, "DEVELOPER_HANDOFF",
        "Only internal code, data integrity, traceability and regression gates are required. "
        "External laboratory, farm, feed-mill and local-rule validations are deliberately deferred.",
    )


def production_release_decision(gates: dict[str, bool]) -> dict:
    return _evaluate(
        gates, PRODUCTION_RELEASE_GATES, "PRODUCTION_RELEASE",
        "All local laboratory, farm, feed-mill, safety-rule and qualified nutritionist gates must be explicitly true.",
    )


def release_decision(gates: dict[str, bool]) -> dict:
    """Legacy alias retained for callers that mean production release."""
    return production_release_decision(gates)
