#!/usr/bin/env python3
"""Safely vendor the signed-off Adineh v1.6.3 source archive into an isolated namespace.

This script never copies vendor SQL migrations into the active Supabase migration
directory and never overwrites the active adineh package.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import re
import shutil
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

EXPECTED_ARCHIVE_SHA256 = "e76bbbff74d1514145f8260b1b83b50d1df1c005e7128961c0bded4bc2aa0743"
ARCHIVE_ROOT = "Adineh_Broiler_Ration_Developer_Package_v1_6_3"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_manifest(
    root: Path,
    manifest: Path,
    path_column: str,
    *,
    allowed_replaced_files: set[str] | None = None,
) -> int:
    """Verify a pinned package manifest, allowing only exact files replaced by verified overlays.

    The archive SHA-256 remains the trust anchor. A stale embedded hash is tolerated
    only when that exact relative path is covered by the separately verified overlay;
    the merged package manifests are regenerated after the replacement is applied.
    """
    if not manifest.is_file() or manifest.is_symlink():
        raise RuntimeError(f"Missing or unsafe manifest: {manifest}")
    root_resolved = root.resolve()
    entries: dict[str, str] = {}
    mismatches: set[str] = set()
    allowed = allowed_replaced_files or set()
    with manifest.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            relative = row.get(path_column, "")
            expected = row.get("sha256", "").lower()
            if not relative or not re.fullmatch(r"[0-9a-f]{64}", expected):
                raise RuntimeError(f"Malformed manifest row in {manifest}: {row}")
            if relative in entries:
                raise RuntimeError(f"Duplicate manifest path in {manifest}: {relative}")
            target = (root / relative).resolve()
            if root_resolved not in target.parents:
                raise RuntimeError(f"Manifest path escapes package root: {relative}")
            if not target.is_file() or target.is_symlink():
                raise RuntimeError(f"Manifest file missing or unsafe: {relative}")
            if sha256_file(target) != expected:
                if relative not in allowed:
                    raise RuntimeError(f"Manifest hash mismatch: {relative}")
                mismatches.add(relative)
            entries[relative] = expected

    if not entries:
        raise RuntimeError(f"Empty manifest: {manifest}")
    if mismatches != allowed:
        raise RuntimeError(
            f"Expected exact overlay-replaced manifest mismatches {sorted(allowed)}, "
            f"observed {sorted(mismatches)} in {manifest}"
        )

    actual_files: set[str] = set()
    for path in root.rglob("*"):
        if path.is_symlink():
            raise RuntimeError(f"Symlink is not permitted in manifested tree: {path}")
        if path.is_file() and path != manifest:
            actual_files.add(path.relative_to(root).as_posix())

    unmanifested = sorted(actual_files - set(entries))
    missing = sorted(set(entries) - actual_files)
    if unmanifested:
        raise RuntimeError(f"Unmanifested files in package tree: {unmanifested}")
    if missing:
        raise RuntimeError(f"Manifest files missing from package tree: {missing}")
    return len(entries)




def _manifest_entries(manifest: Path, path_column: str) -> dict[str, str]:
    if not manifest.is_file():
        raise RuntimeError(f"Missing manifest: {manifest}")
    with manifest.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    entries: dict[str, str] = {}
    for row in rows:
        relative = row.get(path_column, "")
        digest = row.get("sha256", "").lower()
        if not relative or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise RuntimeError(f"Malformed manifest row in {manifest}: {row}")
        if relative in entries:
            raise RuntimeError(f"Duplicate manifest path in {manifest}: {relative}")
        entries[relative] = digest
    if not entries:
        raise RuntimeError(f"Empty manifest: {manifest}")
    return entries


def verify_overlay_tree(overlay_root: Path) -> int:
    """Verify every supplied overlay file against both overlay manifest layers."""
    root_manifest = overlay_root / "MANIFEST_SHA256.csv"
    root_entries = _manifest_entries(root_manifest, "relative_path")
    core_manifest = overlay_root / "core_engine" / "MANIFEST_SHA256.csv"
    core_entries = _manifest_entries(core_manifest, "path")
    count = 0
    errors: list[str] = []
    seen_root_entries: set[str] = set()
    seen_core_entries: set[str] = set()
    for path in sorted(overlay_root.rglob("*")):
        if path.is_symlink():
            errors.append(f"symlink is not permitted: {path}")
            continue
        if not path.is_file() or path == root_manifest:
            continue
        relative = path.relative_to(overlay_root).as_posix()
        seen_root_entries.add(relative)
        actual = sha256_file(path)
        expected = root_entries.get(relative)
        if expected is None or actual != expected:
            errors.append(f"root manifest mismatch {relative}: expected={expected}; actual={actual}")
        if relative.startswith("core_engine/") and relative != "core_engine/MANIFEST_SHA256.csv":
            core_relative = relative[len("core_engine/"):]
            seen_core_entries.add(core_relative)
            core_expected = core_entries.get(core_relative)
            if core_expected is None or actual != core_expected:
                errors.append(f"core manifest mismatch {relative}: expected={core_expected}; actual={actual}")
        count += 1

    missing_root = sorted(set(root_entries) - seen_root_entries)
    missing_core = sorted(set(core_entries) - seen_core_entries)
    if missing_root:
        errors.append(f"root manifest entries missing from overlay tree: {missing_root}")
    if missing_core:
        errors.append(f"core manifest entries missing from overlay tree: {missing_core}")
    if errors:
        raise RuntimeError("Vendor overlay manifest validation failed: " + " | ".join(errors))
    return count


def regenerate_package_manifests(package: Path) -> tuple[int, int]:
    """Rebuild manifests for the merged, already-verified package after applying overlays."""
    core = package / "core_engine"
    core_manifest = core / "MANIFEST_SHA256.csv"
    core_rows = [
        (path.relative_to(core).as_posix(), sha256_file(path))
        for path in sorted(core.rglob("*"))
        if path.is_file() and path != core_manifest and not path.is_symlink()
    ]
    with core_manifest.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["path", "sha256"])
        writer.writerows(core_rows)

    root_manifest = package / "MANIFEST_SHA256.csv"
    root_rows = [
        (path.relative_to(package).as_posix(), sha256_file(path), str(path.stat().st_size))
        for path in sorted(package.rglob("*"))
        if path.is_file() and path != root_manifest and not path.is_symlink()
    ]
    with root_manifest.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["relative_path", "sha256", "size_bytes"])
        writer.writerows(root_rows)
    return len(root_rows), len(core_rows)


def safe_extract(archive: Path, destination: Path) -> Path:
    with zipfile.ZipFile(archive) as zf:
        bad = zf.testzip()
        if bad:
            raise RuntimeError(f"ZIP CRC validation failed at {bad}")
        for info in zf.infolist():
            member = PurePosixPath(info.filename)
            if member.is_absolute() or ".." in member.parts:
                raise RuntimeError(f"Unsafe ZIP member path: {info.filename}")
        zf.extractall(destination)
    package = destination / ARCHIVE_ROOT
    if not package.is_dir():
        raise RuntimeError(f"Expected archive root not found: {ARCHIVE_ROOT}")
    return package


def rewrite_source_namespace(source: Path, data_relative: str) -> None:
    for path in source.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        text = text.replace(
            'Path(__file__).resolve().parents[2]/"data"',
            f'Path(__file__).resolve().parents[2] / "{data_relative}"',
        )
        text = text.replace(
            'Path(__file__).resolve().parents[2] / "data"',
            f'Path(__file__).resolve().parents[2] / "{data_relative}"',
        )
        path.write_text(text, encoding="utf-8")


def rewrite_test_namespace(tests: Path, data_relative: str) -> None:
    for path in tests.glob("test_*.py"):
        text = path.read_text(encoding="utf-8")
        text = re.sub(r"from\s+adineh(?=\.|\s+import)", "from adineh_v163", text)
        text = re.sub(r"import\s+adineh(?=\.|\s|,)", "import adineh_v163", text)
        text = text.replace('__import__("adineh")', '__import__("adineh_v163")')
        text = re.sub(
            r"(?m)^ROOT\s*=\s*Path\(__file__\)\.parents\[1\]\s*$",
            'ROOT = Path(__file__).resolve().parents[2] / "vendor/adineh_v163/package/core_engine"',
            text,
        )
        text = re.sub(
            r"\.parents\[1\]\s*/\s*([\"'])data\1",
            f'.parents[2] / "{data_relative}"',
            text,
        )
        text = re.sub(
            r"\.parents\[1\]\s*/\s*([\"'])src\1",
            '.parents[2] / "src"',
            text,
        )
        path.write_text(text, encoding="utf-8")
        path.rename(path.with_name("test_v163_" + path.name.removeprefix("test_")))

    offenders = []
    for path in tests.glob("test_*.py"):
        text = path.read_text(encoding="utf-8")
        if re.search(r"(?m)^\s*(?:from|import)\s+adineh(?:\.|\s)", text):
            offenders.append(path.name)
    if offenders:
        raise RuntimeError(f"Legacy namespace imports remain in v1.6.3 tests: {offenders}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--backend-dir", required=True, type=Path)
    args = parser.parse_args()

    archive = args.archive.resolve()
    backend = args.backend_dir.resolve()
    if not archive.is_file() or not backend.is_dir():
        raise SystemExit("Archive and existing backend directory are required")
    actual_hash = sha256_file(archive)
    if actual_hash != EXPECTED_ARCHIVE_SHA256:
        raise SystemExit(f"Archive SHA-256 mismatch: {actual_hash}")

    with tempfile.TemporaryDirectory(prefix="adineh-v163-") as temp_name:
        package = safe_extract(archive, Path(temp_name))
        overlay_root = backend / "vendor" / "adineh_v163" / "overrides" / "package"
        overlay_file_count = verify_overlay_tree(overlay_root) if overlay_root.is_dir() else 0
        # The pinned archive contains one stale embedded hash for a test file that
        # is replaced by this independently manifested overlay before runtime use.
        root_manifest_count = verify_manifest(
            package,
            package / "MANIFEST_SHA256.csv",
            "relative_path",
            allowed_replaced_files={"core_engine/tests/test_indian_river.py"},
        )
        original_core = package / "core_engine"
        core_manifest_count = verify_manifest(
            original_core,
            original_core / "MANIFEST_SHA256.csv",
            "path",
            allowed_replaced_files={"tests/test_indian_river.py"},
        )

        vendor_root = backend / "vendor" / "adineh_v163"
        vendor_package = vendor_root / "package"
        runtime_source = backend / "src" / "adineh_v163"
        runtime_tests = backend / "tests" / "v1_6_3"
        for target in (vendor_package, runtime_source, runtime_tests):
            if target.exists():
                shutil.rmtree(target)
        vendor_root.mkdir(parents=True, exist_ok=True)
        runtime_source.parent.mkdir(parents=True, exist_ok=True)
        runtime_tests.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(package, vendor_package)

        # Apply reviewed, version-controlled overlays only after verifying the immutable source archive.
        if overlay_root.is_dir():
            for overlay_file in sorted(overlay_root.rglob("*")):
                if overlay_file.is_symlink() or not overlay_file.is_file():
                    continue
                relative = overlay_file.relative_to(overlay_root).as_posix()
                # Overlay manifests describe the overlay tree; they must never overwrite
                # manifests for the canonical archive. Rebuild both manifests after merge.
                if relative in {"MANIFEST_SHA256.csv", "core_engine/MANIFEST_SHA256.csv"}:
                    continue
                destination = vendor_package / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(overlay_file, destination)

        root_manifest_count, core_manifest_count = regenerate_package_manifests(vendor_package)
        # Re-verify the merged package before creating runtime copies.
        root_manifest_count = verify_manifest(vendor_package, vendor_package / "MANIFEST_SHA256.csv", "relative_path")
        core = vendor_package / "core_engine"
        core_manifest_count = verify_manifest(core, core / "MANIFEST_SHA256.csv", "path")
        source = core / "src" / "adineh"
        tests = core / "tests"
        if not source.is_dir() or not tests.is_dir():
            raise RuntimeError("Core engine source/tests directories are missing")
        shutil.copytree(source, runtime_source)
        shutil.copytree(tests, runtime_tests)

    dockerfile = backend / "Dockerfile"
    if not dockerfile.is_file():
        raise RuntimeError("Backend Dockerfile is required for runtime data integration")
    docker_text = dockerfile.read_text(encoding="utf-8")
    marker = "COPY src ./src\n"
    if marker not in docker_text:
        raise RuntimeError("Dockerfile source COPY marker not found")
    additions = "".join(
        line for line in (
            "COPY vendor/adineh_v163/package/core_engine/data ./vendor/adineh_v163/package/core_engine/data\n",
            "COPY vendor/adineh_v163/README.md ./vendor/adineh_v163/README.md\n",
        ) if line not in docker_text
    )
    if additions:
        dockerfile.write_text(docker_text.replace(marker, marker + additions, 1), encoding="utf-8")

    data_relative = "vendor/adineh_v163/package/core_engine/data"
    rewrite_source_namespace(runtime_source, data_relative)
    rewrite_test_namespace(runtime_tests, data_relative)

    reconciliation_lines = [
        "# v1.6.3 overlay manifest rebuild",
        "",
        f"- Canonical archive SHA-256: `{EXPECTED_ARCHIVE_SHA256}`",
        "- The pinned archive hash was verified; one exact stale embedded test-file hash was allowed only because the independently manifested overlay replaces that file before runtime use.",
        "- All other archive manifest entries, path inventories, ZIP CRCs and package contents were verified; merged manifests were regenerated after overlay application.",
        f"- Version-controlled overlay files independently verified: {overlay_file_count}",
        "- Overlay manifest files were not copied over canonical manifests.",
        "- Root and core manifests were regenerated from the merged, verified package tree.",
        "- Original ZIP bytes and source files were not modified.",
    ]
    (vendor_root / "MANIFEST_RECONCILIATION.md").write_text(
        "\n".join(reconciliation_lines) + "\n", encoding="utf-8"
    )
    (vendor_root / "README.md").write_text(
        "# Adineh v1.6.3 isolated vendor package\n\n"
        f"Archive SHA-256: {EXPECTED_ARCHIVE_SHA256}\n\n"
        "The canonical source archive and both manifest layers are verified before overlays. Version-controlled overlay files are verified "
        "against their own root and core manifests; overlay manifest files are never copied over the canonical manifests. The merged package "
        "receives freshly generated root and core manifests, with the audit record stored beside this README. Original ZIP and source file bytes "
        "are not modified. Source data, tests, research documents, ingredient bank and seven vendor SQL migrations remain under package/. Runtime code "
        "is imported only as adineh_v163; the active adineh package is untouched. "
        "Vendor migrations are evidence only and are never copied to active supabase/migrations.\n",
        encoding="utf-8",
    )
    docs_dir = backend / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)
    (docs_dir / "ADINEH_V1_6_3_INTEGRATION_STATUS_FA.md").write_text(
        "# وضعیت اتصال ایزوله موتور Adineh v1.6.3\n\n"
        f"- SHA-256 بسته مرجع: {EXPECTED_ARCHIVE_SHA256}\n"
        f"- تعداد فایل‌های Manifest اصلی: {root_manifest_count}\n"
        f"- تعداد فایل‌های Manifest هسته: {core_manifest_count}\n"
        f"- ماژول‌های Runtime: {len(list(runtime_source.glob('*.py')))}\n"
        f"- فایل‌های آزمون Runtime: {len(list(runtime_tests.glob('test_*.py')))}\n\n"
        "کد اجرایی در namespace مستقل adineh_v163 قرار دارد و package فعال adineh را جایگزین نمی‌کند. "
        "داده‌های runtime از vendor/adineh_v163/package/core_engine/data خوانده می‌شوند. "
        "نسخه کامل بسته، مستندات، بانک مواد اولیه، آزمون‌ها و Migrationهای مرجع در "
        "backend/vendor/adineh_v163/package نگهداری می‌شوند.\n\n"
        "هفت Migration داخل بسته متعلق به قرارداد دیتابیس مستقل آن هستند و صرفاً برای ممیزی حفظ شده‌اند؛ "
        "هیچ‌کدام به supabase/migrations فعال منتقل نمی‌شوند. اتصال API و UI، برابری ریاضی با موتور فعال، "
        "آزمون‌های End-to-End و تأیید علمی/میدانی هنوز گیت‌های مستقل بعدی هستند. production_eligible=false و NO-GO حفظ می‌شوند.\n",
        encoding="utf-8",
    )
    print(
        f"VENDORED v1.6.3: archive_sha256={actual_hash}; "
        f"root_manifest_files={root_manifest_count}; core_manifest_files={core_manifest_count}; "
        f"runtime_modules={len(list(runtime_source.glob('*.py')))}; "
        f"runtime_tests={len(list(runtime_tests.glob('test_*.py')))}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
