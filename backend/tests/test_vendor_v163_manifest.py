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


def test_reconcile_only_when_repo_pin_and_nested_manifest_agree(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    package = tmp_path / "package"
    relative = "core_engine/tests/test_indian_river.py"
    source = package / relative
    source.parent.mkdir(parents=True)
    source.write_bytes(b"reviewed canonical test bytes\n")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    monkeypatch.setitem(vendor_script.TRUSTED_ARCHIVE_MANIFEST_RECONCILIATIONS, relative, digest)

    write_csv(
        package / "core_engine" / "MANIFEST_SHA256.csv",
        ["path", "sha256"],
        [{"path": "tests/test_indian_river.py", "sha256": digest}],
    )
    root_manifest = package / "MANIFEST_SHA256.csv"
    write_csv(
        root_manifest,
        ["relative_path", "sha256", "size_bytes"],
        [{"relative_path": relative, "sha256": "0" * 64, "size_bytes": "1"}],
    )

    reconciled = vendor_script.reconcile_known_manifest_mismatch(package, root_manifest, "relative_path")

    assert len(reconciled) == 1
    assert reconciled[0]["verified_file_sha256"] == digest
    assert vendor_script.verify_manifest(package, root_manifest, "relative_path") == 1
    assert vendor_script.verify_manifest(
        package / "core_engine",
        package / "core_engine" / "MANIFEST_SHA256.csv",
        "path",
    ) == 1


def test_unknown_or_unpinned_mismatch_remains_blocked(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    package = tmp_path / "package"
    relative = "core_engine/tests/test_indian_river.py"
    source = package / relative
    source.parent.mkdir(parents=True)
    source.write_bytes(b"unreviewed bytes")
    root_manifest = package / "MANIFEST_SHA256.csv"
    write_csv(
        root_manifest,
        ["relative_path", "sha256"],
        [{"relative_path": relative, "sha256": "0" * 64}],
    )
    monkeypatch.setitem(vendor_script.TRUSTED_ARCHIVE_MANIFEST_RECONCILIATIONS, relative, "f" * 64)

    with pytest.raises(RuntimeError, match="Untrusted manifest mismatch"):
        vendor_script.reconcile_known_manifest_mismatch(package, root_manifest, "relative_path")


def test_nested_manifest_must_confirm_pinned_digest(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    package = tmp_path / "package"
    relative = "core_engine/tests/test_indian_river.py"
    source = package / relative
    source.parent.mkdir(parents=True)
    source.write_bytes(b"reviewed canonical test bytes\n")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    monkeypatch.setitem(vendor_script.TRUSTED_ARCHIVE_MANIFEST_RECONCILIATIONS, relative, digest)
    write_csv(
        package / "core_engine" / "MANIFEST_SHA256.csv",
        ["path", "sha256"],
        [{"path": "tests/test_indian_river.py", "sha256": "f" * 64}],
    )
    root_manifest = package / "MANIFEST_SHA256.csv"
    write_csv(
        root_manifest,
        ["relative_path", "sha256"],
        [{"relative_path": relative, "sha256": "0" * 64}],
    )

    with pytest.raises(RuntimeError, match="not independently confirmed"):
        vendor_script.reconcile_known_manifest_mismatch(package, root_manifest, "relative_path")
