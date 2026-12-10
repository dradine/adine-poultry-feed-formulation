from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

import pytest

from adineh.breeder_specs import BreederSpecResolver

ROOT = Path(__file__).parents[1]
BANK = ROOT.parent / "iran_ingredient_bank"
SPECS = ROOT / "data" / "breeder_nutrition_specs.csv"


def read_csv(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


@pytest.fixture
def resolver():
    return BreederSpecResolver(SPECS)


def test_cobb500_digestible_amino_acid_catalogue_mapping_is_exact(resolver):
    # Cobb 500 Broiler Performance & Nutrition Supplement (2022), pp. 8-10.
    # This regression covers the seven nutrient IDs that had been transposed
    # in the extracted catalogue. Values are percentages as-fed.
    expected = {
        ("MEDIUM_LARGE", "STARTER"): {
            "DIG_LYS": 1.26, "DIG_MET": 0.48, "DIG_MET_CYS": 0.94,
            "DIG_TRP": 0.21, "DIG_THR": 0.86, "DIG_ARG": 1.36,
            "DIG_VAL": 0.96, "DIG_ILE": 0.81, "DIG_LEU": 1.39,
        },
        ("MEDIUM_LARGE", "GROWER1"): {
            "DIG_LYS": 1.16, "DIG_MET": 0.47, "DIG_MET_CYS": 0.88,
            "DIG_TRP": 0.18, "DIG_THR": 0.78, "DIG_ARG": 1.25,
            "DIG_VAL": 0.88, "DIG_ILE": 0.75, "DIG_LEU": 1.28,
        },
        ("MEDIUM_LARGE", "GROWER2"): {
            "DIG_LYS": 1.06, "DIG_MET": 0.44, "DIG_MET_CYS": 0.82,
            "DIG_TRP": 0.19, "DIG_THR": 0.70, "DIG_ARG": 1.16,
            "DIG_VAL": 0.81, "DIG_ILE": 0.69, "DIG_LEU": 1.17,
        },
        ("MEDIUM_LARGE", "FINISHER1"): {
            "DIG_LYS": 0.96, "DIG_MET": 0.40, "DIG_MET_CYS": 0.74,
            "DIG_TRP": 0.17, "DIG_THR": 0.62, "DIG_ARG": 1.05,
            "DIG_VAL": 0.74, "DIG_ILE": 0.63, "DIG_LEU": 1.06,
        },
        ("MEDIUM_LARGE", "FINISHER2"): {
            "DIG_LYS": 0.86, "DIG_MET": 0.35, "DIG_MET_CYS": 0.66,
            "DIG_TRP": 0.15, "DIG_THR": 0.56, "DIG_ARG": 0.95,
            "DIG_VAL": 0.67, "DIG_ILE": 0.57, "DIG_LEU": 0.95,
        },
        ("SMALL", "STARTER"): {
            "DIG_LYS": 1.26, "DIG_MET": 0.48, "DIG_MET_CYS": 0.94,
            "DIG_TRP": 0.21, "DIG_THR": 0.86, "DIG_ARG": 1.36,
            "DIG_VAL": 0.96, "DIG_ILE": 0.81, "DIG_LEU": 1.39,
        },
        ("SMALL", "GROWER1"): {
            "DIG_LYS": 1.16, "DIG_MET": 0.47, "DIG_MET_CYS": 0.88,
            "DIG_TRP": 0.18, "DIG_THR": 0.78, "DIG_ARG": 1.25,
            "DIG_VAL": 0.88, "DIG_ILE": 0.75, "DIG_LEU": 1.28,
        },
        ("SMALL", "GROWER2"): {
            "DIG_LYS": 1.08, "DIG_MET": 0.44, "DIG_MET_CYS": 0.83,
            "DIG_TRP": 0.19, "DIG_THR": 0.71, "DIG_ARG": 1.18,
            "DIG_VAL": 0.82, "DIG_ILE": 0.70, "DIG_LEU": 1.19,
        },
        ("SMALL", "FINISHER"): {
            "DIG_LYS": 1.04, "DIG_MET": 0.43, "DIG_MET_CYS": 0.80,
            "DIG_TRP": 0.18, "DIG_THR": 0.67, "DIG_ARG": 1.13,
            "DIG_VAL": 0.80, "DIG_ILE": 0.69, "DIG_LEU": 1.14,
        },
    }
    for (market, phase), nutrients in expected.items():
        for nutrient_id, value in nutrients.items():
            row = resolver.resolve("COBB_500", market, phase, nutrient_id, "2022")
            assert row["parsed_value"] == pytest.approx(value), (market, phase, nutrient_id)
            assert row["nutrient_system"] == "DIGESTIBLE_UNSPECIFIED"


def test_cobb500_catalogue_does_not_conflate_total_and_digestible_aa(resolver):
    digestible = resolver.resolve("COBB_500", "MEDIUM_LARGE", "STARTER", "DIG_MET_CYS", "2022")
    methionine = resolver.resolve("COBB_500", "MEDIUM_LARGE", "STARTER", "DIG_MET", "2022")
    assert digestible["parsed_value"] == pytest.approx(0.94)
    assert methionine["parsed_value"] == pytest.approx(0.48)
    assert digestible["nutrient_system"] == methionine["nutrient_system"] == "DIGESTIBLE_UNSPECIFIED"


def test_soybean_variants_keep_origin_basis_and_energy_system_separate():
    rows = read_csv(BANK / "data" / "iran_studies" / "nutrient_observations.csv")
    by_variant = defaultdict(dict)
    for row in rows:
        if row["ingredient_id"] in {"SOYBEAN_MEAL_44", "SOYBEAN_MEAL_46", "SOYBEAN_MEAL_48"}:
            by_variant[row["variant_id"]][row["analyte"]] = row

    # Global 48% class is a database prior, not a local batch assay.
    global48 = by_variant["SBM_48_FEEDTABLES"]
    assert float(global48["CP"]["value"]) == pytest.approx(46.2)
    assert global48["CP"]["basis"] == "as-fed"
    assert float(global48["DM"]["value"]) == pytest.approx(88.0)
    assert global48["AMEn_broiler"]["energy_system"] == "AMEn_BROILER"
    assert global48["AMEn_broiler"]["basis"] == "as-fed"

    # The 2026 Hubbard-study sample is one NIRS sample on a DM basis.
    local2026 = by_variant["SBM_2026_NIRS"]
    assert float(local2026["CP"]["value"]) == pytest.approx(47.75)
    assert local2026["CP"]["basis"] == "dry-matter"
    assert float(local2026["DM"]["value"]) == pytest.approx(89.99)
    assert local2026["ME"]["energy_system"] == "AME_NIRS_REPORTED"
    assert local2026["ME"]["basis"] == "dry-matter"
    assert local2026["SID_AA_Lysine"]["digestibility_system"] == "SID_NIRS_REPORTED"

    # Three 2018 geographic samples remain separate and as-reported;
    # the basis is not silently converted to as-fed or dry matter.
    for variant, expected_cp in {
        "SBM_BRAZIL_2018": 47.3,
        "SBM_ARGENTINA_2018": 46.2,
        "SBM_46_IRAN_2018": 46.4,
    }.items():
        sample = by_variant[variant]["CP"]
        assert float(sample["value"]) == pytest.approx(expected_cp)
        assert sample["basis"] == "as-reported"

    assert all(
        row["solver_eligible"].lower() == "false"
        for row in rows
        if row["ingredient_id"] in {"SOYBEAN_MEAL_44", "SOYBEAN_MEAL_46", "SOYBEAN_MEAL_48"}
    )


def test_label_only_sbm44_is_not_treated_as_an_assayed_ingredient():
    variants = read_csv(BANK / "data" / "catalogs" / "ingredient_variants.csv")
    observations = read_csv(BANK / "data" / "iran_studies" / "nutrient_observations.csv")
    assert any(v["variant_id"] == "SBM_44_LABEL" for v in variants)
    assert not any(o["variant_id"] == "SBM_44_LABEL" for o in observations)



def test_cobb500_2026_published_recipe_mass_balance_is_not_auto_repaired():
    path = ROOT / "data" / "benchmark_diets" / "cobb500_phytogenic_ne_2026_formulations.csv"
    rows = read_csv(path)
    totals = defaultdict(float)
    for row in rows:
        totals[row["phase"]] += float(row["inclusion_pct"])
        assert row["solver_eligible"].lower() == "false"
    assert len(rows) == 60
    assert totals["STARTER"] == pytest.approx(99.998, abs=1e-6)
    assert totals["GROWER"] == pytest.approx(100.055, abs=1e-6)
    assert totals["FINISHER"] == pytest.approx(100.064, abs=1e-6)
    assert abs(totals["STARTER"] - 100.0) <= 0.02
    assert abs(totals["GROWER"] - 100.0) > 0.02
    assert abs(totals["FINISHER"] - 100.0) > 0.02


def test_cobb500_2026_nirs_nutrients_preserve_non_sid_metadata():
    path = ROOT / "data" / "benchmark_diets" / "cobb500_phytogenic_ne_2026_nutrients.csv"
    rows = read_csv(path)
    assert len(rows) == 60
    assert all(r["solver_eligible"].lower() == "false" for r in rows)
    aa = [r for r in rows if r["nutrient_id"].startswith("DIG_")]
    assert aa and all(r["digestibility_system"] == "digestible_unspecified" for r in aa)
    p = [r for r in rows if r["nutrient_id"] == "AVAILABLE_P"]
    assert len(p) == 3 and all(r["digestibility_system"] == "available_unspecified" for r in p)
    me = [r for r in rows if r["nutrient_id"] == "ME"]
    assert len(me) == 3 and all(r["energy_system"] == "AME" for r in me)


def test_cobb500_2026_soybean_grade_and_noncanonical_ingredients_are_not_guessed():
    path = ROOT / "data" / "benchmark_diets" / "cobb500_phytogenic_ne_2026_formulations.csv"
    rows = read_csv(path)
    soy = [r for r in rows if r["source_ingredient_key"] == "SOYBEAN_MEAL_UNSPECIFIED"]
    assert len(soy) == 3
    assert all(r["mapping_status"] == "UNMAPPED_GRADE_UNSPECIFIED" for r in soy)
    assert all(r["solver_eligible"].lower() == "false" for r in soy)
    assert any(r["mapping_status"] == "MISSING_CANONICAL_INGREDIENT" for r in rows)


def test_ross308_iranian_trial_replays_three_balanced_published_diets():
    path = ROOT / "data" / "benchmark_diets" / "ross308_iran_zinc_2024_formulations.csv"
    rows = read_csv(path)
    totals = defaultdict(float)
    for row in rows:
        totals[row["phase"]] += float(row["inclusion_pct"])
        assert row["solver_eligible"].lower() == "false"
    assert len(rows) == 36
    assert set(totals) == {"STARTER", "GROWER", "FINISHER"}
    assert all(total == pytest.approx(100.0, abs=0.02) for total in totals.values())
    soy = [r for r in rows if r["source_ingredient_key"] == "SOYBEAN_MEAL_UNSPECIFIED"]
    assert len(soy) == 3
    assert all(r["mapping_status"] == "UNMAPPED_GRADE_UNSPECIFIED" for r in soy)


def test_ross308_trial_metadata_cannot_be_promoted_to_sid_or_amen(resolver):
    path = ROOT / "data" / "benchmark_diets" / "ross308_iran_zinc_2024_nutrients.csv"
    rows = read_csv(path)
    aa = [r for r in rows if r["nutrient_id"].startswith("TOTAL_")]
    assert len(aa) == 12
    assert all(r["digestibility_system"] == "total" for r in aa)
    energy = [r for r in rows if r["nutrient_id"] == "ME"]
    assert len(energy) == 3 and all(r["energy_system"] == "AME" for r in energy)
    assert all(r["solver_eligible"].lower() == "false" for r in rows)
    trial_me = next(r for r in rows if r["nutrient_id"] == "ME")
    assert trial_me["energy_system"] == "AME"
    ross_me = resolver.resolve("ROSS_BROILER_2022", ">3.5kg", "STARTER", "ME", "2022")
    assert ross_me["nutrient_system"] == "ME_WPSA"
    assert trial_me["energy_system"] != ross_me["nutrient_system"]


def test_ross_cobb_hubbard_profiles_keep_distinct_amino_acid_semantics(resolver):
    ross = resolver.resolve("ROSS_BROILER_2022", ">3.5kg", "STARTER", "SID_LYS", "2022")
    cobb = resolver.resolve("COBB_500", "MEDIUM_LARGE", "STARTER", "DIG_LYS", "2022")
    hubbard = resolver.resolve("HUBBARD_EFFICIENCY_PLUS", "1.8-2.2kg", "STARTER", "DIG_LYS", "2022")
    assert ross["nutrient_system"] == "SID"
    assert cobb["nutrient_system"] == "DIGESTIBLE_UNSPECIFIED"
    assert hubbard["digestibility_system"] == "digestible_unspecified"
    assert hubbard["energy_normalization_system"] == "ME"
    assert hubbard["energy_system"] == "not_applicable"
    assert ross["digestibility_system"] == "SID"
    assert cobb["digestibility_system"] == "digestible_unspecified"
    assert ross["unit"] == cobb["unit"] == "%"
    assert hubbard["unit"] == "g/1000 kcal ME"
    assert float(ross["value"]) == pytest.approx(1.32)
    assert float(cobb["value"]) == pytest.approx(1.26)
    assert float(hubbard["value"]) == pytest.approx(4.23)

def test_hubbard_2026_study_replays_all_twelve_published_formula_arms():
    formulas = read_csv(BANK / "data" / "iran_studies" / "study_diet_formulations.csv")
    validations = read_csv(BANK / "data" / "iran_studies" / "study_diet_validation.csv")
    totals = defaultdict(float)
    for row in formulas:
        totals[(row["phase"], row["diet_arm"])] += float(row["inclusion_pct"])
        assert row["solver_eligible"].lower() == "false"
    assert len(totals) == 12
    assert len(validations) == 12
    assert all(abs(total - 100.0) <= 0.02 for total in totals.values())
    assert all(row["status"] == "PASS_ROUNDING_TOLERANCE" for row in validations)


def test_hubbard_2026_deb_treatments_are_numerically_distinguishable():
    nutrients = read_csv(BANK / "data" / "iran_studies" / "study_diet_nutrients.csv")
    deb = {
        (r["phase"], r["diet_arm"]): float(r["value"])
        for r in nutrients
        if r["measurement_type"] == "CALCULATED" and r["nutrient"] == "DEB"
    }
    for phase in {"STARTER_D1_10", "GROWER_D11_22", "FINISHER_D23_38"}:
        assert deb[(phase, "CM_H")] > deb[(phase, "CM_E")] > deb[(phase, "CM_L")]
        assert deb[(phase, "CM_E")] == pytest.approx(deb[(phase, "SBM_CONTROL")], abs=1.0)
