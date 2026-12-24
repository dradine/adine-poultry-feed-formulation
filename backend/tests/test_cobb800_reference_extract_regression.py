from __future__ import annotations

import csv
import hashlib
from pathlib import Path


DATA = (
    Path(__file__).parents[1]
    / "vendor/adineh_v163/overrides/package/core_engine/data/cobb800_2026_reference_extract.csv"
)


def rows():
    with DATA.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def test_cobb800_reference_extract_has_expected_record_inventory():
    data = rows()
    assert len(data) == 140
    assert {row["source_id"] for row in data} == {"COBB800_2026"}
    assert {row["source_version"] for row in data} == {"2026"}
    assert all(row["solver_eligible"] == "false" for row in data)
    counts = {}
    for row in data:
        counts[row["record_type"]] = counts.get(row["record_type"], 0) + 1
    assert counts == {
        "feeding_program": 15,
        "nutrient_specification": 78,
        "balanced_aa_ratio": 45,
        "footnote": 2,
    }


def test_cobb800_finisher2_does_not_fill_day_50():
    data = rows()
    phases = {
        row["stage"]: (int(row["age_min_day"]), int(row["age_max_day"]) if row["age_max_day"] else None)
        for row in data
        if row["record_type"] == "feeding_program"
        and row["source_label"] == "Feeding Period (days)"
    }
    assert phases == {
        "STARTER": (0, 14),
        "GROWER1": (15, 29),
        "GROWER2": (30, 39),
        "FINISHER1": (40, 49),
        "FINISHER2": (51, None),
    }
    assert not any(lo <= 50 and (hi is None or 50 <= hi) for lo, hi in phases.values())


def test_cobb800_digestible_amino_acids_are_not_assumed_sid():
    aa = [
        row for row in rows()
        if row["record_type"] == "nutrient_specification"
        and row["source_label"].startswith("Digestible ")
    ]
    assert len(aa) == 45
    assert {row["basis_or_method"] for row in aa} == {"digestible_unspecified"}
    assert all("SID is not stated" in row["notes"] for row in aa)


def test_cobb800_calcium_and_available_phosphorus_methods_remain_unknown():
    data = rows()
    calcium = [row for row in data if row["source_label"] == "Calcium"]
    phosphorus = [row for row in data if row["source_label"] == "Available Phosphorus"]
    assert len(calcium) == 5
    assert {row["basis_or_method"] for row in calcium} == {"calcium_basis_unspecified"}
    assert len(phosphorus) == 5
    assert {row["basis_or_method"] for row in phosphorus} == {"available_method_unspecified"}


def test_cobb800_sodium_chloride_potassium_are_not_propagated_to_other_phases():
    data = rows()
    for label in ("Sodium", "Chloride", "Potassium"):
        matches = [row for row in data if row["source_label"] == label]
        assert len(matches) == 1
        assert matches[0]["stage"] == "GROWER2"
        assert matches[0]["age_min_day"] == "30"
        assert matches[0]["age_max_day"] == "39"


def test_cobb800_aa_ratios_are_separate_from_concentrations():
    ratios = [row for row in rows() if row["record_type"] == "balanced_aa_ratio"]
    assert len(ratios) == 45
    assert {row["basis_or_method"] for row in ratios} == {"ratio_to_lysine"}
    assert all(row["source_semantics"] == "ratio_reference_only" for row in ratios)

def test_cobb800_unknown_sex_and_market_scope_are_not_filled_by_guess():
    data = rows()
    assert {row["sex_scope"] for row in data} == {"not_specified_in_nutrient_table"}
    assert {row["market_weight_scope"] for row in data} == {"not_specified_in_nutrient_table"}

def test_cobb800_rows_retain_official_document_and_page_locators():
    data = rows()
    assert {row["source_url"] for row in data} == {
        "https://cobbgenetics.com/assets/Cobb-Files/Cobb800_5-2026_Digital.pdf"
    }
    assert {row["document_title"] for row in data} == {
        "Cobb800 Broiler Nutrition and Management Supplement 2026"
    }
    assert {row["printed_page"] for row in data} == {"20", "21"}

def test_aviagen_product_page_links_are_explicit_and_non_proxy():
    root = Path(__file__).parents[1]
    override = root / "vendor/adineh_v163/overrides/package/core_engine/data/strain_product_registry.csv"
    package = root / "vendor/adineh_v163/package/core_engine/data/strain_product_registry.csv"

    def read_registry(path):
        with path.open(encoding="utf-8-sig", newline="") as stream:
            return {row["strain_product_id"]: row for row in csv.DictReader(stream)}

    override_rows = read_registry(override)
    package_rows = read_registry(package)
    assert override_rows == package_rows
    for strain in ("ROSS_308", "ROSS_708", "ARBOR_ACRES_PLUS", "ARBOR_ACRES_PLUS_S"):
        row = override_rows[strain]
        assert row["profile_status"] == "ANALYSIS_ONLY_APPROVED_PARTIAL"
        assert row["proxy_allowed"] == "false"
        assert "product page" in row["notes"].lower() or "product-page" in row["notes"].lower()

def test_generic_arbor_acres_uses_its_own_official_broiler_nutrition_source():
    root = Path(__file__).parents[1]
    registry = root / "vendor/adineh_v163/overrides/package/core_engine/data/strain_product_registry.csv"
    with registry.open(encoding="utf-8-sig", newline="") as stream:
        rows = {row["strain_product_id"]: row for row in csv.DictReader(stream)}
    row = rows["ARBOR_ACRES_BROILER_2022"]
    assert row["profile_status"] == "ANALYSIS_ONLY_APPROVED_PARTIAL"
    assert row["proxy_allowed"] == "false"
    assert "official aviagen info center pdf" in row["notes"].lower()
    assert "not an arbor acres plus alias" in row["notes"].lower()
    assert "exact 2000 g blocked" in row["notes"].lower()


def test_indian_river_standard_and_all_plant_are_separate_sources():
    root = Path(__file__).parents[1]
    registry = root / "vendor/adineh_v163/overrides/package/core_engine/data/strain_product_registry.csv"
    with registry.open(encoding="utf-8-sig", newline="") as stream:
        rows = {row["strain_product_id"]: row for row in csv.DictReader(stream)}
    row = rows["INDIAN_RIVER"]
    assert "Standard Nutrition Specifications 2022" in row["available_source"]
    assert "All Plant Protein-Based Nutrition Specifications 2022" in row["available_source"]
    assert "separate source documents" in row["source_scope"]
    assert row["proxy_allowed"] == "false"

def test_ross_308_ap_official_product_page_mapping_is_analysis_only():
    root = Path(__file__).parents[1]
    registry = root / "vendor/adineh_v163/overrides/package/core_engine/data/strain_product_registry.csv"
    with registry.open(encoding="utf-8-sig", newline="") as stream:
        rows = {row["strain_product_id"]: row for row in csv.DictReader(stream)}
    row = rows["ROSS_308_AP"]
    assert row["profile_status"] == "ANALYSIS_ONLY_APPROVED_PARTIAL"
    assert row["proxy_allowed"] == "false"
    assert "official ross 308 ap broiler product page" in row["notes"].lower()
    assert "exact 2000 g blocked" in row["notes"].lower()

def test_updated_vendor_package_manifests_match_changed_assets():
    root = Path(__file__).parents[1]
    package = root / "vendor/adineh_v163/package"
    override = root / "vendor/adineh_v163/overrides/package"

    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def manifest(path, key):
        with path.open(encoding="utf-8-sig", newline="") as stream:
            return {row[key]: row for row in csv.DictReader(stream)}

    package_core = package / "core_engine"
    package_core_manifest_path = package_core / "MANIFEST_SHA256.csv"
    package_core_manifest = manifest(package_core_manifest_path, "path")
    for rel in (
        "data/strain_product_registry.csv",
        "data/cobb800_2026_reference_extract.csv",
        "docs/ARIAN_CATALOG_EXTRACTION_FA.md",
        "sources/arian/Arian_Broiler_Rearing_Guide_1399_user_supplied.pdf",
    ):
        assert digest(package_core / rel) == package_core_manifest[rel]["sha256"]

    package_root_manifest = manifest(package / "MANIFEST_SHA256.csv", "relative_path")
    assert digest(package_core_manifest_path) == package_root_manifest["core_engine/MANIFEST_SHA256.csv"]["sha256"]
    assert digest(package_core / "data/cobb800_2026_reference_extract.csv") == package_root_manifest["core_engine/data/cobb800_2026_reference_extract.csv"]["sha256"]
    assert (package_core / "data/cobb800_2026_reference_extract.csv").stat().st_size == int(
        package_root_manifest["core_engine/data/cobb800_2026_reference_extract.csv"]["size_bytes"]
    )
    assert (package_core_manifest_path.stat().st_size ==
            int(package_root_manifest["core_engine/MANIFEST_SHA256.csv"]["size_bytes"]))

    override_core = override / "core_engine"
    override_core_manifest_path = override_core / "MANIFEST_SHA256.csv"
    override_core_manifest = manifest(override_core_manifest_path, "path")
    for rel in (
        "data/strain_product_registry.csv",
        "data/cobb800_2026_reference_extract.csv",
        "data/aviagen_allplant_2022_reference_extract.csv",
    ):
        assert digest(override_core / rel) == override_core_manifest[rel]["sha256"]

    override_root_manifest = manifest(override / "MANIFEST_SHA256.csv", "relative_path")
    assert digest(override_core_manifest_path) == override_root_manifest["core_engine/MANIFEST_SHA256.csv"]["sha256"]
    for rel in ("data/cobb800_2026_reference_extract.csv", "data/aviagen_allplant_2022_reference_extract.csv"):
        assert digest(override_core / rel) == override_root_manifest[f"core_engine/{rel}"]["sha256"]
        assert (override_core / rel).stat().st_size == int(
            override_root_manifest[f"core_engine/{rel}"]["size_bytes"]
        )

def test_cobb800_reference_extract_is_identical_in_package_and_override():
    root = Path(__file__).parents[1]
    package_csv = root / "vendor/adineh_v163/package/core_engine/data/cobb800_2026_reference_extract.csv"
    override_csv = root / "vendor/adineh_v163/overrides/package/core_engine/data/cobb800_2026_reference_extract.csv"
    assert package_csv.read_bytes() == override_csv.read_bytes()
