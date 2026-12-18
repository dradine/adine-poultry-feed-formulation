import csv
from pathlib import Path


DATA_ROOT = (
    Path(__file__).resolve().parents[1]
    / "vendor"
    / "adineh_v163"
)


def _rows(relative_path):
    with (DATA_ROOT / "package" / relative_path).open(
        encoding="utf-8-sig", newline=""
    ) as stream:
        return list(csv.DictReader(stream))


def test_hubbard_edge_is_region_limited_and_not_a_broiler_nutrition_profile():
    registry = {
        row["strain_product_id"]: row
        for row in _rows("core_engine/data/strain_product_registry.csv")
    }
    edge = registry["HUBBARD_EDGE"]

    assert edge["profile_status"] == "BLOCKED"
    assert edge["proxy_allowed"].lower() == "false"
    assert "North America only" in edge["source_scope"]
    assert "USA/Canada" in edge["source_scope"]
    assert "no broiler nutrient specification" in edge["source_scope"]
    assert "do not proxy from Efficiency Plus" in edge["notes"]


def test_hubbard_edge_product_page_is_reference_only_not_a_nutrient_source():
    sources = {
        row["source_id"]: row
        for row in _rows("core_engine/data/source_register.csv")
    }
    source = sources["HUBBARD_EDGE_PRODUCT_PAGE_2026"]

    assert source["doi_or_url"] == "https://www.hubbardbreeders.com/hubbard-edge"
    assert source["year"] == "Undated (accessed 2026)"
    assert "available only in USA and Canada" in source["scope_used"]
    assert "no nutrient values extracted" in source["license_status"]
    assert "Reference-only" in source["adoption_policy"]
    assert "do not reuse Efficiency Plus" in source["adoption_policy"]


def test_hubbard_edge_package_and_override_registries_are_byte_identical():
    for relative_path in (
        "core_engine/data/strain_product_registry.csv",
        "core_engine/data/source_register.csv",
    ):
        package = (DATA_ROOT / "package" / relative_path).read_bytes()
        override = (DATA_ROOT / "overrides" / "package" / relative_path).read_bytes()
        assert package == override, relative_path
