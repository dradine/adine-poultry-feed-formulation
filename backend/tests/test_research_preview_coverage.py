import pytest

from adineh.requirements import validate_research_omitted_requirement_ids


def test_research_omitted_requirements_must_still_resolve_to_source_rows():
    assert validate_research_omitted_requirement_ids(
        ["AMEn", "CRUDE_PROTEIN"],
        ["LYSINE", "CALCIUM_TOTAL"],
        {"AMEn", "CRUDE_PROTEIN", "LYSINE", "CALCIUM_TOTAL"},
    ) == ["CALCIUM_TOTAL", "LYSINE"]


@pytest.mark.parametrize(
    ("included", "omitted", "resolved", "message"),
    [
        (["AMEn"], ["AMEn"], {"AMEn"}, "both included and omitted"),
        (["AMEn"], ["LYSINE", "LYSINE"], {"AMEn", "LYSINE"}, "must be unique"),
        (["AMEn"], ["UNKNOWN_NUTRIENT"], {"AMEn"}, "must still resolve"),
        (["AMEn", "AMEn"], [], {"AMEn"}, "must be unique"),
    ],
)
def test_research_omitted_requirement_contract_fails_closed(included, omitted, resolved, message):
    with pytest.raises(ValueError, match=message):
        validate_research_omitted_requirement_ids(included, omitted, resolved)
