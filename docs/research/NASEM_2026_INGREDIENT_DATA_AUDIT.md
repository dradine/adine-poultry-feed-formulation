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

- The audit contains 22 mineral-source rows. It identifies a name/formula conflict for one sodium-phosphate entry and a second sodium-phosphate entry whose formula needs visual verification.
- The workbook header omitted a separate `Zn mg/kg` field: numeric values in the final column (e.g. 100, 2, 200) are consistent with zinc concentrations, while the column was labelled as a source-discrepancy note. The corrected extract now separates `zn_mg_kg` from `source_discrepancy_use_restriction`.
- Six existing catalogue materials were mapped: dicalcium phosphate, monocalcium phosphate, limestone, meat-and-bone meal, sodium bicarbonate, and salt. This added 6 partial profiles and 47 mineral reference values.
- Entries 20 and 21 remain excluded from ingredient mapping. Entry 20 has a printed-name/formula conflict; entry 21 has an unresolved formula. The Zn-column reconstruction and all Table 6-1 values remain draft pending direct verification against the original page image.
- All imported Table 6-1 values are stored as `as_fed`, not lot assays. Supplier COAs take precedence; source version is draft and license status remains unknown.
- Table 6-6 chronic maximum-tolerable levels are not legal inclusion limits and were not used as formulation policies.

## Database changes applied

Migrations:
- `20261205183000_nasem2026_reference_data_seed.sql`
- `20261205190000_nasem2026_table31_profile_links.sql`
- `20261205200000_nasem2026_table6_1_mineral_values.sql`
- `20261205210000_evonik_2025_reference_priors_and_quality.sql`

Changes:
- Added a distinct `AME` nutrient definition; kept it separate from `AMEn`.
- Added `as_reported` as a reference-data basis so unspecified basis is not mislabeled as as-fed or dry matter.
- Added `sd_pct` to ingredient amino-acid digestibility records.
- Added eight inactive catalogue identities needed by the NASEM/Evonik reference set: feather meal, field peas, meat and bone meal, soybean meal 44% CP, rye grain, generic solvent-extracted soybean meal, poultry fat, and corn germ meal. They remain inactive because their full formulation matrices are incomplete.
- Added 14 partial Table 3-1 digestibility profiles and 24 partial Table C-3 method-specific energy profiles.
- Added two SHA-256 normalized-extract source versions. Both remain draft under the source document whose license status is unknown.

### Live database counts after import

| Table | Count |
|---|---:|
| ingredient_catalog | 48 |
| ingredient_reference_profiles | 129 |
| ingredient_reference_values | 483 |
| ingredient_aa_digestibility | 704 |
| ingredient_quality_marker_reference_values | 7 |
| source_documents | 41 |
| source_versions | 47 |

Profile status: 40 missing, 87 partial, 2 ambiguous variants. The increase in partial profiles reflects additional evidence with explicit limitations; it does not mean the bank is complete.

## Evonik 2025 and Feedipedia evidence from engine v1.1

- Evonik Tables 2-3 contributed 60 total-composition reference values across maize grain, soybean meal 46% CP, DDGS, and corn germ meal. Four partial profiles were added.
- The Evonik source basis is described as “as-fed standardized to 88% DM”. It is not a true lot-specific as-fed or dry-matter assay, so the values are stored as `as_reported`, not silently converted. The report marks these priors `solver_eligible=false`.
- Seven Evonik quality observations were added to the separate `ingredient_quality_marker_reference_values` table: KOH protein solubility, trypsin-inhibitor activity (mg/g), reactive lysine (%), and reactive-lysine/total-lysine ratio (%), for soybean meal 46% CP and DDGS. These are quality priors, not nutrient values; the mg/g trypsin-inhibitor result is not interchangeable with TIU/mg assays.
- The Evonik global-prior CSV had an unquoted comma in its notes field. Fifty rows parsed as 17 fields against a 16-field header. The import rejoined the trailing note tokens without changing numeric observations; the original archive CSV remains defective and its validator needs strict CSV-width checks.
- Evonik licensing remains unknown and its source version is draft. All imported Evonik values remain reference-only and non-solver-eligible.
- Feedipedia maize and soybean source records were registered with `license_status=research_only`; their numeric values were not imported because the source register limits use to non-commercial research pending permission.
- The Evonik digestibility-coefficient file was not assigned to ingredients: it has no ingredient-specific identity and labels the digestibility system as unspecified. It was not relabelled AID or SID.

## New research-engine archive found

Main branch contains `Adineh_Internal_Research_Engine_v1_1_Final.zip`:
- ZIP size: 4,766,428 bytes
- Entries: 94
- Includes source register, ingredient-prior CSVs (Evonik 2025, Feedipedia, NASEM Tables 3-1/C-3/6-1), an audited NASEM workbook, engine modules, and 12 test files.
- ZIP CRC, `validate_bundle.py`, and Python byte-compilation passed in CI. Backend and frontend jobs also passed in the same CI run.
- The audited workbook confirms a Table 6-1 header defect: the final numeric column was labelled as a source-discrepancy field, although the values align with Zn mg/kg. A corrected CSV was added with the Zn field separated and the two disputed entries blocked. The original book page image was not found in the v0.8 handoff archive, so visual confirmation remains open.
- `evonik_2025_global_ingredient_priors.csv` is malformed: an unquoted comma in the notes field causes 50 rows to parse as 17 columns instead of the 16-column header. The bundle validator did not detect this CSV shape error. It must be repaired and strict row-width validation added before import.
- The Evonik poultry digestibility file has no ingredient-specific IDs and labels its system as unspecified; it must not be relabelled SID or assigned to individual ingredients. Feedipedia is marked research-only/non-commercial in the source register; its numeric priors were not imported.
- The archive's `requirements-lock.txt` omits a SHA-256 hash for `scipy==1.17.0`. Strict `pip --require-hashes` installation fails. The CI does not bypass this control; full runtime tests remain unverified until the lockfile is repaired. The archive's own test report states 276 tests passed, but that result has not yet been independently reproduced.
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


## Live database coverage snapshot — 2026-12-05 (follow-up)

This section supersedes earlier row-count snapshots in this document and is based on direct read-only queries against Supabase project `rizjpwmyvxvtbyzcnnvr` during the follow-up review.

### Current normalized bank

| Object | Live rows |
|---|---:|
| Ingredient catalogue | 48 |
| Ingredient reference profiles | 133 |
| Ingredient reference nutrient values | 483 |
| Ingredient amino-acid digestibility observations | 704 |
| Digestibility summaries | 7 |
| Inclusion guidance records | 39 |
| Quality-marker definitions | 57 |
| Quality-marker reference observations | 7 |
| Source documents | 46 |
| Source versions | 52 |

Profile status: 91 partial, 40 missing placeholders, 2 ambiguous variants, and **0 complete**. The bank must not be described as complete. There are 27 active catalogue ingredients. A direct active-ingredient/profile/value join found no numeric reference values for at least: broiler vitamin/mineral premix, DL-methionine, L-lysine HCl, L-threonine, L-tryptophan, L-valine, poultry by-product meal, and generic vegetable oil. Product identity/specification or lot COA is required; do not infer additive purity or generic oil composition.

Reference-value basis distribution: 399 `as_fed`, 84 `as_reported`; no `dry_matter` values were returned in this snapshot. `as_reported` values remain ineligible for solver input until a documented, source-compatible basis normalization is implemented and tested.

### NASEM 2026 provenance and use boundary

The live source registry contains `NASEM_2026_POULTRY` and table-specific NASEM records. The NASEM source document license is still `unknown`; the observed source versions are `draft`. The current NASEM extracts are reference evidence, not same-lot analyses and not automatically approved operational solver inputs. Preserve the distinctions among total AA, AID, SID, AME, AMEn, and available phosphorus. NASEM Table 20-2 is an ingredient identity/AAFCO crosswalk, not a complete nutrient-composition matrix. Do not populate missing composition values from identity labels.

The project handoff records that the supplied 701-page working PDF has watermark/metadata associated with Booksvets/ConvertAPI and is not verified as the publisher's official file. Cite the official DOI (`10.17226/25395`), but do not infer redistribution or commercial-use permission from possession of the working copy. Original-page visual confirmation remains open for the reconstructed Zn column in Table 6-1; disputed mineral entries remain blocked.

### Engine archive and current integration gate

The main branch contains `Adineh_Internal_Research_Engine_v1_1_Final.zip` (94 entries). CI run 1185 completed successfully for archive-integrity, backend, and frontend jobs; the archive job ran the bundle validator and byte-compilation and staged the engine review bundle. This is not equivalent to independently reproducing the archive's full runtime test suite. The archive's SciPy lock-hash omission and malformed Evonik CSV are still documented blockers. Do not bypass hash-locked dependency installation or accept malformed CSV rows.

The v1.1 engine remains unintegrated. Its explicit database adapter must preserve nutrient IDs, ingredient identity, units, basis, source/version provenance, evidence class, license/approval state, and scope. Operational formulation remains fail-closed and requires approved same-lot evidence and reviewed ingredient-use policies. Literature priors may only be exposed in a separate, clearly labelled research/scenario path when source rights and applicability allow.

### Live platform checks

- GitHub CI run 1185: all three jobs succeeded (archive integrity, backend, frontend).
- PR #2 remains open, Draft, and unmerged.
- Supabase Security Advisor: no findings.
- Supabase Health Advisor: no findings.
- Performance Advisor: 5 unindexed-FK INFO findings and 46 unused-index INFO notices. The five missing FK indexes should be reviewed and added through a versioned migration; unused indexes should not be removed without production workload evidence.

**Release boundary:** the bank remains incomplete and the engine is not yet integrated or approved for production. A green CI run does not establish scientific completeness, source licensing, feed-mill feasibility, or biological validation.


## Engine review-bundle findings — 2026-12-05

The CI artifact `engine-v1.1-review.zip` (artifact SHA-256 `01036d604b4c5c029130c26737694ea79acb8ddf7ba6c1d029eabd5f4f3c0106`) was downloaded and inspected locally. It contains a selected review subset (28 files), not the complete 94-entry engine archive.

### Verified CSV defect

A strict CSV-width audit found that `data/ingredient_priors/evonik_2025_global_ingredient_priors.csv` has 60 data rows, of which **24 rows contain 17 fields against a 16-field header**. The unquoted comma in the notes text splits the final field. Numeric columns remain aligned in the observed rows, but Python `csv.DictReader` places the trailing note fragment under the `None` key and the engine's `evonik_2025_prior()` returns only the truncated note (for example, `MAIZE_GRAIN/MET` returns `notes='Total AA'`, omitting `digestibility coefficient is separate`). This is a confirmed provenance/documentation defect, not evidence that the numeric observations are wrong. Correct quoting and exact row-width/schema validation are required before relying on this file.

### NASEM Table 20-2 interpretation

The CSV has 98 physical rows: 3 metadata rows, 1 header row, and **94 ingredient identity rows**. It records printed ingredient names, AAFCO identifiers and page locators. It is not a nutrient composition matrix; the source notes direct users to NANP for numeric composition. Do not populate missing ingredient values from the AAFCO identity list. Several catalogue items also require exact processing/form resolution before a safe crosswalk (for example, mechanical vs solvent extraction, defatted vs full-fat, or unspecified oil type).

### Workbook and original book file access

The review bundle includes `Adineh_NASEM2026_Reference_v0_5_5_ArchitectureReady.xlsx` (71 worksheets; no embedded page images). Its source manifest identifies a 701-page, 13,749,413-byte working PDF named `Nutrient Requirements of Poultry, 10th Edition (Booksvets.com)(1).pdf`, with Booksvets/ConvertAPI metadata and no computed SHA-256. The PDF is not included in the downloaded 28-file review artifact, and its Library raw-byte reference is not currently accessible through the available file surface. The official DOI remains the citation anchor; the working copy is internal-review-only until publisher-copy identity and rights are verified. If a separate NASEM ZIP exists in GitHub, its exact repository path still needs to be identified before claiming direct page-by-page verification of that archive.

### Reproducibility boundary

- `compileall` passed for all Python source and test files present in the 28-file review artifact.
- Running pytest against this selected artifact subset failed collection because required modules (`adineh.units`, `adineh.safe_form`) are not included in the subset. This is an incomplete-artifact limitation, not a demonstrated failure of the full 94-entry archive.
- The archive CI job verifies the complete ZIP, bundle validator and byte-compilation, but the complete runtime pytest suite has not been independently reproduced in this environment. The reported 276-pass/92%-coverage result remains a package-reported result until the full archive can be installed with a corrected hash-locked dependency file and retested.

**Required before engine integration:** repair the Evonik CSV quoting, make the bundle validator reject malformed CSV width/schema, obtain/identify the exact NASEM book archive, and independently reproduce the full v1.1 runtime tests. Keep all literature priors outside operational solver inputs.


### Source-license and requirement approval snapshot — 2026-12-05

A fresh live query found 46 source documents: 5 marked `public_domain`, 2 marked `research_only`, and **39 marked `unknown`**. All **52/52 source versions are `draft`**. All **13/13 requirement profiles are `draft`**. Thus, even where individual records contain numeric data, no source version or requirement profile is currently approved for operational use. The five `public_domain` labels still require source-specific scope checks; they do not automatically approve every extracted value or downstream derivative.


### Database performance follow-up — 2026-12-05

The five missing foreign-key indexes identified by the Performance Advisor were added in Supabase migration `20261205181454_index_reference_specification_foreign_keys`; the matching SQL file is committed at `supabase/migrations/20261205181454_index_reference_specification_foreign_keys.sql`. A fresh advisor check now reports no unindexed-FK finding. Security and Health Advisors remain clear. The Performance Advisor still reports unused-index INFO notices (51 after adding the five new indexes); this is expected without representative production workload and is not a reason to remove indexes. Live migration history is now 73 versions.


### Reference-bank structural checks — 2026-12-05

Read-only integrity queries against the live database returned:
- `ingredient_reference_values`: 483/483 non-null means, zero negative means, zero invalid basis values, zero duplicate groups on (profile, nutrient, method), and zero orphan rows. However, sample count is not reported for 245 rows, SD is absent for 322, and min/max range is absent for 314; these remain explicitly unknown, not imputed.
- `ingredient_aa_digestibility`: 704 rows; zero digestibility percentages outside 0–100, zero negative digestible-AA content, zero missing source-version links, and zero duplicate groups on (ingredient, profile, amino acid, digestibility system).
- `ingredient_inclusion_guidance`: 39 rows; zero invalid inclusion fractions, zero invalid age scopes, and zero missing source-version links. Tested inclusion levels are evidence observations, not universal safe maxima.
- Live tenant memberships, ingredient lots, lab analyses, lot prices, approved ingredient-use policies/reviews, formula candidates, and engine runs are all zero. There is therefore no local-lot COA or real-farm/tenant end-to-end validation dataset yet.


## Follow-up crosswalk finding — SBM 44/48 Table 3-1 coefficients (2026-12-10)

A live database check confirms that the Table 3-1 soybean digestibility coefficients are stored in the dedicated `ingredient_aa_digestibility` table, not in `ingredient_reference_values`. The two `ingredient_reference_profiles` rows therefore having zero general nutrient-value rows is intentional; it does not mean the digestibility extract was not imported.

- SBM 44: 36 rows = 18 amino acids × AID/SID.
- SBM 48: 36 rows = 18 amino acids × AID/SID.
- Sample count and SD are preserved independently for each AID/SID coefficient.
- `digestible_content_g_kg` remains NULL by design. A digestibility percentage alone is not digestible amino-acid content; it must not be multiplied by an unrelated total-AA matrix or a different lot's COA.
- AID and SID remain distinct systems and must never be merged or interchanged.

**Source page verification completed:** the 701-page working PDF was inspected in CI. The embedded text layer on PDF page 79 contains only the BooksVets header, so the page was rendered at 300 dpi and OCR was used as a fallback. OCR confirms two separately printed blocks: “Soybean meal, solvent extracted, 48% CP” and “Soybean meal, solvent extracted, 44% CP”. The 18 amino-acid AID/SID means, sample counts and SD values are identical in both printed blocks. The normalized extract therefore reflects the source page; this is not a database mapping or import defect. The page's visual table has been independently OCR-reviewed, although OCR digit recognition itself is not used to overwrite the visually audited numeric extract.

A direct CSV-to-Supabase comparison matched all 72 AID/SID observations (72/72, zero missing rows, zero mean/SD/n mismatches). Keep the 44% and 48% profiles separate as source classes, but do not treat their identical coefficients and shared sample counts as two independent biological datasets in meta-analysis or uncertainty aggregation. No values were edited and neither profile was promoted.

A proposed migration that would have marked the two profiles missing was removed before application after confirming the dedicated digestibility table. The live database was not changed by that proposed migration.
