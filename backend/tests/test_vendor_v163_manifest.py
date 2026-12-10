from __future__ import annotations

import csv
import hashlib
import importlib.util
from pathlib import Path

import pytest


SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "vendor_v163.py"
SPEC = importlib.util.spec_from_file_location("vendor_v163_manifest_test", SCRIPT_PATH)
assert SPEC is not None and SPEC.loader is not None
vendor_script = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(vendor_script)


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def test_overlay_files_require_both_manifest_layers(tmp_path: Path) -> None:
    overlay = tmp_path / "overlay"
    core_file = overlay / "core_engine" / "tests" / "test_indian_river.py"
    core_file.parent.mkdir(parents=True)
    core_file.write_bytes(b"reviewed overlay bytes\n")
    digest = hashlib.sha256(core_file.read_bytes()).hexdigest()
    write_csv(
        overlay / "core_engine" / "MANIFEST_SHA256.csv",
        ["path", "sha256"],
        [{"path": "tests/test_indian_river.py", "sha256": digest}],
    )
    core_manifest_digest = hashlib.sha256(
        (overlay / "core_engine" / "MANIFEST_SHA256.csv").read_bytes()
    ).hexdigest()
    write_csv(
        overlay / "MANIFEST_SHA256.csv",
        ["relative_path", "sha256", "size_bytes"],
        [
            {
                "relative_path": "core_engine/tests/test_indian_river.py",
                "sha256": digest,
                "size_bytes": str(core_file.stat().st_size),
            },
            {
                "relative_path": "core_engine/MANIFEST_SHA256.csv",
                "sha256": core_manifest_digest,
                "size_bytes": str((overlay / "core_engine" / "MANIFEST_SHA256.csv").stat().st_size),
            },
        ],
    )

    assert vendor_script.verify_overlay_tree(overlay) == 2


def test_overlay_tampering_is_rejected(tmp_path: Path) -> None:
    overlay = tmp_path / "overlay"
    core_file = overlay / "core_engine" / "tests" / "test_indian_river.py"
    core_file.parent.mkdir(parents=True)
    core_file.write_bytes(b"reviewed overlay bytes\n")
    digest = hashlib.sha256(core_file.read_bytes()).hexdigest()
    write_csv(
        overlay / "core_engine" / "MANIFEST_SHA256.csv",
        ["path", "sha256"],
        [{"path": "tests/test_indian_river.py", "sha256": digest}],
    )
    core_manifest_digest = hashlib.sha256(
        (overlay / "core_engine" / "MANIFEST_SHA256.csv").read_bytes()
    ).hexdigest()
    write_csv(
        overlay / "MANIFEST_SHA256.csv",
        ["relative_path", "sha256"],
        [
            {"relative_path": "core_engine/tests/test_indian_river.py", "sha256": digest},
            {"relative_path": "core_engine/MANIFEST_SHA256.csv", "sha256": core_manifest_digest},
        ],
    )
    core_file.write_bytes(b"tampered after manifest")

    with pytest.raises(RuntimeError, match="root manifest mismatch"):
        vendor_script.verify_overlay_tree(overlay)


def test_merged_manifests_are_regenerated_and_verified(tmp_path: Path) -> None:
    package = tmp_path / "package"
    core = package / "core_engine"
    (core / "src").mkdir(parents=True)
    (core / "src" / "engine.py").write_text("value = 1\n", encoding="utf-8")
    (package / "README.md").write_text("merged package\n", encoding="utf-8")

    root_count, core_count = vendor_script.regenerate_package_manifests(package)

    assert root_count == 3
    assert core_count == 1
    assert vendor_script.verify_manifest(package, package / "MANIFEST_SHA256.csv", "relative_path") == root_count
    assert vendor_script.verify_manifest(core, core / "MANIFEST_SHA256.csv", "path") == core_count


def test_overlay_manifest_rejects_missing_listed_files(tmp_path: Path) -> None:
    overlay = tmp_path / "overlay"
    core_file = overlay / "core_engine" / "tests" / "test_indian_river.py"
    core_file.parent.mkdir(parents=True)
    core_file.write_bytes(b"reviewed overlay bytes\\n")
    digest = hashlib.sha256(core_file.read_bytes()).hexdigest()
    write_csv(
        overlay / "core_engine" / "MANIFEST_SHA256.csv",
        ["path", "sha256"],
        [{"path": "tests/test_indian_river.py", "sha256": digest}],
    )
    core_manifest = overlay / "core_engine" / "MANIFEST_SHA256.csv"
    core_manifest_digest = hashlib.sha256(core_manifest.read_bytes()).hexdigest()
    write_csv(
        overlay / "MANIFEST_SHA256.csv",
        ["relative_path", "sha256", "size_bytes"],
        [
            {
                "relative_path": "core_engine/tests/test_indian_river.py",
                "sha256": digest,
                "size_bytes": str(core_file.stat().st_size),
            },
            {
                "relative_path": "core_engine/MANIFEST_SHA256.csv",
                "sha256": core_manifest_digest,
                "size_bytes": str(core_manifest.stat().st_size),
            },
        ],
    )
    core_file.unlink()

    with pytest.raises(RuntimeError, match="manifest entries missing"):
        vendor_script.verify_overlay_tree(overlay)


def test_canonical_manifest_rejects_unmanifested_extra_files(tmp_path: Path) -> None:
    package = tmp_path / "package"
    package.mkdir()
    tracked = package / "tracked.txt"
    tracked.write_text("tracked\\n", encoding="utf-8")
    digest = hashlib.sha256(tracked.read_bytes()).hexdigest()
    manifest = package / "MANIFEST_SHA256.csv"
    write_csv(manifest, ["relative_path", "sha256"], [{"relative_path": "tracked.txt", "sha256": digest}])
    assert vendor_script.verify_manifest(package, manifest, "relative_path") == 1

    (package / "untracked.txt").write_text("untracked\\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="Unmanifested files"):
        vendor_script.verify_manifest(package, manifest, "relative_path")


def test_canonical_manifest_rejects_duplicate_paths(tmp_path: Path) -> None:
    package = tmp_path / "package"
    package.mkdir()
    tracked = package / "tracked.txt"
    tracked.write_text("tracked\\n", encoding="utf-8")
    digest = hashlib.sha256(tracked.read_bytes()).hexdigest()
    manifest = package / "MANIFEST_SHA256.csv"
    write_csv(
        manifest,
        ["relative_path", "sha256"],
        [
            {"relative_path": "tracked.txt", "sha256": digest},
            {"relative_path": "tracked.txt", "sha256": digest},
        ],
    )
    with pytest.raises(RuntimeError, match="Duplicate manifest path"):
        vendor_script.verify_manifest(package, manifest, "relative_path")


def test_canonical_manifest_allows_only_exact_overlay_replaced_file(tmp_path: Path) -> None:
    package = tmp_path / "package"
    package.mkdir()
    replaced = package / "core_engine" / "tests" / "test_indian_river.py"
    replaced.parent.mkdir(parents=True)
    replaced.write_bytes(b"overlay replacement\n")
    stale_digest = hashlib.sha256(b"stale archive bytes\n").hexdigest()
    manifest = package / "MANIFEST_SHA256.csv"
    write_csv(
        manifest,
        ["relative_path", "sha256"],
        [{"relative_path": "core_engine/tests/test_indian_river.py", "sha256": stale_digest}],
    )

    assert vendor_script.verify_manifest(
        package,
        manifest,
        "relative_path",
        allowed_replaced_files={"core_engine/tests/test_indian_river.py"},
    ) == 1


def test_canonical_manifest_still_rejects_non_overlay_mismatch(tmp_path: Path) -> None:
    package = tmp_path / "package"
    package.mkdir()
    tracked = package / "tracked.txt"
    tracked.write_bytes(b"actual bytes\n")
    manifest = package / "MANIFEST_SHA256.csv"
    write_csv(
        manifest,
        ["relative_path", "sha256"],
        [{"relative_path": "tracked.txt", "sha256": hashlib.sha256(b"stale bytes\n").hexdigest()}],
    )

    with pytest.raises(RuntimeError, match="Manifest hash mismatch: tracked.txt"):
        vendor_script.verify_manifest(
            package,
            manifest,
            "relative_path",
            allowed_replaced_files={"core_engine/tests/test_indian_river.py"},
        )


def test_canonical_manifest_requires_every_allowed_replacement_to_be_observed(tmp_path: Path) -> None:
    package = tmp_path / "package"
    package.mkdir()
    tracked = package / "tracked.txt"
    tracked.write_bytes(b"actual bytes\n")
    manifest = package / "MANIFEST_SHA256.csv"
    write_csv(
        manifest,
        ["relative_path", "sha256"],
        [{"relative_path": "tracked.txt", "sha256": hashlib.sha256(tracked.read_bytes()).hexdigest()}],
    )

    with pytest.raises(RuntimeError, match="Expected exact overlay-replaced manifest mismatches"):
        vendor_script.verify_manifest(
            package,
            manifest,
            "relative_path",
            allowed_replaced_files={"core_engine/tests/test_indian_river.py"},
        )
