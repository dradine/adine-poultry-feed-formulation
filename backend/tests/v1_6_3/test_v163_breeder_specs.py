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


def test_arian_overlapping_phase_labels_are_resolved_by_nutrient_source(r):
    # Table 15 has digestible lysine for 36-45 d; Table 17 has CP for 35-42 d.
    # Both phases are active on day 36, but the nutrient records are not duplicates.
    cp = r.resolve_by_age("ARIAN_BROILER", "NOT_SPECIFIED", 36, "CRUDE_PROTEIN", "1399")
    lys = r.resolve_by_age("ARIAN_BROILER", "NOT_SPECIFIED", 36, "DIG_LYS", "1399")
    assert cp["source_table"] == "17" and cp["age_days"] == "35-42"
    assert lys["source_table"] == "15" and lys["age_days"] == "36-45"
    with pytest.raises(BreederSpecError, match="do not extrapolate"):
        r.resolve_by_age("ARIAN_BROILER", "NOT_SPECIFIED", 43, "CRUDE_PROTEIN", "1399")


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


def test_hubbard_digestibility_and_energy_normalization_are_separate(r):
    d=r.resolve("HUBBARD_EFFICIENCY_PLUS","1.8-2.2kg","STARTER","DIG_LYS","2022")
    assert d["nutrient_system"]=="ME" and d["digestibility_system"]=="digestible_unspecified"
    assert d["energy_system"]=="not_applicable" and d["energy_normalization_system"]=="ME"
    assert d["unit"]=="g/1000 kcal ME"

def test_hubbard_energy_row_has_energy_system_not_digestibility(r):
    me=r.resolve("HUBBARD_EFFICIENCY_PLUS","1.8-2.2kg","STARTER","ME","2022")
    assert me["energy_system"]=="ME" and me["digestibility_system"]=="not_applicable"
    assert me["energy_normalization_system"]=="none"

def test_total_calcium_is_not_total_amino_acid_metadata(r):
    ca=r.resolve("COBB_500","MEDIUM_LARGE","STARTER","TOTAL_CA","2022")
    lys=r.resolve("HUBBARD_EFFICIENCY_PLUS","1.8-2.2kg","STARTER","TOTAL_LYS","2022")
    assert ca["digestibility_system"]=="not_applicable" and lys["digestibility_system"]=="total"


@pytest.mark.parametrize("nutrient_id", ["ME", "DIG_LYS", "TOTAL_LYS", "CRUDE_PROTEIN"])
def test_hubbard_heavy_market_finisher_age_domain_matches_official_table(r, nutrient_id):
    # Official Hubbard Efficiency Plus Broiler Guide, 2022, p.8, section 5.2:
    # heavy-market Finisher = days 22-38; Finisher 2 = day 38-end.
    finisher = r.resolve_by_age(
        "HUBBARD_EFFICIENCY_PLUS", "2.2-3.0kg", 37, nutrient_id, "2022"
    )
    assert finisher["phase"] == "FINISHER"
    assert finisher["age_days"] == "22-38"
    assert finisher["age_max_day"] == "38"

    # Day 38 is printed in both source intervals; do not silently choose a phase.
    with pytest.raises(BreederSpecError, match="overlapping source age ranges"):
        r.resolve_by_age(
            "HUBBARD_EFFICIENCY_PLUS", "2.2-3.0kg", 38, nutrient_id, "2022"
        )

    finisher2 = r.resolve_by_age(
        "HUBBARD_EFFICIENCY_PLUS", "2.2-3.0kg", 39, nutrient_id, "2022"
    )
    assert finisher2["phase"] == "FINISHER2"
    assert finisher2["age_days"] == "38-end"

    # The lighter market has no Finisher 2 column and remains on Finisher.
    light = r.resolve_by_age(
        "HUBBARD_EFFICIENCY_PLUS", "1.8-2.2kg", 39, nutrient_id, "2022"
    )
    assert light["phase"] == "FINISHER"
    assert light["age_days"] == "22-end"
