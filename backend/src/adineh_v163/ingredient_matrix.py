"""Ingredient evidence, priors, and lot-assay records.

Literature/manual scenario matrices are explicitly non-production. Only complete, approved,
same-lot assays can create an operational lot matrix.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
import csv
import math
from typing import Iterable

from .formulation import Ingredient, NutrientMeta


@dataclass(frozen=True)
class LotAssay:
    ingredient_id: str
    lot_id: str
    analyte_id: str
    value: float
    unit: str
    basis: str
    method_id: str
    lab_id: str
    sample_date: str
    source_status: str = "APPROVED"
    uncertainty_sd: float | None = None
    system_id: str = "NA"
    coa_id: str | None = None
    source_locator: str | None = None
    approved_by: str | None = None
    approval_date: str | None = None
    sample_n: int | None = None
    lod: float | None = None
    loq: float | None = None


@dataclass(frozen=True)
class ManualNutrientEntry:
    ingredient_id: str
    nutrient_id: str
    value: float
    unit: str
    basis: str
    system_id: str
    source_id: str
    source_version: str
    source_locator: str
    entered_by: str
    entry_status: str = "UNVERIFIED"


@dataclass(frozen=True)
class ScenarioMatrixResult:
    status: str
    ingredient: Ingredient | None
    provenance: tuple[dict, ...]
    message: str


class IngredientMatrix:
    def __init__(self, data_dir: str | Path):
        self.root = Path(data_dir)
        self.digestibility = self._read("nasem_table3_1_digestibility_priors.csv")
        self.energy = self._read("nasem_appendix_c3_energy_estimates.csv")
        self.minerals = self._read("nasem_table6_1_mineral_sources.csv")
        self.evonik = self._read("evonik_2025_global_ingredient_priors.csv")
        self.evonik_digestibility = self._read("evonik_2025_poultry_digestibility_coefficients.csv")
        self.evonik_quality = self._read("evonik_2025_quality_indicators.csv")
        self.feedipedia = self._read("feedipedia_global_priors.csv")

    def _read(self, name):
        with (self.root / name).open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))

    def digestibility_prior(self, ingredient: str, analyte: str, basis: str = "SID"):
        if basis == "CR":
            raise LookupError("NASEM Table 3.1 does not provide CR coefficients; import an exact caecectomized-rooster assay with its own source/method metadata")
        if basis not in {"SID", "AID"}:
            raise ValueError("digestibility basis must be SID, AID or CR (CR requires a separate imported assay source)")
        col = basis.lower() + "_mean_pct"
        ncol = basis.lower() + "_n"
        sdcol = basis.lower() + "_sd"
        rows = [
            r for r in self.digestibility
            if r["ingredient"].casefold() == ingredient.casefold()
            and r["analyte"].casefold() == analyte.casefold()
            and r[col] not in ("", None)
        ]
        if len(rows) != 1:
            raise LookupError("prior missing or ambiguous")
        r = rows[0]
        return {
            "value_pct": float(r[col]),
            "n": int(float(r[ncol])) if r[ncol] else None,
            "sd_pct": float(r[sdcol]) if r[sdcol] else None,
            "basis": basis,
            "source_id": "NASEM2026_TABLE3_1",
            "source_locator": f"PDF p.{r['pdf_page']}",
            "evidence_class": "LITERATURE_AGGREGATE_PRIOR",
            "solver_eligible": False,
            "restriction": r["use_restriction"],
        }

    def energy_prior(self, ingredient: str, system: str, method: str):
        system_token = system.strip().casefold()
        method_token = method.strip().casefold()
        if system_token not in {"ame", "amen"} or not method_token:
            raise ValueError("system must be AME or AMEn and method must be explicit")
        import re
        system_pattern = re.compile(r"\b" + re.escape(system_token) + r"\b")
        rows = [
            r for r in self.energy
            if r["ingredient"].casefold() == ingredient.casefold()
            and system_pattern.search(r["method_table"].casefold())
            and method_token in r["method_table"].casefold()
            and _is_number(r["energy_mean_kcal_kg"])
        ]
        if len(rows) != 1:
            raise LookupError("energy prior missing or ambiguous; keep method/system explicit")
        r = rows[0]
        return {
            "kcal_kg": float(r["energy_mean_kcal_kg"]),
            "sd_kcal_kg": float(r["sd_kcal_kg"]) if r["sd_kcal_kg"] else None,
            "system": system,
            "method": method,
            "source_id": "NASEM2026_APPENDIX_C3",
            "source_locator": r["pdf_pages"],
            "solver_eligible": False,
            "evidence_class": "LITERATURE_ESTIMATE",
        }

    def evonik_2025_prior(self, ingredient_id: str, analyte: str):
        rows = [
            r for r in self.evonik
            if r["ingredient_id"] == ingredient_id and r["analyte"].casefold() == analyte.casefold()
        ]
        if len(rows) != 1:
            raise LookupError("Evonik 2025 prior missing or ambiguous")
        r = rows[0]
        return {
            "mean": float(r["mean"]), "sd": float(r["sd"]),
            "min": float(r["min"]), "max": float(r["max"]), "n": int(r["n"]),
            "unit": r["unit"], "basis": r["basis"], "geography": r["geography"],
            "source_id": r["source_id"], "source_locator": r["source_locator"],
            "solver_eligible": False, "evidence_class": r["evidence_class"], "notes": r["notes"],
        }

    def feedipedia_prior(self, ingredient_id: str, analyte: str, geography: str):
        """Return one exact Feedipedia variant/geography row; never merge regional and global rows."""
        rows = [
            r for r in self.feedipedia
            if r["ingredient_id"] == ingredient_id
            and r["analyte"].casefold() == analyte.casefold()
            and r["geography"].casefold() == geography.casefold()
        ]
        if len(rows) != 1:
            raise LookupError("Feedipedia prior missing or ambiguous; specify exact ingredient and geography")
        r = rows[0]
        return {
            "mean": float(r["value"]), "sd": float(r["sd"]) if r["sd"] else None,
            "min": float(r["min"]) if r["min"] else None,
            "max": float(r["max"]) if r["max"] else None,
            "n": int(float(r["n"])) if r["n"] else None,
            "unit": r["unit"], "basis": r["basis"], "geography": r["geography"],
            "source_id": r["source_id"], "source_locator": r["source_locator"],
            "last_updated": r["last_updated"], "evidence_class": r["evidence_class"],
            "solver_eligible": False, "notes": r["notes"],
        }

    def evonik_poultry_digestibility_prior(self, amino_acid: str):
        rows = [
            r for r in self.evonik_digestibility
            if r["amino_acid"].casefold() == amino_acid.casefold()
            and r["species_group"].casefold() == "poultry"
        ]
        if len(rows) != 1:
            raise LookupError("Evonik poultry digestibility coefficient missing or ambiguous")
        r = rows[0]
        return {
            "coefficient_pct": float(r["digestibility_coefficient_pct"]),
            "system_id": r["system_id"],
            "solver_eligible": False,
            "source_id": r["source_id"],
            "source_locator": r["source_locator"],
            "notes": r["notes"],
        }

    @staticmethod
    def apply_digestibility_coefficient(total_aa_value: float, coefficient_pct: float, coefficient_system_id: str, target_system_id: str) -> float:
        """Convert total AA to a digestible estimate only when the coefficient method is explicitly identified."""
        if (
            isinstance(total_aa_value, bool) or not isinstance(total_aa_value, (int, float)) or not math.isfinite(total_aa_value) or total_aa_value < 0
            or isinstance(coefficient_pct, bool) or not isinstance(coefficient_pct, (int, float)) or not math.isfinite(coefficient_pct)
            or not 0 <= coefficient_pct <= 100
        ):
            raise ValueError("total AA must be >=0 and coefficient must be 0..100")
        if target_system_id not in {"SID", "AID", "CR"} or coefficient_system_id != target_system_id:
            raise ValueError(
                "digestibility coefficient method must exactly match the requested SID/AID/CR system; "
                "do not relabel an unspecified coefficient or convert CR to SID"
            )
        return total_aa_value * coefficient_pct / 100.0

    def evonik_quality_prior(self, ingredient_id: str, analyte: str):
        rows = [
            r for r in self.evonik_quality
            if r["ingredient_id"] == ingredient_id and r["analyte"].casefold() == analyte.casefold()
        ]
        if len(rows) != 1:
            raise LookupError("Evonik quality prior missing or ambiguous")
        r = rows[0]
        return {
            "mean": float(r["mean"]), "sd": float(r["sd"]),
            "min": float(r["min"]), "max": float(r["max"]), "n": int(r["n"]),
            "unit": r["unit"], "source_id": r["source_id"],
            "source_locator": r["source_locator"], "solver_eligible": False,
        }

    @staticmethod
    def validate_lot_assay(a: LotAssay):
        if not all([
            a.ingredient_id, a.lot_id, a.analyte_id, a.unit, a.basis,
            a.method_id, a.lab_id, a.sample_date, a.system_id, a.coa_id, a.source_locator,
        ]):
            raise ValueError("lot assay requires ingredient, lot, analyte, unit, basis, method, lab and date")
        if isinstance(a.value, bool) or not isinstance(a.value, (int, float)) or not math.isfinite(a.value) or a.value < 0:
            raise ValueError("assay value must be finite and >=0")
        try:
            date.fromisoformat(a.sample_date)
        except (TypeError, ValueError) as exc:
            raise ValueError("sample_date must be ISO YYYY-MM-DD") from exc
        if a.uncertainty_sd is not None and (
            isinstance(a.uncertainty_sd, bool) or not isinstance(a.uncertainty_sd, (int, float)) or not math.isfinite(a.uncertainty_sd) or a.uncertainty_sd < 0
        ):
            raise ValueError("SD must be finite and >=0")
        if a.sample_n is not None and (
            isinstance(a.sample_n, bool) or not isinstance(a.sample_n, int) or a.sample_n <= 0
        ):
            raise ValueError("sample_n must be a positive integer")
        for label, value in (("LOD", a.lod), ("LOQ", a.loq)):
            if value is not None and (
                isinstance(value, bool) or not isinstance(value, (int, float))
                or not math.isfinite(value) or value < 0
            ):
                raise ValueError(f"{label} must be finite and >=0")
        if a.lod is not None and a.loq is not None and a.loq < a.lod:
            raise ValueError("LOQ cannot be lower than LOD")
        if a.source_status != "APPROVED":
            raise ValueError("only approved assays may enter the operational lot matrix")
        if not a.approved_by or not a.approval_date:
            raise ValueError("approved assay requires reviewer and approval date")
        try:
            approval_date = date.fromisoformat(a.approval_date)
        except (TypeError, ValueError) as exc:
            raise ValueError("approval_date must be ISO YYYY-MM-DD") from exc
        if approval_date < date.fromisoformat(a.sample_date):
            raise ValueError("approval_date cannot precede sample_date")
        return True

    @staticmethod
    def as_fed_to_dm(value_as_fed: float, moisture_pct: float) -> float:
        if isinstance(value_as_fed, bool) or not isinstance(value_as_fed, (int, float)) or not math.isfinite(value_as_fed) or value_as_fed < 0:
            raise ValueError("value_as_fed must be finite and >=0")
        if isinstance(moisture_pct, bool) or not isinstance(moisture_pct, (int, float)) or not math.isfinite(moisture_pct) or not 0 <= moisture_pct < 100:
            raise ValueError("moisture must be in [0,100)")
        return value_as_fed / (1 - moisture_pct / 100)

    @staticmethod
    def dm_to_as_fed(value_dm: float, moisture_pct: float) -> float:
        if isinstance(value_dm, bool) or not isinstance(value_dm, (int, float)) or not math.isfinite(value_dm) or value_dm < 0:
            raise ValueError("value_dm must be finite and >=0")
        if isinstance(moisture_pct, bool) or not isinstance(moisture_pct, (int, float)) or not math.isfinite(moisture_pct) or not 0 <= moisture_pct < 100:
            raise ValueError("moisture must be in [0,100)")
        return value_dm * (1 - moisture_pct / 100)


class ManualScenarioMatrixBuilder:
    """Build an explicit, incomplete-allowed scenario vector from user-entered normalized values."""

    def build(
        self,
        entries: Iterable[ManualNutrientEntry],
        cost_per_kg: float,
        cost_currency: str,
        min_inclusion: float = 0.0,
        max_inclusion: float = 1.0,
    ) -> ScenarioMatrixResult:
        rows = list(entries)
        if not rows:
            return ScenarioMatrixResult("BLOCKED_NO_MANUAL_ENTRIES", None, (), "No manual nutrient entries supplied")
        ingredient_ids = {r.ingredient_id for r in rows}
        if len(ingredient_ids) != 1:
            return ScenarioMatrixResult("BLOCKED_MIXED_INGREDIENTS", None, (), "One scenario ingredient per build")
        if not cost_currency:
            return ScenarioMatrixResult("BLOCKED_CURRENCY_MISSING", None, (), "Cost currency must be explicit")
        if (
            isinstance(cost_per_kg, bool) or not isinstance(cost_per_kg, (int, float)) or not math.isfinite(cost_per_kg) or cost_per_kg < 0
            or isinstance(min_inclusion, bool) or isinstance(max_inclusion, bool)
            or not isinstance(min_inclusion, (int, float)) or not isinstance(max_inclusion, (int, float)) or not math.isfinite(min_inclusion) or not math.isfinite(max_inclusion)
            or not 0 <= min_inclusion <= max_inclusion <= 1
        ):
            return ScenarioMatrixResult("BLOCKED_INVALID_INPUT", None, (), "Invalid price or inclusion bounds")
        ingredient_id = next(iter(ingredient_ids))
        nutrients, metadata, provenance = {}, {}, []
        for r in rows:
            if not all([
                r.ingredient_id, r.nutrient_id, r.unit, r.basis, r.system_id,
                r.source_id, r.source_version, r.source_locator, r.entered_by,
            ]):
                return ScenarioMatrixResult("BLOCKED_PROVENANCE_MISSING", None, (), f"Missing provenance for {r.nutrient_id}")
            if r.nutrient_id in nutrients:
                return ScenarioMatrixResult("BLOCKED_DUPLICATE_NUTRIENT", None, (), f"Duplicate nutrient {r.nutrient_id}")
            if isinstance(r.value, bool) or not isinstance(r.value, (int, float)) or not math.isfinite(r.value) or r.value < 0:
                return ScenarioMatrixResult("BLOCKED_INVALID_VALUE", None, (), f"Invalid value for {r.nutrient_id}")
            nutrients[r.nutrient_id] = float(r.value)
            metadata[r.nutrient_id] = NutrientMeta(r.unit, r.basis, r.system_id)
            provenance.append({
                "nutrient_id": r.nutrient_id, "value": r.value, "unit": r.unit,
                "basis": r.basis, "system_id": r.system_id, "source_id": r.source_id,
                "source_version": r.source_version, "source_locator": r.source_locator,
                "entered_by": r.entered_by, "entry_status": r.entry_status,
            })
        ing = Ingredient(
            ingredient_id=ingredient_id, cost_per_kg=cost_per_kg,
            nutrients_per_kg=nutrients, min_inclusion=min_inclusion,
            max_inclusion=max_inclusion, matrix_status="MANUAL_SCENARIO",
            nutrient_metadata=metadata, cost_currency=cost_currency,
            evidence_class="USER_ENTERED_SCENARIO",
            source_id="USER_MANUAL_SCENARIO", source_version="USER_ENTERED",
            source_locator="manual scientific override form",
        )
        return ScenarioMatrixResult(
            "SCENARIO_MATRIX_READY", ing, tuple(provenance),
            "Manual matrix built for scenario analysis only; not eligible for operational release.",
        )



class LiteratureScenarioMatrixBuilder:
    """Build a non-operational ingredient vector from explicitly sourced literature priors."""

    def build(
        self,
        entries: Iterable[ManualNutrientEntry],
        cost_per_kg: float,
        cost_currency: str,
        min_inclusion: float = 0.0,
        max_inclusion: float = 1.0,
    ) -> ScenarioMatrixResult:
        rows = list(entries)
        if not rows:
            return ScenarioMatrixResult("BLOCKED_NO_PRIOR_ENTRIES", None, (), "No literature prior entries supplied")
        ingredient_ids = {r.ingredient_id for r in rows}
        if len(ingredient_ids) != 1:
            return ScenarioMatrixResult("BLOCKED_MIXED_INGREDIENTS", None, (), "One scenario ingredient per build")
        if not cost_currency:
            return ScenarioMatrixResult("BLOCKED_CURRENCY_MISSING", None, (), "Cost currency must be explicit")
        if (
            isinstance(cost_per_kg, bool) or not isinstance(cost_per_kg, (int, float))
            or not math.isfinite(cost_per_kg) or cost_per_kg < 0
            or isinstance(min_inclusion, bool) or isinstance(max_inclusion, bool)
            or not isinstance(min_inclusion, (int, float)) or not isinstance(max_inclusion, (int, float))
            or not math.isfinite(min_inclusion) or not math.isfinite(max_inclusion)
            or not 0 <= min_inclusion <= max_inclusion <= 1
        ):
            return ScenarioMatrixResult("BLOCKED_INVALID_INPUT", None, (), "Invalid price or inclusion bounds")
        ingredient_id = next(iter(ingredient_ids))
        nutrients, metadata, provenance = {}, {}, []
        for r in rows:
            if not all([
                r.ingredient_id, r.nutrient_id, r.unit, r.basis, r.system_id,
                r.source_id, r.source_version, r.source_locator,
            ]):
                return ScenarioMatrixResult("BLOCKED_PROVENANCE_MISSING", None, (), f"Missing literature provenance for {r.nutrient_id}")
            if r.source_id in {"USER_MANUAL", "USER_MANUAL_SCENARIO", "MANUAL"}:
                return ScenarioMatrixResult("BLOCKED_SOURCE_CLASS", None, (), "Manual records must use ManualScenarioMatrixBuilder")
            if r.nutrient_id in nutrients:
                return ScenarioMatrixResult("BLOCKED_DUPLICATE_NUTRIENT", None, (), f"Duplicate nutrient {r.nutrient_id}")
            if isinstance(r.value, bool) or not isinstance(r.value, (int, float)) or not math.isfinite(r.value) or r.value < 0:
                return ScenarioMatrixResult("BLOCKED_INVALID_VALUE", None, (), f"Invalid value for {r.nutrient_id}")
            nutrients[r.nutrient_id] = float(r.value)
            metadata[r.nutrient_id] = NutrientMeta(r.unit, r.basis, r.system_id)
            provenance.append({
                "nutrient_id": r.nutrient_id, "value": r.value, "unit": r.unit,
                "basis": r.basis, "system_id": r.system_id, "source_id": r.source_id,
                "source_version": r.source_version, "source_locator": r.source_locator,
                "evidence_class": "LITERATURE_AGGREGATE_PRIOR",
            })
        ing = Ingredient(
            ingredient_id=ingredient_id, cost_per_kg=cost_per_kg,
            nutrients_per_kg=nutrients, min_inclusion=min_inclusion,
            max_inclusion=max_inclusion, matrix_status="LITERATURE_PRIOR",
            nutrient_metadata=metadata, cost_currency=cost_currency,
            evidence_class="LITERATURE_AGGREGATE_PRIOR",
            source_id="MULTI_SOURCE_PRIOR", source_version="PER_NUTRIENT",
            source_locator="see per-nutrient provenance records",
        )
        return ScenarioMatrixResult(
            "LITERATURE_SCENARIO_MATRIX_READY", ing, tuple(provenance),
            "Literature priors are scenario-only and are not eligible for operational formulation.",
        )

def _is_number(value):
    try:
        return math.isfinite(float(value))
    except (TypeError, ValueError):
        return False
