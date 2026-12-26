# v1.6.3 integration compatibility patches

The original vendor archive under package/ is immutable and hash-verified.
The runtime copy receives these narrow, regression-tested changes:
1. RatioConstraint supports separate numerator/denominator units, basis and nutrient systems, lower/upper bounds, and an explicit ratio scale. This supports constraints such as SID amino acid g/1000 kcal ME without pretending g/kg and kcal/kg are identical units.
2. Zero prices are blocked for ordinary operational and scenario formulations. The only exception is the internal ENTRY_PRICE_* scenario probe used by break-even ingredient-entry-price analysis.
3. The active app's APPROVED_LOT_ANALYSIS_SET provenance is accepted only after the backend has fetched and verified the same-tenant lot and approved assay cohort; arbitrary client-supplied source IDs remain rejected.
4. Regression tests cover ratio scaling, both bounds, metadata mismatch, zero-price behavior and the server-validated lot provenance contract.
5. Target-price formulation adds a non-negative deviation variable and minimizes absolute distance from the requested price; it is a soft objective, not a hard price cap. A tiny normalized cost term breaks equal-gap ties toward the cheaper formula.
No source values, NASEM tables, ingredient-bank data or vendor migrations are modified.
