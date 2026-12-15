from adineh_v163.validator import validate_formula


def test_validator_accepts_denominator_exactly_at_minimum():
    nutrients = {"A": {"NUM": 5e-10, "DEN": 1e-9}}
    report = validate_formula(
        {"A": 1.0}, nutrients, {},
        ratio_constraints=(("NUM", "DEN", 0.5, 1e-9, 0.5),),
        require_metadata=False,
    )
    assert report.passed, report.errors


def test_validator_rejects_denominator_below_minimum_even_when_ratio_is_valid():
    nutrients = {"A": {"NUM": 2.5e-10, "DEN": 5e-10}}
    report = validate_formula(
        {"A": 1.0}, nutrients, {},
        ratio_constraints=(("NUM", "DEN", 0.5, 1e-9, 0.5),),
        require_metadata=False,
    )
    assert not report.passed
    assert any("denominator not positive/above epsilon" in error for error in report.errors)
