from pathlib import Path
import sys

import pytest

_TEST_FILE = Path(__file__).resolve()
_SOURCE_ROOTS = []
for _ancestor in _TEST_FILE.parents:
    _SOURCE_ROOTS.append(_ancestor / "src")
    _SOURCE_ROOTS.append(
        _ancestor / "vendor" / "adineh_v163" / "package" / "core_engine" / "src"
    )
for _source_root in _SOURCE_ROOTS:
    if (_source_root / "adine").is_dir() or (_source_root / "adineh_v163").is_dir():
        sys.path.insert(0, str(_source_root))
        break

try:
    from adine.phase_formulation import (  # noqa: E402
        PhaseFormulationError,
        _source_basis_metadata,
    )
except ModuleNotFoundError as _vendor_import_error:
    # The vendor script mirrors this test into backend/tests/v1_6_3, where
    # the active application uses the isolated adineh_v163 namespace.
    try:
        from adineh_v163.phase_formulation import (  # noqa: E402
            PhaseFormulationError,
            _source_basis_metadata,
        )
    except ModuleNotFoundError:
        raise _vendor_import_error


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
