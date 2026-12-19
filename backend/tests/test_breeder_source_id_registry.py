import csv
from pathlib import Path


DATA_DIR = (
    Path(__file__).resolve().parents[1]
    / "vendor"
    / "adineh_v163"
    / "package"
    / "core_engine"
    / "data"
)


def _rows(name):
    with (DATA_DIR / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def test_every_breeder_nutrition_row_has_a_registered_source_id():
    registry = _rows("source_register.csv")
    registered_ids = {row["source_id"] for row in registry}
    source_files = (
        "breeder_nutrition_specs.csv",
        "breeder_nutrition_specs_generated.csv",
        "breeder_nutrition_specs_2022_generated.csv",
    )
    referenced_ids = {
        row["source_id"]
        for filename in source_files
        for row in _rows(filename)
    }
    assert referenced_ids <= registered_ids, (
        "Unregistered breeder source IDs: "
        + ", ".join(sorted(referenced_ids - registered_ids))
    )


def test_legacy_ross_2022_source_id_is_an_explicit_alias():
    aliases = {
        row["source_id"]: row
        for row in _rows("source_register.csv")
    }
    row = aliases["AVIAGEN_ROSS_2022"]
    assert row["year"] == "2022"
    assert "alias" in row["title"].lower()
    assert "AVIAGEN_ROSS_2022_NUMERIC" in row["scope_used"]
    assert row["doi_or_url"].endswith(
        "/Ross-BroilerNutritionSpecifications2022-EN.pdf"
    )

def test_legacy_arbor_acres_2022_source_id_is_an_explicit_alias():
    aliases = {
        row["source_id"]: row
        for row in _rows("source_register.csv")
    }
    row = aliases["AVIAGEN_ARBOR_ACRES_2022"]
    assert row["year"] == "2022"
    assert "alias" in row["title"].lower()
    assert "AVIAGEN_ARBOR_ACRES_2022_NUMERIC" in row["scope_used"]
    assert row["doi_or_url"].endswith(
        "/AA-BroilerNutritionSpecifications2022-EN.pdf"
    )
