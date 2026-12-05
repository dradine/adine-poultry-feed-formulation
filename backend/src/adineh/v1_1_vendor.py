from __future__ import annotations

import argparse
import importlib
import hashlib
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path, PurePosixPath


ARCHIVE_NAME = "Adineh_Internal_Research_Engine_v1_1_Patched.zip"
PACKAGE_NAME = "engine-v1.1-review"


def _expected_sha256(archive_path: Path) -> str:
    readme = archive_path.parent / "README.md"
    if not readme.is_file():
        raise RuntimeError("Vendor README with the expected SHA-256 is missing")
    match = re.search(r"SHA-256:\s*([0-9a-f]{64})", readme.read_text(encoding="utf-8"))
    if not match:
        raise RuntimeError("Vendor README does not contain a valid SHA-256")
    return match.group(1)


def extract_v1_1_bundle(archive_path: str | Path, vendor_dir: str | Path) -> Path:
    archive = Path(archive_path).resolve()
    destination = Path(vendor_dir).resolve()
    if not archive.is_file():
        raise RuntimeError(f"Patched v1.1 archive not found: {archive}")
    expected = _expected_sha256(archive)
    actual = hashlib.sha256(archive.read_bytes()).hexdigest()
    if actual != expected:
        raise RuntimeError("Patched v1.1 archive SHA-256 does not match the reviewed vendor manifest")

    package_root = destination / PACKAGE_NAME
    if not package_root.exists():
        destination.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(archive) as bundle:
            if bundle.testzip() is not None:
                raise RuntimeError("Patched v1.1 ZIP integrity check failed")
            for member in bundle.infolist():
                member_path = PurePosixPath(member.filename)
                if member_path.is_absolute() or ".." in member_path.parts:
                    raise RuntimeError(f"Unsafe path in v1.1 archive: {member.filename}")
                if member_path.parts and member_path.parts[0].endswith(":"):
                    raise RuntimeError(f"Drive-qualified path in v1.1 archive: {member.filename}")
            bundle.extractall(destination)

    source_package = package_root / "src" / "adineh"
    versioned_package = package_root / "src" / "adineh_engine_v1_1"
    if not source_package.is_dir():
        raise RuntimeError("v1.1 source package is missing from the patched archive")
    if not versioned_package.exists():
        # Verify the original package manifest before adding the namespaced runtime copy.
        subprocess.run(
            [sys.executable, "validate_bundle.py"],
            cwd=package_root,
            check=True,
            capture_output=True,
            text=True,
        )
        shutil.copytree(source_package, versioned_package)
    init_file = versioned_package / "__init__.py"
    if not init_file.exists():
        init_file.write_text(
            '"""Versioned Adineh internal research engine v1.1."""\n__version__ = "1.1.0"\n',
            encoding="utf-8",
        )

    required_data = (
        "table14_1_cobb500_daily_lysine.csv",
        "table14_2_sid_aa_ratios.csv",
        "table14_3_sid_aa_bw_bands.csv",
        "table14_5_vitamins_minerals_cell_level.csv",
        "table14_3_model_parameters.csv",
    )
    data_dir = package_root / "data" / "nasem2026"
    missing = [name for name in required_data if not (data_dir / name).is_file()]
    if missing:
        raise RuntimeError(f"Required NASEM 2026 source extracts are missing: {missing}")
    return package_root


def verify_v1_1_engine(package_root: str | Path) -> dict:
    root = Path(package_root).resolve()
    source_path = str(root / "src")
    if source_path in sys.path:
        sys.path.remove(source_path)
    sys.path.insert(0, source_path)
    # Docker's PYTHONPATH can contain this path before extraction; refresh cached finders.
    importlib.invalidate_caches()
    try:
        from adineh_engine_v1_1.requirements import NASEM2026Requirements
    except ImportError as exc:
        raise RuntimeError("Could not import the versioned v1.1 NASEM requirements engine") from exc

    engine = NASEM2026Requirements(root / "data" / "nasem2026")
    record = engine.cobb500_daily(1, "male")
    if record.get("source_id") != "NASEM2026_TABLE14_1" or record.get("age_day") != 1:
        raise RuntimeError("NASEM Table 14-1 v1.1 engine self-check returned an unexpected record")
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify and extract the patched Adineh v1.1 research engine")
    parser.add_argument("--archive", default=f"vendor/{ARCHIVE_NAME}")
    parser.add_argument("--vendor-dir", default="vendor")
    args = parser.parse_args()
    package_root = extract_v1_1_bundle(args.archive, args.vendor_dir)
    record = verify_v1_1_engine(package_root)
    print(
        "v1.1 research engine loaded; "
        f"source={record['source_id']}; page={record['source_locator']}; "
        f"age_day={record['age_day']}; sex={record['sex']}"
    )


if __name__ == "__main__":
    main()
