from __future__ import annotations
import csv
from collections import defaultdict
from pathlib import Path
import pytest
from adineh_v163.breeder_specs import BreederSpecResolver, BreederSpecError
VENDOR = Path(__file__).resolve().parents[2] / "vendor/adineh_v163"
ROOT = VENDOR / "overrides/package/core_engine"
BANK = VENDOR / "package/iran_ingredient_bank"
SPECS = ROOT / "data" / "breeder_nutrition_specs.csv"
def read_csv(path):
    with path.open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))
@pytest.fixture
def resolver():return BreederSpecResolver(SPECS)
def test_cobb500_digestible_amino_acid_catalogue_mapping_is_exact(resolver):
    expected={("MEDIUM_LARGE","STARTER"):[1.26,.48,.94,.21,.86,1.36,.96,.81,1.39],("MEDIUM_LARGE","GROWER1"):[1.16,.47,.88,.18,.78,1.25,.88,.75,1.28],("MEDIUM_LARGE","GROWER2"):[1.06,.44,.82,.19,.70,1.16,.81,.69,1.17],("MEDIUM_LARGE","FINISHER1"):[.96,.40,.74,.17,.62,1.05,.74,.63,1.06],("MEDIUM_LARGE","FINISHER2"):[.86,.35,.66,.15,.56,.95,.67,.57,.95],("SMALL","STARTER"):[1.26,.48,.94,.21,.86,1.36,.96,.81,1.39],("SMALL","GROWER1"):[1.16,.47,.88,.18,.78,1.25,.88,.75,1.28],("SMALL","GROWER2"):[1.08,.44,.83,.19,.71,1.18,.82,.70,1.19],("SMALL","FINISHER"):[1.04,.43,.80,.18,.67,1.13,.80,.69,1.14]}
    ids=["DIG_LYS","DIG_MET","DIG_MET_CYS","DIG_TRP","DIG_THR","DIG_ARG","DIG_VAL","DIG_ILE","DIG_LEU"]
    for (market,phase),values in expected.items():
        for nid,value in zip(ids,values):
            row=resolver.resolve("COBB_500",market,phase,nid,"2022")
            assert row["parsed_value"]==pytest.approx(value) and row["digestibility_system"]=="digestible_unspecified"
def test_soybean_variants_keep_origin_basis_and_energy_system_separate():
    rows=read_csv(BANK/"data"/"iran_studies"/"nutrient_observations.csv"); by=defaultdict(dict)
    for r in rows:
        if r["ingredient_id"] in {"SOYBEAN_MEAL_44","SOYBEAN_MEAL_46","SOYBEAN_MEAL_48"}:by[r["variant_id"]][r["analyte"]]=r
    g=by["SBM_48_FEEDTABLES"]; assert float(g["CP"]["value"])==pytest.approx(46.2) and g["CP"]["basis"]=="as-fed" and float(g["DM"]["value"])==pytest.approx(88) and g["AMEn_broiler"]["energy_system"]=="AMEn_BROILER"
    n=by["SBM_2026_NIRS"]; assert float(n["CP"]["value"])==pytest.approx(47.75) and n["CP"]["basis"]=="dry-matter" and float(n["DM"]["value"])==pytest.approx(89.99) and n["ME"]["energy_system"]=="AME_NIRS_REPORTED" and n["SID_AA_Lysine"]["digestibility_system"]=="SID_NIRS_REPORTED"
    for variant,value in {"SBM_BRAZIL_2018":47.3,"SBM_ARGENTINA_2018":46.2,"SBM_46_IRAN_2018":46.4}.items():assert float(by[variant]["CP"]["value"])==pytest.approx(value) and by[variant]["CP"]["basis"]=="as-reported"
    assert all(r["solver_eligible"].lower()=="false" for r in rows if r["ingredient_id"] in {"SOYBEAN_MEAL_44","SOYBEAN_MEAL_46","SOYBEAN_MEAL_48"})
def test_label_only_sbm44_is_not_treated_as_an_assayed_ingredient():
    variants=read_csv(BANK/"data"/"catalogs"/"ingredient_variants.csv"); obs=read_csv(BANK/"data"/"iran_studies"/"nutrient_observations.csv")
    assert any(v["variant_id"]=="SBM_44_LABEL" for v in variants) and not any(v["variant_id"]=="SBM_44_LABEL" for v in obs)
def test_hubbard_2026_study_replays_all_twelve_published_formula_arms():
    formulas=read_csv(BANK/"data"/"iran_studies"/"study_diet_formulations.csv"); validations=read_csv(BANK/"data"/"iran_studies"/"study_diet_validation.csv"); totals=defaultdict(float)
    for r in formulas:totals[(r["phase"],r["diet_arm"])]+=float(r["inclusion_pct"]); assert r["solver_eligible"].lower()=="false"
    assert len(totals)==12 and len(validations)==12 and all(abs(v-100)<=.02 for v in totals.values()) and all(r["status"]=="PASS_ROUNDING_TOLERANCE" for r in validations)
def test_hubbard_2026_deb_treatments_are_numerically_distinguishable():
    rows=read_csv(BANK/"data"/"iran_studies"/"study_diet_nutrients.csv"); deb={(r["phase"],r["diet_arm"]):float(r["value"]) for r in rows if r["measurement_type"]=="CALCULATED" and r["nutrient"]=="DEB"}
    for phase in {"STARTER_D1_10","GROWER_D11_22","FINISHER_D23_38"}:assert deb[(phase,"CM_H")]>deb[(phase,"CM_E")]>deb[(phase,"CM_L")] and deb[(phase,"CM_E")]==pytest.approx(deb[(phase,"SBM_CONTROL")],abs=1)
def test_cobb500_2026_published_recipe_mass_balance_is_not_auto_repaired():
    rows=read_csv(ROOT/"data"/"benchmark_diets"/"cobb500_phytogenic_ne_2026_formulations.csv"); totals=defaultdict(float)
    for r in rows:totals[r["phase"]]+=float(r["inclusion_pct"]); assert r["solver_eligible"].lower()=="false"
    assert len(rows)==60 and totals["STARTER"]==pytest.approx(99.998,abs=1e-6) and totals["GROWER"]==pytest.approx(100.055,abs=1e-6) and totals["FINISHER"]==pytest.approx(100.064,abs=1e-6)
    assert abs(totals["STARTER"]-100)<=.02 and abs(totals["GROWER"]-100)>.02 and abs(totals["FINISHER"]-100)>.02
def test_cobb500_2026_nirs_nutrients_preserve_non_sid_metadata():
    rows=read_csv(ROOT/"data"/"benchmark_diets"/"cobb500_phytogenic_ne_2026_nutrients.csv"); assert len(rows)==60 and all(r["solver_eligible"].lower()=="false" for r in rows)
    aa=[r for r in rows if r["nutrient_id"].startswith("DIG_")]; assert aa and all(r["digestibility_system"]=="digestible_unspecified" for r in aa)
    p=[r for r in rows if r["nutrient_id"]=="AVAILABLE_P"]; assert len(p)==3 and all(r["digestibility_system"]=="available_unspecified" for r in p)
    me=[r for r in rows if r["nutrient_id"]=="ME"]; assert len(me)==3 and all(r["energy_system"]=="AME" for r in me)
def test_cobb500_2026_soybean_grade_and_noncanonical_ingredients_are_not_guessed():
    rows=read_csv(ROOT/"data"/"benchmark_diets"/"cobb500_phytogenic_ne_2026_formulations.csv"); soy=[r for r in rows if r["source_ingredient_key"]=="SOYBEAN_MEAL_UNSPECIFIED"]
    assert len(soy)==3 and all(r["mapping_status"]=="UNMAPPED_GRADE_UNSPECIFIED" for r in soy) and any(r["mapping_status"]=="MISSING_CANONICAL_INGREDIENT" for r in rows)
def test_ross308_iranian_trial_replays_three_balanced_published_diets():
    rows=read_csv(ROOT/"data"/"benchmark_diets"/"ross308_iran_zinc_2024_formulations.csv"); totals=defaultdict(float)
    for r in rows:totals[r["phase"]]+=float(r["inclusion_pct"]); assert r["solver_eligible"].lower()=="false"
    assert len(rows)==36 and set(totals)=={"STARTER","GROWER","FINISHER"} and all(v==pytest.approx(100,abs=.02) for v in totals.values())
    soy=[r for r in rows if r["source_ingredient_key"]=="SOYBEAN_MEAL_UNSPECIFIED"]; assert len(soy)==3 and all(r["mapping_status"]=="UNMAPPED_GRADE_UNSPECIFIED" for r in soy)
def test_ross308_trial_metadata_cannot_be_promoted_to_sid_or_amen(resolver):
    rows=read_csv(ROOT/"data"/"benchmark_diets"/"ross308_iran_zinc_2024_nutrients.csv"); aa=[r for r in rows if r["nutrient_id"] in {"TOTAL_LYS","TOTAL_MET","TOTAL_MET_CYS","TOTAL_THR"}]
    assert len(aa)==12 and all(r["digestibility_system"]=="total" for r in aa)
    me=next(r for r in rows if r["nutrient_id"]=="ME"); ross=resolver.resolve("ROSS_BROILER_2022",">3.5kg","STARTER","ME","2022")
    assert me["energy_system"]=="AME" and ross["energy_system"]=="ME_WPSA" and all(r["solver_eligible"].lower()=="false" for r in rows)
def test_ross_cobb_hubbard_profiles_keep_distinct_amino_acid_semantics(resolver):
    ross=resolver.resolve("ROSS_BROILER_2022",">3.5kg","STARTER","SID_LYS","2022"); cob=resolver.resolve("COBB_500","MEDIUM_LARGE","STARTER","DIG_LYS","2022"); hub=resolver.resolve("HUBBARD_EFFICIENCY_PLUS","1.8-2.2kg","STARTER","DIG_LYS","2022")
    assert ross["digestibility_system"]=="SID" and cob["digestibility_system"]=="digestible_unspecified" and hub["digestibility_system"]=="digestible_unspecified"
    assert hub["energy_normalization_system"]=="ME" and hub["unit"]=="g/1000 kcal ME"
    assert float(ross["value"])==pytest.approx(1.32) and float(cob["value"])==pytest.approx(1.26) and float(hub["value"])==pytest.approx(4.23)


# Exhaustive source-versioned catalogue regression suite (2026-12-10)

ROSS_AA_PHASES = {
    "STARTER": ("0-10", 2975, [1.32, 1.00, .55, .88, 1.00, .88, 1.40, .21, 1.45], 23.0, .95, .50),
    "GROWER": ("11-24", 3050, [1.18, .92, .51, .79, .91, .80, 1.27, .19, 1.30], 21.5, .75, .42),
    "FINISHER1": ("25-39", 3100, [1.08, .86, .48, .72, .84, .75, 1.17, .17, 1.19], 19.5, .65, .36),
    "FINISHER2": ("40-51", 3125, [1.02, .82, .45, .68, .80, .70, 1.12, .16, 1.12], 18.0, .60, .34),
    "FINISHER3": ("52-market", 3150, [.96, .77, .42, .64, .77, .67, 1.08, .15, 1.06], 17.0, .55, .32),
}
ROSS_AA_AA_IDS = ["SID_LYS", "SID_MET_CYS", "SID_MET", "SID_THR", "SID_VAL", "SID_ILE", "SID_ARG", "SID_TRP", "SID_LEU"]
ROSS_AA_MARKETS = {
    "<2.0kg": ("1", ["STARTER", "GROWER", "FINISHER1"]),
    "2.0-3.5kg": ("2", ["STARTER", "GROWER", "FINISHER1", "FINISHER2"]),
    ">3.5kg": ("3", ["STARTER", "GROWER", "FINISHER1", "FINISHER2", "FINISHER3"]),
}
ROSS_AA_VITAMINS = {
    "ADDED_VIT_A": [13000, 11000, 10000, 10000, 10000],
    "ADDED_VIT_D3": [5000, 4500, 4000, 4000, 4000],
    "ADDED_VIT_E": [80, 65, 55, 55, 55],
    "ADDED_VIT_K": [4, 3.6, 3.2, 3.2, 3.2],
    "ADDED_B1": [5, 4, 3, 3, 3],
    "ADDED_B2": [9, 8, 7, 7, 7],
    "ADDED_NIACIN": [70, 65, 50, 50, 50],
    "ADDED_PANTOTHENIC": [25, 20, 15, 15, 15],
    "ADDED_B6": [5, 4, 3, 3, 3],
    "ADDED_BIOTIN": [.35, .28, .22, .22, .22],
    "ADDED_FOLIC_ACID": [2.5, 2.0, 1.8, 1.8, 1.8],
    "ADDED_B12": [.02, .018, .016, .016, .016],
}
ROSS_AA_TRACE = {"ADDED_CU": 16, "ADDED_I": 1.25, "ADDED_FE": 20, "ADDED_MN": 120, "ADDED_SE": .30, "ADDED_ZN": 120}


def _exact(resolver, strain, market, phase, nutrient, version="2022", table=None):
    return resolver.resolve(strain, market, phase, nutrient, version, table)


def test_every_breeder_catalogue_row_roundtrips_without_implicit_fallback(resolver):
    assert len(resolver.rows) == 1913
    for original in resolver.rows:
        resolved = _exact(
            resolver, original["strain_product_id"], original["market_weight_class"],
            original["phase"], original["nutrient_id"], original["source_version"],
            original.get("source_table") or None,
        )
        assert resolved["source_id"] == original["source_id"]
        assert resolved["source_locator"] == original["source_locator"]
        assert resolved["value"] == original["value"]
        assert resolved["parsed_value"] == resolver.parse_numeric_value(original["value"])
        assert resolved["production_eligible"] is False
        assert resolved["evidence_class"] == "BREEDER_RECOMMENDATION"


def test_registry_covers_exactly_seven_numeric_breeder_profiles_and_blocks_unintegrated_variants(resolver):
    registry = read_csv(ROOT / "data" / "strain_product_registry.csv")
    registered = {r["strain_product_id"]: r for r in registry}
    numeric = {r["strain_product_id"] for r in resolver.rows}
    assert numeric == {
        "ROSS_BROILER_2022", "ARBOR_ACRES_BROILER_2022", "COBB_500", "COBB_700",
        "HUBBARD_EFFICIENCY_PLUS", "ARIAN_BROILER", "COBB_800",
    }
    assert "INDIAN_RIVER" in registered and "INDIAN_RIVER" not in numeric
    assert all(r["proxy_allowed"].lower() == "false" for r in registry)
    for product_id in set(registered) - numeric:
        with pytest.raises(BreederSpecError):
            _exact(resolver, product_id, "MEDIUM_LARGE", "STARTER", "SID_LYS", registered[product_id]["source_version"])
    # These are intentionally not aliases of their nearest related commercial line.
    for product_id in ("ROSS_308", "ROSS_308_AP", "ROSS_708",
                       "COBB_MVx500", "HUBBARD_EDGE", "HUBBARD_REDBRO", "HUBBARD_MINI"):
        assert product_id not in numeric


def test_ross_and_arbor_acres_all_weight_classes_and_all_phases_match_2022_tables(resolver):
    for strain, expected_source in (
        ("ROSS_BROILER_2022", "AVIAGEN_ROSS_2022"),
        ("ARBOR_ACRES_BROILER_2022", "AVIAGEN_ARBOR_ACRES_2022"),
    ):
        for market, (table, phases) in ROSS_AA_MARKETS.items():
            for phase in phases:
                age, me, aa, cp, ca, avp = ROSS_AA_PHASES[phase]
                group = [r for r in resolver.rows if r["strain_product_id"] == strain
                         and r["market_weight_class"] == market and r["phase"] == phase]
                assert len(group) == 37
                assert {r["source_table"] for r in group} == {table}
                assert {r["source_id"] for r in group} == {expected_source}
                assert {r["age_days"] for r in group} == {
                    "25-market" if market == "<2.0kg" and phase == "FINISHER1" else
                    "40-market" if market == "2.0-3.5kg" and phase == "FINISHER2" else age
                }
                energy = _exact(resolver, strain, market, phase, "AMEN", table=table)
                assert float(energy["value"]) == pytest.approx(me)
                assert energy["energy_system"] == "AMEn"
                assert energy["nutrient_system"] == "AMEn"
                assert energy["constraint_type"] == "TARGET"
                for nutrient, value in zip(ROSS_AA_AA_IDS, aa):
                    row = _exact(resolver, strain, market, phase, nutrient, table=table)
                    assert float(row["value"]) == pytest.approx(value)
                    assert row["digestibility_system"] == "SID"
                    assert row["nutrient_system"] == "SID"
                protein = _exact(resolver, strain, market, phase, "CRUDE_PROTEIN", table=table)
                assert float(protein["value"]) == pytest.approx(cp)
                assert protein["constraint_type"] == "MONITOR"
                assert _exact(resolver, strain, market, phase, "TOTAL_CA", table=table)["parsed_value"] == pytest.approx(ca)
                p = _exact(resolver, strain, market, phase, "AVAILABLE_P", table=table)
                assert p["parsed_value"] == pytest.approx(avp)
                assert p["digestibility_system"] == "available_classical"
                for nutrient, expected_range in {
                    "MG": (.05, .30), "NA": (.18, .23), "CL": (.18, .23), "K": (.60, .90)
                }.items():
                    assert _exact(resolver, strain, market, phase, nutrient, table=table)["parsed_value"] == pytest.approx(expected_range)
                for nutrient, expected_value in ROSS_AA_TRACE.items():
                    assert float(_exact(resolver, strain, market, phase, nutrient, table=table)["value"]) == pytest.approx(expected_value)
                phase_index = list(ROSS_AA_PHASES).index(phase)
                for nutrient, expected_values in ROSS_AA_VITAMINS.items():
                    assert float(_exact(resolver, strain, market, phase, nutrient, table=table)["value"]) == pytest.approx(expected_values[phase_index])
                choline = [1700, 1600, 1500, 1450, 1450][phase_index]
                linoleic = [1.25, 1.20, 1.00, 1.00, 1.00][phase_index]
                assert float(_exact(resolver, strain, market, phase, "CHOLINE", table=table)["value"]) == pytest.approx(choline)
                assert float(_exact(resolver, strain, market, phase, "LINOLEIC_ACID", table=table)["value"]) == pytest.approx(linoleic)


def test_ross_small_market_finisher_is_open_ended_and_resolves_after_day_39(resolver):
    for strain in ("ROSS_BROILER_2022", "ARBOR_ACRES_BROILER_2022"):
        row = resolver.resolve_by_age(strain, "<2.0kg", 45, "SID_LYS", "2022")
        assert row["phase"] == "FINISHER1"
        assert row["age_days"] == "25-market"
        assert row["age_min_day"] == "25" and row["age_max_day"] == ""


COBB_AA_IDS = ["DIG_LYS", "DIG_MET", "DIG_MET_CYS", "DIG_TRP", "DIG_THR", "DIG_ARG", "DIG_VAL", "DIG_ILE", "DIG_LEU"]
COBB_EXPECTED = {
    "MEDIUM_LARGE": {
        "STARTER": (2900, [1.26,.48,.94,.21,.86,1.36,.96,.81,1.39], (21,22), .96, .58, 1.20),
        "GROWER1": (2950, [1.16,.47,.88,.18,.78,1.25,.88,.75,1.28], (19,20), .80, .40, 1.20),
        "GROWER2": (3050, [1.06,.44,.82,.19,.70,1.16,.81,.69,1.17], (18,19), .74, .37, 1.00),
        "FINISHER1": (3100, [.96,.40,.74,.17,.62,1.05,.74,.63,1.06], (17,18), .72, .36, 1.00),
        "FINISHER2": (3150, [.86,.35,.66,.15,.56,.95,.67,.57,.95], (17,18), .68, .34, 1.00),
    },
    "SMALL": {
        "STARTER": (2900, [1.26,.48,.94,.21,.86,1.36,.96,.81,1.39], (21,22), .96, .54, 1.20),
        "GROWER1": (2950, [1.16,.47,.88,.18,.78,1.25,.88,.75,1.28], (19,20), .80, .40, 1.20),
        "GROWER2": (3020, [1.08,.44,.83,.19,.71,1.18,.82,.70,1.19], (18,19), .74, .37, 1.00),
        "FINISHER": (3100, [1.04,.43,.80,.18,.67,1.13,.80,.69,1.14], (17,18), .72, .36, 1.00),
    },
}


def test_cobb500_all_phases_and_both_market_classes_match_2022_supplement(resolver):
    for market, phases in COBB_EXPECTED.items():
        for phase, (me, aa, cp, ca, avp, linoleic) in phases.items():
            group = [r for r in resolver.rows if r["strain_product_id"] == "COBB_500"
                     and r["market_weight_class"] == market and r["phase"] == phase]
            assert len(group) == 17
            energy = _exact(resolver, "COBB_500", market, phase, "AMEN")
            assert float(energy["value"]) == pytest.approx(me)
            assert energy["energy_system"] == "AMEn"
            assert energy["nutrient_system"] == "AMEn"
            for nutrient, value in zip(COBB_AA_IDS, aa):
                row = _exact(resolver, "COBB_500", market, phase, nutrient)
                assert float(row["value"]) == pytest.approx(value)
                assert row["digestibility_system"] == "digestible_unspecified"
            assert _exact(resolver, "COBB_500", market, phase, "CRUDE_PROTEIN")["parsed_value"] == pytest.approx(cp)
            assert _exact(resolver, "COBB_500", market, phase, "TOTAL_CA")["parsed_value"] == pytest.approx(ca)
            p = _exact(resolver, "COBB_500", market, phase, "AVAILABLE_P")
            assert float(p["value"]) == pytest.approx(avp)
            assert p["digestibility_system"] == "available_cobb_unspecified"
            for nutrient, expected in {"NA":(.16,.23), "CL":(.16,.30), "K":(.60,.95)}.items():
                assert _exact(resolver, "COBB_500", market, phase, nutrient)["parsed_value"] == pytest.approx(expected)
            assert float(_exact(resolver, "COBB_500", market, phase, "LINOLEIC_ACID")["value"]) == pytest.approx(linoleic)


def test_cobb500_open_ended_phase_boundaries_are_not_silently_extrapolated(resolver):
    assert resolver.resolve_by_age("COBB_500", "SMALL", 30, "DIG_LYS", "2022")["phase"] == "FINISHER"
    assert resolver.resolve_by_age("COBB_500", "MEDIUM_LARGE", 51, "DIG_LYS", "2022")["phase"] == "FINISHER2"
    with pytest.raises(BreederSpecError):
        resolver.resolve_by_age("COBB_500", "SMALL", 29, "DIG_LYS", "2022")
    with pytest.raises(BreederSpecError):
        resolver.resolve_by_age("COBB_500", "MEDIUM_LARGE", 50, "DIG_LYS", "2022")


def test_cobb500_table10_supplement_is_shared_but_not_a_legal_maximum(resolver):
    rows = [r for r in resolver.rows if r["strain_product_id"] == "COBB_500" and r["source_table"] == "10"]
    assert len(rows) == 60
    assert {r["market_weight_class"] for r in rows} == {"ALL_MARKETS"}
    assert all("legal maximum" in r["notes"] for r in rows)
    assert all(r["constraint_type"] == "ADDED_MICRONUTRIENT" for r in rows)


HUBBARD_PHASES = {
    "STARTER": ("0-10", (2850,3000), {
        "LYS":(4.69,4.23),"MET":(1.88,1.69),"MET_CYS":(3.56,3.17),"VAL":(3.65,3.21),
        "ILE":(3.12,2.75),"ARG":(5.04,4.44),"TRP":(.79,.68),"THR":(3.16,2.75)},
        (75,77),(3.27,3.43),(1.60,1.65),(.52,.75),(.52,.80)),
    "GROWER": ("10-22", (2850,3050), {
        "LYS":(4.16,3.70),"MET":(1.70,1.52),"MET_CYS":(3.20,2.81),"VAL":(3.27,2.85),
        "ILE":(2.81,2.44),"ARG":(4.50,3.91),"TRP":(.69,.59),"THR":(2.81,2.44)},
        (66,68),(2.85,3.05),(1.45,1.50),(.50,.65),(.50,.70)),
    "FINISHER": ("22-end", (2850,3200), {
        "LYS":(3.60,3.21),"MET":(1.51,1.35),"MET_CYS":(2.81,2.47),"VAL":(2.88,2.50),
        "ILE":(2.47,2.15),"ARG":(3.94,3.43),"TRP":(.63,.55),"THR":(2.47,2.15)},
        (59.5,62.5),(2.49,2.67),(1.23,1.31),(.48,.57),(.50,.70)),
    "FINISHER2": ("38-end", (2850,3200), {
        "LYS":(3.41,3.00),"MET":(1.47,1.29),"MET_CYS":(2.66,2.34),"VAL":(2.72,2.37),
        "ILE":(2.34,2.04),"ARG":(3.72,3.24),"TRP":(.59,.51),"THR":(2.34,2.04)},
        (57.5,60),(2.28,2.46),(1.14,1.23),(.48,.57),(.50,.70)),
}


def test_hubbard_efficiency_plus_all_phases_markets_and_me_normalization(resolver):
    for phase, spec in HUBBARD_PHASES.items():
        age, me, aas, cp, ca, avp, na, cl = spec
        markets = ("1.8-2.2kg", "2.2-3.0kg") if phase != "FINISHER2" else ("2.2-3.0kg",)
        for market in markets:
            group = [r for r in resolver.rows if r["strain_product_id"] == "HUBBARD_EFFICIENCY_PLUS"
                     and r["market_weight_class"] == market and r["phase"] == phase]
            assert len(group) == 22
            energy = _exact(resolver, "HUBBARD_EFFICIENCY_PLUS", market, phase, "ME")
            assert energy["parsed_value"] == pytest.approx(me)
            assert energy["energy_system"] == "ME"
            for aa, (total, digestible) in aas.items():
                t = _exact(resolver, "HUBBARD_EFFICIENCY_PLUS", market, phase, "TOTAL_" + aa)
                d = _exact(resolver, "HUBBARD_EFFICIENCY_PLUS", market, phase, "DIG_" + aa)
                assert float(t["value"]) == pytest.approx(total)
                assert float(d["value"]) == pytest.approx(digestible)
                assert t["digestibility_system"] == "total"
                assert d["digestibility_system"] == "digestible_unspecified"
                assert t["unit"] == d["unit"] == "g/1000 kcal ME"
                assert t["energy_normalization_system"] == d["energy_normalization_system"] == "ME"
                assert t["basis"] == d["basis"] == "per 1000 kcal ME"
            for nutrient, expected in {
                "CRUDE_PROTEIN":cp, "TOTAL_CA":ca, "AVAILABLE_P":avp, "NA":na, "CL":cl
            }.items():
                row = _exact(resolver, "HUBBARD_EFFICIENCY_PLUS", market, phase, nutrient)
                assert row["parsed_value"] == pytest.approx(expected)
                assert row["unit"] == "g/1000 kcal ME"
                assert row["energy_normalization_system"] == "ME"
            assert _exact(resolver, "HUBBARD_EFFICIENCY_PLUS", market, phase, "AVAILABLE_P")["digestibility_system"] == "available_hubbard_unspecified"
    assert BreederSpecResolver.hubbard_g_per_1000kcal_to_g_per_kg(4.23, 3000) == pytest.approx(12.69)
    assert BreederSpecResolver.hubbard_g_per_1000kcal_to_g_per_kg(3.70, 3050) == pytest.approx(11.285)


def test_hubbard_age_boundary_overlaps_require_explicit_reconciliation(resolver):
    with pytest.raises(BreederSpecError, match="overlapping source age ranges"):
        resolver.resolve_by_age("HUBBARD_EFFICIENCY_PLUS", "1.8-2.2kg", 10, "DIG_LYS", "2022")
    with pytest.raises(BreederSpecError, match="overlapping source age ranges"):
        resolver.resolve_by_age("HUBBARD_EFFICIENCY_PLUS", "2.2-3.0kg", 38, "DIG_LYS", "2022")


def test_arian_all_four_source_tables_keep_their_own_aa_and_energy_semantics(resolver):
    rows = [r for r in resolver.rows if r["strain_product_id"] == "ARIAN_BROILER"]
    assert len(rows) == 208
    assert {str(r["source_table"]) for r in rows} == {"15", "16", "17", "18"}
    assert {r["source_version"] for r in rows} == {"1399"}
    assert {r["market_weight_class"] for r in rows} == {"NOT_SPECIFIED"}
    assert {r["nutrient_system"] for r in rows if r["nutrient_id"].startswith("DIG_")} == {
        "DIGESTIBLE_UNSPECIFIED", "DIGESTIBLE_UNSPECIFIED_RATIO_TO_LYS"
    }
    lys = _exact(resolver, "ARIAN_BROILER", "NOT_SPECIFIED", "STARTER", "DIG_LYS", "1399", "15")
    assert float(lys["value"]) == pytest.approx(1.18)
    assert lys["digestibility_system"] == "digestible_unspecified"
    assert lys["energy_system"] == "not_applicable"
    me = _exact(resolver, "ARIAN_BROILER", "NOT_SPECIFIED", "STARTER", "ME", "1399", "15")
    assert float(me["value"]) == pytest.approx(2870)
    assert me["energy_system"] == "ME_UNSPECIFIED"
    ratio = _exact(resolver, "ARIAN_BROILER", "NOT_SPECIFIED", "STARTER", "DIG_MET_CYS_RATIO", "1399", "16")
    assert float(ratio["value"]) == pytest.approx(75)
    assert ratio["ratio_reference_system"] == "DIGESTIBLE_LYSINE"
    table17 = _exact(resolver, "ARIAN_BROILER", "NOT_SPECIFIED", "STARTER", "DIG_MET_CYS", "1399", "17")
    assert float(table17["value"]) == pytest.approx(.88)
    assert table17["digestibility_system"] == "digestible_unspecified"
    vitamin = _exact(resolver, "ARIAN_BROILER", "NOT_SPECIFIED", "FINISHER_35_42", "ADDED_VIT_A", "1399", "18")
    assert float(vitamin["value"]) == pytest.approx(9000)


def test_arian_overlapping_phase_labels_are_resolved_by_nutrient_source_not_guessed(resolver):
    # Table 15 has digestible lysine for 36-45 d; Table 17 has CP for 35-42 d.
    # Both phases are active on day 36, but the nutrient records are not duplicates.
    cp = resolver.resolve_by_age("ARIAN_BROILER", "NOT_SPECIFIED", 36, "CRUDE_PROTEIN", "1399")
    lys = resolver.resolve_by_age("ARIAN_BROILER", "NOT_SPECIFIED", 36, "DIG_LYS", "1399")
    assert cp["source_table"] == "17" and cp["age_days"] == "35-42"
    assert lys["source_table"] == "15" and lys["age_days"] == "36-45"
    with pytest.raises(BreederSpecError, match="do not extrapolate"):
        resolver.resolve_by_age("ARIAN_BROILER", "NOT_SPECIFIED", 43, "CRUDE_PROTEIN", "1399")


def test_wrong_profile_phase_version_market_or_nutrient_never_falls_back(resolver):
    invalid = [
        ("ROSS_308", ">3.5kg", "STARTER", "SID_LYS", "2022"),
        ("ROSS_BROILER_2022", "MEDIUM_LARGE", "STARTER", "SID_LYS", "2022"),
        ("ROSS_BROILER_2022", ">3.5kg", "PRESTARTER", "SID_LYS", "2022"),
        ("ROSS_BROILER_2022", ">3.5kg", "STARTER", "DIG_LYS", "2022"),
        ("ROSS_BROILER_2022", ">3.5kg", "STARTER", "SID_LYS", "2021"),
    ]
    for args in invalid:
        with pytest.raises(BreederSpecError):
            _exact(resolver, *args)
    with pytest.raises(BreederSpecError, match="source_version is mandatory"):
        resolver.resolve("ROSS_BROILER_2022", ">3.5kg", "STARTER", "SID_LYS")


COBB700_PHASES = {
    "STARTER": ("0-14",2977,21,[1.26,.50,.94,.21,.86,1.32,.93,.83],.94,.47),
    "GROWER": ("15-27",3032,20,[1.16,.46,.87,.19,.79,1.22,.87,.78],.84,.42),
    "FINISHER1": ("28-38",3131,19,[1.08,.43,.83,.17,.73,1.13,.83,.72],.74,.37),
    "FINISHER2": ("39-51",3164,18,[1.00,.42,.78,.17,.69,1.05,.78,.68],.72,.36),
    "FINISHER3": (">52",3197,17,[.94,.40,.74,.17,.65,.99,.73,.64],.70,.35),
}
COBB700_AA_IDS = ["SID_LYS","SID_MET","SID_MET_CYS","SID_TRP","SID_THR","SID_ARG","SID_VAL","SID_ILE"]
COBB700_RATIO_IDS = ["SID_LYS_RATIO","SID_MET_RATIO","SID_MET_CYS_RATIO","SID_TRP_RATIO","SID_THR_RATIO","SID_ARG_RATIO","SID_VAL_RATIO","SID_ILE_RATIO"]
COBB700_RATIOS = {
    "STARTER":[100,40,75,16,68,105,74,66],
    "GROWER":[100,40,77,16,68,105,77,67],
    "FINISHER1":[100,42,78,17,69,105,78,68],
    "FINISHER2":[100,43,79,18,69,105,78,68],
    "FINISHER3":[100,40,75,16,68,105,75,67],
}


def test_cobb700_all_five_phases_match_2024_official_supplement(resolver):
    for phase,(age,me,cp,aa,ca,avp) in COBB700_PHASES.items():
        group=[r for r in resolver.rows if r["strain_product_id"]=="COBB_700" and r["market_weight_class"]=="ALL_MARKETS" and r["phase"]==phase and "PDF p.7" in r["source_locator"]]
        assert len(group)==16
        assert {r["source_id"] for r in group}=={"COBB_700_2024"}
        assert {r["source_version"] for r in group}=={"2024"}
        energy=_exact(resolver,"COBB_700","ALL_MARKETS",phase,"AMEN","2024")
        assert float(energy["value"])==pytest.approx(me) and energy["energy_system"]=="AMEn"
        assert float(_exact(resolver,"COBB_700","ALL_MARKETS",phase,"CRUDE_PROTEIN","2024")["value"])==pytest.approx(cp)
        for nutrient,value in zip(COBB700_AA_IDS,aa):
            row=_exact(resolver,"COBB_700","ALL_MARKETS",phase,nutrient,"2024")
            assert float(row["value"])==pytest.approx(value)
            assert row["digestibility_system"]=="SID" and row["nutrient_system"]=="SID"
        assert float(_exact(resolver,"COBB_700","ALL_MARKETS",phase,"TOTAL_CA","2024")["value"])==pytest.approx(ca)
        p=_exact(resolver,"COBB_700","ALL_MARKETS",phase,"AVAILABLE_P","2024")
        assert float(p["value"])==pytest.approx(avp) and p["digestibility_system"]=="available_cobb_unspecified"
        assert _exact(resolver,"COBB_700","ALL_MARKETS",phase,"NA","2024")["parsed_value"]==pytest.approx((.15,.24))
        assert _exact(resolver,"COBB_700","ALL_MARKETS",phase,"CL","2024")["parsed_value"]==pytest.approx((.15,.28))
        assert float(_exact(resolver,"COBB_700","ALL_MARKETS",phase,"K","2024")["value"])==pytest.approx(.60)
        assert float(_exact(resolver,"COBB_700","ALL_MARKETS",phase,"LINOLEIC_ACID","2024")["value"])==pytest.approx(1.0)
        ratios=[r for r in resolver.rows if r["strain_product_id"]=="COBB_700" and r["phase"]==phase and "PDF p.9" in r["source_locator"]]
        assert len(ratios)==8
        for nutrient,value in zip(COBB700_RATIO_IDS,COBB700_RATIOS[phase]):
            row=_exact(resolver,"COBB_700","ALL_MARKETS",phase,nutrient,"2024")
            assert float(row["value"])==pytest.approx(value)
            assert row["digestibility_system"]=="SID"
            assert row["ratio_reference_system"]=="DIGESTIBLE_LYSINE"
            assert row["constraint_type"]=="RATIO"


def test_cobb700_per_tonne_micronutrient_page8_conversion_and_scope(resolver):
    rows=[r for r in resolver.rows if r["strain_product_id"]=="COBB_700" and "PDF p.8" in r["source_locator"]]
    assert len(rows)==60
    assert {r["market_weight_class"] for r in rows}=={"ALL_MARKETS"}
    assert all("per-tonne" in r["notes"] and "not a legal maximum" in r["notes"] for r in rows)
    assert float(_exact(resolver,"COBB_700","ALL_MARKETS","STARTER","ADDED_VIT_A","2024")["value"])==pytest.approx(11500)
    assert float(_exact(resolver,"COBB_700","ALL_MARKETS","GROWER_ANY","ADDED_CHOLINE","2024")["value"])==pytest.approx(500)
    assert float(_exact(resolver,"COBB_700","ALL_MARKETS","FINISHER_ANY","ADDED_SE","2024")["value"])==pytest.approx(.3)


def test_cobb700_open_ended_finisher3_is_not_used_on_day_52(resolver):
    assert resolver.resolve_by_age("COBB_700","ALL_MARKETS",53,"SID_LYS","2024")["phase"]=="FINISHER3"
    with pytest.raises(BreederSpecError):
        resolver.resolve_by_age("COBB_700","ALL_MARKETS",52,"SID_LYS","2024")


def test_aviagen_2025_energy_interpretation_is_amen_not_me_wpsa(resolver):
    rows = [
        r for r in resolver.rows
        if r["strain_product_id"] in {"ROSS_BROILER_2022", "ARBOR_ACRES_BROILER_2022"}
        and r["source_version"] == "2022"
        and r["nutrient_id"] == "AMEN"
    ]
    assert len(rows) == 24
    assert all(r["energy_system"] == "AMEn" and r["nutrient_system"] == "AMEn" for r in rows)
    assert all("2025 supplement p.4" in r["source_locator"] for r in rows)
    assert all("WPSA 1989" in r["notes"] for r in rows)


def test_aviagen_2025_ideal_aa_ratios_are_lysine_relative_guidance(resolver):
    rows = [
        r for r in resolver.rows
        if r["source_id"] in {"AVIAGEN_ROSS_2025_SUPPLEMENT", "AVIAGEN_ARBOR_ACRES_2025_SUPPLEMENT"}
    ]
    assert len(rows) == 90
    assert {r["source_version"] for r in rows} == {"2025"}
    assert {r["phase"] for r in rows} == {
        "AGE_0_10", "AGE_11_24", "AGE_25_39", "AGE_40_51", "AGE_52_PLUS"
    }
    assert {r["nutrient_id"] for r in rows} == {
        "SID_LYS_RATIO", "SID_MET_RATIO", "SID_MET_CYS_RATIO", "SID_THR_RATIO",
        "SID_VAL_RATIO", "SID_ILE_RATIO", "SID_ARG_RATIO", "SID_TRP_RATIO", "SID_LEU_RATIO"
    }
    assert all(r["basis"] == "ratio_to_digestible_lysine" for r in rows)
    assert all(r["ratio_reference_system"] == "DIGESTIBLE_LYSINE" for r in rows)
    assert all(r["constraint_type"] == "RATIO" for r in rows)
    assert all(r["energy_system"] == "not_applicable" for r in rows)
    assert all("not an independent absolute minimum" in r["notes"] for r in rows)


def test_cobb800_2026_five_phase_numeric_profile_and_source_semantics(resolver):
    phases = {
        "STARTER": (0, 14, 3010, 1.32, 0.96, 0.58, 1700),
        "GROWER1": (15, 29, 3054, 1.22, 0.80, 0.40, 1600),
        "GROWER2": (30, 39, 3098, 1.11, 0.74, 0.37, 1500),
        "FINISHER1": (40, 49, 3119, 0.98, 0.68, 0.34, 1400),
        "FINISHER2": (51, None, 3130, 0.84, 0.64, 0.32, 1400),
    }
    rows = [r for r in resolver.rows if r["strain_product_id"] == "COBB_800"]
    assert len(rows) == 180
    assert {r["source_version"] for r in rows} == {"2026-05"}
    for phase, (age_min, age_max, energy_value, lys, ca, avp, choline) in phases.items():
        energy = _exact(resolver, "COBB_800", "ALL_MARKETS", phase, "AMEN", "2026-05")
        assert float(energy["value"]) == pytest.approx(energy_value)
        assert energy["energy_system"] == "AMEn"
        assert energy["nutrient_system"] == "AMEn"
        lysine = _exact(resolver, "COBB_800", "ALL_MARKETS", phase, "DIG_LYS", "2026-05")
        assert float(lysine["value"]) == pytest.approx(lys)
        assert lysine["digestibility_system"] == "digestible_unspecified"
        assert _exact(resolver, "COBB_800", "ALL_MARKETS", phase, "TOTAL_CA", "2026-05")["parsed_value"] == pytest.approx(ca)
        p = _exact(resolver, "COBB_800", "ALL_MARKETS", phase, "AVAILABLE_P", "2026-05")
        assert p["parsed_value"] == pytest.approx(avp)
        assert p["digestibility_system"] == "available_unspecified"
        assert float(_exact(resolver, "COBB_800", "ALL_MARKETS", phase, "CHOLINE", "2026-05")["value"]) == pytest.approx(choline)
        assert energy["age_min_day"] == str(age_min)
        assert energy["age_max_day"] == ("" if age_max is None else str(age_max))
    electrolyte_phases = {
        r["phase"] for r in rows if r["nutrient_id"] in {"NA", "CL", "K"}
    }
    assert electrolyte_phases == {"GROWER2"}
    assert resolver.resolve_by_age("COBB_800", "ALL_MARKETS", 51, "AMEN", "2026-05")["phase"] == "FINISHER2"
    with pytest.raises(BreederSpecError):
        resolver.resolve_by_age("COBB_800", "ALL_MARKETS", 50, "AMEN", "2026-05")


def test_cobb800_digestible_lysine_ratios_and_added_micros_are_not_solver_minima(resolver):
    ratios = [
        r for r in resolver.rows
        if r["strain_product_id"] == "COBB_800" and r["constraint_type"] == "RATIO"
    ]
    assert len(ratios) == 45
    assert all(r["ratio_reference_system"] == "DIGESTIBLE_LYSINE" for r in ratios)
    assert all(r["basis"] == "ratio_to_digestible_lysine" for r in ratios)
    assert all(r["energy_system"] == "not_applicable" for r in ratios)

    micros = [
        r for r in resolver.rows
        if r["strain_product_id"] == "COBB_800" and r["constraint_type"] == "ADDED_MICRONUTRIENT"
    ]
    assert len(micros) == 57
    assert all(r["production_eligible"] is False for r in micros)
    assert all("not a legal maximum" in r["notes"] for r in micros)
    mn = _exact(resolver, "COBB_800", "ALL_MARKETS", "STARTER", "ADDED_MN", "2026-05")
    assert float(mn["value"]) == pytest.approx(100)
    assert mn["unit"] == "mg/kg feed"
    assert "g/1000 kg" in mn["notes"]
