from __future__ import annotations

import csv
from decimal import Decimal
from pathlib import Path

import pytest

from adineh_v163.mixing_sheet import build_mixing_sheet, reconcile_actual_weighing
from adineh_v163.price_book import normalize_price_to_irr_per_kg


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return [{key: (value or "").strip() for key, value in row.items()} for row in csv.DictReader(handle)]


def test_ross308_iranian_published_diets_market_cost_and_mixing_scenario():
    """Replay the published Iranian Ross diets with dated, non-operational price assumptions."""
    backend_root = Path(__file__).resolve().parents[1]
    benchmark_path = (
        backend_root / "vendor" / "adineh_v163" / "package" / "core_engine"
        / "data" / "benchmark_diets" / "ross308_iran_zinc_2024_formulations.csv"
    )
    price_path = (
        backend_root / "tests" / "fixtures"
        / "ross308_iran_zinc_2024_price_scenario_1405-09-24.csv"
    )

    formula_rows = _read_csv(benchmark_path)
    price_rows = _read_csv(price_path)
    assert len(formula_rows) == 36
    assert len(price_rows) == 12

    prices: dict[str, Decimal] = {}
    lows: dict[str, Decimal] = {}
    highs: dict[str, Decimal] = {}
    for row in price_rows:
        ingredient_id = row["ingredient_id"]
        assert ingredient_id not in prices
        assert row["quote_status"] == "PENDING_REVIEW"
        assert row["production_eligible"].lower() == "false"
        assert row["raw_price_unit"] in {"TOMAN_PER_KG", "IRR_PER_KG"}
        prices[ingredient_id] = (
            Decimal(normalize_price_to_irr_per_kg(row["raw_price"], row["raw_price_unit"])) / Decimal("10")
        )
        lows[ingredient_id] = (
            Decimal(normalize_price_to_irr_per_kg(row["low_price"], row["raw_price_unit"])) / Decimal("10")
        )
        highs[ingredient_id] = (
            Decimal(normalize_price_to_irr_per_kg(row["high_price"], row["raw_price_unit"])) / Decimal("10")
        )
        assert lows[ingredient_id] <= prices[ingredient_id] <= highs[ingredient_id]
        if row["provenance_class"] == "SCENARIO_ASSUMPTION":
            assert not row["source_url"]
        else:
            assert row["source_url"] and row["source_date_jalali"] == "1405/09/24"

    expected_base_cost = {
        "STARTER": Decimal("85362.83"),
        "GROWER": Decimal("82988.795"),
        "FINISHER": Decimal("80613.65"),
    }
    for phase, expected_cost in expected_base_cost.items():
        phase_rows = [row for row in formula_rows if row["phase"] == phase]
        assert len(phase_rows) == 12
        assert all(row["solver_eligible"].lower() == "false" for row in phase_rows)
        inclusion_pct = {
            row["source_ingredient_key"]: Decimal(row["inclusion_pct"])
            for row in phase_rows
        }
        assert set(inclusion_pct) == set(prices)
        assert abs(sum(inclusion_pct.values()) - Decimal("100")) <= Decimal("0.02")

        base_cost = sum(inclusion_pct[key] / Decimal("100") * prices[key] for key in inclusion_pct)
        low_cost = sum(inclusion_pct[key] / Decimal("100") * lows[key] for key in inclusion_pct)
        high_cost = sum(inclusion_pct[key] / Decimal("100") * highs[key] for key in inclusion_pct)
        assert float(base_cost) == pytest.approx(float(expected_cost), abs=0.01)
        assert low_cost < base_cost < high_cost

        sheet = build_mixing_sheet(
            {key: float(value / Decimal("100")) for key, value in inclusion_pct.items()},
            1000,
            batch_count=1,
            display_unit="kg",
            scale_increment_kg=0.01,
            max_rounding_error_fraction=0.001,
        )
        assert sheet["status"] == "MIXING_SHEET_READY"
        assert sheet["rounding_passed"] is True
        assert sheet["production_status"] == "INSTRUCTIONS_ONLY_NOT_PRODUCTION_CONFIRMATION"
        actual = {
            row["ingredient_id"]: row["rounded_amount_all_batches_kg"]
            for row in sheet["items"]
        }
        reconciled = reconcile_actual_weighing(sheet, actual, tolerance_fraction=0.001)
        assert reconciled["status"] == "WEIGHING_RECONCILED_PASS"
        assert reconciled["passed"] is True
        assert reconciled["production_release"] is False

        deviated = dict(actual)
        first_id = next(iter(deviated))
        deviated[first_id] += 1.0
        deviation_check = reconcile_actual_weighing(sheet, deviated, tolerance_fraction=0.001)
        assert deviation_check["status"] == "WEIGHING_DEVIATION"
        assert deviation_check["passed"] is False
