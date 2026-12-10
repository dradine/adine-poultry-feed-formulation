from __future__ import annotations

import csv
from pathlib import Path


BANK = (
    Path(__file__).resolve().parents[1]
    / "vendor"
    / "adineh_v163"
    / "package"
    / "iran_ingredient_bank"
)


def read_rows(relative_path: str) -> list[dict[str, str]]:
    overlay = (
        BANK.parents[1]
        / "overrides"
        / "package"
        / "iran_ingredient_bank"
        / relative_path
    )
    source = overlay if overlay.is_file() else BANK / relative_path
    with source.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def test_all_registered_soybean_meal_variants_are_distinct_and_non_operational():
    meal_ids = {"SOYBEAN_MEAL_44", "SOYBEAN_MEAL_46", "SOYBEAN_MEAL_48"}
    variants = [
        row for row in read_rows("data/catalogs/ingredient_variants.csv")
        if row["ingredient_id"] in meal_ids
    ]
    assert len(variants) == 9
    assert len({row["variant_id"] for row in variants}) == 9
    assert all(row["solver_eligible_default"].lower() == "false" for row in variants)
    assert all(row["processing_class"] == "unknown" for row in variants)

    masters = {
        row["ingredient_id"]: row
        for row in read_rows("data/catalogs/ingredient_master.csv")
    }
    coverage = {
        row["ingredient_id"]: row
        for row in read_rows("data/catalogs/data_coverage_matrix.csv")
    }
    for ingredient_id in meal_ids:
        assert masters[ingredient_id]["default_solver_eligible"].lower() == "false"
        assert coverage[ingredient_id]["operational_solver_eligible"].lower() == "false"


def test_known_soy_classification_conflicts_are_explicitly_quarantined():
    issues = read_rows("data/iran_studies/source_issues.csv")
    issue_text = " ".join(
        f"{row['source_id']} {row['issue']} {row['figure_value']} {row['detailed_table_value']} "
        f"{row['implementation_choice']} {row['reason']}"
        for row in issues
    )
    assert "42.97% as-fed" in issue_text
    assert "46.2% as-fed" in issue_text
    assert "12.4%" in issue_text
    assert len(issues) == 10


def test_exact_duplicate_sbm_observations_are_removed_from_both_tables():
    normalized = read_rows("data/iran_studies/nutrient_observations.csv")
    imported = read_rows("data/import/ingredient_observations_import.csv")
    removed_ids = {"OBS00305", "OBS00306", "OBS00307", "OBS00308"}
    normalized_ids = {row["observation_id"] for row in normalized}
    imported_ids = {row["observation_id"] for row in imported}
    assert len(normalized) == 445
    assert len(imported) == 445
    assert removed_ids.isdisjoint(normalized_ids)
    assert removed_ids.isdisjoint(imported_ids)
    assert {"OBS00173", "OBS00174", "OBS00175", "OBS00176"}.issubset(normalized_ids)


def test_soybean_meal_qc_registry_covers_processing_and_heat_damage_indicators():
    rows = [
        row for row in read_rows("data/catalogs/quality_control_analytes.csv")
        if row["ingredient_group"] == "SOYBEAN_MEAL"
    ]
    analytes = {row["analyte"] for row in rows}
    required = {
        "Urease activity",
        "KOH protein solubility",
        "Trypsin inhibitor activity",
        "Reactive lysine",
        "Protein dispersibility index",
        "Raffinose/stachyose",
    }
    assert required.issubset(analytes)
    assert all(not row["numeric_limit"] for row in rows)
    assert all("NO_VERIFIED_IRANIAN_LIMIT" in row["limit_status"] for row in rows)


def test_nasem_table31_sbm44_48_digestibility_crosswalk_is_explicitly_quarantined():
    rows = read_rows("data/source_priors/nasem_table3_1_digestibility_priors.csv")
    amino_acid_rows = [
        row for row in rows
        if row["ingredient"] in {
            "Soybean meal, solvent extracted, 44% CP",
            "Soybean meal, solvent extracted, 48% CP",
        }
        and row["analyte"] != "Crude protein (N × 6.25)"
    ]
    by_class = {
        ingredient: {
            row["analyte"]: (
                row["aid_mean_pct"], row["aid_n"], row["aid_sd"],
                row["sid_mean_pct"], row["sid_n"], row["sid_sd"],
            )
            for row in amino_acid_rows if row["ingredient"] == ingredient
        }
        for ingredient in {
            "Soybean meal, solvent extracted, 44% CP",
            "Soybean meal, solvent extracted, 48% CP",
        }
    }
    assert len(by_class["Soybean meal, solvent extracted, 44% CP"]) == 18
    assert len(by_class["Soybean meal, solvent extracted, 48% CP"]) == 18
    assert by_class["Soybean meal, solvent extracted, 44% CP"] == by_class[
        "Soybean meal, solvent extracted, 48% CP"
    ]

    audit = (Path(__file__).resolve().parents[1] / "docs" / "SOY_MATRIX_SCOPE_AND_GATES_FA.md").read_text(
        encoding="utf-8"
    )
    assert "source-crosswalk issue" in audit
    assert "نباید فرض شود که دو گرید مستقل" in audit
