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


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--source",
        type=Path,
        default=Path("backend/src/adineh_v163/procurement.py"),
    )
    source = parser.parse_args().source
    if not source.is_file():
        raise SystemExit(f"Runtime procurement module not found: {source}")
    text = source.read_text(encoding="utf-8")
    if NEW in text:
        print("Procurement snapshot date guard already present.")
        return 0
    count = text.count(OLD)
    if count != 1:
        raise SystemExit(
            "Expected exactly one canonical procurement snapshot-date block; "
            f"found {count}. Refusing an ambiguous runtime patch."
        )
    source.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")
    print("Applied ISO-date parsing and future-snapshot rejection to vendor runtime.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
