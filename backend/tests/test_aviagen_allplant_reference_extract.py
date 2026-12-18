from __future__ import annotations

import csv
import hashlib
from pathlib import Path


DATA = (
    Path(__file__).parents[1]
    / "vendor/adineh_v163/overrides/package/core_engine/data/aviagen_allplant_2022_reference_extract.csv"
)


def rows():
    with DATA.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def test_aviagen_allplant_extract_inventory_and_solver_gate():
    data = rows()
    assert len(data) == 512
    counts = {}
    for row in data:
        counts[row["record_type"]] = counts.get(row["record_type"], 0) + 1
    assert counts == {
        "phase_definition": 10,
        "nutrient_specification": 390,
        "balanced_aa_ratio": 90,
        "footnote": 22,
    }
    assert {row["source_id"] for row in data} == {
        "ROSS_ALL_PLANT_2022",
        "ARBOR_ACRES_ALL_PLANT_2022",
    }
    assert all(row["solver_eligible"] == "false" for row in data)


def test_aviagen_allplant_sources_remain_distinct_and_keep_scope():
    data = rows()
    expected = {
        "ROSS_ALL_PLANT_2022": (
            "https://ross-na.aviagen.com/assets/Tech_Center/Ross_Broiler/Ross-PlantProteinBasedBroilerNutritionSpecifications2022-EN.pdf",
            "Ross Broiler Nutrition Specifications (All Plant Protein-Based Feeds) 2022",
        ),
        "ARBOR_ACRES_ALL_PLANT_2022": (
            "https://aa-intl.aviagen.com/assets/Tech_Center/AA_Broiler/AA-PlantProteinBasedBroilerNutritionSpecifications2022-EN.pdf",
            "Arbor Acres Broiler Nutrition Specifications (All Plant Protein-Based Feeds) 2022",
        ),
    }
    for source_id, (url, title) in expected.items():
        subset = [row for row in data if row["source_id"] == source_id]
        assert len(subset) == 256
        assert {row["source_url"] for row in subset} == {url}
        assert {row["document_title"] for row in subset} == {title}
        assert {row["sex_scope"] for row in subset} == {"as-hatched"}
        assert {row["market_weight_scope"] for row in subset} == {"1.70-3.50 kg"}
        assert {row["source_scope"] for row in subset} == {"all_plant_protein_based"}


def test_aviagen_allplant_phase_boundaries_are_exact_and_shared():
    data = rows()
    expected = {
        "STARTER": ("0-10", "0", "10"),
        "GROWER1": ("11-20", "11", "20"),
        "GROWER2": ("21-30", "21", "30"),
        "FINISHER1": ("31-40", "31", "40"),
        "FINISHER2": ("41-market", "41", ""),
    }
    for source in ("ROSS_ALL_PLANT_2022", "ARBOR_ACRES_ALL_PLANT_2022"):
        phases = {
            row["stage"]: (row["age_range_source"], row["age_min_day"], row["age_max_day"])
            for row in data
            if row["source_id"] == source and row["record_type"] == "phase_definition"
        }
        assert phases == expected


def test_aviagen_allplant_energy_aa_ca_and_p_bases_are_source_grounded():
    data = rows()
    energy = [r for r in data if r["source_label"] == "Energy per kg (kcal)"]
    aa = [r for r in data if r["record_type"] == "nutrient_specification" and r["source_label"].startswith("Digestible ")]
    ca = [r for r in data if r["source_label"] == "Total Calcium"]
    phosphorus = [r for r in data if r["source_label"] == "Available Phosphorus"]
    assert len(energy) == 10
    assert {r["basis_or_method"] for r in energy} == {"ME_WPSA"}
    assert len(aa) == 90
    assert {r["basis_or_method"] for r in aa} == {"SID"}
    assert len(ca) == 10
    assert {r["basis_or_method"] for r in ca} == {"total_calcium"}
    assert len(phosphorus) == 10
    assert {r["basis_or_method"] for r in phosphorus} == {"classical_availability"}


def test_aviagen_allplant_cp_and_supplemental_micro_nutrients_are_not_hard_constraints():
    data = rows()
    cp = [r for r in data if r["source_label"] == "Crude Protein"]
    added = [r for r in data if r["source_semantics"] == "supplemental_addition_reference"]
    minimums = [r for r in data if r["source_semantics"] == "minimum_specification_reference"]
    assert len(cp) == 10
    assert {r["source_semantics"] for r in cp} == {"advisory_reference"}
    assert len(added) == 180
    assert len(minimums) == 20
    assert all("added" in r["source_label"].lower() for r in added)


def test_aviagen_allplant_aa_ratios_are_not_concentrations():
    ratios = [r for r in rows() if r["record_type"] == "balanced_aa_ratio"]
    assert len(ratios) == 90
    assert {r["basis_or_method"] for r in ratios} == {"ratio_to_digestible_lysine"}
    assert {r["source_semantics"] for r in ratios} == {"ratio_reference_only"}


def test_aviagen_allplant_footnotes_preserve_source_constraints():
    footnotes = [r for r in rows() if r["record_type"] == "footnote"]
    assert len(footnotes) == 22
    text = " ".join(r["raw_value"].lower() for r in footnotes)
    assert "not a requirement per se" in text
    assert "withdrawal" in text
    assert "limestone" in text
    assert "sex-separate" in text



def test_aviagen_allplant_numeric_rows_match_between_distinct_sources():
    data = rows()
    identity_fields = {"source_id", "source_url", "document_title"}
    ross = [
        tuple((key, value) for key, value in row.items() if key not in identity_fields)
        for row in data
        if row["source_id"] == "ROSS_ALL_PLANT_2022"
    ]
    arbor = [
        tuple((key, value) for key, value in row.items() if key not in identity_fields)
        for row in data
        if row["source_id"] == "ARBOR_ACRES_ALL_PLANT_2022"
    ]
    assert ross == arbor


def test_aviagen_allplant_package_and_override_assets_and_manifests_match():
    root = Path(__file__).parents[1]
    package = root / "vendor/adineh_v163/package"
    override = root / "vendor/adineh_v163/overrides/package"
    rel = Path("core_engine/data/aviagen_allplant_2022_reference_extract.csv")
    package_csv = package / rel
    override_csv = override / rel
    assert package_csv.read_bytes() == override_csv.read_bytes()

    def read_manifest(path, path_field):
        with path.open(encoding="utf-8-sig", newline="") as stream:
            return {row[path_field]: row for row in csv.DictReader(stream)}

    digest = hashlib.sha256(package_csv.read_bytes()).hexdigest()
    size = package_csv.stat().st_size
    for package_root in (package, override):
        root_manifest = read_manifest(
            package_root / "MANIFEST_SHA256.csv", "relative_path"
        )
        entry = root_manifest["core_engine/data/aviagen_allplant_2022_reference_extract.csv"]
        assert entry["sha256"] == digest
        assert int(entry["size_bytes"]) == size

        core_manifest = read_manifest(
            package_root / "core_engine/MANIFEST_SHA256.csv", "path"
        )
        core_entry = core_manifest["data/aviagen_allplant_2022_reference_extract.csv"]
        assert core_entry["sha256"] == digest
        assert package_csv.stat().st_size == size



def test_aviagen_allplant_sources_are_registered_in_both_source_registers():
    root = Path(__file__).parents[1]
    expected = {
        "ROSS_ALL_PLANT_2022": "https://ross-na.aviagen.com/assets/Tech_Center/Ross_Broiler/Ross-PlantProteinBasedBroilerNutritionSpecifications2022-EN.pdf",
        "ARBOR_ACRES_ALL_PLANT_2022": "https://aa-intl.aviagen.com/assets/Tech_Center/AA_Broiler/AA-PlantProteinBasedBroilerNutritionSpecifications2022-EN.pdf",
    }
    package_roots = (
        root / "vendor/adineh_v163/package",
        root / "vendor/adineh_v163/overrides/package",
    )
    registers = [
        (package_root / "core_engine/data/source_register.csv").read_bytes()
        for package_root in package_roots
    ]
    assert registers[0] == registers[1]
    for package_root in package_roots:
        register = package_root / "core_engine/data/source_register.csv"
        with register.open(encoding="utf-8-sig", newline="") as stream:
            records = list(csv.DictReader(stream))
        by_id = {row["source_id"]: row for row in records}
        for source_id, url in expected.items():
            assert source_id in by_id
            assert by_id[source_id]["doi_or_url"] == url
            assert "all-plant" in by_id[source_id]["adoption_policy"].lower()
