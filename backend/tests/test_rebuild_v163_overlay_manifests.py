from __future__ import annotations

import importlib.util
from pathlib import Path


SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "rebuild_v163_overlay_manifests.py"
SPEC = importlib.util.spec_from_file_location("rebuild_v163_overlay_manifests_test", SCRIPT_PATH)
assert SPEC is not None and SPEC.loader is not None
generator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(generator)


def test_rebuild_generates_both_manifest_layers(tmp_path: Path) -> None:
    overlay = tmp_path / "overlay"
    core = overlay / "core_engine"
    (core / "src").mkdir(parents=True)
    (core / "src" / "engine.py").write_text("value = 1\n", encoding="utf-8")
    (overlay / "README_FA.md").write_text("overlay readme\n", encoding="utf-8")

    root_count, core_count = generator.rebuild_manifests(overlay)

    assert root_count == 3
    assert core_count == 1
    import csv

    with (overlay / "MANIFEST_SHA256.csv").open(encoding="utf-8", newline="") as stream:
        root_rows = list(csv.DictReader(stream))
    with (core / "MANIFEST_SHA256.csv").open(encoding="utf-8", newline="") as stream:
        core_rows = list(csv.DictReader(stream))
    assert {row["relative_path"] for row in root_rows} == {
        "README_FA.md",
        "core_engine/MANIFEST_SHA256.csv",
        "core_engine/src/engine.py",
    }
    assert {row["path"] for row in core_rows} == {"src/engine.py"}
