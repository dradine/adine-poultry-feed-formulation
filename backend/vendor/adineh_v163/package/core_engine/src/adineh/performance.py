"""Exact breeder performance-reference adapters; no daily interpolation or extrapolation."""
from __future__ import annotations

from pathlib import Path
import csv
import math


class PerformanceReferenceError(ValueError):
    pass


class ArianPerformanceReference:
    """Arian 1399 Table 25: mixed-sex weekly BW, cumulative FI and cumulative FCR."""

    def __init__(self, data_dir: str | Path):
        root = Path(data_dir)
        with (root / "arian_performance_reference_1399.csv").open(
            encoding="utf-8-sig", newline=""
        ) as f:
            self.rows = list(csv.DictReader(f))
        with (root / "arian_performance_weekly_derived_1399.csv").open(
            encoding="utf-8-sig", newline=""
        ) as f:
            self.derived = list(csv.DictReader(f))
        if len(self.rows) != 6 or [int(r["age_day"]) for r in self.rows] != [7, 14, 21, 28, 35, 42]:
            raise PerformanceReferenceError("Arian Table 25 must contain exact week 1–6 records")

    def at_exact_age(self, age_day: int) -> dict:
        if isinstance(age_day, bool) or not isinstance(age_day, int) or age_day < 0:
            raise PerformanceReferenceError("age_day must be a non-negative integer")
        matches = [r for r in self.rows if int(r["age_day"]) == age_day]
        if len(matches) != 1:
            raise PerformanceReferenceError(
                "Arian Table 25 contains weekly observations only at days 7, 14, 21, 28, 35 and 42; "
                "no interpolation or extrapolation is performed"
            )
        r = matches[0]
        return {
            "strain_product_id": r["strain_product_id"],
            "age_day": int(r["age_day"]),
            "week": int(r["week"]),
            "body_weight_g": float(r["body_weight_g"]),
            "cumulative_feed_intake_g_bird": float(r["cumulative_feed_intake_g_bird"]),
            "cumulative_fcr": float(r["cumulative_fcr"]),
            "sex_basis": r["sex_basis"],
            "source_id": r["source_id"],
            "source_version": r["source_version"],
            "source_locator": r["source_locator"],
            "evidence_class": r["evidence_class"],
            "production_eligible": False,
        }

    def interval(self, start_day: int, end_day: int) -> dict:
        if isinstance(start_day, bool) or isinstance(end_day, bool):
            raise PerformanceReferenceError("interval days must be integers")
        if not isinstance(start_day, int) or not isinstance(end_day, int) or end_day <= start_day:
            raise PerformanceReferenceError("end_day must be an integer greater than start_day")
        matches = [
            r for r in self.derived
            if int(r["interval_start_day"]) == start_day and int(r["interval_end_day"]) == end_day
        ]
        if len(matches) != 1:
            raise PerformanceReferenceError(
                "Only source-aligned weekly intervals are available; no custom interval interpolation"
            )
        r = matches[0]
        parse = lambda x: None if x == "" else float(x)
        return {
            "interval_start_day": start_day,
            "interval_end_day": end_day,
            "feed_intake_increment_g_bird": float(r["feed_intake_increment_g_bird"]),
            "mean_feed_intake_g_bird_day": float(r["mean_feed_intake_g_bird_day"]),
            "body_weight_gain_g": parse(r["body_weight_gain_g"]),
            "mean_daily_gain_g_day": parse(r["mean_daily_gain_g_day"]),
            "interval_fcr": parse(r["interval_fcr"]),
            "derivation": r["derivation"],
            "source_id": r["source_id"],
            "source_version": r["source_version"],
            "evidence_class": "DERIVED_FROM_SOURCE_WEEKLY_CUMULATIVES",
            "production_eligible": False,
        }

    def all_weekly_points(self) -> list[dict]:
        return [self.at_exact_age(int(r["age_day"])) for r in self.rows]
