#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT/core_engine"
python -m pytest -q
python -m compileall -q src tests
python validate_bundle.py
python scripts/validate_sql_static.py
cd "$ROOT/iran_ingredient_bank"
python -m pytest -q tests
python src/validate_bank.py
cd "$ROOT"
python validate_transfer_package.py
echo "ALL CHECKS PASSED"
