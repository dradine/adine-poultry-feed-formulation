#!/usr/bin/env python3
"""Regenerate version-controlled v1.6.3 overlay manifests from Git-checked-out files.

Overlay content is pinned by the Git commit. These CSV manifests are derived
integrity indexes, not independent signatures; they are rebuilt after edits and
then checked by vendor_v163.py before any overlay is applied.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
from pathlib import Path


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _files(root: Path, excluded: Path) -> list[Path]:
    result = []
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise RuntimeError(f"Overlay symlinks are forbidden: {path}")
        if path.is_file() and path != excluded:
            result.append(path)
    return result


def rebuild_manifests(overlay_root: Path) -> tuple[int, int]:
    overlay_root = overlay_root.resolve()
    core_root = overlay_root / "core_engine"
    if not overlay_root.is_dir() or not core_root.is_dir():
        raise RuntimeError("Overlay root and core_engine directory are required")

    core_manifest = core_root / "MANIFEST_SHA256.csv"
    core_rows = [
        (path.relative_to(core_root).as_posix(), sha256_file(path))
        for path in _files(core_root, core_manifest)
    ]
    with core_manifest.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\\n")
        writer.writerow(["path", "sha256"])
        writer.writerows(core_rows)

    root_manifest = overlay_root / "MANIFEST_SHA256.csv"
    root_rows = [
        (path.relative_to(overlay_root).as_posix(), sha256_file(path), str(path.stat().st_size))
        for path in _files(overlay_root, root_manifest)
    ]
    with root_manifest.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\\n")
        writer.writerow(["relative_path", "sha256", "size_bytes"])
        writer.writerows(root_rows)
    return len(root_rows), len(core_rows)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--overlay-root", required=True, type=Path)
    args = parser.parse_args()
    root_count, core_count = rebuild_manifests(args.overlay_root)
    print(f"REBUILT V1.6.3 OVERLAY MANIFESTS: root_files={root_count}; core_files={core_count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
