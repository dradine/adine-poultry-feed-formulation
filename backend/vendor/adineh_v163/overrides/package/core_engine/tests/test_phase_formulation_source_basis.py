import pytest

try:
    from adine.phase_formulation import (
        PhaseFormulationError,
        _source_basis_metadata,
    )
except ModuleNotFoundError:
    # The vendor script also mirrors these tests into the active app suite,
    # whose isolated namespace is adineh_v163 rather than adine.
    from adineh_v163.phase_formulation import (
        PhaseFormulationError,
        _source_basis_metadata,
    )


@pytest.mark.parametrize(
    "source_basis, expected",
    [
        ("AMEn; as-fed feed", ("as-fed", "AMEn")),
        ("SID, as-fed diet", ("as-fed", "SID")),
        ("as-fed diet", ("as-fed", "not_applicable")),
        ("total, as-fed diet", ("as-fed", "not_applicable")),
        ("classical available P, as-fed diet", ("as-fed", "AVAILABLE_CLASSICAL")),
        ("minimum in complete feed; ingredient contribution included", ("as-fed", "not_applicable")),
        ("supplemented amount per kg complete feed", ("as-fed", "not_applicable")),
    ],
)
def test_indian_river_source_basis_maps_to_separate_physical_basis_and_system(source_basis, expected):
    assert _source_basis_metadata(source_basis) == expected


def test_indian_river_source_basis_unknown_wording_fails_closed():
    with pytest.raises(PhaseFormulationError, match="unsupported Indian River source basis"):
        _source_basis_metadata("dry matter; guessed digestible")
