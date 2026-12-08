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


def verify_manifest(root: Path, manifest: Path, path_column: str) -> int:
    if not manifest.is_file():
        raise RuntimeError(f"Missing manifest: {manifest}")
    count = 0
    with manifest.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            relative = row.get(path_column, "")
            expected = row.get("sha256", "").lower()
            if not relative or not re.fullmatch(r"[0-9a-f]{64}", expected):
                raise RuntimeError(f"Malformed manifest row in {manifest}: {row}")
            target = (root / relative).resolve()
            if root.resolve() not in target.parents:
                raise RuntimeError(f"Manifest path escapes package root: {relative}")
            if not target.is_file():
                raise RuntimeError(f"Manifest file missing: {relative}")
            if sha256_file(target) != expected:
                raise RuntimeError(f"Manifest hash mismatch: {relative}")
            count += 1
    if count == 0:
        raise RuntimeError(f"Empty manifest: {manifest}")
    return count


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
        root_manifest_count = verify_manifest(package, package / "MANIFEST_SHA256.csv", "relative_path")
        core = package / "core_engine"
        core_manifest_count = verify_manifest(core, core / "MANIFEST_SHA256.csv", "path")
        source = core / "src" / "adineh"
        tests = core / "tests"
        if not source.is_dir() or not tests.is_dir():
            raise RuntimeError("Core engine source/tests directories are missing")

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

    (vendor_root / "README.md").write_text(
        "# Adineh v1.6.3 isolated vendor package\n\n"
        f"Archive SHA-256: {EXPECTED_ARCHIVE_SHA256}\n\n"
        "The original package, source data, tests, research documents, ingredient bank, "
        "and seven vendor SQL migrations are retained under package/. Runtime code "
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
