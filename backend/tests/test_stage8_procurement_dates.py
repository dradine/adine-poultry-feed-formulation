from datetime import date

import pytest

from adineh_v163.procurement import plan_procurement_from_availability


def _inputs(checked_date):
    return (
        {"starter": {"A": 1.0}},
        {"starter": 10.0},
        {"starter": 1},
        {"A": {
            "ingredient_id": "A",
            "site_id": None,
            "variant_id": None,
            "status": "IN_STOCK",
            "checked_date": checked_date,
            "stock_kg": 10.0,
        }},
    )


def test_procurement_accepts_iso_date_snapshot_and_parses_it():
    formulas, batch_kg, batches, availability = _inputs("2026-12-16")
    result = plan_procurement_from_availability(
        formulas, batch_kg, batches, availability,
        as_of_date=date(2026, 12, 16), run_mode="SCENARIO",
    )
    assert result["status"] == "STOCK_SUFFICIENT"
    assert "AVAILABILITY_DATE_MISSING" not in result["availability_warnings"]


def test_procurement_rejects_future_dated_snapshot():
    formulas, batch_kg, batches, availability = _inputs("2026-12-17")
    with pytest.raises(ValueError, match="checked_date is after as_of_date"):
        plan_procurement_from_availability(
            formulas, batch_kg, batches, availability,
            as_of_date=date(2026, 12, 16), run_mode="SCENARIO",
        )


def test_operational_procurement_rejects_future_dated_snapshot_before_price_checks():
    formulas, batch_kg, batches, availability = _inputs("2026-12-17")
    availability["A"].update({
        "site_id": "SITE_1",
        "variant_id": "VAR_A",
        "stock_source_locator": "ledger://site-1/variant-a",
    })
    with pytest.raises(ValueError, match="checked_date is after as_of_date"):
        plan_procurement_from_availability(
            formulas, batch_kg, batches, availability,
            ingredient_variant_ids={"A": "VAR_A"},
            as_of_date=date(2026, 12, 16), run_mode="OPERATIONAL",
            site_id="SITE_1",
        )


def test_procurement_rejects_malformed_snapshot_date():
    formulas, batch_kg, batches, availability = _inputs("16/12/2026")
    with pytest.raises(ValueError, match="checked_date must be an ISO date"):
        plan_procurement_from_availability(
            formulas, batch_kg, batches, availability,
            as_of_date=date(2026, 12, 16), run_mode="SCENARIO",
        )
