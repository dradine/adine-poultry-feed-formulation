from dataclasses import asdict
import pytest
from adineh.requirements import _decision


def profile():
    return dict(requirement_profile_id="p", evidence_class="breeder_recommendation",
                source_id="guide", source_version="v1", source_hash="a"*64,
                source_version_approval_status="approved", license_status="approved")


def row():
    return dict(nutrient_id="LYSINE", target_value=1.1, unit="%", basis="as_fed",
                source_locator="table 2", source_version_id="row-version",
                source_versions=dict(version_label="extract-v2", sha256="b"*64,
                    approval_status="draft", source_documents=dict(source_id="extract", license_status="unknown")))


def test_row_source_overrides_profile_without_inheriting_approval():
    d = _decision(profile(), row())
    assert (d.source_id, d.source_version, d.source_hash) == ("extract", "extract-v2", "b"*64)
    assert d.source_version_id == "row-version"
    assert d.source_version_approval_status == "draft"
    assert d.license_status == "unknown"
    assert asdict(d)["source_version_id"] == "row-version"


def test_explicit_missing_source_fails_closed():
    r = row()
    r["source_versions"] = None
    with pytest.raises(ValueError, match="source version metadata"):
        _decision(profile(), r)


def test_legacy_fixture_without_row_fk_uses_profile():
    r = row()
    del r["source_version_id"]
    d = _decision(profile(), r)
    assert d.source_id == "guide"
    assert d.source_version_id is None
