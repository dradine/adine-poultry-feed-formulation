# NASEM 2026 ingredient-data audit and import record

Date: 2026-12-05  
Primary reference: *Nutrient Requirements of Poultry: Tenth Revised Edition* (2026), National Academies of Sciences, Engineering, and Medicine. DOI: https://doi.org/10.17226/25395

## Source governance

- The repository contains a user-provided working copy/extraction. Its distribution rights have not been established.
- The NASEM source document remains `license_status=unknown`; the two normalized extracts imported in this work remain `approval_status=draft`.
- Numeric data imported here are research/reference records only. They are not approved commercial formulation inputs, ingredient-lot assays, or inclusion-limit policies.
- No source was promoted to approved, and no commercial-use permission was inferred.

## What the relevant book tables actually provide

### Table 20-2 — ingredient identity index

Table 20-2 lists 94 ingredient identities and AAFCO identifiers. It is an identity/index table, not a complete nutrient-composition matrix. The book directs users to the National Animal Nutrition Program (NANP) database for composition data. Accordingly, no AMEn, proximate, mineral, or amino-acid composition values were invented from Table 20-2.

### Table 3-1 — apparent and standardized amino-acid digestibility

- Audited source rows: 266 (14 ingredient classes × 19 analytes).
- The 14 crude-protein rows were excluded from the amino-acid digestibility table because crude protein is not an amino acid.
- Imported numeric observations: 482 — 234 AID and 248 SID.
- All 482 imported observations have a positive sample count; 424 include an SD value.
- All imported digestibility percentages fall within 0–100%.
- Fourteen method/source-specific partial profiles were linked to the ingredient catalogue.
- Digestible amino-acid content (g/kg) was deliberately left null: Table 3-1 supplies digestibility coefficients, not the matching total amino-acid concentration for each local ingredient lot.
- These are literature aggregates, not batch-specific analyses. They are not automatically solver-eligible.

### Appendix C, Table C-3 — broiler AME/AMEn estimates

- The normalized table contains 68 rows and 28 numeric energy means.
- The companion cell-style audit distinguishes normal-font values meeting the Table C-1 study-rigor criteria from bold-italic guidance values.
- Imported: 24 normal-font values (9 AME and 15 AMEn).
- Excluded: four bold-italic guidance values — wheat grain, higher protein, and field peas in both the AME-substitution and AMEn-substitution subtables.
- AME and AMEn are stored as distinct nutrient identifiers.
- The table header does not explicitly identify an as-fed or dry-matter basis. These values are therefore stored as `as_reported`, not silently assigned to either basis. They remain partial/reference-only and must not enter the optimizer until basis and source-use gates are resolved.
- Single-study values retain their sample count and are flagged in their notes. The printed canola-meal AME estimate and single-study meat-and-bone-meal AMEn estimate require primary-study review before any solver use.

### Table 6-1 — mineral-source element concentrations

- The audit contains 22 mineral-source rows and identifies a name/formula conflict for one sodium-phosphate entry.
- The current normalized CSV also needs a column-alignment check against the original page before its numeric fields can be mapped safely. No Table 6-1 mineral values were imported in this pass.
- Existing limestone, DCP, MCP, salt, and sodium-bicarbonate profiles remain unsourced until the original table columns and the relevant chemical identities are visually verified.
- Table 6-6 chronic maximum-tolerable levels are not legal inclusion limits and were not used as formulation policies.

## Database changes applied

Migrations:
- `20261205183000_nasem2026_reference_data_seed.sql`
- `20261205190000_nasem2026_table31_profile_links.sql`

Changes:
- Added a distinct `AME` nutrient definition; kept it separate from `AMEn`.
- Added `as_reported` as a reference-data basis so unspecified basis is not mislabeled as as-fed or dry matter.
- Added `sd_pct` to ingredient amino-acid digestibility records.
- Added seven inactive catalogue identities needed by the audited NASEM ingredient set: feather meal, field peas, meat and bone meal, soybean meal 44% CP, rye grain, generic solvent-extracted soybean meal, and poultry fat. They remain inactive because their full formulation matrices are incomplete.
- Added 14 partial Table 3-1 digestibility profiles and 24 partial Table C-3 method-specific energy profiles.
- Added two SHA-256 normalized-extract source versions. Both remain draft under the source document whose license status is unknown.

### Live database counts after import

| Table | Count |
|---|---:|
| ingredient_catalog | 47 |
| ingredient_reference_profiles | 119 |
| ingredient_reference_values | 376 |
| ingredient_aa_digestibility | 704 |
| source_documents | 38 |
| source_versions | 43 |

Profile status: 40 missing, 77 partial, 2 ambiguous variants. The increase in partial profiles reflects additional evidence with explicit limitations; it does not mean the bank is complete.

## New research-engine archive found

Main branch contains `Adineh_Internal_Research_Engine_v1_1_Final.zip`:
- ZIP size: 4,766,428 bytes
- Entries: 94
- Includes source register, ingredient-prior CSVs (Evonik 2025, Feedipedia, NASEM Tables 3-1/C-3/6-1), a source workbook, engine modules, and 12 test files.
- ZIP CRC check passed in CI.
- The archive's `requirements-lock.txt` currently omits a SHA-256 hash for `scipy==1.17.0`. The strict `pip --require-hashes` installation therefore fails. The CI does not bypass this control; full runtime tests are deferred until the engine lockfile is repaired and the bundle is reviewed.
- This archive has not yet been merged into the active engine. Its schemas, formulas, source priorities, unit conversions, and tests still require a line-by-line comparison with the current database and API contracts.

## Remaining bank-data gates

1. Reconcile all 47 catalogue entries with NASEM Table 20-2 identifiers and the exact NANP/AAFCO product forms; preserve ambiguous variants rather than collapsing them.
2. Complete proximate composition, energy, minerals, total AA, SID AA, and quality markers only from source records with known unit, basis, product form, scope, and sample metadata.
3. Visually resolve Table 6-1 column alignment and the sodium-phosphate name/formula conflict before importing mineral numbers.
4. Review the NASEM source-use/license status before any public or commercial exposure; draft data remain gated.
5. Obtain Iran-specific lot COAs/laboratory analyses and use them to calibrate or replace literature priors.
6. Re-run data coverage, source-gate, API, frontend, and database checks after each import.

## Release position

The ingredient bank is materially richer but still incomplete. No production formulation release is authorized. The active PR remains draft; the formulation engine is intentionally not being integrated until the ingredient data and source gates are sufficiently complete.
