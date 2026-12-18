from __future__ import annotations

import csv
from functools import lru_cache
from pathlib import Path
from typing import Any

BANK_VERSION = "1.6.3"
_BANK_ROOT = Path(__file__).resolve().parents[2] / "vendor" / "adineh_v163" / "package" / "iran_ingredient_bank"
_DATA_ROOT = _BANK_ROOT / "data"

_CORE_FILES = {
    "variants": "catalogs/ingredient_variants.csv",
    "sources": "catalogs/source_registry.csv",
    "observations": "iran_studies/nutrient_observations.csv",
}
_RECORD_FILES = {
    "qc_analytes": "catalogs/quality_control_analytes.csv",
    "study_diet_formulations": "iran_studies/study_diet_formulations.csv",
    "study_diet_nutrients": "iran_studies/study_diet_nutrients.csv",
    "energy_quarantine": "iran_studies/study_energy_values_unresolved.csv",
    "study_diet_validation": "iran_studies/study_diet_validation.csv",
    "study_premix_specs": "iran_studies/study_premix_specs.csv",
    "qc_evidence": "iran_studies/qc_evidence.csv",
    "study_design_context": "iran_studies/study_design_context.csv",
    "study_sample_registry": "iran_studies/study_sample_registry.csv",
    "source_issues": "iran_studies/source_issues.csv",
    "nasem_table20_2": "catalogs/nasem2026_table20_2_ingredients.csv",
    "assay_profiles": "catalogs/assay_profiles.csv",
    "source_prior_evonik_global": "source_priors/evonik_2025_global_ingredient_priors.csv",
    "source_prior_evonik_digestibility": "source_priors/evonik_2025_poultry_digestibility_coefficients.csv",
    "source_prior_evonik_quality": "source_priors/evonik_2025_quality_indicators.csv",
    "source_prior_feedipedia": "source_priors/feedipedia_global_priors.csv",
    "source_prior_nasem_energy": "source_priors/nasem_appendix_c3_energy_estimates.csv",
    "source_prior_nasem_digestibility": "source_priors/nasem_table3_1_digestibility_priors.csv",
    "source_prior_nasem_minerals": "source_priors/nasem_table6_1_mineral_sources.csv",
}


class IranIngredientBankError(RuntimeError):
    """Raised when the bundled research bank is missing or fails its safety checks."""


@lru_cache(maxsize=32)
def _read_csv(relative_path: str) -> tuple[dict[str, str], ...]:
    path = _DATA_ROOT / relative_path
    if not path.is_file():
        raise IranIngredientBankError(f"Research-bank file is missing: {relative_path}")
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return tuple(dict(row) for row in csv.DictReader(handle))


def _false_flag(row: dict[str, str], field: str) -> bool:
    return str(row.get(field, "false")).strip().lower() in {"false", "0", "no", ""}


@lru_cache(maxsize=1)
def _core() -> dict[str, tuple[dict[str, str], ...]]:
    data = {name: _read_csv(path) for name, path in _CORE_FILES.items()}
    variants, sources, observations = data["variants"], data["sources"], data["observations"]
    variant_ids = [row.get("variant_id", "") for row in variants]
    source_ids = [row.get("source_id", "") for row in sources]
    observation_ids = [row.get("observation_id", "") for row in observations]
    if len(set(variant_ids)) != len(variant_ids) or "" in variant_ids:
        raise IranIngredientBankError("Research-bank variant identifiers are not unique.")
    if len(set(source_ids)) != len(source_ids) or "" in source_ids:
        raise IranIngredientBankError("Research-bank source identifiers are not unique.")
    if len(set(observation_ids)) != len(observation_ids) or "" in observation_ids:
        raise IranIngredientBankError("Research-bank observation identifiers are not unique.")
    source_set, variant_set = set(source_ids), set(variant_ids)
    if any(row.get("source_id") not in source_set for row in observations):
        raise IranIngredientBankError("Research-bank observation has an unknown source_id.")
    if any(row.get("variant_id") not in variant_set for row in observations):
        raise IranIngredientBankError("Research-bank observation has an unknown variant_id.")
    if any(not _false_flag(row, "solver_eligible_default") for row in variants):
        raise IranIngredientBankError("A research variant is incorrectly marked solver eligible.")
    if any(not _false_flag(row, "solver_eligible") for row in sources + observations):
        raise IranIngredientBankError("A research source or observation is incorrectly solver eligible.")
    return data


def _records(kind: str) -> tuple[dict[str, str], ...]:
    if kind not in _RECORD_FILES:
        raise ValueError(f"Unsupported research-bank record kind: {kind}")
    rows = _read_csv(_RECORD_FILES[kind])
    for row in rows:
        flag = row.get("solver_eligible")
        if flag is not None and not _false_flag(row, "solver_eligible"):
            raise IranIngredientBankError(f"Record in {kind} is incorrectly marked solver eligible.")
    return rows


def get_iran_bank_summary() -> dict[str, Any]:
    core = _core()
    record_counts = {kind: len(_records(kind)) for kind in _RECORD_FILES}
    return {
        "bank_version": BANK_VERSION,
        "variants": len(core["variants"]),
        "sources": len(core["sources"]),
        "observations": len(core["observations"]),
        "supporting_records": record_counts,
        "source_prior_records": sum(
            count for kind, count in record_counts.items() if kind.startswith("source_prior_")
        ),
        "solver_eligible": False,
        "production_eligible": False,
        "energy_quarantine_count": record_counts["energy_quarantine"],
        "integrity": {
            "unique_variant_ids": True,
            "unique_source_ids": True,
            "unique_observation_ids": True,
            "all_observation_sources_resolve": True,
            "all_observation_variants_resolve": True,
            "all_core_records_non_solver_eligible": True,
        },
    }


def get_iran_bank_variants(*, ingredient_id: str | None = None) -> list[dict[str, Any]]:
    rows = _core()["variants"]
    selected = [dict(row) for row in rows if ingredient_id is None or row.get("ingredient_id") == ingredient_id]
    for row in selected:
        row["solver_eligible_default"] = False
        row["production_eligible"] = False
    return selected


def get_iran_bank_sources(*, source_id: str | None = None) -> list[dict[str, Any]]:
    rows = _core()["sources"]
    selected = [dict(row) for row in rows if source_id is None or row.get("source_id") == source_id]
    for row in selected:
        row["solver_eligible"] = False
    return selected


def get_iran_bank_observations(
    *,
    ingredient_id: str | None = None,
    variant_id: str | None = None,
    source_id: str | None = None,
    analyte: str | None = None,
    limit: int = 100,
) -> list[dict[str, Any]]:
    rows = _core()["observations"]
    selected = [
        dict(row) for row in rows
        if (ingredient_id is None or row.get("ingredient_id") == ingredient_id)
        and (variant_id is None or row.get("variant_id") == variant_id)
        and (source_id is None or row.get("source_id") == source_id)
        and (analyte is None or row.get("analyte", "").casefold() == analyte.casefold())
    ][:limit]
    for row in selected:
        row["solver_eligible"] = False
        row["production_eligible"] = False
    return selected


def get_iran_bank_records(*, kind: str, limit: int = 100) -> list[dict[str, Any]]:
    rows = [dict(row) for row in _records(kind)[:limit]]
    for row in rows:
        row["solver_eligible"] = False
        row["production_eligible"] = False
    return rows
