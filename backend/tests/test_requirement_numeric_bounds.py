import pytest

from adineh.requirements import _decision


@pytest.mark.parametrize("bounds", [
    {"lower_value": float("nan")},
    {"lower_value": float("inf")},
    {"lower_value": -1},
    {"lower_value": 3, "upper_value": 2},
    {"lower_value": 1, "target_value": float("nan")},
])
def test_invalid_requirement_bounds_are_rejected(bounds):
    with pytest.raises(ValueError):
        _decision({}, bounds)


def test_zero_lower_bound_is_valid():
    profile = dict(source_id="guide", source_version="1", source_hash="a" * 64,
                   requirement_profile_id="p", evidence_class="breeder_recommendation")
    row = dict(nutrient_id="TEST", unit="g/kg", basis="as_fed",
               source_locator="table 1", lower_value=0, upper_value=2)
    assert _decision(profile, row).value == 0
