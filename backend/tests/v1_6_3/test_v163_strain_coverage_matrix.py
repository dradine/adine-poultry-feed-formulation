from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path

import pytest

from adineh_v163 import indian_river


DATA = Path(__file__).resolve().parents[2] / "vendor/adineh_v163/package/core_engine/data"
BREEDER_ROWS = DATA / "breeder_nutrition_specs.csv"
PRODUCT_REGISTRY = DATA / "strain_product_registry.csv"
INDIAN_RIVER_DATA = DATA / "indian_river"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def test_breeder_numeric_dataset_contains_only_explicitly_integrated_products():
    specs = read_csv(BREEDER_ROWS)
    registry = read_csv(PRODUCT_REGISTRY)
    registered_ids = {row["strain_product_id"] for row in registry}
    data_ids = {row["strain_product_id"] for row in specs}

    assert len(registered_ids) == len(registry), "product IDs must be unique"
    assert data_ids == {
        "ROSS_BROILER_2022",
        "ARBOR_ACRES_BROILER_2022",
        "COBB_500",
        "COBB_700",
        "HUBBARD_EFFICIENCY_PLUS",
        "ARIAN_BROILER",
    }
    assert data_ids <= registered_ids


def test_unintegrated_variants_cannot_receive_silent_numeric_aliases():
    specs = read_csv(BREEDER_ROWS)
    unintegrated = {
        "ROSS_308",
        "ROSS_308_AP",
        "ROSS_708",
        "ARBOR_ACRES_PLUS",
        "ARBOR_ACRES_PLUS_S",
        "COBB_800",
        "COBB_MVx500",
        "HUBBARD_EDGE",
        "HUBBARD_REDBRO",
        "HUBBARD_MINI",
    }
    assert not ({row["strain_product_id"] for row in specs} & unintegrated)

    registry = {row["strain_product_id"]: row for row in read_csv(PRODUCT_REGISTRY)}
    for product_id in unintegrated:
        assert product_id in registry
        assert registry[product_id]["proxy_allowed"].strip().lower() == "false"


def test_source_versions_are_not_inferred_from_current_year_or_companion_guides():
    specs = read_csv(BREEDER_ROWS)
    versions = Counter((row["strain_product_id"], row["source_version"]) for row in specs)
    assert versions[("COBB_700", "undated")] > 0
    assert versions[("COBB_700", "2024")] == 0
    assert versions[("ARIAN_BROILER", "1399")] > 0
    assert versions[("ARIAN_BROILER", "2025")] == 0


def test_indian_river_is_a_separate_native_dataset_not_a_breeder_alias():
    specs = read_csv(BREEDER_ROWS)
    assert "INDIAN_RIVER" not in {row["strain_product_id"] for row in specs}

    profiles = read_csv(INDIAN_RIVER_DATA / "Profile_Registry.csv")
    profile_codes = {
        "IR_STD_LE_2KG",
        "IR_STD_2_0_TO_3_5KG",
        "IR_STD_GT_3_5KG",
        "IR_ALL_PLANT_1_7_TO_3_5KG",
    }
    assert profile_codes <= {row["profile_code"] for row in profiles}


@pytest.mark.parametrize(
    ("profile_code", "last_covered_day", "open_ended"),
    [
        ("IR_STD_LE_2KG", 39, False),
        ("IR_STD_2_0_TO_3_5KG", 56, True),
        ("IR_STD_GT_3_5KG", 56, True),
        ("IR_ALL_PLANT_1_7_TO_3_5KG", 56, True),
    ],
)
def test_indian_river_phase_matrix_has_exact_single_coverage(profile_code, last_covered_day, open_ended):
    for age_day in range(last_covered_day + 1):
        phase = indian_river.resolve_phase(profile_code, age_day)
        assert phase["profile_code"] == profile_code
        assert int(phase["start_day"]) <= age_day
        assert not phase["end_day"] or age_day <= int(phase["end_day"])
        assert len(indian_river.nutrient_rows(profile_code, phase["phase"])) == 37

    if not open_ended:
        with pytest.raises(ValueError, match="exactly one match"):
            indian_river.resolve_phase(profile_code, last_covered_day + 1)


def test_indian_river_phase_boundaries_are_not_merged_by_ordinal():
    expected = {
        "IR_STD_LE_2KG": [(0, 10, "STARTER"), (11, 24, "GROWER"), (25, 39, "FINISHER")],
        "IR_STD_2_0_TO_3_5KG": [
            (0, 10, "STARTER"), (11, 24, "GROWER"),
            (25, 39, "FINISHER_1"), (40, 56, "FINISHER_2"),
        ],
        "IR_STD_GT_3_5KG": [
            (0, 10, "STARTER"), (11, 24, "GROWER"),
            (25, 39, "FINISHER_1"), (40, 51, "FINISHER_2"), (52, 56, "FINISHER_3"),
        ],
        "IR_ALL_PLANT_1_7_TO_3_5KG": [
            (0, 10, "STARTER"), (11, 20, "GROWER_1"), (21, 30, "GROWER_2"),
            (31, 40, "FINISHER_1"), (41, 56, "FINISHER_2"),
        ],
    }
    for profile_code, intervals in expected.items():
        for start, end, phase_code in intervals:
            assert indian_river.resolve_phase(profile_code, start)["phase"] == phase_code
            assert indian_river.resolve_phase(profile_code, end)["phase"] == phase_code


def test_indian_river_standard_day_52_gap_does_not_leak_into_all_plant():
    assert indian_river.ideal_aa_ratio_rows("IR_STD_GT_3_5KG", 52) == []
    assert len(indian_river.ideal_aa_ratio_rows("IR_ALL_PLANT_1_7_TO_3_5KG", 52)) == 9
