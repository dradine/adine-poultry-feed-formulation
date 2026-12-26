from types import SimpleNamespace
from adineh.main import _source_manifest
from adineh.schemas import SourceProvenance


def test_distinct_version_ids_are_not_collapsed():
    base = dict(source_id="guide", source_version="1", source_hash="a" * 64,
                locator="table 1", evidence_class="breeder_recommendation")
    first = SourceProvenance(**base, source_version_id="version-a")
    second = SourceProvenance(**base, source_version_id="version-b")
    request = SimpleNamespace(profile_provenance=first, ingredients=[],
        requirements=[SimpleNamespace(provenance=x) for x in (second, first)])
    result = _source_manifest(request)
    assert len(result) == 2
    assert {x["source_version_id"] for x in result} == {"version-a", "version-b"}
