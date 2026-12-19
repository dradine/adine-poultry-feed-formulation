"""Digestible true-protein calculation with fully explicit user-supplied coefficients.

No default N-to-true-protein or choline/betaine conversion factor is embedded. The caller
must supply method-, ingredient- and system-specific coefficients with provenance.
"""
from __future__ import annotations

from typing import Mapping
import math


def calculate_digestible_true_protein(
    total_amino_acids_g_per_kg: Mapping[str, float],
    digestibility_percent: Mapping[str, float],
    nitrogen_to_true_protein_factors: Mapping[str, float],
    *,
    digestibility_system_id: str,
    basis: str,
    coefficient_provenance: Mapping[str, Mapping],
    choline_equivalent_g_per_kg: float = 0.0,
    betaine_equivalent_g_per_kg: float = 0.0,
    choline_to_glycine_factor: float | None = None,
    betaine_to_glycine_factor: float | None = None,
) -> dict:
    if digestibility_system_id not in {"SID", "AID", "CR"}:
        raise ValueError("digestibility_system_id must be explicit: SID, AID, CR or UNSPECIFIED")
    if basis not in {"as-fed", "dry-matter", "as-received"}:
        raise ValueError("basis must be explicit")
    keys = set(total_amino_acids_g_per_kg)
    if not keys or set(digestibility_percent) != keys or set(nitrogen_to_true_protein_factors) != keys:
        raise ValueError("amino acid, digestibility and N-to-TP maps must have identical non-empty keys")
    if set(coefficient_provenance) != keys:
        raise ValueError("every amino acid coefficient requires source provenance")
    contributions = {}
    for aa in sorted(keys):
        total = total_amino_acids_g_per_kg[aa]
        digestibility = digestibility_percent[aa]
        factor = nitrogen_to_true_protein_factors[aa]
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in (total, digestibility, factor)):
            raise ValueError(f"{aa}: inputs must be finite numbers")
        if total < 0 or not 0 <= digestibility <= 100 or factor < 0:
            raise ValueError(f"{aa}: invalid total AA, digestibility or N-to-TP factor")
        prov = coefficient_provenance[aa]
        if not isinstance(prov, Mapping) or not all(prov.get(k) for k in ("source_id", "source_locator", "method_version")):
            raise ValueError(f"{aa}: coefficient provenance must include source_id, source_locator and method_version")
        digestible_aa = total * digestibility / 100.0
        contributions[aa] = {
            "total_aa_g_per_kg": float(total),
            "digestibility_percent": float(digestibility),
            "digestible_aa_g_per_kg": digestible_aa,
            "n_to_true_protein_factor": float(factor),
            "digestible_true_protein_contribution_g_per_kg": digestible_aa * factor,
            "coefficient_provenance": dict(prov),
        }
    for label, value in (("choline_equivalent_g_per_kg", choline_equivalent_g_per_kg),
                         ("betaine_equivalent_g_per_kg", betaine_equivalent_g_per_kg)):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise ValueError(f"{label} must be finite and >=0")
    additional_glycine_equivalent = 0.0
    for label, amount, factor in (("choline", choline_equivalent_g_per_kg, choline_to_glycine_factor),
                                  ("betaine", betaine_equivalent_g_per_kg, betaine_to_glycine_factor)):
        if amount > 0:
            if factor is None or isinstance(factor, bool) or not isinstance(factor, (int, float)) or not math.isfinite(factor) or not 0 <= factor <= 1:
                raise ValueError(f"{label} contribution requires an explicit validated conversion factor between 0 and 1")
            additional_glycine_equivalent += amount * float(factor)
    d_tp = sum(x["digestible_true_protein_contribution_g_per_kg"] for x in contributions.values()) + additional_glycine_equivalent
    return {
        "digestible_true_protein_g_per_kg": d_tp,
        "digestibility_system_id": digestibility_system_id,
        "basis": basis,
        "amino_acid_contributions": contributions,
        "choline_betaine_glycine_equivalent_g_per_kg": additional_glycine_equivalent,
        "method": "USER_SUPPLIED_DIGESTIBILITY_AND_N_TO_TP_FACTORS",
        "production_eligible": False,
        "warning": "This calculation is only as valid as the supplied coefficients and conversion assumptions; it does not infer missing coefficients or assume 100% choline/betaine conversion.",
    }
