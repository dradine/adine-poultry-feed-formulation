# Catalogue-based broiler diet benchmarks

## Cobb 500 — Khairunnesa et al. (2026)

Source: M. Khairunnesa et al., *Poultry Science* 105 (2026), 106592, DOI: https://doi.org/10.1016/j.psj.2026.106592. Open-access article: https://pmc.ncbi.nlm.nih.gov/articles/PMC12934304/

- 450 mixed-sex Cobb 500 chicks; three phases: starter d0–10, grower d10–24, finisher d24–35.
- The paper says diets followed Cobb 500 recommendations and provides exact ingredient inclusion rates and whole-diet nutrient values in Table 1.
- Nutrient rows are preserved as printed. Although the table heading calls them calculated nutrients, its footnote says nutrient contents were measured using NIRS.
- AME is retained as AME; it is not converted or relabelled as AMEn.
- Digestible amino acids are retained as `digestible_unspecified`; no SID/AID equivalence is inferred.
- Available phosphorus is retained as `available_unspecified`; no unreported availability method is inferred.
- The soybean meal grade/CP class is not stated. Do not map it automatically to SBM 44, 46, or 48.
- Several source ingredient names need canonical/product-grade mapping (canola oil, arginine HCl, premixes, enzyme products, sand carrier). This is a benchmark, not an operational ingredient matrix.
- All rows are `solver_eligible=false`.

### Formula mass-balance audit

Re-summing the published inclusion percentages gives:
- Starter: 99.998% (−0.002 percentage points)
- Grower: 100.055% (+0.055 percentage points)
- Finisher: 100.064% (+0.064 percentage points)

The grower and finisher sums exceed the 0.02 percentage-point source transcription tolerance used elsewhere in this package. The values are intentionally preserved as published and are not auto-normalized. Those formula vectors must remain quarantined from formulation/solver replay until the source table is reconciled. The separately reported whole-diet NIRS nutrient values can still be tested in analysis-only mode.

## Iranian Hubbard cold-stress trial — Delfani et al. (2026)

The existing `iran_ingredient_bank/data/iran_studies/study_diet_formulations.csv` and `study_diet_nutrients.csv` preserve four arms × three phases (12 diets). These are experimental diets, not universal inclusion recommendations. Their formulas and nutrient observations remain solver-ineligible.
