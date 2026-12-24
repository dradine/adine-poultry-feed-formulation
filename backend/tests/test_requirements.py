from __future__ import annotations

import pytest

from adineh.requirements import RequirementContext, eligible_requirement_ids, profiles_for_exact_analysis, resolve_requirements

HASH = "a" * 64


def profile(pid, evidence, strain, scope, values, source="BREEDER", version="2022", priority=10):
    return {
        "requirement_profile_id": pid,
        "evidence_class": evidence,
        "strain_profile_id": strain,
        "scope": scope,
        "values": values,
        "source_id": source,
        "source_version": version,
        "source_hash": HASH,
        "approval_status": "approved",
        "policy_label": pid,
        "priority": priority,
    }


def row(nutrient, value, *, age_min=None, age_max=None, bw_min=None, bw_max=None,
        digestibility="SID", unit="%"):
    return {
        "nutrient_id": nutrient, "lower_value": value, "target_value": None,
        "age_day_min": age_min, "age_day_max": age_max,
        "bw_g_min": bw_min, "bw_g_max": bw_max,
        "unit": unit, "basis": "as_fed",
        "digestibility_system": digestibility, "energy_system": None,
        "source_locator": "Table 2, page 2",
    }


def test_exact_breeder_value_precedes_applicable_nasem():
    breeder = profile(
        "ROSS_2022", "breeder_recommendation", "ROSS_308",
        {"bird_class": "broiler", "sex_basis": "any",
         "market_weight_min_g": 2000, "market_weight_max_g": 3500},
        [row("SID_LYSINE", 1.18, age_min=11, age_max=24)],
        source="ROSS_NUTRITION_2022", version="2022", priority=10,
    )
    nasem = profile(
        "NASEM_14_3", "NASEM_minimum", "ROSS_308",
        {"strain_profile_ids": ["ROSS_308", "COBB500"], "sex_basis": ["male"],
         "requires_live_weight": True, "bw_g_min": 0, "bw_g_max": 4300},
        [row("SID_LYSINE", 1.09, bw_min=601, bw_max=1600)],
        source="NASEM14_3", version="2026", priority=20,
    )
    # Both sources are eligible for this male Ross 308 bird; breeder has precedence.
    ctx = RequirementContext(
        "ROSS_308", "male", 21, target_market_weight_g=2800, live_weight_g=1200
    )
    result = resolve_requirements(
        context=ctx, required_nutrients=["SID_LYSINE"],
        breeder_profiles=[breeder], nasem_profiles=[nasem],
    )
    assert result.status == "READY_BREEDER_PROFILE"
    assert result.decisions[0].value == 1.18
    assert result.decisions[0].source_id == "ROSS_NUTRITION_2022"
    assert result.decisions[0].evidence_class == "breeder_recommendation"


def test_nasem_fills_only_nutrients_missing_from_breeder_profile():
    breeder = profile(
        "ROSS_2022", "breeder_recommendation", "ROSS_308",
        {"bird_class": "broiler", "sex_basis": "any"},
        [row("SID_LYSINE", 1.18, age_min=11, age_max=24)],
        source="ROSS_NUTRITION_2022", version="2022",
    )
    nasem = profile(
        "NASEM_14_3", "NASEM_minimum", "ROSS_308",
        {"strain_profile_ids": ["ROSS_308", "COBB500"], "sex_basis": ["male"],
         "requires_live_weight": True, "bw_g_min": 0, "bw_g_max": 4300},
        [row("SID_MET", 0.42, bw_min=601, bw_max=1600)],
        source="NASEM14_3", version="2026",
    )
    result = resolve_requirements(
        context=RequirementContext("ROSS_308", "male", 21, live_weight_g=1200),
        required_nutrients=["SID_LYSINE", "SID_MET"],
        breeder_profiles=[breeder], nasem_profiles=[nasem],
    )
    assert result.status == "READY_MIXED_WITH_PROVENANCE"
    assert [item.source_id for item in result.decisions] == ["ROSS_NUTRITION_2022", "NASEM14_3"]
    assert result.decisions[0].evidence_class == "breeder_recommendation"
    assert result.decisions[1].evidence_class == "NASEM_minimum"
    assert any("SID_MET" in warning and "NASEM fallback" in warning for warning in result.warnings)


@pytest.mark.parametrize("strain", ["ROSS_308", "ROSS_708", "ARBOR_ACRES_PLUS"])
def test_breeder_ambiguous_2000g_market_weight_boundary_is_blocked(strain):
    profiles = [
        profile("TABLE_1", "breeder_recommendation", strain,
                {"bird_class":"broiler","sex_basis":"as_hatched","market_weight_min_g":0,"market_weight_max_g":2000,
                 "blocked_market_weight_g_values":[2000]},
                [row("SID_LYSINE",1.3,age_min=1,age_max=10)], priority=10),
        profile("TABLE_2", "breeder_recommendation", strain,
                {"bird_class":"broiler","sex_basis":"as_hatched","market_weight_min_g":2001,"market_weight_max_g":3500,
                 "blocked_market_weight_g_values":[2000]},
                [row("SID_LYSINE",1.2,age_min=1,age_max=10)], priority=20),
        profile("TABLE_3", "breeder_recommendation", strain,
                {"bird_class":"broiler","sex_basis":"as_hatched","market_weight_min_g":3501,
                 "blocked_market_weight_g_values":[2000]},
                [row("SID_LYSINE",1.1,age_min=1,age_max=10)], priority=30),
    ]
    ambiguous = resolve_requirements(
        context=RequirementContext(strain,"as_hatched",5,target_market_weight_g=2000),
        required_nutrients=["SID_LYSINE"], breeder_profiles=profiles,
    )
    assert ambiguous.status == "BLOCKED_MISSING_REQUIREMENTS"
    assert ambiguous.missing_nutrients == ("SID_LYSINE",)

    expected = [(2001, "TABLE_2", 1.2), (3500, "TABLE_2", 1.2),
                (3501, "TABLE_3", 1.1)]
    for weight, profile_id, value in expected:
        result = resolve_requirements(
            context=RequirementContext(strain,"as_hatched",5,target_market_weight_g=weight),
            required_nutrients=["SID_LYSINE"], breeder_profiles=profiles,
        )
        assert result.status == "READY_BREEDER_PROFILE"
        assert result.decisions[0].profile_id == profile_id
        assert result.decisions[0].value == value


@pytest.mark.parametrize("sex", ["male", "female", "as_hatched"])
def test_cobb700_explicit_day52_gap_blocks_without_cross_phase_extrapolation(sex):
    cobb700 = profile(
        "COBB700_UNDATED", "breeder_recommendation", "COBB_700",
        {"bird_class": "broiler", "sex_basis": "any", "age_day_min": 0,
         "age_day_max": 70, "blocked_age_day_values": [52],
         "coverage_status": "partial"},
        [
            row("AMEn", 2977, age_min=0, age_max=14, digestibility="not_applicable", unit="kcal/kg"),
            row("LYSINE", 1.26, age_min=0, age_max=14, digestibility="SID"),
            row("AMEn", 3197, age_min=53, age_max=70, digestibility="not_applicable", unit="kcal/kg"),
            row("LYSINE", 0.94, age_min=53, age_max=70, digestibility="SID"),
        ],
        source="COBB_700_UNDATED", version="undated",
    )
    day_52 = resolve_requirements(
        context=RequirementContext("COBB_700", sex, 52),
        required_nutrients=["AMEn", "LYSINE"], breeder_profiles=[cobb700],
    )
    assert day_52.status == "BLOCKED_MISSING_REQUIREMENTS"
    assert day_52.missing_nutrients == ("AMEn", "LYSINE")

    day_53 = resolve_requirements(
        context=RequirementContext("COBB_700", sex, 53),
        required_nutrients=["AMEn", "LYSINE"], breeder_profiles=[cobb700],
    )
    assert day_53.status == "READY_BREEDER_PROFILE"
    assert {item.nutrient_id for item in day_53.decisions} == {"AMEn", "LYSINE"}


def test_cobb800_day50_gap_blocks_and_finisher2_starts_day51():
    cobb800 = profile(
        "COBB800_2026", "breeder_recommendation", "COBB_800",
        {"bird_class":"broiler","sex_basis":"any","age_day_min":0,"age_day_max":70,
         "blocked_age_day_values":[50],"coverage_status":"partial"},
        [
            row("AMEn", 3010, age_min=40, age_max=49, unit="kcal/kg"),
            row("LYSINE", 0.84, age_min=40, age_max=49, digestibility="digestible"),
            row("AMEn", 3130, age_min=51, age_max=None, unit="kcal/kg"),
            row("LYSINE", 0.84, age_min=51, age_max=None, digestibility="digestible"),
        ],
        source="COBB800_2026", version="2026-05",
    )
    day_50 = resolve_requirements(
        context=RequirementContext("COBB_800","male",50,digestibility_preference="digestible"),
        required_nutrients=["AMEn","LYSINE"], breeder_profiles=[cobb800],
    )
    assert day_50.status == "BLOCKED_MISSING_REQUIREMENTS"
    assert day_50.missing_nutrients == ("AMEn","LYSINE")

    day_51 = resolve_requirements(
        context=RequirementContext("COBB_800","male",51,digestibility_preference="digestible"),
        required_nutrients=["AMEn","LYSINE"], breeder_profiles=[cobb800],
    )
    assert day_51.status == "READY_BREEDER_PROFILE"
    assert {item.nutrient_id for item in day_51.decisions} == {"AMEn","LYSINE"}


def test_exact_analysis_uses_only_fully_approved_profiles_when_available():
    approved = {
        "strain_profile_id":"COBB500","approval_status":"approved",
        "source_version_approval_status":"approved","strain_profile_approval_status":"approved",
        "source_id":"COBB500_2022",
    }
    draft_nasem = {
        "strain_profile_id":"COBB500","approval_status":"draft",
        "source_version_approval_status":"draft","strain_profile_approval_status":"draft",
        "source_id":"NASEM2026_TABLE14_1",
    }
    approved_other_strain = {
        "strain_profile_id":"ROSS_308","approval_status":"approved",
        "source_version_approval_status":"approved","strain_profile_approval_status":"approved",
        "source_id":"ROSS_2022",
    }
    assert profiles_for_exact_analysis("COBB500",[approved,draft_nasem,approved_other_strain]) == [approved]


def test_exact_analysis_keeps_preview_profiles_when_no_approved_exact_strain_exists():
    draft = {
        "strain_profile_id":"INDIAN_RIVER","approval_status":"draft",
        "source_version_approval_status":"draft","strain_profile_approval_status":"draft",
        "source_id":"INDIAN_RIVER_2022",
    }
    assert profiles_for_exact_analysis("INDIAN_RIVER",[draft]) == [draft]


def test_generic_arbor_acres_weight_bands_and_day51_limit_are_exact():
    profiles = [
        profile("AA_TABLE_1","breeder_recommendation","ARBOR_ACRES_BROILER_2022",
            {"bird_class":"broiler","sex_basis":"any","market_weight_min_g":0,"market_weight_max_g":1999,
             "age_day_min":0,"age_day_max":70,"blocked_market_weight_g_values":[2000],"coverage_status":"partial"},
            [row("ME",2975,age_min=0,age_max=10,digestibility="not_applicable",unit="kcal/kg"),
             row("LYSINE",1.32,age_min=0,age_max=10,digestibility="SID")],priority=10),
        profile("AA_TABLE_2","breeder_recommendation","ARBOR_ACRES_BROILER_2022",
            {"bird_class":"broiler","sex_basis":"any","market_weight_min_g":2001,"market_weight_max_g":3500,
             "age_day_min":0,"age_day_max":51,"blocked_market_weight_g_values":[2000],"coverage_status":"partial"},
            [row("ME",3000,age_min=40,age_max=51,digestibility="not_applicable",unit="kcal/kg"),
             row("LYSINE",0.95,age_min=40,age_max=51,digestibility="SID")],priority=20),
        profile("AA_TABLE_3","breeder_recommendation","ARBOR_ACRES_BROILER_2022",
            {"bird_class":"broiler","sex_basis":"any","market_weight_min_g":3501,
             "age_day_min":0,"age_day_max":70,"blocked_market_weight_g_values":[2000],"coverage_status":"partial"},
            [row("ME",3100,age_min=52,age_max=70,digestibility="not_applicable",unit="kcal/kg"),
             row("LYSINE",0.90,age_min=52,age_max=70,digestibility="SID")],priority=30),
    ]

    expected = [(1999,5,"AA_TABLE_1"),(2001,45,"AA_TABLE_2"),(3500,45,"AA_TABLE_2"),(3501,55,"AA_TABLE_3")]
    for weight,age,profile_id in expected:
        result=resolve_requirements(
            context=RequirementContext("ARBOR_ACRES_BROILER_2022","male",age,target_market_weight_g=weight,digestibility_preference="SID"),
            required_nutrients=["ME","LYSINE"],breeder_profiles=profiles,
        )
        assert result.status=="READY_BREEDER_PROFILE"
        assert result.decisions[0].profile_id==profile_id

    ambiguous=resolve_requirements(
        context=RequirementContext("ARBOR_ACRES_BROILER_2022","male",5,target_market_weight_g=2000,digestibility_preference="SID"),
        required_nutrients=["ME","LYSINE"],breeder_profiles=profiles,
    )
    assert ambiguous.status=="BLOCKED_MISSING_REQUIREMENTS"
    assert ambiguous.missing_nutrients==("ME","LYSINE")

    table2_day52=resolve_requirements(
        context=RequirementContext("ARBOR_ACRES_BROILER_2022","male",52,target_market_weight_g=2800,digestibility_preference="SID"),
        required_nutrients=["ME","LYSINE"],breeder_profiles=profiles,
    )
    assert table2_day52.status=="BLOCKED_MISSING_REQUIREMENTS"
    assert table2_day52.missing_nutrients==("ME","LYSINE")

    table3_day52=resolve_requirements(
        context=RequirementContext("ARBOR_ACRES_BROILER_2022","male",52,target_market_weight_g=3600,digestibility_preference="SID"),
        required_nutrients=["ME","LYSINE"],breeder_profiles=profiles,
    )
    assert table3_day52.status=="READY_BREEDER_PROFILE"
    assert {item.nutrient_id for item in table3_day52.decisions}=={"ME","LYSINE"}


def test_hubbard_2200g_boundary_selects_lower_band_without_overlap():
    profiles = [
        profile("HUBBARD_18_22", "breeder_recommendation", "HUBBARD_EFFICIENCY_PLUS",
                {"bird_class":"broiler","sex_basis":"any","market_weight_min_g":1800,"market_weight_max_g":2200},
                [row("SID_LYSINE",1.1,age_min=1,age_max=21)], priority=10),
        profile("HUBBARD_22_30", "breeder_recommendation", "HUBBARD_EFFICIENCY_PLUS",
                {"bird_class":"broiler","sex_basis":"any","market_weight_min_g":2201,"market_weight_max_g":3000},
                [row("SID_LYSINE",1.0,age_min=1,age_max=21)], priority=20),
    ]
    for weight, expected in [(2200,"HUBBARD_18_22"),(2201,"HUBBARD_22_30")]:
        result = resolve_requirements(
            context=RequirementContext("HUBBARD_EFFICIENCY_PLUS","as_hatched",7,target_market_weight_g=weight),
            required_nutrients=["SID_LYSINE"], breeder_profiles=profiles,
        )
        assert result.status == "READY_BREEDER_PROFILE"
        assert result.decisions[0].profile_id == expected


def test_nasem_14_3_is_male_pooled_only_and_bw_bounded():
    ctx = RequirementContext("ROSS_308", "male", 28, live_weight_g=1800)
    nasem = profile(
        "NASEM_14_3", "NASEM_minimum", "NASEM_POOLED",
        {"strain_profile_ids": ["ROSS_308", "COBB500"], "sex_basis": ["male"],
         "requires_live_weight": True, "bw_g_min": 0, "bw_g_max": 4300},
        [row("SID_LYSINE", 0.97, bw_min=1601, bw_max=2800)],
        source="NASEM14_3", version="2026",
    )
    result = resolve_requirements(context=ctx, required_nutrients=["SID_LYSINE"],
                                  breeder_profiles=[], nasem_profiles=[nasem])
    assert result.status == "READY_SCOPED_NASEM"
    assert result.decisions[0].value == 0.97

    female = RequirementContext("ROSS_308", "female", 28, live_weight_g=1800)
    blocked = resolve_requirements(context=female, required_nutrients=["SID_LYSINE"],
                                   breeder_profiles=[], nasem_profiles=[nasem])
    assert blocked.status == "BLOCKED_MISSING_REQUIREMENTS"


@pytest.mark.parametrize("strain", ["ROSS_308_AP", "ARBOR_ACRES_PLUS", "HUBBARD_EFFICIENCY_PLUS", "ARIAN"])
def test_nasem_14_3_is_not_a_universal_cross_strain_fallback(strain):
    nasem = profile(
        "NASEM_14_3", "NASEM_minimum", "NASEM_POOLED",
        {"strain_profile_ids": ["ROSS_308", "COBB500"], "sex_basis": ["male"],
         "requires_live_weight": True, "bw_g_min": 0, "bw_g_max": 4300},
        [row("SID_LYSINE", 1.0, bw_min=1601, bw_max=2800)],
        source="NASEM14_3", version="2026",
    )
    result = resolve_requirements(
        context=RequirementContext(strain, "male", 28, live_weight_g=1800, proxy_acknowledged=True),
        required_nutrients=["SID_LYSINE"], breeder_profiles=[], nasem_profiles=[nasem],
    )
    assert result.status == "BLOCKED_MISSING_REQUIREMENTS"
    assert result.missing_nutrients == ("SID_LYSINE",)


def test_nasem_14_3_never_extrapolates_outside_weight_domain():
    ctx = RequirementContext("COBB500", "male", 60, live_weight_g=4500)
    nasem = profile(
        "NASEM_14_3", "NASEM_minimum", "NASEM_POOLED",
        {"strain_profile_ids": ["COBB500"], "sex_basis": ["male"],
         "requires_live_weight": True, "bw_g_min": 0, "bw_g_max": 4300},
        [row("SID_LYSINE", 0.89, bw_min=3601, bw_max=4300)],
        source="NASEM14_3", version="2026",
    )
    result = resolve_requirements(context=ctx, required_nutrients=["SID_LYSINE"],
                                  breeder_profiles=[], nasem_profiles=[nasem])
    assert result.status == "BLOCKED_MISSING_REQUIREMENTS"

def test_nasem_14_3_table_lookup_includes_first_band_but_not_regression_only_tail():
    nasem = profile(
        "NASEM_14_3", "NASEM_minimum", "NASEM_POOLED",
        {"strain_profile_ids": ["COBB500"], "sex_basis": ["male"],
         "requires_live_weight": True, "bw_g_min": 0, "bw_g_max": 4300},
        [row("SID_LYSINE", 1.20, bw_min=0, bw_max=600)],
        source="NASEM14_3", version="2026",
    )
    in_table = resolve_requirements(
        context=RequirementContext("COBB500", "male", 1, live_weight_g=100),
        required_nutrients=["SID_LYSINE"], breeder_profiles=[], nasem_profiles=[nasem],
    )
    assert in_table.status == "READY_SCOPED_NASEM"
    out_of_table = resolve_requirements(
        context=RequirementContext("COBB500", "male", 60, live_weight_g=4301),
        required_nutrients=["SID_LYSINE"], breeder_profiles=[], nasem_profiles=[nasem],
    )
    assert out_of_table.status == "BLOCKED_MISSING_REQUIREMENTS"


def test_nasem_14_1_requires_cobb500_early_developing_and_day_1_to_56():
    nasem = profile(
        "NASEM_14_1", "NASEM_minimum", "NASEM_LOOKUP",
        {"strain_profile_ids": ["COBB500"], "sex_basis": ["male", "female"],
         "age_day_min": 1, "age_day_max": 56, "requires_early_developing": True},
        [row("SID_LYSINE", 1.07, age_min=21, age_max=21)],
        source="NASEM14_1", version="2026",
    )
    valid = resolve_requirements(
        context=RequirementContext("COBB500", "male", 21, early_developing=True),
        required_nutrients=["SID_LYSINE"], breeder_profiles=[], nasem_profiles=[nasem],
    )
    assert valid.status == "READY_SCOPED_NASEM"

    not_early = resolve_requirements(
        context=RequirementContext("COBB500", "male", 21, early_developing=False),
        required_nutrients=["SID_LYSINE"], breeder_profiles=[], nasem_profiles=[nasem],
    )
    assert not_early.status == "BLOCKED_MISSING_REQUIREMENTS"

    other_strain = resolve_requirements(
        context=RequirementContext("ROSS_308", "male", 21, early_developing=True),
        required_nutrients=["SID_LYSINE"], breeder_profiles=[], nasem_profiles=[nasem],
    )
    assert other_strain.status == "BLOCKED_MISSING_REQUIREMENTS"


def test_market_weight_band_must_match_exactly():
    breeder = profile(
        "ROSS_2022_TABLE_2", "breeder_recommendation", "ROSS_308",
        {"bird_class": "broiler", "sex_basis": "as_hatched",
         "market_weight_min_g": 2000, "market_weight_max_g": 3500},
        [row("SID_LYSINE", 1.18, age_min=11, age_max=24)],
    )
    ctx = RequirementContext("ROSS_308", "as_hatched", 21, target_market_weight_g=1800)
    result = resolve_requirements(context=ctx, required_nutrients=["SID_LYSINE"],
                                  breeder_profiles=[breeder])
    assert result.status == "BLOCKED_MISSING_REQUIREMENTS"


def test_arian_requires_explicit_proxy_acknowledgement():
    result = resolve_requirements(
        context=RequirementContext("ARIAN", "as_hatched", 21, proxy_acknowledged=False),
        required_nutrients=["SID_LYSINE"], breeder_profiles=[],
    )
    assert result.status == "BLOCKED_PROXY_ACK_REQUIRED"


def test_missing_nutrient_blocks_even_if_other_nutrient_resolves():
    breeder = profile(
        "ROSS_2022", "breeder_recommendation", "ROSS_308",
        {"bird_class": "broiler", "sex_basis": "as_hatched"},
        [row("SID_LYSINE", 1.18, age_min=11, age_max=24)],
    )
    result = resolve_requirements(
        context=RequirementContext("ROSS_308", "as_hatched", 21),
        required_nutrients=["SID_LYSINE", "SID_MET"],
        breeder_profiles=[breeder],
    )
    assert result.status == "BLOCKED_MISSING_REQUIREMENTS"
    assert result.missing_nutrients == ("SID_MET",)


def test_source_precedence_respects_ingredient_digestibility_basis():
    ctx = RequirementContext("COBB500", "male", 21, live_weight_g=900, early_developing=True)
    breeder = profile(
        "COBB500_2022", "breeder_recommendation", "COBB500",
        {"bird_class": "broiler", "sex_basis": "any", "market_class": "medium_large"},
        [row("LYSINE", 1.16, age_min=13, age_max=28, digestibility="digestible")],
        source="COBB500_2022", version="2022",
    )
    nasem = profile(
        "NASEM_14_1", "NASEM_minimum", "COBB500",
        {"strain_profile_ids": ["COBB500"], "sex_basis": ["male", "female"],
         "age_day_min": 1, "age_day_max": 56, "requires_early_developing": True},
        [row("LYSINE", 1.08, age_min=21, age_max=21, digestibility="SID")],
        source="NASEM14_1", version="2026",
    )
    compatible_sid = {"LYSINE": {("%", "as_fed", "SID", None, None, None, None)}}
    result = resolve_requirements(
        context=ctx, required_nutrients=["LYSINE"],
        breeder_profiles=[breeder], nasem_profiles=[nasem],
        nutrient_compatibility=compatible_sid,
    )
    assert result.status == "READY_SCOPED_NASEM"
    assert result.decisions[0].digestibility_system == "SID"
    assert result.decisions[0].source_id == "NASEM14_1"


def test_incompatible_nutrient_basis_blocks_instead_of_silent_conversion():
    ctx = RequirementContext("COBB500", "female", 21, market_class="medium_large")
    breeder = profile(
        "COBB500_2022", "breeder_recommendation", "COBB500",
        {"bird_class": "broiler", "sex_basis": "any", "market_class": "medium_large"},
        [row("LYSINE", 1.16, age_min=13, age_max=28, digestibility="digestible")],
        source="COBB500_2022", version="2022",
    )
    result = resolve_requirements(
        context=ctx, required_nutrients=["LYSINE"],
        breeder_profiles=[breeder],
        nutrient_compatibility={"LYSINE": {("%", "as_fed", "SID", None, None, None, None)}},
    )
    assert result.status == "BLOCKED_MISSING_REQUIREMENTS"


def test_digestibility_preference_selects_only_the_requested_amino_acid_basis():
    sid_profile = profile(
        "ROSS_SID", "breeder_recommendation", "ROSS_308_AP",
        {"bird_class":"broiler","sex_basis":"as_hatched","market_weight_min_g":2001,"market_weight_max_g":3500},
        [row("LYSINE",1.15,age_min=11,age_max=24,digestibility="SID")],
        source="ROSS_NUTRITION_2022",version="2022",priority=10,
    )
    total_profile = profile(
        "ROSS_TOTAL", "breeder_recommendation", "ROSS_308_AP",
        {"bird_class":"broiler","sex_basis":"as_hatched","market_weight_min_g":2001,"market_weight_max_g":3500},
        [row("LYSINE",1.30,age_min=11,age_max=24,digestibility="total")],
        source="ROSS_NUTRITION_2022",version="2022",priority=10,
    )
    result = resolve_requirements(
        context=RequirementContext(
            "ROSS_308_AP","as_hatched",21,target_market_weight_g=2800,
            digestibility_preference="SID",
        ),
        required_nutrients=["LYSINE"],
        breeder_profiles=[sid_profile,total_profile],
    )
    assert result.status == "READY_BREEDER_PROFILE"
    assert result.decisions[0].digestibility_system == "SID"
    assert result.decisions[0].value == 1.15


def test_nasem_14_1_priority_precedes_14_3_only_for_early_developing_cobb500():
    ctx = RequirementContext("COBB500", "male", 21, live_weight_g=900, early_developing=True)
    table_14_1 = profile(
        "NASEM_14_1", "NASEM_minimum", "COBB500",
        {"strain_profile_ids":["COBB500"],"sex_basis":["male"],"age_day_min":1,"age_day_max":56,"requires_early_developing":True},
        [row("LYSINE", 1.08, age_min=21, age_max=21)],
        source="NASEM14_1", version="2026", priority=10,
    )
    table_14_3 = profile(
        "NASEM_14_3", "NASEM_minimum", "NASEM_POOLED",
        {"strain_profile_ids":["COBB500","ROSS_308"],"sex_basis":["male"],"requires_live_weight":True,"bw_g_min":0,"bw_g_max":4300},
        [row("LYSINE", 1.03, bw_min=601, bw_max=1600)],
        source="NASEM14_3", version="2026", priority=20,
    )
    result = resolve_requirements(
        context=ctx, required_nutrients=["LYSINE"], breeder_profiles=[],
        nasem_profiles=[table_14_1, table_14_3],
    )
    assert result.status == "READY_SCOPED_NASEM"
    assert result.decisions[0].source_id == "NASEM14_1"
    assert result.decisions[0].value == 1.08


def test_equal_priority_nasem_sources_are_blocked_not_arbitrarily_selected():
    ctx = RequirementContext("COBB500", "male", 21, live_weight_g=900, early_developing=True)
    first = profile(
        "NASEM_14_1", "NASEM_minimum", "COBB500",
        {"strain_profile_ids":["COBB500"],"sex_basis":["male"],"age_day_min":1,"age_day_max":56,"requires_early_developing":True},
        [row("LYSINE", 1.08, age_min=21, age_max=21)],
        source="NASEM14_1", version="2026", priority=10,
    )
    second = profile(
        "NASEM_14_3", "NASEM_minimum", "NASEM_POOLED",
        {"strain_profile_ids":["COBB500"],"sex_basis":["male"],"requires_live_weight":True,"bw_g_min":0,"bw_g_max":4300},
        [row("LYSINE", 1.03, bw_min=601, bw_max=1600)],
        source="NASEM14_3", version="2026", priority=10,
    )
    result = resolve_requirements(
        context=ctx, required_nutrients=["LYSINE"], breeder_profiles=[],
        nasem_profiles=[first, second],
    )
    assert result.status == "BLOCKED_AMBIGUOUS_SOURCE"
    assert result.ambiguous_nutrients == ("LYSINE",)
    assert result.decisions == ()


def test_nasem_research_diet_context_is_never_an_optimizer_constraint():
    nasem = profile(
        "NASEM_14_3", "NASEM_minimum", "NASEM_POOLED",
        {"strain_profile_ids": ["COBB500", "ROSS_308"], "sex_basis": ["male"],
         "requires_live_weight": True, "bw_g_min": 0, "bw_g_max": 4300},
        [{
            "nutrient_id": "ME_RESEARCH_DIET", "lower_value": 3200,
            "target_value": None, "upper_value": None, "unit": "kcal/kg",
            "basis": "as_fed", "digestibility_system": "not_applicable",
            "energy_system": "ME", "bw_g_min": 0, "bw_g_max": 600,
            "constraint_role": "reference_only",
        }],
        source="NASEM14_3", version="2026",
    )
    result = resolve_requirements(
        context=RequirementContext("COBB500", "male", 1, live_weight_g=100),
        required_nutrients=["ME_RESEARCH_DIET"],
        breeder_profiles=[], nasem_profiles=[nasem],
    )
    assert result.status == "BLOCKED_MISSING_REQUIREMENTS"
    assert result.missing_nutrients == ("ME_RESEARCH_DIET",)


def test_upper_only_source_requirement_is_resolved_without_inventing_a_lower_bound():
    upper_only = profile(
        "ROSS_UPPER_ONLY", "breeder_recommendation", "ROSS_308",
        {"bird_class": "broiler", "sex_basis": "any"},
        [{
            "nutrient_id": "MAX_SODIUM", "lower_value": None,
            "target_value": None, "upper_value": 0.20,
            "age_day_min": 1, "age_day_max": 21,
            "bw_g_min": None, "bw_g_max": None,
            "unit": "%", "basis": "as_fed",
            "digestibility_system": "not_applicable",
            "energy_system": None, "source_locator": "Table 2, maximum sodium",
        }],
        source="ROSS_NUTRITION_2022", version="2022",
    )
    result = resolve_requirements(
        context=RequirementContext("ROSS_308", "as_hatched", 14),
        required_nutrients=["MAX_SODIUM"],
        breeder_profiles=[upper_only],
    )
    assert result.status == "READY_BREEDER_PROFILE"
    assert result.decisions[0].value == 0.20
    assert result.decisions[0].lower_value is None
    assert result.decisions[0].target_value is None
    assert result.decisions[0].upper_value == 0.20



def test_server_requirement_contract_includes_all_in_scope_constraint_rows_only():
    breeder = profile(
        "COBB500_STARTER", "breeder_recommendation", "COBB500",
        {"bird_class": "broiler", "sex_basis": "any",
         "market_weight_min_g": 1000, "market_weight_max_g": 3000},
        [
            row("AMEn", 3000, age_min=1, age_max=10, digestibility="not_applicable", unit="kcal/kg"),
            row("LYSINE", 1.25, age_min=1, age_max=10),
            {**row("CRUDE_PROTEIN", 22.0, age_min=1, age_max=10), "constraint_role": "reference_only"},
            row("OUT_OF_PHASE", 0.5, age_min=11, age_max=24),
        ],
        source="COBB500_2022", version="2022-01",
    )
    context = RequirementContext(
        "COBB500", "as_hatched", 7, target_market_weight_g=2200
    )
    assert eligible_requirement_ids(
        context=context, breeder_profiles=[breeder]
    ) == ("AMEn", "LYSINE")


def test_server_requirement_contract_respects_hubbard_market_weight_boundary():
    low = profile(
        "HUBBARD_18_22", "breeder_recommendation", "HUBBARD_EFFICIENCY_PLUS",
        {"bird_class": "broiler", "sex_basis": "any",
         "market_weight_min_g": 1800, "market_weight_max_g": 2200},
        [row("LYSINE", 1.1, age_min=1, age_max=10)],
        source="HUBBARD_NUTRITION_2022", version="2022-03-25", priority=10,
    )
    high = profile(
        "HUBBARD_22_30", "breeder_recommendation", "HUBBARD_EFFICIENCY_PLUS",
        {"bird_class": "broiler", "sex_basis": "any",
         "market_weight_min_g": 2201, "market_weight_max_g": 3000},
        [row("LYSINE", 1.0, age_min=1, age_max=10)],
        source="HUBBARD_NUTRITION_2022", version="2022-03-25", priority=20,
    )
    for weight, expected in ((2200, "HUBBARD_18_22"), (2201, "HUBBARD_22_30")):
        context = RequirementContext(
            "HUBBARD_EFFICIENCY_PLUS", "as_hatched", 7,
            target_market_weight_g=weight,
        )
        chosen = [p for p in (low, high) if p["requirement_profile_id"] in {
            d.profile_id for d in resolve_requirements(
                context=context, required_nutrients=["LYSINE"],
                breeder_profiles=[low, high],
            ).decisions
        }]
        assert len(chosen) == 1
        assert chosen[0]["requirement_profile_id"] == expected
        assert eligible_requirement_ids(
            context=context, breeder_profiles=[low, high]
        ) == ("LYSINE",)



@pytest.mark.parametrize("system", ["digestible", "total"])
def test_hubbard_explicit_digestibility_selection_resolves_only_matching_column(system):
    hubbard = profile(
        "HUBBARD_EP", "breeder_recommendation", "HUBBARD_EFFICIENCY_PLUS",
        {"bird_class": "broiler", "sex_basis": "any",
         "market_weight_min_g": 1800, "market_weight_max_g": 2200},
        [
            {**row("LYSINE", 4.23, age_min=1, age_max=10, unit="g/1000kcal_ME", digestibility="digestible"),
             "energy_system": "ME", "ratio_energy_nutrient_id": "ME",
             "ratio_numerator_unit": "g/kg", "ratio_denominator_unit": "kcal/kg"},
            {**row("LYSINE", 4.69, age_min=1, age_max=10, unit="g/1000kcal_ME", digestibility="total"),
             "energy_system": "ME", "ratio_energy_nutrient_id": "ME",
             "ratio_numerator_unit": "g/kg", "ratio_denominator_unit": "kcal/kg"},
        ],
        source="HUBBARD_NUTRITION_2022", version="2022-03-25",
    )
    result = resolve_requirements(
        context=RequirementContext(
            "HUBBARD_EFFICIENCY_PLUS", "as_hatched", 7,
            target_market_weight_g=2000, digestibility_preference=system,
        ),
        required_nutrients=["LYSINE"], breeder_profiles=[hubbard],
    )
    assert result.status == "READY_BREEDER_PROFILE"
    assert result.decisions[0].digestibility_system == system
    assert result.decisions[0].value == (4.23 if system == "digestible" else 4.69)
