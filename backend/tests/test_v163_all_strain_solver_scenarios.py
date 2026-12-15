from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

import adineh.engine_v163_adapter as adapter_module
from adineh.engine_v163_adapter import V163AdapterError, formulate_v163_preview
from adineh.schemas import (
    FormulationRequest,
    Ingredient,
    NutrientRequirement,
    NutrientValue,
    SourceProvenance,
)
from adineh_v163.breeder_specs import BreederSpecError, BreederSpecResolver


BACKEND = Path(__file__).resolve().parents[1]
SPECS = BACKEND / "vendor" / "adineh_v163" / "overrides" / "package" / "core_engine" / "data" / "breeder_nutrition_specs.csv"
SOURCE_HASH = hashlib.sha256(SPECS.read_bytes()).hexdigest()
RESOLVER = BreederSpecResolver(SPECS)

# These are source-profile/phase coverage cases. Ingredient assays and prices are
# deliberately synthetic; this suite tests adapter, metadata, LP and independent
# validation paths, not commercial feeding formulas.
CASES: list[tuple[str, str, str, str, str, str]] = []
for strain in ("ROSS_BROILER_2022", "ARBOR_ACRES_BROILER_2022"):
    for market, phases in (
        ("<2.0kg", ("STARTER", "GROWER", "FINISHER1")),
        ("2.0-3.5kg", ("STARTER", "GROWER", "FINISHER1", "FINISHER2")),
        (">3.5kg", ("STARTER", "GROWER", "FINISHER1", "FINISHER2", "FINISHER3")),
    ):
        CASES.extend((strain, market, phase, "2022", "AMEN", "SID_LYS") for phase in phases)

for market, phases in (
    ("MEDIUM_LARGE", ("STARTER", "GROWER1", "GROWER2", "FINISHER1", "FINISHER2")),
    ("SMALL", ("STARTER", "GROWER1", "GROWER2", "FINISHER")),
):
    CASES.extend(("COBB_500", market, phase, "2022", "AMEN", "DIG_LYS") for phase in phases)

CASES.extend(
    ("COBB_700", "ALL_MARKETS", phase, "2024", "AMEN", "SID_LYS")
    for phase in ("STARTER", "GROWER", "FINISHER1", "FINISHER2", "FINISHER3")
)

CASES.extend(
    ("COBB_800", "ALL_MARKETS", phase, "2026-05", "AMEN", "DIG_LYS")
    for phase in ("STARTER", "GROWER1", "GROWER2", "FINISHER1", "FINISHER2")
)


def _qa_provenance(source_id: str, version: str, locator: str) -> SourceProvenance:
    return SourceProvenance(
        source_id=f"QA_DERIVED_{source_id}",
        source_version=f"qa-fixture-{version}",
        source_hash=SOURCE_HASH,
        locator=f"synthetic QA fixture derived from {locator}; not an approved feeding specification",
        evidence_class="synthetic",
        license_status="unknown",
    )


def _constraint_and_supply(row: dict) -> tuple[float | None, float | None, float]:
    parsed = row.get("parsed_value")
    if parsed is None:
        parsed = RESOLVER.parse_numeric_value(row["value"])
    kind = row["constraint_type"]
    if isinstance(parsed, tuple):
        lower, upper = float(parsed[0]), float(parsed[1])
        return lower, upper, (lower + upper) / 2.0
    value = float(parsed)
    if kind == "MINIMUM":
        return value, None, value * 1.05
    if kind == "MAXIMUM":
        return None, value, value * 0.95
    if kind == "TARGET":
        # A narrow QA-only band around the published energy target is used to
        # exercise the solver; it is not a new breeder recommendation.
        return value * 0.995, value * 1.005, value
    raise AssertionError(f"Unsupported constraint type in selected QA rows: {kind}")


def _build_source_derived_qa_request(
    strain: str, market: str, phase: str, version: str, energy_id: str, lysine_id: str
) -> FormulationRequest:
    rows = [
        row for row in RESOLVER.rows
        if row["strain_product_id"] == strain
        and row["market_weight_class"] == market
        and row["phase"] == phase
        and row["source_version"] == version
    ]
    assert rows, f"Missing exact source rows for {strain}/{market}/{phase}/{version}"

    selected_ids = {
        energy_id, lysine_id, "TOTAL_CA", "AVAILABLE_P", "NA", "CL", "K", "LINOLEIC_ACID", "CHOLINE"
    }
    selected_ids.update(
        row["nutrient_id"] for row in rows
        if row["nutrient_id"].startswith(("SID_", "DIG_"))
        and row["basis"] == "as-fed"
        and row["constraint_type"] == "MINIMUM"
    )
    selected = [
        row for row in rows
        if row["nutrient_id"] in selected_ids
        and row["basis"] == "as-fed"
        and row["constraint_type"] in {"MINIMUM", "MAXIMUM", "RANGE", "TARGET"}
    ]
    by_id: dict[str, dict] = {}
    for row in selected:
        if row["nutrient_id"] in by_id:
            raise AssertionError(
                f"Ambiguous source rows for {strain}/{market}/{phase}/{row['nutrient_id']}"
            )
        by_id[row["nutrient_id"]] = row

    required_ids = {energy_id, lysine_id, "TOTAL_CA", "AVAILABLE_P"}
    missing = required_ids - set(by_id)
    assert not missing, f"{strain}/{market}/{phase} missing required QA nutrients: {sorted(missing)}"
    assert all(row["basis"] == "as-fed" for row in by_id.values())

    requirements: list[NutrientRequirement] = []
    supplies: dict[str, tuple[float, dict]] = {}
    for nutrient_id, row in by_id.items():
        lower, upper, supply = _constraint_and_supply(row)
        energy_system = row["energy_system"] if row["energy_system"] != "not_applicable" else None
        provenance = _qa_provenance(row["source_id"], version, row["source_locator"])
        requirements.append(
            NutrientRequirement(
                nutrient_id=nutrient_id,
                unit=row["unit"],
                basis="as_fed",
                digestibility_system=row["digestibility_system"],
                energy_system=energy_system,
                lower=lower,
                upper=upper,
                provenance=provenance,
            )
        )
        supplies[nutrient_id] = (supply, row)

    energy_row = by_id[energy_id]
    profile_provenance = _qa_provenance(
        energy_row["source_id"], version, energy_row["source_locator"]
    )
    matrix_provenance = SourceProvenance(
        source_id="SYNTHETIC_ALL_STRAIN_ASSAY_MATRIX",
        source_version="qa-fixture-2026-12-11",
        source_hash=SOURCE_HASH,
        locator="synthetic ingredient matrix; values chosen to satisfy the selected QA constraints",
        evidence_class="synthetic",
        license_status="unknown",
    )

    def make_ingredient(ingredient_id: str, cost: float) -> Ingredient:
        nutrients = {}
        for nutrient_id, (value, row) in supplies.items():
            nutrients[nutrient_id] = NutrientValue(
                value=value,
                unit=row["unit"],
                basis="as_fed",
                digestibility_system=row["digestibility_system"],
                energy_system=(
                    row["energy_system"]
                    if row["energy_system"] != "not_applicable"
                    else None
                ),
                provenance=matrix_provenance,
            )
        return Ingredient(
            ingredient_id=ingredient_id,
            canonical_name=f"Synthetic QA ingredient {ingredient_id}",
            nutrients=nutrients,
            cost_per_kg=cost,
            cost_currency="IRR",
            cost_basis="per_kg_as_fed",
            min_inclusion=0.05,
            max_inclusion=0.95,
            provenance=matrix_provenance,
            cost_provenance=matrix_provenance,
        )

    age_value = energy_row.get("age_min_day") or "0"
    return FormulationRequest(
        strain_profile_id=strain,
        profile_version=version,
        profile_provenance=profile_provenance,
        phase_code=phase,
        age_day=int(age_value),
        sex_basis="as_hatched",
        market_class=market,
        requirement_policy="synthetic",
        ingredients=[make_ingredient("QA_A", 1.0), make_ingredient("QA_B", 1.2)],
        requirements=requirements,
        currency="IRR",
        decimals=5,
    )


@pytest.mark.parametrize(
    "strain,market,phase,version,energy_id,lysine_id",
    CASES,
    ids=[f"{case[0]}-{case[1]}-{case[2]}" for case in CASES],
)
def test_all_supported_strain_phase_profiles_solve_and_double_validate(
    monkeypatch, strain, market, phase, version, energy_id, lysine_id
):
    monkeypatch.setenv("APP_ENV", "development")
    request = _build_source_derived_qa_request(
        strain, market, phase, version, energy_id, lysine_id
    )
    result = formulate_v163_preview(request)

    assert result["status"] == "CANDIDATE_NOT_APPROVED"
    assert result["run_mode"] == "SCENARIO"
    assert result["production_eligible"] is False
    assert result["approval_required"] is True
    assert result["independent_validation"]["valid"] is True
    assert result["rounded_validation"]["valid"] is True
    assert result["rounding_policy"]["independent_validation_tolerance"] == 1e-8
    assert sum(result["rounded_inclusions"].values()) == pytest.approx(1.0, abs=1e-8)
    assert all(0.05 - 1e-8 <= value <= 0.95 + 1e-8 for value in result["rounded_inclusions"].values())


@pytest.mark.parametrize(
    "basis,profile",
    [
        ("per 1000 kcal ME", "Hubbard Efficiency Plus"),
        ("per_kg_diet_as_reported", "Arian 1399"),
        ("ratio_to_digestible_lysine", "Cobb 700 SID-to-lysine ratio"),
    ],
)
def test_profiles_with_non_as_fed_or_non_energy_ratio_basis_fail_closed(basis, profile):
    with pytest.raises(V163AdapterError) as exc:
        adapter_module._basis(basis, profile)
    assert exc.value.code == "V163_UNSUPPORTED_BASIS"


def test_hubbard_ratio_conversion_requires_an_explicit_selected_me_density():
    lysine_g_per_1000_kcal = 4.23
    selected_me_kcal_per_kg = 2900.0
    converted = RESOLVER.hubbard_g_per_1000kcal_to_g_per_kg(
        lysine_g_per_1000_kcal, selected_me_kcal_per_kg
    )
    assert converted == pytest.approx(12.267)
    with pytest.raises(ValueError):
        RESOLVER.hubbard_g_per_1000kcal_to_g_per_kg(lysine_g_per_1000_kcal, 0)


@pytest.mark.parametrize(
    "strain",
    ["ROSS_708", "HUBBARD_EDGE", "INDIAN_RIVER"],
)
def test_unintegrated_or_separate_strains_never_fall_back_to_nearest_profile(strain):
    with pytest.raises(BreederSpecError):
        RESOLVER.resolve(strain, "ALL_MARKETS", "STARTER", "ME", "2022")



def test_cobb800_day_50_is_an_explicit_source_gap_not_a_phase_to_be_guessed():
    """Cobb800 5-2026 leaves day 50 uncovered; preserve that source boundary."""
    rows = [
        row for row in RESOLVER.rows
        if row["strain_product_id"] == "COBB_800"
        and row.get("age_min_day") not in (None, "")
    ]
    phase_ranges = {
        row["phase"]: (
            int(row["age_min_day"]),
            int(row["age_max_day"]) if row.get("age_max_day") not in (None, "") else None,
        )
        for row in rows
        if row["phase"] in {"STARTER", "GROWER1", "GROWER2", "FINISHER1", "FINISHER2"}
    }
    assert phase_ranges == {
        "STARTER": (0, 14),
        "GROWER1": (15, 29),
        "GROWER2": (30, 39),
        "FINISHER1": (40, 49),
        "FINISHER2": (51, None),
    }
    assert not any(start <= 50 and (end is None or 50 <= end) for start, end in phase_ranges.values())

    expected_boundaries = {
        0: "STARTER", 14: "STARTER", 15: "GROWER1", 29: "GROWER1",
        30: "GROWER2", 39: "GROWER2", 40: "FINISHER1", 49: "FINISHER1",
        51: "FINISHER2", 70: "FINISHER2",
    }
    for nutrient_id in ("AMEN", "DIG_LYS"):
        with pytest.raises(BreederSpecError, match="no source value"):
            RESOLVER.resolve_by_age("COBB_800", "ALL_MARKETS", 50, nutrient_id, "2026-05")
        for age_day, expected_phase in expected_boundaries.items():
            row = RESOLVER.resolve_by_age(
                "COBB_800", "ALL_MARKETS", age_day, nutrient_id, "2026-05"
            )
            assert row["phase"] == expected_phase


@pytest.mark.parametrize(
    "strain",
    ["ROSS_308_AP", "HUBBARD_REDBRO", "HUBBARD_MINI"],
)
def test_unverified_product_variants_never_inherit_a_neighbouring_strain_profile(strain):
    with pytest.raises(BreederSpecError):
        RESOLVER.resolve(strain, "ALL_MARKETS", "STARTER", "ME", "2022")



def test_arian_1399_keeps_its_own_source_and_nutrient_specific_age_domains():
    """Arian guide tables have distinct domains; do not proxy or extrapolate."""
    day_14 = RESOLVER.resolve_by_age(
        "ARIAN_BROILER", "NOT_SPECIFIED", 14, "ME", "1399"
    )
    assert day_14["source_id"] == "ARIAN_BROILER_GUIDE_1399"
    assert day_14["source_table"] == "15"

    digestible_lysine_end = RESOLVER.resolve_by_age(
        "ARIAN_BROILER", "NOT_SPECIFIED", 45, "DIG_LYS", "1399"
    )
    assert digestible_lysine_end["source_table"] == "15"
    with pytest.raises(BreederSpecError, match="no source value"):
        RESOLVER.resolve_by_age(
            "ARIAN_BROILER", "NOT_SPECIFIED", 46, "DIG_LYS", "1399"
        )

    total_lysine_end = RESOLVER.resolve_by_age(
        "ARIAN_BROILER", "NOT_SPECIFIED", 42, "TOTAL_LYS", "1399"
    )
    assert total_lysine_end["source_table"] == "17"
    with pytest.raises(BreederSpecError, match="no source value"):
        RESOLVER.resolve_by_age(
            "ARIAN_BROILER", "NOT_SPECIFIED", 43, "TOTAL_LYS", "1399"
        )
