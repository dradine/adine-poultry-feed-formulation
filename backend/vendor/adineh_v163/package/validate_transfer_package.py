from pathlib import Path
import csv, hashlib, subprocess, sys

ROOT=Path(__file__).resolve().parent

def check_manifest():
    p=ROOT/"MANIFEST_SHA256.csv"
    if not p.exists():
        raise SystemExit("MANIFEST_SHA256.csv is missing")
    errors=[]
    with p.open(encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    manifest_paths={r["relative_path"] for r in rows}
    expected_paths=set()
    for target in ROOT.rglob("*"):
        if not target.is_file() or target==p:
            continue
        rel=target.relative_to(ROOT).parts
        if any(part in {"__pycache__", ".pytest_cache", ".ruff_cache", ".git"} for part in rel):
            continue
        if target.suffix in {".pyc", ".pyo"} or target.name==".coverage":
            continue
        expected_paths.add(target.relative_to(ROOT).as_posix())
    for missing in sorted(expected_paths-manifest_paths):
        errors.append("OMITTED "+missing)
    for stale in sorted(manifest_paths-expected_paths):
        errors.append("STALE "+stale)
    for r in rows:
        target=ROOT/r["relative_path"]
        if not target.is_file():
            errors.append("MISSING "+r["relative_path"])
            continue
        data=target.read_bytes()
        if hashlib.sha256(data).hexdigest()!=r["sha256"]:
            errors.append("HASH "+r["relative_path"])
        if len(data)!=int(r["size_bytes"]):
            errors.append("SIZE "+r["relative_path"])
    if errors:
        print("\\n".join(errors))
        return False
    print(f"MANIFEST PASS: {len(rows)} files")
    return True

def run(label, command, cwd):
    print(f"=== {label} ===")
    p=subprocess.run(command,cwd=cwd)
    return p.returncode==0

if __name__=="__main__":
    ok=True
    ok &= run("CORE ENGINE BUNDLE VALIDATOR",[sys.executable,"validate_bundle.py"],ROOT/"core_engine")
    ok &= run("IRAN INGREDIENT BANK VALIDATOR",[sys.executable,"src/validate_bank.py"],ROOT/"iran_ingredient_bank")
    ok &= check_manifest()
    if not ok:
        raise SystemExit(1)
    print("TRANSFER PACKAGE VALIDATION PASS")
