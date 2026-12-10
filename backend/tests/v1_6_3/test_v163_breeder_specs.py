from pathlib import Path
import pytest
from adineh_v163.breeder_specs import *

P = Path(__file__).parents[2] / "vendor/adineh_v163/package/core_engine/data" / "breeder_nutrition_specs.csv"


@pytest.fixture
def r():
    return BreederSpecResolver(P)


def test_ross_heavy_finisher_lysine(r):
    x = r.resolve("ROSS_BROILER_2022", ">3.5kg", "FINISHER3", "SID_LYS", "2022")
    assert float(x["value"]) == .96 and x["nutrient_system"] == "SID"


def test_ross_target_weight_exact(r):
    with pytest.raises(BreederSpecError):
        r.resolve("ROSS_BROILER_2022", "2.0-3.5kg", "FINISHER3", "SID_LYS", "2022")


def test_ross_308_not_ross_708_proxy(r):
    with pytest.raises(BreederSpecError):
        r.resolve("ROSS_708", ">3.5kg", "FINISHER3", "SID_LYS", "2022")


def test_arbor_acres_separate_profile(r):
    x = r.resolve("ARBOR_ACRES_BROILER_2022", ">3.5kg", "FINISHER3", "SID_LYS", "2022")
    assert x["source_id"] == "AVIAGEN_ARBOR_ACRES_2022"


def test_cobb_500_amen_basis(r):
    x = r.resolve("COBB_500", "MEDIUM_LARGE", "FINISHER2", "AMEN", "2022")
    assert float(x["value"]) == 3150 and x["nutrient_system"] == "AMEn"


def test_cobb_digestible_not_sid(r):
    x = r.resolve("COBB_500", "MEDIUM_LARGE", "STARTER", "DIG_LYS", "2022")
    assert x["nutrient_system"] == "DIGESTIBLE_UNSPECIFIED"



def test_cobb_500_starter_digestible_amino_acid_mapping(r):
    expected = {
        "DIG_LYS": 1.26, "DIG_MET": 0.48, "DIG_MET_CYS": 0.94,
        "DIG_TRP": 0.21, "DIG_THR": 0.86, "DIG_ARG": 1.36,
        "DIG_VAL": 0.96, "DIG_ILE": 0.81, "DIG_LEU": 1.39,
    }
    for nutrient, value in expected.items():
        row = r.resolve("COBB_500", "MEDIUM_LARGE", "STARTER", nutrient, "2022")
        assert float(row["value"]) == pytest.approx(value)
        assert row["digestibility_system"] == "digestible_unspecified"


def test_hubbard_digestibility_and_energy_normalization_are_separate(r):
    row = r.resolve("HUBBARD_EFFICIENCY_PLUS", "1.8-2.2kg", "STARTER", "DIG_LYS", "2022")
    assert row["nutrient_system"] == "ME"
    assert row["digestibility_system"] == "digestible_unspecified"
    assert row["energy_system"] == "not_applicable"
    assert row["energy_normalization_system"] == "ME"
    assert row["unit"] == "g/1000 kcal ME"


def test_ross_sid_and_wpsa_energy_are_explicit(r):
    aa = r.resolve("ROSS_BROILER_2022", ">3.5kg", "STARTER", "SID_LYS", "2022")
    me = r.resolve("ROSS_BROILER_2022", ">3.5kg", "STARTER", "ME", "2022")
    assert aa["digestibility_system"] == "SID"
    assert me["energy_system"] == "ME_WPSA"


def test_total_calcium_is_not_total_amino_acid(r):
    ca = r.resolve("COBB_500", "MEDIUM_LARGE", "STARTER", "TOTAL_CA", "2022")
    assert ca["digestibility_system"] == "not_applicable"


def test_hubbard_total_and_digestible_are_distinct(r):
    t = r.resolve("HUBBARD_EFFICIENCY_PLUS", "1.8-2.2kg", "STARTER", "TOTAL_LYS", "2022")
    d = r.resolve("HUBBARD_EFFICIENCY_PLUS", "1.8-2.2kg", "STARTER", "DIG_LYS", "2022")
    assert float(t["value"]) == 4.69 and float(d["value"]) == 4.23


def test_hubbard_finisher2_only_heavy_market(r):
    with pytest.raises(BreederSpecError):
        r.resolve("HUBBARD_EFFICIENCY_PLUS", "1.8-2.2kg", "FINISHER2", "DIG_LYS", "2022")


def test_hubbard_me_normalization():
    assert BreederSpecResolver.hubbard_g_per_1000kcal_to_g_per_kg(4.23, 3000) == pytest.approx(12.69)


def test_hubbard_me_density_positive():
    with pytest.raises(ValueError):
        BreederSpecResolver.hubbard_g_per_1000kcal_to_g_per_kg(4.23, 0)


def test_unknown_variant_blocks(r):
    with pytest.raises(BreederSpecError):
        r.resolve("ARIAN", ">3.5kg", "STARTER", "SID_LYS", "2022")


def test_source_version_is_mandatory(r):
    with pytest.raises(BreederSpecError):
        r.resolve("ROSS_BROILER_2022", ">3.5kg", "FINISHER3", "SID_LYS")


def test_range_value_parse():
    assert BreederSpecResolver.parse_numeric_value("0.18-0.23") == (0.18, 0.23)


def test_numeric_value_parser_single():
    assert BreederSpecResolver.parse_numeric_value("0.96") == 0.96


def test_cobb_supplement_vitamin_a_per_kg_conversion(r):
    x = r.resolve("COBB_500", "ALL_MARKETS", "STARTER", "ADDED_VIT_A", "2022")
    assert BreederSpecResolver.parse_numeric_value(x["value"]) == (10000, 13000)
    assert "per-tonne" in x["notes"]


def test_cobb_supplement_trace_mineral_conversion(r):
    x = r.resolve("COBB_500", "ALL_MARKETS", "GROWER_ANY", "ADDED_MN", "2022")
    assert float(x["value"]) == 100 and x["unit"] == "mg/kg feed"


def test_cobb_supplement_is_not_a_legal_limit(r):
    x = r.resolve("COBB_500", "ALL_MARKETS", "FINISHER_ANY", "ADDED_SE", "2022")
    assert "legal maximum" in x["notes"]


def test_arian_catalog_digestible_lysine_not_sid(r):
    x = r.resolve("ARIAN_BROILER", "NOT_SPECIFIED", "STARTER", "DIG_LYS", "1399", "15")
    assert x["parsed_value"] == pytest.approx(1.18)
    assert x["nutrient_system"] == "DIGESTIBLE_UNSPECIFIED"
    assert x["source_locator"].endswith("Table 15")
    me = r.resolve("ARIAN_BROILER", "NOT_SPECIFIED", "STARTER", "ME", "1399", "15")
    assert me["nutrient_system"] == "ME_UNSPECIFIED"


def test_arian_table17_detailed_aa_basis_not_sid(r):
    x = r.resolve("ARIAN_BROILER", "NOT_SPECIFIED", "GROWER1", "DIG_MET_CYS", "1399", "17")
    assert x["parsed_value"] == pytest.approx(.81)
    assert x["nutrient_system"] == "DIGESTIBLE_UNSPECIFIED"


def test_arian_printed_age_overlap_is_not_silently_resolved(r):
    with pytest.raises(BreederSpecError, match="overlapping source age ranges"):
        r.resolve_by_age("ARIAN_BROILER", "NOT_SPECIFIED", 35, "CRUDE_PROTEIN", "1399")


def test_arian_age_43_only_resolves_nutrients_with_source_coverage(r):
    x = r.resolve_by_age("ARIAN_BROILER", "NOT_SPECIFIED", 43, "DIG_LYS", "1399")
    assert x["value"] == "0.93" and x["source_table"] == "15"
    with pytest.raises(BreederSpecError, match="do not extrapolate"):
        r.resolve_by_age("ARIAN_BROILER", "NOT_SPECIFIED", 43, "CRUDE_PROTEIN", "1399")


def test_arian_table18_added_vitamin_mineral_values(r):
    x = r.resolve("ARIAN_BROILER", "NOT_SPECIFIED", "FINISHER_35_42", "ADDED_VIT_A", "1399", "18")
    assert float(x["value"]) == 9000 and x["unit"] == "IU/kg"


def test_arian_table19_single_stage_premix_separate_file():
    import csv
    path = P.parent / "arian_single_stage_premix_1399.csv"
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 19
    assert {r["early_age_multiplier"] for r in rows} == {"1.2"}
