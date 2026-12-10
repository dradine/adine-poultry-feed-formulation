"""Exact, source-versioned broiler breeder-specification retrieval.

No implicit strain, market-class, phase, digestibility-system, or version fallback is permitted.
"""
from __future__ import annotations

from pathlib import Path
import csv
import math
import re
from typing import Any


class BreederSpecError(ValueError):
    pass


class BreederSpecResolver:
    REQUIRED_COLUMNS = {
        "strain_product_id", "source_id", "source_version", "source_locator",
        "market_weight_class", "phase", "age_days", "nutrient_id", "value",
        "unit", "basis", "nutrient_system", "digestibility_system", "energy_system",
        "energy_normalization_system", "ratio_reference_system", "constraint_type",
    }

    def __init__(self, path: str | Path):
        self.path = Path(path)
        with self.path.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            self.rows = list(reader)
            fields = set(reader.fieldnames or [])
        missing = self.REQUIRED_COLUMNS - fields
        if missing:
            raise BreederSpecError(f"specification file missing columns: {sorted(missing)}")
        for idx, row in enumerate(self.rows, start=2):
            for key in self.REQUIRED_COLUMNS:
                if row.get(key) is None or str(row[key]).strip() == "":
                    raise BreederSpecError(f"row {idx}: blank required field {key}")
            if row["digestibility_system"] not in {
                "not_applicable", "total", "SID", "digestible_unspecified",
                "available_classical", "available_unspecified", "available_hubbard_unspecified",
            }:
                raise BreederSpecError(f"row {idx}: invalid digestibility_system")
            if row["energy_system"] not in {
                "not_applicable", "ME", "ME_WPSA", "ME_UNSPECIFIED", "AME",
                "AME_NIRS_REPORTED", "AMEn", "AMEn_BROILER",
            }:
                raise BreederSpecError(f"row {idx}: invalid energy_system")
            if row["energy_normalization_system"] not in {"none", "ME"}:
                raise BreederSpecError(f"row {idx}: invalid energy_normalization_system")
            if row["ratio_reference_system"] not in {"none", "DIGESTIBLE_LYSINE", "CRUDE_PROTEIN"}:
                raise BreederSpecError(f"row {idx}: invalid ratio_reference_system")
            nutrient_id = row["nutrient_id"]
            if nutrient_id.startswith("SID_") and row["digestibility_system"] != "SID":
                raise BreederSpecError(f"row {idx}: SID nutrient must carry SID metadata")
            if nutrient_id.startswith("DIG_") and row["digestibility_system"] != "digestible_unspecified":
                raise BreederSpecError(f"row {idx}: DIG nutrient must carry explicit non-SID digestible metadata")
            if nutrient_id in {
                "TOTAL_LYS", "TOTAL_MET", "TOTAL_MET_CYS", "TOTAL_VAL",
                "TOTAL_ILE", "TOTAL_ARG", "TOTAL_TRP", "TOTAL_THR", "TOTAL_LEU",
            } and row["digestibility_system"] != "total":
                raise BreederSpecError(f"row {idx}: total amino acid must carry total-AA metadata")
            if nutrient_id == "TOTAL_CA" and row["digestibility_system"] != "not_applicable":
                raise BreederSpecError(f"row {idx}: total calcium is not an amino-acid digestibility system")
            if row["basis"] == "per 1000 kcal ME" and row["energy_normalization_system"] != "ME":
                raise BreederSpecError(f"row {idx}: per-1000-kcal values must identify ME normalization")
            if row["nutrient_id"] in {"ME", "AMEN"} and row["energy_system"] == "not_applicable":
                raise BreederSpecError(f"row {idx}: energy nutrient must identify its energy system")
        self._validate_duplicate_keys()

    def _validate_duplicate_keys(self):
        seen = {}
        for idx, row in enumerate(self.rows, start=2):
            key = (
                row["strain_product_id"], row["market_weight_class"], row["phase"],
                row["nutrient_id"], row["source_version"], row.get("source_table", ""),
            )
            if key in seen:
                raise BreederSpecError(
                    f"duplicate specification key at rows {seen[key]} and {idx}: {key}"
                )
            seen[key] = idx

    @staticmethod
    def parse_numeric_value(value: str | float | int) -> float | tuple[float, float]:
        """Parse a single value or a printed numeric range without changing its meaning."""
        if isinstance(value, bool):
            raise BreederSpecError("boolean is not a numeric nutrient value")
        if isinstance(value, (int, float)):
            v = float(value)
            if not math.isfinite(v):
                raise BreederSpecError("numeric value must be finite")
            return v
        s = str(value).strip().replace("−", "-").replace("–", "-").replace("—", "-")
        s = re.sub(r"\s+", "", s)
        match = re.fullmatch(r"([0-9]+(?:\.[0-9]+)?)-([0-9]+(?:\.[0-9]+)?)", s)
        if match:
            lo, hi = float(match.group(1)), float(match.group(2))
            if not (math.isfinite(lo) and math.isfinite(hi) and 0 <= lo <= hi):
                raise BreederSpecError(f"invalid numeric range: {value!r}")
            return (lo, hi)
        try:
            v = float(s)
        except ValueError as exc:
            raise BreederSpecError(f"unparseable numeric value: {value!r}") from exc
        if not math.isfinite(v) or v < 0:
            raise BreederSpecError(f"numeric value must be finite and >=0: {value!r}")
        return v

    def _matching_rows(
        self,
        strain_product_id: str,
        market_weight_class: str,
        phase: str,
        nutrient_id: str,
        source_version: str,
        source_table: str | None,
    ) -> list[dict[str, Any]]:
        rows = [
            r for r in self.rows
            if r["strain_product_id"] == strain_product_id
            and r["market_weight_class"] == market_weight_class
            and r["phase"] == phase
            and r["nutrient_id"] == nutrient_id
            and r["source_version"] == str(source_version)
            and (source_table is None or r.get("source_table", "") == str(source_table))
        ]
        return rows

    def resolve(
        self,
        strain_product_id: str,
        market_weight_class: str,
        phase: str,
        nutrient_id: str,
        source_version: str | None = None,
        source_table: str | None = None,
    ) -> dict[str, Any]:
        if not source_version:
            raise BreederSpecError("source_version is mandatory; no implicit latest-version selection")
        if not all([strain_product_id, market_weight_class, phase, nutrient_id]):
            raise BreederSpecError("strain, market class, phase and nutrient are all mandatory")
        found = self._matching_rows(
            strain_product_id, market_weight_class, phase, nutrient_id, str(source_version), source_table
        )
        if len(found) != 1:
            raise BreederSpecError(
                f"Expected one exact source row; found {len(found)}. "
                "Specify source_table or resolve the source conflict; no fallback/averaging allowed."
            )
        row = dict(found[0])
        row["parsed_value"] = self.parse_numeric_value(row["value"])
        row["evidence_class"] = "BREEDER_RECOMMENDATION"
        row["production_eligible"] = False
        row["notes"] = (
            (row.get("notes") or "")
            + "; source-version locked; check current regional guidance before production"
        ).strip("; ")
        return row

    def resolve_by_age(
        self,
        strain_product_id: str,
        market_weight_class: str,
        age_day: int,
        nutrient_id: str,
        source_version: str | None = None,
        source_table: str | None = None,
    ) -> dict[str, Any]:
        """Resolve only a single printed age interval; overlapping source intervals are not auto-selected."""
        if not source_version:
            raise BreederSpecError("source_version is mandatory; no implicit latest-version selection")
        if isinstance(age_day, bool) or not isinstance(age_day, int) or age_day < 0:
            raise BreederSpecError("age_day must be a non-negative integer")
        candidates = [
            r for r in self.rows
            if r["strain_product_id"] == strain_product_id
            and r["market_weight_class"] == market_weight_class
            and r["nutrient_id"] == nutrient_id
            and r["source_version"] == str(source_version)
            and (source_table is None or r.get("source_table", "") == str(source_table))
            and str(r.get("age_min_day", "")).isdigit()
            and int(r["age_min_day"]) <= age_day
            and (
                not str(r.get("age_max_day", "")).strip()
                or (str(r.get("age_max_day", "")).isdigit() and age_day <= int(r["age_max_day"]))
            )
        ]
        if len(candidates) != 1:
            if len(candidates) > 1:
                intervals = [f"{r['age_days']} (Table {r.get('source_table','?')})" for r in candidates]
                raise BreederSpecError(
                    f"overlapping source age ranges for age {age_day}: {intervals}; "
                    "choose the source table explicitly or resolve the printed overlap"
                )
            raise BreederSpecError(
                f"no source value for {strain_product_id}/{nutrient_id} at day {age_day} "
                f"within version {source_version}; do not extrapolate"
            )
        row = dict(candidates[0])
        row["parsed_value"] = self.parse_numeric_value(row["value"])
        row["evidence_class"] = "BREEDER_RECOMMENDATION"
        row["production_eligible"] = False
        row["notes"] = (
            (row.get("notes") or "")
            + "; exact printed age domain; no interpolation/extrapolation"
        ).strip("; ")
        return row

    @staticmethod
    def hubbard_g_per_1000kcal_to_g_per_kg(value: float, me_kcal_kg: float) -> float:
        """Convert g/1000 kcal ME to g/kg only after the selected ME density is explicit."""
        if (
            isinstance(value, bool) or isinstance(me_kcal_kg, bool)
            or not math.isfinite(value) or value < 0
            or not math.isfinite(me_kcal_kg) or me_kcal_kg <= 0
        ):
            raise ValueError("value >=0 and ME density >0 required")
        return value * me_kcal_kg / 1000.0
