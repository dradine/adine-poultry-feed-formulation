#!/usr/bin/env python3
"""Apply a narrow, fail-closed date validation overlay to the isolated v1.6.3 runtime."""
from __future__ import annotations

import argparse
from pathlib import Path


OLD = """        checked = get("checked_date")
        if checked is None:
            if run_mode == "OPERATIONAL":
                raise ValueError(f"{ingredient_id}: availability checked_date is required")
            warnings.append(f"{ingredient_id}:AVAILABILITY_DATE_MISSING")
        elif (as_of_date - checked).days > max_availability_age_days:
            if run_mode == "OPERATIONAL":
                raise ValueError(f"{ingredient_id}: availability snapshot is stale")
            warnings.append(f"{ingredient_id}:AVAILABILITY_STALE")
"""

NEW = """        checked = get("checked_date")
        if checked is None:
            if run_mode == "OPERATIONAL":
                raise ValueError(f"{ingredient_id}: availability checked_date is required")
            warnings.append(f"{ingredient_id}:AVAILABILITY_DATE_MISSING")
        else:
            if isinstance(checked, str):
                try:
                    checked_date = date.fromisoformat(checked)
                except ValueError as exc:
                    raise ValueError(f"{ingredient_id}: availability checked_date must be an ISO date") from exc
            elif type(checked) is date:
                checked_date = checked
            else:
                raise ValueError(f"{ingredient_id}: availability checked_date must be a date or ISO date string")
            if checked_date > as_of_date:
                raise ValueError(f"{ingredient_id}: availability checked_date is after as_of_date")
            if (as_of_date - checked_date).days > max_availability_age_days:
                if run_mode == "OPERATIONAL":
                    raise ValueError(f"{ingredient_id}: availability snapshot is stale")
                warnings.append(f"{ingredient_id}:AVAILABILITY_STALE")
"""


def replace_once(source: Path, old: str, new: str, label: str) -> None:
    if not source.is_file():
        raise SystemExit(f"Runtime {label} module not found: {source}")
    text = source.read_text(encoding="utf-8")
    if new in text:
        print(f"{label} overlay already present.")
        return
    count = text.count(old)
    if count != 1:
        raise SystemExit(
            f"Expected exactly one canonical {label} source block; "
            f"found {count}. Refusing an ambiguous runtime patch."
        )
    source.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"Applied reviewed {label} overlay.")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--source-root",
        type=Path,
        default=Path("backend/src/adineh_v163"),
    )
    root = parser.parse_args().source_root
    formulation = root / "formulation.py"
    procurement = root / "procurement.py"
    replace_once(
        formulation,
        '                or ing.source_id != "LAB_COA"\n',
        '                or ing.source_id not in {"LAB_COA", "APPROVED_LOT_ANALYSIS_SET"}\n',
        "formulation provenance",
    )
    replace_once(procurement, OLD, NEW, "procurement snapshot date")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
