from types import SimpleNamespace

from adineh.main import _source_manifest


def test_manifest_preserves_distinct_evidence_and_license():
    source = dict(source_id="guide", source_version="v1", source_hash="a" * 64,
                  locator="table 1", evidence_class="breeder_recommendation",
                  license_status="unknown")
    other = {**source, "license_status": "research_only"}
    third = {**source, "evidence_class": "NASEM_minimum"}
    request = SimpleNamespace(
        profile_provenance=source,
        requirements=[SimpleNamespace(provenance=x) for x in (source, other, third)],
        ingredients=[],
    )
    manifest = _source_manifest(request)
    assert len(manifest) == 3
    assert source in manifest and other in manifest and third in manifest


def test_manifest_keeps_distinct_locators_and_deduplicates_exact_sources():
    source = dict(source_id="guide", source_version="v1", source_hash="a" * 64,
                  locator="table 1", evidence_class="breeder_recommendation")
    request = SimpleNamespace(profile_provenance=source, ingredients=[],
        requirements=[SimpleNamespace(provenance={**source, "locator": "table 2"}),
                      SimpleNamespace(provenance=source)])
    assert len(_source_manifest(request)) == 2
