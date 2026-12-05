# Adineh Poultry Feed Formulation — Project Handoff

Last updated: 2026-12-05

## Repository and live environment

- GitHub repository: `dradine/adine-poultry-feed-formulation`
- Working branch: `feature/v0.10-foundation`
- Current branch head at last verification: `478987ad5306060955aafa938b7766732225d0b4`
- Pull request: #2, draft, open, not merged
- Supabase project: `rizjpwmyvxvtbyzcnnvr`
- No credentials, service-role keys, or secrets are recorded in this document.

## Work order

The agreed sequence is:
1. Complete and scientifically audit the ingredient/reference bank against the existing database schema.
2. Reconcile the supplied v1.1 engine with the database and API contracts.
3. Implement and independently test the separate formulation engines.
4. Only then consider production readiness.

Do not merge the draft PR or claim production readiness while the source, local-lot, engine, regulatory, and validation gates below remain open.

## Primary scientific reference

*Nutrient Requirements of Poultry: Tenth Revised Edition* (NASEM, 2026), DOI: https://doi.org/10.17226/25395.

Important provenance limitation: the supplied 701-page working PDF is reported by the accompanying audit workbook to contain Booksvets/ConvertAPI watermark/metadata. It is not verified as the publisher's official file, and redistribution/commercial-use authorization has not been established. Cite the official DOI; do not infer permission from possession of the working copy.

NASEM Table 20-2 lists 94 ingredient identities and AAFCO identifiers; it is not a full nutrient matrix. The book directs numeric composition users to NANP. NANP commercial terms require licensing review. Local Iranian supplier COAs and accredited laboratory assays remain essential.

## Live database snapshot

| Object | Count |
|---|---:|
| Ingredient catalogue | 48 |
| Reference profiles | 129 |
| Reference nutrient values | 483 |
| Amino-acid digestibility observations | 704 |
| Quality-marker reference observations | 7 |
| Source documents | 41 |
| Source versions | 47 |
| Applied migrations | 72 |

Profile statuses: 87 partial, 40 missing placeholders, 2 ambiguous variants, 0 complete.

There are 27 active catalogue ingredients. Twenty have at least one partial source-backed profile; seven active ingredients still have no source-backed composition profile beyond the missing placeholder: broiler vitamin/mineral premix, DL-methionine, L-lysine HCl, L-threonine, L-tryptophan, L-valine, and generic vegetable oil. Product labels and lot COAs are required for these; do not invent standard values.

## Reference data imported

### NASEM 2026

- Table 3-1: 482 numeric AID/SID observations imported (234 AID, 248 SID), with sample counts and available SDs. These are literature aggregates, not lot assays.
- Appendix C Table C-3: 24 normal-font energy values imported (9 AME, 15 AMEn). Four bold-italic guidance values were excluded. AME and AMEn remain separate. Values whose basis is not explicit are stored as `as_reported` and remain draft.
- Table 6-1: six existing mineral ingredients received partial as-fed profiles and 47 values: DCP, MCP, limestone, meat-and-bone meal, sodium bicarbonate, and salt. The audit workbook omitted a separate Zn header; the final numeric field was reconstructed as Zn mg/kg in the corrected extract. Original-page visual confirmation is still pending. Entries 20 and 21 remain blocked due name/formula conflicts.
- Table 20-2: identity list is available in the engine workbook; no 94-row nutrient matrix was inferred from it.

### Evonik 2025

- 60 total-composition values were imported for maize grain, soybean meal 46% CP, DDGS, and corn germ meal.
- Four partial profiles were added. Source basis is described as “as-fed standardized to 88% DM”; values are stored as `as_reported`, not silently converted to as-fed or dry matter.
- Seven quality-marker observations were stored separately: KOH protein solubility, trypsin-inhibitor activity (mg/g), reactive lysine (%), and reactive-lysine/total-lysine ratio (%).
- Evonik license status is unknown; source version is draft and all values are reference-only/non-solver-eligible.
- The source CSV has an unquoted comma in the notes field; 50 rows parse as 17 fields against a 16-field header. The database import rejoined the trailing note tokens without changing numeric observations. The original archive CSV and its insufficient CSV validator still need correction.

### Feedipedia and other sources

- Feedipedia maize and soybean source records were registered as `research_only`; numeric values were not imported because the source register limits use to non-commercial research pending permission.
- The Evonik generic digestibility coefficients were not assigned to ingredients or relabelled AID/SID because the file has no ingredient-specific identity and its digestibility system is unspecified.
- Do not use any source with unknown/research-only rights as a commercial formulation input until permissions are resolved.

## Data governance and access

- Reference nutrient values, amino-acid digestibility, and quality-marker reference observations are protected for service-role access; no direct anon/authenticated table grants were found for these numeric tables.
- The backend reference-library API returns source/version/license metadata. The frontend now has Persian labels for the added mineral/sugar nutrients and a reference-only quality-marker display.
- Draft/partial/research-only data must remain outside operational formulation. Do not promote profiles to complete or solver-eligible without a source, explicit basis, product identity, applicable method, and appropriate approval.
- Supabase advisors: no security or health warnings in the latest check; 46 unused-index INFO notices remain. Do not drop indexes without workload evidence.

## v1.1 engine archive findings

Main branch contains `Adineh_Internal_Research_Engine_v1_1_Final.zip` (94 entries, 25 modules, 12 test files). Its own test report states 276 tests passed and 92% coverage, but this has not been independently reproduced.

CI successfully verifies ZIP integrity, `validate_bundle.py`, and Python byte-compilation. Full runtime installation/pytest is deferred because `requirements-lock.txt` omits a SHA-256 hash for `scipy==1.17.0`; do not bypass `--require-hashes`.

The engine is not integrated into the active backend. Contract differences requiring an explicit adapter:
- Engine nutrient IDs (e.g. `CP`, `Lys_total`, `P_available`) differ from database IDs (e.g. `CRUDE_PROTEIN`, `AA_LYS_TOTAL`, `AVAILABLE_P_BROILER`).
- Engine accepts only `as_fed` and `dry_matter`; the database also has `as_reported`, which must be blocked from solver inputs until explicitly normalized.
- Engine uses `source_id`, `evidence_class`, and string version labels; the database uses source-document/source-version foreign keys and `evidence_type`/approval/license states.
- Engine uses `DDGS`; the database canonical ID is `CORN_DDGS`.
- Engine matrix currently distinguishes AMEn/ME but does not yet expose a separate AME nutrient contract.
- Operational mode must remain fail-closed and require approved same-lot assay evidence; literature priors may only enter a separately labelled scenario path when licensing and applicability permit.

The workbook includes a multi-engine architecture: Reference/Provenance Registry, Flock Context, Growth Potential, Realized Growth Response, Compensatory Growth, Requirement, Ingredient Matrix, Ration Analysis, Optimizer, Independent Validator, Economics, and Decision Orchestrator. These engines must exchange versioned immutable contracts; do not collapse them into one shared mutable calculation module.

## CI and release state

- Latest fully successful CI at this handoff: run #1179 on commit `478987a`; archive-integrity, backend, and frontend jobs all passed.
- Run #1178 had one transient PWA cache e2e failure; the immediately subsequent full run #1179 passed.
- PR #2 remains draft/open and unmerged.
- No production release is authorized. The workbook explicitly marks production readiness NOT APPROVED and requires local assays, current Iranian regulatory sources, independent expert review, feed-manufacturing feasibility review, farm backtesting, external validation, and qualified human sign-off.

## Immediate next actions

1. Close the seven active ingredient gaps using supplier labels/COAs or authoritative product specifications; keep premix and generic vegetable oil blocked until product identity is known.
2. Continue source-backed proximate, mineral, total-AA, SID-AA, energy, anti-nutritional, mycotoxin, and oil-quality coverage for active ingredients. Preserve species, processing, geography, unit, basis, sample count, SD, method, and source locator.
3. Obtain/verify the original NASEM Table 6-1 page to confirm the reconstructed Zn column; keep disputed entries 20–21 blocked.
4. Resolve source-use rights for the NASEM working copy, NANP, and Evonik; do not import Feedipedia numeric data without permission.
5. Repair the v1.1 Evonik CSV and strengthen bundle validation to parse every CSV and verify exact row width/schema.
6. Repair the SciPy lock hash and independently run the full engine test suite.
7. Build and test the database-to-engine adapter; map nutrient IDs, basis, ingredient IDs, provenance, approval/license gates, and AME/AMEn distinctions.
8. Only after the bank and adapter are stable, proceed with mathematical specifications, golden tests, farm hold-out validation, and independent professional sign-off.
