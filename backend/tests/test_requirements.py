from __future__ import annotations

from adineh.requirements import RequirementContext, resolve_requirements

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


def test_exact_breeder_value_precedes_nasem():
    ctx = RequirementContext("ROSS_308", "as_hatched", 21, 2800)
    breeder = profile(
        "ROSS_2022", "breeder_recommendation", "ROSS_308",
        {"bird_class": "broiler", "sex_basis": "as_hatched",
         "market_weight_min_g": 2000, "market_weight_max_g": 3500},
        [row("SID_LYSINE", 1.18, age_min=11, age_max=24)],
    )
    nasem = profile(
        "NASEM_14_3", "NASEM_minimum", "NASEM_POOLED",
        {"strain_profile_ids": ["ROSS_308"], "sex_basis": ["male"],
         "requires_live_weight": True, "bw_g_min": 108, "bw_g_max": 4306},
        [row("SID_LYSINE", 1.09, bw_min=601, bw_max=1600)],
        source="NASEM14_3", version="2026",
    )
    # Male context deliberately permits NASEM, but breeder as-hatched profile does not match.
    male_ctx = RequirementContext("ROSS_308", "as_hatched", 21, 2800, live_weight_g=1200)
    result = resolve_requirements(context=male_ctx, required_nutrients=["SID_LYSINE"],
                                  breeder_profiles=[breeder], nasem_profiles=[nasem])
    assert result.status == "READY_BREEDER_PROFILE"
    assert result.decisions[0].value == 1.18
    assert result.decisions[0].evidence_class == "breeder_recommendation"


def test_nasem_14_3_is_male_pooled_only_and_bw_bounded():
    ctx = RequirementContext("ROSS_308", "male", 28, live_weight_g=1800)
    nasem = profile(
        "NASEM_14_3", "NASEM_minimum", "NASEM_POOLED",
        {"strain_profile_ids": ["ROSS_308", "COBB500"], "sex_basis": ["male"],
         "requires_live_weight": True, "bw_g_min": 108, "bw_g_max": 4306},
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


def test_nasem_14_3_never_extrapolates_outside_weight_domain():
    ctx = RequirementContext("COBB500", "male", 60, live_weight_g=4500)
    nasem = profile(
        "NASEM_14_3", "NASEM_minimum", "NASEM_POOLED",
        {"strain_profile_ids": ["COBB500"], "sex_basis": ["male"],
         "requires_live_weight": True, "bw_g_min": 108, "bw_g_max": 4306},
        [row("SID_LYSINE", 0.89, bw_min=3601, bw_max=4300)],
        source="NASEM14_3", version="2026",
    )
    result = resolve_requirements(context=ctx, required_nutrients=["SID_LYSINE"],
                                  breeder_profiles=[], nasem_profiles=[nasem])
    assert result.status == "BLOCKED_MISSING_REQUIREMENTS"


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
