from adineh.research_bank import (
    get_iran_bank_observations,
    get_iran_bank_records,
    get_iran_bank_sources,
    get_iran_bank_summary,
    get_iran_bank_variants,
)


def test_iran_bank_summary_is_complete_and_non_operational():
    summary = get_iran_bank_summary()
    assert summary["bank_version"] == "1.6.3"
    assert summary["variants"] == 41
    assert summary["sources"] == 35
    assert summary["observations"] == 449
    assert summary["energy_quarantine_count"] == 84
    assert summary["solver_eligible"] is False
    assert summary["production_eligible"] is False
    assert all(summary["integrity"].values())


def test_iran_bank_observation_filters_preserve_source_and_basis():
    rows = get_iran_bank_observations(ingredient_id="MAIZE_GRAIN", limit=500)
    assert rows
    assert all(row["ingredient_id"] == "MAIZE_GRAIN" for row in rows)
    assert all(row["source_id"] and row["variant_id"] and row["basis"] and row["unit"] for row in rows)
    assert all(row["solver_eligible"] is False for row in rows)
    assert all(row["production_eligible"] is False for row in rows)


def test_iran_bank_variant_and_source_filters_are_exact():
    variants = get_iran_bank_variants(ingredient_id="MAIZE_GRAIN")
    assert variants
    assert all(row["ingredient_id"] == "MAIZE_GRAIN" for row in variants)
    assert all(row["solver_eligible_default"] is False for row in variants)
    sources = get_iran_bank_sources(source_id="EVONIK_FEED_REPORT_2025")
    assert len(sources) == 1
    assert sources[0]["solver_eligible"] is False


def test_iran_bank_quarantined_energy_is_never_solver_eligible():
    rows = get_iran_bank_records(kind="energy_quarantine", limit=500)
    assert len(rows) == 84
    assert all(row["solver_eligible"] is False for row in rows)
    assert all(row["production_eligible"] is False for row in rows)


def test_iran_bank_rejects_unknown_record_kind():
    import pytest
    with pytest.raises(ValueError):
        get_iran_bank_records(kind="../../etc/passwd")
