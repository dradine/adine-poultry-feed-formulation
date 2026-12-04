from __future__ import annotations
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
commands = [
    [sys.executable, "-m", "compileall", "-q", "src", "tests", "reference"],
    [sys.executable, "-m", "pytest", "-q"],
]
for cmd in commands:
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=ROOT, check=True)
print("CODE-LEVEL CHECKS PASSED. This does not validate live Supabase, RLS, farm data or biology.")
