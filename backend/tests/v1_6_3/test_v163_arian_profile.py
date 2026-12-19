from pathlib import Path
import pytest

from adineh_v163.performance import ArianPerformanceReference, PerformanceReferenceError
from adineh_v163.breeder_specs import BreederSpecResolver, BreederSpecError


DATA = Path(__file__).parents[2] / "vendor/adineh_v163/package/core_engine/data"


def test_arian_performance_exact_weekly_points():
    ref = ArianPerformanceReference(DATA)
    x = ref.at_exact_age(42)
    assert x["body_weight_g"] == 2570
    assert x["cumulative_feed_intake_g_bird"] == 4652
    assert x["cumulative_fcr"] == pytest.approx(1.81)
    assert x["sex_basis"] == "MIXED_MALE_FEMALE"
    assert x["production_eligible"] is False


def test_arian_performance_no_daily_interpolation():
    ref = ArianPerformanceReference(DATA)
    with pytest.raises(PerformanceReferenceError):
        ref.at_exact_age(20)


def test_arian_weekly_increment_derived_and_marked():
    ref = ArianPerformanceReference(DATA)
    x = ref.interval(35, 42)
    assert x["feed_intake_increment_g_bird"] == 1382
    assert x["body_weight_gain_g"] == 600
    assert x["mean_daily_gain_g_day"] == pytest.approx(600 / 7)
    assert x["production_eligible"] is False


def test_arian_first_week_no_invented_initial_weight():
    ref = ArianPerformanceReference(DATA)
    x = ref.interval(0, 7)
    assert x["body_weight_gain_g"] is None
    assert x["mean_daily_gain_g_day"] is None


def test_arian_nutrition_master_has_source_version_1399():
    resolver = BreederSpecResolver(DATA / "breeder_nutrition_specs.csv")
    x = resolver.resolve("ARIAN_BROILER", "NOT_SPECIFIED", "STARTER", "ME", "1399", "15")
    assert x["source_id"] == "ARIAN_BROILER_GUIDE_1399"
    assert x["parsed_value"] == 2870
