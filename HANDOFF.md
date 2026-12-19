# دستور مرجع ادامه پروژه

**پیش از هر اقدام، سند [پروپوزال معماری اجرایی و پروتکل تداوم پروژه آدینه](docs/PROJECT_EXECUTION_PROTOCOL_AND_ARCHITECTURE_PROPOSAL_FA_2026-12-18.md) را کامل بخوانید و طبق آن عمل کنید.** این سند مرجع الزامی همه چت‌ها و عامل‌های توسعه است. در انتهای هر نشست، آخرین اصلاحات، commit SHA، تست‌ها، workflowها، موانع و گام بعدی باید در همان سند و این HANDOFF ثبت شوند. از نو شروع نکنید، معماری مصوب را بی‌دلیل بازطراحی نکنید و تست/تأیید انجام‌نشده را PASS گزارش نکنید.

---

# Adineh Poultry Feed Formulation — Project Handoff

Last updated: 2026-12-05

## Repository and live environment

- GitHub repository: `dradine/adine-poultry-feed-formulation`
- Working branch: `feature/v0.10-foundation`
- Latest code/CI workflow revision at this audit: `5ba4832120fe8c015cdeefdfd54bf122d29f4457` (documentation snapshot follows)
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


## Follow-up audit snapshot — 2026-12-05 (NASEM and v1.1 engine review)

This is the newest live snapshot and supersedes earlier counts above.

### GitHub / CI
- Working branch: `feature/v0.10-foundation`.
- Current branch head after audit-document updates: `1535170b27869c7fc4df7d367dfe13aa76835135`.
- PR #2 remains open, Draft, unmerged.
- Latest observed full CI run: #1185 on code commit `429dc2d3480e7e83478861b2ce217d69481dede2`; archive-integrity, backend, and frontend jobs all completed successfully.
- The later commits `abb00141...` and `1535170b...` update audit documentation only. No CI run was returned for those documentation-only commits; do not describe #1185 as testing those documentation commits.

### Live Supabase bank snapshot
- Catalogue 48; reference profiles 133; nutrient reference values 483; AA digestibility observations 704; digestibility summaries 7; inclusion guidance 39; quality-marker definitions 57; quality-marker reference observations 7; source documents 46; source versions 52.
- Profile statuses: 91 partial, 40 missing, 2 ambiguous, 0 complete.
- 27 active catalogue ingredients. A direct active-ingredient/profile/value join found no numeric reference values for at least: broiler vitamin/mineral premix, DL-methionine, L-lysine HCl, L-threonine, L-tryptophan, L-valine, poultry by-product meal, and generic vegetable oil.
- Nutrient-reference basis counts: 399 `as_fed`, 84 `as_reported`; no `dry_matter` values in this snapshot. Block `as_reported` values from solver inputs until explicit source-compatible normalization is documented and tested.
- Security and Health Advisors: no findings. Performance Advisor: 5 unindexed-FK INFO findings and 46 unused-index INFO notices. Review the five missing FK indexes through a versioned migration; do not drop unused indexes without workload evidence.

### NASEM 2026 source boundary
- NASEM records exist in Supabase; NASEM source license remains `unknown`, source versions are draft.
- Table 20-2 contains 94 ingredient identity/AAFCO rows, not a complete nutrient matrix; the book points to NANP for numeric composition.
- The engine review workbook records a 701-page, 13,749,413-byte working PDF named `Nutrient Requirements of Poultry, 10th Edition (Booksvets.com)(1).pdf`, with Booksvets/ConvertAPI metadata and no computed SHA-256. It is not verified as the publisher's official file. The PDF itself was not present in the downloaded CI review artifact, and its Library raw bytes could not be materialized/read. If the separate GitHub NASEM ZIP is a different file, its exact repository path still needs identification before claiming direct page-by-page audit of that archive.
- Continue to cite official DOI `10.17226/25395`; do not infer redistribution/commercial-use rights from possession of the working PDF.

### v1.1 engine archive audit
- Main branch contains `Adineh_Internal_Research_Engine_v1_1_Final.zip` (94 entries). CI artifact `engine-v1.1-review.zip` was downloaded and inspected; it is a 28-file review subset, not the full archive.
- Strict CSV check: 24 of 60 rows in `evonik_2025_global_ingredient_priors.csv` have 17 fields against a 16-field header due to an unquoted comma in the notes column. `csv.DictReader` silently truncates the notes exposed by `evonik_2025_prior()`; numeric columns observed remain aligned. Correct quoting and strict row-width/schema validation are required.
- The 28-file review subset compiles, but its pytest collection fails because modules such as `adineh.units` and `adineh.safe_form` are absent from that subset. This is not a full-archive test failure. The reported 276-pass/92%-coverage result remains un-reproduced here; CI validates the full ZIP, bundle validator and byte-compilation, not the complete runtime pytest suite.
- Keep engine integration sequenced after bank audit. Before integration: identify the exact NASEM book archive, repair the Evonik CSV and validator, repair the SciPy lock hash without bypassing hash checking, independently reproduce the full runtime suite, then implement the versioned database adapter.

### Release decision
The bank remains incomplete, source rights are unresolved, and the v1.1 engine is not integrated or approved for production. PR #2 remains Draft. A green software CI does not establish scientific, legal, farm, or feed-mill validation.


### Current source approval counts — 2026-12-05

- Source documents: 46 total — 5 `public_domain`, 2 `research_only`, 39 `unknown`.
- Source versions: 52 total — all 52 are `draft`.
- Requirement profiles: 13 total — all 13 are `draft`.
- Consequently, no current requirement profile/source version is approved for operational formulation. Even `public_domain` source labels need source-specific scope and extraction review before use.


### Database performance follow-up — 2026-12-05

- Added migration `20261205181454_index_reference_specification_foreign_keys` in Supabase and committed the identical SQL at `supabase/migrations/20261205181454_index_reference_specification_foreign_keys.sql`.
- Live migration history: 73 versions; the new version is present and the checked-in migration matches the applied DDL.
- A fresh Performance Advisor check no longer reports unindexed foreign keys. It reports 51 unused-index INFO notices, including the five new FK indexes; retain them pending real workload evidence.
- Security and Health Advisors: no findings.


### Reference-bank structural checks — 2026-12-05

- 483 reference nutrient values: no null means, negative means, invalid bases, duplicate profile/nutrient/method groups, or orphan profile references. Sample count is unreported in 245 rows; SD is absent in 322; min/max range absent in 314. Do not impute these metadata.
- 704 AA digestibility observations: no percentage outside 0–100, negative digestible content, missing source-version link, or duplicate ingredient/profile/AA/system group.
- 39 inclusion-guidance rows: all fractions and age scopes are structurally valid and all have source-version links. These are tested-evidence records, not universal maximum inclusion limits.
- Live tenant memberships, ingredient lots, lab analyses, lot prices, ingredient-use policies/reviews, formula candidates and engine runs remain zero; real-lot and farm validation cannot yet be performed.


### Final verification after FK-index migration — 2026-12-05

- Latest branch head at this handoff update: `72744d73876afa56267ab7f4c84c7c2d91287f89`.
- PR #2 remains Draft/open/unmerged.
- CI run #1191 completed successfully on commit `dadf9c2af0435ec8d25bb4ffd3cd1d5ee81dd4bf`: archive-integrity, backend, and frontend jobs all completed successfully. This run includes the FK-index migration and migration SQL file. Later commits `2718d22...` and `72744d7...` only update audit/handoff documentation.
- Live Supabase migration count is 73 and the latest FK-index migration is present.
- The five missing-FK-index advisor findings are resolved. Security and Health Advisors have no findings; 51 unused-index INFO notices remain and must be assessed only after representative workload exists.
- Do not claim CI #1191 tested the later documentation-only commits; it tested the code/migration state before those two documentation commits.


## Authoritative scientific-reference policy — 2026-12-05

**This section supersedes the earlier NASEM working-copy limitation wording in the original handoff section above.** The project owner has explicitly approved use of the 701-page NASEM 2026 working copy identified as **BooksVets/ConvertAPI** as the project's primary scientific reference. Its use for internal project research, extraction, development, and testing is authorized by the owner's instruction; the former uncertainty must not be used to block such project work.

NASEM 2026 is the default primary reference for poultry nutrient requirements and related nutrition data. Use reputable peer-reviewed research (including Elsevier, ScienceDirect, Springer and PubMed-indexed literature) and authoritative academic books on poultry nutrition and poultry diseases only where NASEM does not cover the question, does not provide sufficient implementation detail, or its scope does not match the target population/production context. Record the reason for using a supplement and the exact source locator.

Existing narrowly scoped breeder/company recommendations recorded in D-009/D-010 remain applicable only when their strain/sex/age/weight scope exactly matches; they do not make those recommendations universal. Preserve provenance, page/table/DOI/PMID, species/strain/sex/age, units and reporting basis. Do not silently normalize unknown bases or promote draft/partial/unvalidated data to solver inputs.

This owner authorization concerns use within this project; it is not a blanket statement that the complete book file may be redistributed publicly. See [SCIENCE_REFERENCE_POLICY.md](docs/SCIENCE_REFERENCE_POLICY.md) for the binding full policy.


## Live reconciliation addendum — 2026-12-05

This addendum supersedes older snapshots in this file where counts or branch state differ.

- Latest asset-reconciliation commit before this documentation/CI follow-up: `5a4f3b84f1b23be306ed6947b1097e6f2f5da823`.
- The active feature branch now contains the same three reference assets already present on `main`: `NASEM2026_user_provided_working_copy.pdf`, `Adineh_Internal_Research_Engine_v1_1_Final.zip`, and `Adineh_RnD_Continuity_v0_8_DOWNLOAD_2.7z`.
- CI was changed so the NASEM PDF and v1.1 engine ZIP are checked out of the exact PR revision being tested, not silently taken from `main`. The 701-page PDF and direct continuity archive are also checked for basic file/archive integrity.
- Supabase live counts: 74 migration records; 36/36 public tables with RLS; 42 policies; 48 catalog items; 133 reference profiles; 483 nutrient values; 704 AA digestibility observations; 46 source documents; 52 source versions.
- Migration version drift is open: 74 local migration files and 74 remote records, but only 50 version identifiers match; 24 timestamps differ although migration names align. Do not push/apply migrations until reconciled by exact version, name and SQL content.
- Source versions: 52/52 draft. Ingredient-use policies/review rows: 0/0. Tenant/membership/lot/analysis/price/run/candidate rows: all zero.
- Security and Health Advisors have no findings; Performance Advisor reports 50 unused-index INFO notices.
- PR #2 remains Draft/open/unmerged. Do not merge or deploy production until migration drift, scientific evidence, real lot data, reviewer workflow, tenant isolation and offline/device acceptance gates are closed.


## CI status after the independent audit

- Previous completed full PR run on asset-sync commit `5a4f3b84f1b23be306ed6947b1097e6f2f5da823`: backend passed; frontend failed in the offline PWA test because the stable `/solver-assets/highs.wasm` cache key was absent while the fingerprinted asset was cached.
- The service-worker cache-key behavior and Playwright offline assertion were corrected in code commit `c057b5a68046dc57c3d7ab0f752c3421d8f26ec7`.
- A subsequent CI workflow-edit commit had malformed YAML due shell-regex quoting; that workflow block was repaired in `5ba4832120fe8c015cdeefdfd54bf122d29f4457`.
- No completed CI run is yet available for the corrected workflow/code head. Do not report the PWA fix or new branch-asset verification as CI-passed until the corrected workflow executes successfully.
- The current workflow checks the exact PR-branch NASEM PDF, engine ZIP and continuity archive; the feature branch is included in push triggers.


## Canonical archive-path verification — 2026-12-05

The final active branch tree now contains the exact canonical root paths:
- `NASEM2026_user_provided_working_copy.pdf`
- `Adineh_Internal_Research_Engine_v1_1_Final.zip`
- `Adineh_RnD_Continuity_v0_8_DOWNLOAD_2.7z`

The temporary misspelled archive paths created during the first tree reconciliation were removed. The CI references use the canonical names above. Latest code/assets revision checked: `1f7984087e52fb41356cbdf9d55881181b3fc555`.

GitHub recorded an instant failed push run for that revision with zero jobs and no job logs. This is not a test result. A valid full workflow execution is still required.


## Current implementation handoff — 2026-12-05 20:20 UTC

**Repository:** `dradine/adine-poultry-feed-formulation`  
**Branch:** `feature/v0.10-foundation`  
**PR:** [#2 — Draft](https://github.com/dradine/adine-poultry-feed-formulation/pull/2)  
**Latest commit at this handoff:** `10acda7bffe317fc7beeddcd67a7d086ecfa7535`

### Work committed
- Rebuilt GitHub Actions CI to remove duplicate job keys; split archive integrity, backend tests, and frontend/PWA/offline browser checks into unique jobs.
- Reconciled the 74 local migration filenames to the 74 live Supabase migration records by exact version and name. The three pairs of historical NASEM Table 14-3 migrations are retained separately; their SQL blobs are identical. No live migration was run.
- Live RLS verification: 36/36 public tables protected; Security and Health Advisors clean; 50 unused-index INFO notices retained for later workload review.
- Live data remains research-only: 133 ingredient reference profiles (91 partial, 40 missing, 2 ambiguous, 0 complete), 52/52 source versions draft, 13/13 requirement profiles draft, no real tenant memberships/lots/analyses/prices/policies/runs/candidates.
- Added a CI workflow contract test to prevent duplicate YAML mapping keys and ensure the three expected jobs and triggers exist.

### Immediate next steps
1. Verify the current CI run reaches all three jobs and resolves any actual test failures.
2. Obtain the v1.1 archive contents in a testable environment; repair its SciPy hash and Evonik CSV, run the complete v1.1 test suite, and retain source/provenance metadata.
3. Implement and independently test the v1.1-to-database adapter. Never conflate AME/AMEn/ME, total AA/SID AA, total/available/digestible P, or `as_reported` with normalized bases.
4. Close source licensing/approval, requirement profile review, missing additive specifications, real local COAs/prices, reviewer bootstrap and two-user RLS/sync tests.
5. Keep PR #2 Draft and production NO-GO until scientific, legal, security, field and device gates pass.

**Do not report the product ready for final user acceptance yet.** The current CI run must complete first; software CI alone cannot validate nutritional adequacy or commercial/legal readiness.


## Latest implementation checkpoint — 2026-12-05

**Latest fully tested code baseline:** `aa863ba0024d6698d0ebd95c0d339bbca8a6ce4e` on `feature/v0.10-foundation`. PR #2 remains Draft/open/unmerged.

### Verified CI
- Push workflow run [#47569848253](https://github.com/dradine/adine-poultry-feed-formulation/actions/runs/47569848253): success.
- Pull-request workflow run [#47569853483](https://github.com/dradine/adine-poultry-feed-formulation/actions/runs/47569853483): success.
- Backend: 305 tests passed; compile, dependency audit, OpenAPI export, Compose validation, production Docker image build, and container smoke test passed.
- Frontend: 36 Vitest tests and 2 Playwright browser tests passed; TypeScript/build and dependency audit passed.
- Research engine v1.1: 279 independently executed tests passed with hash-locked dependencies; archive and internal manifest validation passed.
- PWA: shell precache and offline reload passed. The 3,985,864-byte HiGHS WASM payload is persisted in IndexedDB and successfully fetched after network loss.

### v1.1 research engine integration
- Original user-provided ZIP remains unchanged at the repository root.
- Patched review bundle is versioned at `backend/vendor/Adineh_Internal_Research_Engine_v1_1_Patched.zip`.
- SHA-256: `42854c2c3822561d3545df0c3de4d986a6853edefee8220a3d1101b26a24c1f7`.
- Repairs the 24 malformed Evonik notes cells without changing numeric observations; includes the SHA-256 dependency lock and 279-test result.
- Docker image extraction verifies the bundle hash and runtime-loads the namespaced v1.1 package. The backend exposes authenticated, owner/nutritionist-only research previews for NASEM Tables 14-1, 14-2, 14-3, and 14-5. These endpoints explicitly return `preview_only=true`, `operational_use_allowed=false`, `approval_status=draft`, and `license_status=unknown`. They are not wired into the production optimizer.

### Frontend/API and pricing hardening
- All authenticated frontend API requests now include `X-Tenant-ID` through a fail-closed shared helper; missing token or tenant is rejected before fetch.
- Profiles page contains a read-only Table 14-1 preview for Cobb 500 early-developing birds, age 1–56 days, male/female; values are not fed to the solver.
- Supabase migration `20261205203110_positive_lot_prices_only` enforces `price_per_kg_as_fed > 0` on `ingredient_lot_prices`; the constraint is validated. Backend, frontend, and v1.1 matrix checks also reject zero/negative prices.

### Live Supabase snapshot
- Local migrations: 75; remote applied migrations: 75; exact version-set match 75/75. Latest: `20261205203110`.
- Public tables: 36; RLS enabled on all 36.
- Catalogue: 48 ingredients (27 active); reference profiles: 133 (91 partial, 40 missing, 2 ambiguous, 0 complete); nutrient values: 483; AA digestibility observations: 704.
- Source documents: 46; source versions: 52 (all draft); requirement profiles: 13 (all draft); requirement values: 1,362.
- No live lots, lot prices, ingredient analyses, formula candidates, engine runs, ingredient-use policies, or policy reviews exist yet (all zero).
- Security and Health Advisors: no findings. Performance Advisor: 50 unused-index INFO notices; do not drop indexes without workload evidence.

### Remaining release blockers
1. Ingredient/reference profiles remain incomplete; no profile is complete and no requirement profile is approved.
2. All source versions remain draft; NASEM working-copy, NANP, and Evonik commercial-use rights are unresolved.
3. No real supplier lots, prices, COAs, or laboratory analyses exist in the live database.
4. The v1.1 engine is bundled and available for research preview, but its full database-to-engine adapter and optimizer integration are not complete; the active solver remains separately gated.
5. Two-account/two-tenant live isolation testing, real farm backtesting, Iranian regulatory review, feed-mill feasibility, mobile Safari/iOS testing, and independent nutritionist sign-off remain open.

**Release decision: NO-GO.** The system is ready for controlled technical review and the next integration/test phase, not for production feeding recommendations. Keep PR #2 Draft.


## Continuation checkpoint — 2026-12-05 22:25 UTC

- Branch head: 8885fdfb4b32cf01dcf8eda573c9c259619971be. This commit restores the complete audited tree after an obsolete bootstrap workflow produced a stale v0.9 overwrite; the frontend policy fix from parent 8f48684248750873e15b057617d0351f6ecedd0a is retained.
- Frontend policy gate now mirrors backend policy: source license is provenance only, while policy approval, source-version approval, scope fingerprint, exact context match, unique policy and inclusion bounds remain mandatory. Regression coverage includes all five license states.
- CI independent v1.1 package revalidation: 279 tests passed; generated hash lock installed with pip --require-hashes. Artifact run: 47576450634, artifact 15956024508.
- Obsolete .github/workflows/bootstrap-foundation.yml was removed because it could overwrite the maintained branch with a stale archive snapshot. Do not recreate or run it.
- CI on the restored head is pending. Supabase was not modified; live state remains 75/75 migrations matched, RLS 36/36, no security/health lints, and zero operational lots/prices/analyses.
- Next implementation work: complete the strict v1.1 database adapter with explicit analyte/system/unit/basis crosswalk and golden tests; keep it non-operational until real same-lot COA/assay data and approved requirement profiles exist. Then add isolated v1.1 analysis/formulation endpoints and tenant-scoped persistence tests.
- Release remains NO-GO for production feeding recommendations.


## Continuation checkpoint — 2026-12-05 22:45 UTC

- Active branch head before documentation update: 296c16e6a8056f34d804d5349fc31fb78d71951d.
- Added strict v1.1 database assay adapter with canonical nutrient IDs verified against live public.nutrient_definitions. It rejects unsupported units/bases, total-vs-digestible-vs-SID mismatches, energy-system mismatches, mixed lots/dates/labs, duplicate analytes, unapproved assays, missing reviewer metadata and unapproved/missing COA. Analysis IDs, source-version IDs and per-row SHA-256 hashes are preserved in an audit sidecar.
- The adapter invokes the real v1.1 LotMatrixBuilder in preview-only mode. Integration tests use a complete synthetic Arian matrix; they confirm matrix construction and fail-closed handling for Ross energy-system mismatch and zero price.
- Added GET /v1/research/v1-1/lot-matrix-preview. It uses service-role reads with explicit tenant_id filters for lot, analyses and price; requires a unique active positive price; requires owner/nutritionist; never invokes the optimizer.
- Added Persian UI to the ingredient workspace: v1.1 profile selector, per-synced-lot preview button, normalized matrix display, missing/excluded analytes and explicit production-ineligible notice. The selector clears stale results and preview is disabled for unsynced lots.
- CI run 47578429688 passed on the prior UI head: backend 335, frontend 42, Playwright 2, v1.1 independent package 279; production Docker image and smoke test, OpenAPI, Compose, PWA/offline and audits passed.
- Supabase remains unchanged: 75/75 migrations, 36/36 RLS, zero operational lots/prices/analyses; 52 source versions and 13 requirement profiles remain draft; 133 ingredient profiles are still 91 partial, 40 missing, 2 ambiguous and 0 complete.
- Remaining: real lot/COA/assay/price data; complete approved ingredient and requirement profiles; exact strain-specific v1.1 requirement/optimizer integration; tenant-isolation two-account tests; iOS Safari/offline conflict testing; independent feed-mill/farm backtesting and regulatory/scientific review.
- Production remains NO-GO. Do not mark any preview as a production ration.


## Source-rights checkpoint — 2026-12-06

NASEM 2026 source records remain license_status=unknown and source versions draft. The NASEM Table 20-2 ingredient list does not provide the full numeric composition matrix; that data is external. Registered NANP Feed Composition Database in Supabase with license_status=non_commercial (source_document_id 276f5300-1668-42e1-9c68-59af2988acc7), without importing any values or creating a source version. The live NANP site restricts use to non-commercial purposes; commercial reuse requires permission. A separate 2026 curated dataset is described as CC BY 4.0 (DOI 10.57760/sciencedb.46393; article DOI 10.3724/dea-20260006), but its actual package has not been downloaded or hash-verified and is not yet used. The NLM catalog record is only a website pointer and is not treated as a license to the live data. Current source registry: 47 documents, 1 non-commercial source, 52 versions, 0 approved versions. Keep production blocked pending source package verification and rights review.


## 2026-12-06 optimizer parity note

The v1.1 package's own solver currently lacks the backend's energy-normalized requirement support (g/1000kcal_ME). The active backend solver supports this through explicit numerator/denominator nutrient metadata and has a dedicated test proving weighted nutrient/weighted energy calculation and independent-validator agreement. Do not replace the active solver with v1.1 until the v1.1 EnergyRatioConstraint extension and golden tests are complete. Current architecture uses v1.1 LotMatrixBuilder for strict lot matrix preview, and the backend solver for candidate least-cost optimization. No silent conversion from g/1000kcal to g/kg is allowed.


## Active solver cohort gate — 2026-12-06

The shared v1.1 cohort validator is now called by both the v1.1 matrix preview adapter and database.fetch_approved_lot_inputs, so it is enforced before active optimizer inputs are constructed. It requires verified non-deleted lot, approved/accepted COA, tenant and lot identity on every row, active approved non-superseded analyses, nutrient/analysis IDs, reviewer and review timestamp, method, sample date, lab name, review date not before sample date, and one common sample date and lab for the entire lot cohort. The operational query explicitly selects superseded_at. This intentionally blocks mixing assays from different sample dates/labs and blocks lots without reviewed COA. Latest full CI head 18b1ffe5c1e674a08bbfcf1e1c4d83cb4d0f94a7 passed: backend 337, frontend 42, Playwright 2; Docker image/smoke, OpenAPI, Compose, PWA/offline and dependency audits passed.


## Current handoff pointer — 2026-12-06

- Current active branch: `feature/v0.10-foundation`.
- Latest code-changing commit: `18b1ffe5c1e674a08bbfcf1e1c4d83cb4d0f94a7`.
- Latest full CI before this documentation-only handoff update: [47580573456](https://github.com/dradine/adine-poultry-feed-formulation/actions/runs/47580573456) on docs head `f63147c4b7daca15aacd6b1891afa831e31cb008` — backend 337, frontend 42, Playwright 2; archive integrity, Docker build/smoke, OpenAPI, Compose, PWA/offline and dependency audits passed.
- For the exact current branch tip, always read GitHub branch `feature/v0.10-foundation`; subsequent commits in this handoff section are documentation-only.
- Latest implementation includes shared v1.1 lot-assay cohort validation in both preview and active optimizer input loading. It requires verified lot, approved COA, reviewer/time, method, same sample date and same laboratory across all analyses.
- PR #2 remains Draft. Production remains NO-GO.
- Source registry: 47 source documents, 1 non-commercial NANP metadata record, 52 draft source versions, 0 approved versions. No operational lots, prices or lab analyses exist. Requirement profiles: 13 draft. Ingredient reference profiles: 133 total, 0 complete.
- Main unresolved work: obtain/verify commercially usable ingredient composition data; complete approved ingredient/requirement profiles; integrate v1.1 energy-ratio parity before replacing the active optimizer; populate real lot/COA/analysis/price data; run two-tenant, iOS/offline, feed-mill and farm validation.


## 2026-12-06 — user-confirmed operating decisions

1. **Variable ingredient data are entered manually.** Supplier prices and lot-specific analyses are variable and must be editable by the user in the Persian application. Build workflows for supplier, ingredient, lot, COA, sample date, lab/method, nutrient values, units/basis, price and effective date.
2. **Preserve history.** Never overwrite the historical values used by a completed formulation. Each formulation must retain an immutable snapshot/reference to the exact lot, approved analysis and price versions used at calculation time. Support multiple concurrent lots for one ingredient.
3. **Keep data layers separate.** NASEM 2026 requirement data already extracted/validated in the project remain accepted inputs and must not be re-extracted/revalidated without a specific defect. Reference ingredient profiles remain distinct from user-entered lot-specific composition/assay data. Do not silently replace one with the other.
4. **No manual-entry licensing gate.** Per the user's direction for the Iran-based workflow, do not block user-entered analyses/prices behind a separate commercial-license approval workflow. Preserve provenance/source fields for auditability. This is not a blanket legal determination about copying or redistributing third-party databases; external dataset ingestion is out of scope unless separately requested.
5. **Solver safety remains.** Manual values still require explicit units, basis, method and lot/date/lab consistency; missing/ambiguous values must be excluded or cause a clear validation error, never guessed. Positive price and approved-data gates remain.

### Immediate implementation priority
- Implement Persian manual-entry and edit/history screens and corresponding tenant-scoped API/database support.
- Add immutable formulation input snapshots tied to exact lot/analysis/price versions.
- Add tests for multi-lot selection, price changes, historical reproducibility, unsupported units/bases, missing values, mixed cohorts, and tenant isolation.
- Continue engine adapter/optimizer parity work after this data-entry foundation. Keep production release gated on real-world validation and qualified review.


## Deep audit continuation — 2026-12-06

Latest fully tested code revision: `c338e45df376115b1b1283dfc0b157aaafa064d7`. Full CI passed on run [47592401165](https://github.com/dradine/adine-poultry-feed-formulation/actions/runs/47592401165): 356 backend tests, 58 frontend Vitest tests, 2 Playwright tests, archive integrity, PWA build, HiGHS WASM smoke, OpenAPI, Compose, production Docker build and container smoke. Dependency audit reported no known vulnerabilities.

### Code corrections made
- Local lot and assay validation now rejects malformed identifiers, non-positive prices, invalid dry-matter fractions, non-finite/negative assay values and uncertainty, and impossible ISO sample dates before they enter the outbox.
- Assay UI now distinguishes canonical total-composition nutrient IDs from legacy active-optimizer amino-acid IDs that require explicit SID/digestible metadata. Compatible digestibility and energy systems are preselected.
- Total amino-acid values are never silently relabelled as SID. They remain excluded from v1.1 LotMatrixBuilder preview until the actual runtime contract is proven by a golden test.
- The v1.1 crosswalk was corrected against the actual bundled runtime: the builder reports `TOTAL_CA`, `AVAILABLE_P`, `NA`, and `CL` as required analyte identifiers. Static documentation labels such as `Ca`, `P_available`, `Na`, and `Cl` must not override runtime evidence.
- Golden tests confirmed that K and linoleic acid survive into the final v1.1 matrix. EE, CF, NDF, total phosphorus, Mg, and total amino-acid analytes are silently dropped by the current builder; they are now excluded by the adapter rather than presented as supported inputs. Total amino acids remain stored in the user's data but are never relabelled as SID.
- Assay-cohort approval now locks the parent lot row before locking analysis rows. This closes the empty-cohort concurrency race. The approval path requires sample date and lab; rejection remains possible for incomplete records.

### Pending database action
- New migration: `supabase/migrations/20261206130000_serialize_assay_cohort_review.sql`.
- It is committed and statically tested, but has **not** been applied to the live Supabase project because no eligible Supabase account connection is currently available in this session. The last known live migration audit was 75/75; this new migration is pending application and verification.

### Scientific-data directive from the user
- Preserve the NASEM 2026 numeric values already extracted and scientifically validated. Do not re-extract or revalidate those values, and do not alter them. Continue only technical compatibility checks: nutrient IDs, unit, basis, scope, resolver selection and engine consumption.
- Draft status in database metadata is not, by itself, a reason to change scientific values or ask the user to repeat scientific review. Investigate workflow metadata separately.
- User-entered lot-specific analysis, COA and price data must not be blocked by source-license metadata. Keep lot observations separate from reference values; never silently overwrite reference values.
- Synthetic data is allowed only in tests/fixtures and must never be seeded into operational tables.

### Cloud pull now implemented; acceptance still open
- `GET /v1/sync/snapshot` returns tenant-filtered lots, all price history, all analyses (including superseded), ration drafts and the ingredient catalogue. It uses `Cache-Control: no-store, private`, stable primary-key pagination and a 10,000-row-per-table safety cap.
- COA download is now wired from the lot list to the private `ingredient-coa` bucket. Client verifies the object path starts with the active tenant/lot IDs before download; storage RLS independently checks tenant membership. The content-addressed SHA prefix is stripped to restore the original filename.
- Frontend pulls on startup, after push sync and on manual sync. Snapshot merge runs in one Dexie transaction including outbox reads, preserves pending/conflict/failed operations, protects local newer versions and pending assay parent lots, and refuses ambiguous active prices or unknown currencies. Superseded assays hydrate into the existing analysis list.
- Golden tests found that v1.1 silently drops EE, CF, NDF, total phosphorus, Mg and total-AA analytes. Those are now excluded from the v1.1 adapter; K and linoleic acid were verified to survive. Never re-add an analyte to the active crosswalk without a real LotMatrixBuilder golden test.

### Remaining architecture and release gaps
1. **Independent formulation alternatives:** multiple genuinely independent candidates with distinct objective functions and full independent validation are not yet a completed workflow. Do not generate cosmetic variants or arbitrary cost perturbations. Design proposal and acceptance criteria are documented in `docs/architecture/MULTI_CANDIDATE_OPTIMIZATION_DESIGN.md`.
2. **Live acceptance:** two-tenant isolation, two-device sync, real iOS/Safari offline behavior, real lot/COA/assay/price end-to-end and farm validation remain open. COA binary download on a real second device still needs end-to-end verification.
3. **Live database migration:** migration `20261206130000_serialize_assay_cohort_review.sql` is committed and CI-tested but not applied to Supabase because no eligible connection was available.
4. **Scale:** snapshot endpoint caps each table at 10,000 rows; larger workspaces need cursor-based incremental sync.

PR #2 remains Draft and unmerged. Production status remains NO-GO. Do not claim completion until the pending migration and the release gates above are resolved.


### Additional release gates confirmed in the active formulation path
- The active optimizer calls `resolve_ingredient_use_policy_map` before solving. Every selected ingredient must have exactly one approved policy whose source version is also approved and whose scope matches species, broiler class, strain, sex, age and market context. There are currently zero approved policies in the last live audit, so formulation is expected to stop before LP; do not bypass this guard or invent generic 0–1 inclusion bounds.
- Policy create/review API routes exist, but the frontend has no policy authoring/review workflow. The routes require owner membership plus platform-source-reviewer authorization; the last known reviewer allowlist was empty. This must be resolved through an authorized governance path before users can configure policy records.
- The last known live audit showed all 13 requirement profiles and all 52 source versions in draft. This is a workflow/metadata approval blocker, not a reason to re-extract or scientifically revalidate the user's already validated NASEM 2026 numeric values. Preserve those values exactly; resolve only the permitted approval metadata.
- A proper policy UI must capture source version, evidence locator, species/production/strain/sex/age/market scope, inclusion min/max, rationale, supersession and reviewer audit. No default range may be represented as a safe scientific inclusion limit.



## v1.6.3 reconciliation checkpoint — 2026-12-08

- New working branch: integration/v1.6.3-engine, based on feature/v0.10-foundation. Audit report: docs/audit/ADINEH_V1_6_3_RECONCILIATION_2026-12-08_FA.md.
- Exact uploaded v1.6.3 archive was downloaded and extracted. SHA-256: e76bbbff74d1514145f8260b1b83b50d1df1c005e7128961c0bded4bc2aa0743. Archive contains 301 ZIP entries / 269 extracted files.
- Package checks: validate_bundle.py PASS; SQL lexical validator PASS for all seven package migrations; run_validation.sh PASS with 439 Core Engine tests and 5 Iranian Ingredient Bank tests; compileall PASS.
- Package requirements-lock.txt does not contain SHA-256 hashes. Installation with --require-hashes fails at scipy==1.17.0. Do not bypass this by installing without hashes; backend/requirements.lock is the hash-verified dependency source for integration.
- The package's seven SQL migrations are not compatible with the current live schema as written. They reuse public table names with incompatible primary-key/column contracts. Keep them archived; do not copy them into active supabase/migrations or execute them on the existing project.
- Live Supabase read-only audit: 75 migration records; active branch has 78 migration files. Three local migrations are pending remotely: 20261206110000_atomic_lot_price_recording.sql, 20261206120000_assay_cohort_supersession.sql, 20261206130000_serialize_assay_cohort_review.sql.
- Live public.adineh_record_lot_price RPC is absent although the active Backend calls it. The live adineh_review_ingredient_analysis RPC is an older implementation without lot-row locking and sample-date/lab cohort consistency. This must be resolved through a separate staging migration acceptance process.
- Current Backend/Frontend are still v0.10.2. The v1.6.3 engine is not yet connected to production API/UI. Preserve the existing solver until parity is proven.
- Local namespace-adaptation rehearsal (not yet committed as runtime source): combined Backend + v1.6.3 tests yielded 793 PASS; two PostgreSQL parser tests were deselected because pglast was unavailable in the local offline container. The GitHub Actions packaging attempt initially exposed duplicate test module names; unique v1.6.3 test prefixes and pathlib import preservation were added to the isolated harness, but a final green Actions run is still required.
- Important parity gap: v1.6.3 RatioConstraint requires numerator/denominator to share unit/basis/system_id and therefore cannot directly replace the active backend's energy-normalized g/1000kcal_ME constraints. Add a dedicated extension and golden tests before any solver replacement.
- No live Migration was executed and no Supabase data was changed during this audit. Production remains NO-GO and production_eligible=false.
- Next: complete isolated namespace vendoring and full CI; implement explicit DTO/unit/basis/system adapters; add independent API persistence and manual workbench; reconcile existing migrations in a separate Staging project; only then connect the Persian UI.


## ممیزی زنده آمادگی تولید — 2026-12-09
گزارش جامع اتصال‌ها، CI، Supabase، migrationهای pending، وضعیت موتورهای v0.10.2/v1.1/v1.6.3 و گیت‌های NO-GO در `docs/audit/PRODUCTION_READINESS_AUDIT_2026-12-09_FA.md` ثبت شد. در این snapshot، CI برنامه فعال سبز است (356 Backend، 58 Frontend، 2 Playwright)، اما source موتور v1.6.3 هنوز وارد Backend نشده؛ 75/78 migration اعمال شده، RPC ثبت قیمت غایب است و هیچ Tenant/Lot/COA/Price/Analysis واقعی در دیتابیس وجود ندارد. Staging هنوز ایجاد نشده است؛ بنابراین migrationهای pending فقط پس از ایجاد Staging و تأیید آزمون اجرا شوند. Production همچنان NO-GO است.


## بازبینی اجرایی تکمیلی — 2026-12-09
- بسته مرجع v1.6.3 از Library و GitHub بازیابی شد؛ SHA-256 واقعی با مقدار ثبت‌شده برابر است: e76bbbff74d1514145f8260b1b83b50d1df1c005e7128961c0bded4bc2aa0743.
- اجرای محلی کامل run_validation.sh موفق: Core Engine 439/439، بانک مواد اولیه ایران 5/5، compileall، bundle validator، SQL lexical validator، بانک مواد اولیه و transfer validator همگی PASS.
- آزمون vendoring ایزوله در namespace adineh_v163 با 54 ماژول و 20 فایل تست انجام شد؛ 439/439 تست در مسیر نصب‌شده و بازنویسی‌شده نیز PASS.
- اسکریپت تکرارپذیر و hash-pinned برای واردکردن نسخه مرجع به backend/scripts/vendor_v163.py اضافه شده است. این اسکریپت دو Manifest (268 و 193 فایل) را بررسی می‌کند، namespace قدیمی را حفظ می‌کند، داده runtime را به Docker image می‌افزاید و Migrationهای vendor را به مسیر فعال Supabase منتقل نمی‌کند.
- Workflow اختصاصی vendoring/CI و triggerهای CI برای PR به feature/v0.10-foundation و push شاخه integration اضافه شده‌اند. نتیجه GitHub Actions هنوز باید پس از اجرای workflow تأیید شود.
- وضعیت فعلی همچنان SOURCE-INTEGRATION IN PROGRESS؛ API/UI parity، تست کامل Backend پس از vendoring، Docker build، Staging و داده واقعی تولیدی هنوز gateهای باز هستند. Production NO-GO.


## v1.6.3 integration patch — 2026-12-09
- Added immutable, SHA-256-pinned vendoring workflow. The archive is verified against both embedded manifests before runtime copy; the original vendor package remains untouched.
- Added `backend/scripts/v163_compat.patch`: explicit ratio numerator/denominator units, basis and systems; lower/upper energy-normalized ratios with scale (e.g. g/1000 kcal ME); independent validation of both metadata sides; zero-cost guard with narrowly scoped ENTRY_PRICE_* scenario exception.
- Local isolated namespace regression suite: 443 passed; ingredient-bank tests: 5 passed; compileall, bundle validator, SQL static validator, bank validator and transfer validator passed. Runtime test coverage: 82% aggregate across 5,570 statements.
- Patch was applied with git apply to a clean vendor staging tree and rerun: 443/443 passed.
- The original package files under `backend/vendor/adineh_v163/package` are immutable evidence. Compatibility edits apply only to `backend/src/adineh_v163` and namespaced regression tests. Vendor SQL migrations are not promoted to Supabase.
- Dedicated vendor workflow now runs on PR #4 synchronization, validates all package tests and builds the API image, then pushes the isolated runtime to the integration branch. Awaiting actual GitHub Actions execution result.
- Still NO-GO: API adapter and UI wiring, active-engine parity, database staging migrations, real tenant/lot/COA/price data, device/offline E2E and veterinary nutritionist sign-off remain open.


## اجرای خودکار اتصال موتور — 2026-12-09
- Workflow اختصاصی vendoring اکنون روی push به شاخه integration/v1.6.3-engine فعال است؛ workflow از SHA-256 ثابت بسته مرجع استفاده می‌کند، vendor package را بازسازی می‌کند، compatibility patch را با git apply اعمال می‌کند، 443 تست Core/API را اجرا می‌کند، بانک مواد اولیه و Migrationهای مرجع را static-validate می‌کند و Docker image را build می‌کند.
- Root CI نیز در همین شاخه فعال شده و روی push اجرا می‌شود.
- Commitهای workflow و CI در شاخه integration ثبت شده‌اند؛ این به‌روزرسانی HANDOFF اجرای واقعی GitHub Actions را آغاز می‌کند.
- نتیجه نهایی تنها پس از مشاهده وضعیت واقعی jobها و لاگ‌ها اعلام می‌شود؛ تست محلی 443/443 به‌تنهایی تأییدیه GitHub یا Production نیست.


## اتصال provenance موتور v1.6.3 به داده واقعی Lot — 2026-12-09
- بررسی تابع fetch_approved_lot_inputs نشان داد منبع واقعی snapshot در Backend برابر APPROVED_LOT_ANALYSIS_SET است، نه LAB_COA. این منبع فقط پس از اعتبارسنجی tenant، lot status، cohort فعال و assayهای approved از دیتابیس ساخته می‌شود.
- Patch دوم فقط APPROVED_LOT_ANALYSIS_SET را به allowlist موتور اضافه می‌کند؛ source IDهای arbitrary/client-supplied همچنان رد می‌شوند. دو تست رگرسیون برای مسیر معتبر و forged source افزوده شد.
- تعداد تست‌های محلی namespace مستقل به 445 رسید و همه PASS شدند. Patchهای اصلی و تکمیلی جداگانه با git apply روی درخت تمیز آزموده شدند.
- Workflow اکنون هر دو patch را به ترتیب اعمال می‌کند و هر دو را در Git نگه می‌دارد. اتصال API هنوز باید این source_id را فقط از نتیجه server-side fetch بسازد؛ هرگز از payload کاربر پذیرفته نشود.


## اصلاح CI patch context — 2026-12-09
- در اجرای واقعی GitHub Actions، vendor archive و دو Manifest با موفقیت verify شدند و 54 ماژول/20 فایل تست در namespace مستقل ساخته شدند.
- اجرای اول patch تکمیلی به علت context اشتباه در hunk انتهای فایل تست متوقف شد؛ هیچ مرحله نصب، تست یا Docker build پس از آن اجرا نشد.
- patch تکمیلی با diff واقعی از درخت 443-test به درخت 445-test بازتولید شد؛ هر دو patch در محیط تمیز با git apply --check و git apply اعمال شدند و 445/445 تست مجدداً PASS شد.
- فایل `v163_active_app_source.patch` در GitHub اصلاح شد. اجرای بعدی workflow برای تأیید این اصلاح و سپس build کامل در انتظار است.


## کاهش سطح patch و جداسازی تست provenance — 2026-12-09
- patch تکمیلی فعال Lot به یک hunk محدود در formulation.py کاهش یافت؛ تست‌های operational و forged-source در `backend/tests/test_engine_v163_adapter.py` قرار دارند و از مسیر واقعی adapter تا solver اجرا می‌شوند.
- حذف hunk افزوده‌شده به فایل تست vendor از تعارض context جلوگیری می‌کند؛ main patch همچنان 443 تست core را اجرا می‌کند و پنج تست adapter جداگانه اضافه شده‌اند.
- هر دو patch در درخت تمیز با git apply --check و git apply موفق شدند؛ 443 تست Core در namespace نصب‌شده PASS شدند. اجرای CI بعدی باید adapter tests و Docker build را هم تأیید کند.


## Handoff update — 2026-12-10 (free-tier database hardening)

Current working branch: integration/v1.6.3-engine; current audited integration commit: a280f7e38759205228369132a96fb850e6daba71; PR #4 remains Draft/open/unmerged.

The existing Supabase Free project rizjpwmyvxvtbyzcnnvr is ACTIVE_HEALTHY. No paid branch, project, or external infrastructure was created. Four hardening migrations are now applied; migration history contains 79 records and the four new version/name pairs are reconciled to the canonical checked-in migration filenames. Four finite-number/energy consistency constraints are validated. The lot-price and assay-review RPCs are restricted to service_role; a no-write smoke test confirms zero and Infinity prices are rejected.

Live database checks: 36/36 public tables have RLS; Security and Health Advisors have no findings; Performance Advisor reports 50 unused-index INFO notices (retained pending real workload). There are still zero tenant memberships, lots, assays, lot prices, ingredient-use policies, approved requirement profiles, and approved source versions. The schema is hardened, but there is no live operational dataset.

GitHub Actions: Root CI run 48179421258 SUCCESS; isolated v1.6.3 validation run 48179421125 SUCCESS on the audited commit.

Critical remaining blockers: frontend does not call /v1/rations/formulate/v1.6.3-preview; only the backend isolated preview exists. Requirement/source approvals, ingredient-use policies, real local lots/COAs/lab analyses/prices, two-tenant and real-device offline acceptance, feed-mill validation, and independent scientific/farm validation remain open. Keep the legacy solver in place until the new engine passes these gates. Do not merge PR #4 or claim production readiness.


## Handoff addendum — 2026-12-10 (price write security + UI preview)

A live security review found authenticated direct INSERT on ingredient_lot_prices, which could bypass the atomic/idempotent RPC. New migration `20261210005728_backend_only_lot_price_writes` revoked INSERT from anon/authenticated and removed the direct INSERT policy. Verified live privileges: authenticated SELECT only, no INSERT/UPDATE; anon has no INSERT; direct insert policy count is zero. The backend price endpoint uses the service-role-only RPC, and a backend contract test covers the API-to-RPC path.

The frontend now has an explicit v1.6.3 Preview button. The legacy formulation route remains the default and is not deleted. A unit test covers both endpoint paths. CI for head `96ec8fc9723edf0dc8092665a85d1b41a01f2c30` is pending at the time of this note.

Supabase migration history is now 80; all 36 public tables retain RLS. Security/Health Advisors have no findings; 50 unused-index INFO notices remain. No tenant memberships, ingredient lots, COAs, assays, lot prices, ingredient-use policies, approved source versions or approved requirement profiles exist yet. Keep production NO-GO and do not remove the legacy engine.


## Final automated verification — 2026-12-10

- Root CI run 1691 on code commit `3ee760bea9b25b1c9dfcc583e2da32ca488db385`: SUCCESS. Backend 815 passed; frontend/Vitest 60 passed; Playwright 2 passed; archive/scientific asset integrity, production Docker build, hardened-container smoke, PWA verification and HiGHS WASM smoke all passed.
- Isolated v1.6.3 workflow run 48: SUCCESS. Package verification, vendoring, compile/runtime tests, manifests, ingredient-bank/vendor SQL validation and Docker build all passed.
- This confirms automated software/build validation for the tested commit only. It does not replace operational tenant/lot data, approved source/requirement/policy records, real-device offline acceptance, feed-mill validation or independent scientific/farm sign-off. Production remains NO-GO.


## Manual ration scenario rehearsal — 2026-12-10

- Added `backend/tests/test_manual_ration_scenarios.py` with synthetic starter/grower/finisher scenarios. It exercises CP bounds, AMEn, SID amino-acid ratios, Ca, available P, Na, positive IRR/kg prices, mass balance, independent validation, and 5-decimal post-rounding validation.
- Added `docs/validation/MANUAL_RATION_SCENARIOS_2026-12-10.md` with price basis, source links, independent numerical output, sensitivity checks, and explicit limitations.
- Market price inputs are QA-only: maize ~59,500 Toman/kg; soybean meal ~86,600; methionine ~1,840,000; lysine ~915,000; threonine ~1,775,000; phosphate ~305,200; limestone ~1,075. Vegetable oil 140,000, salt 15,000 and premix 250,000 are manually estimated placeholders. All are converted to IRR/kg for engine fixtures.
- A separate SciPy/HiGHS reproduction returned balanced 5-decimal starter/grower/finisher candidates at approximately 78,328 / 77,767 / 77,050 Toman/kg under synthetic nutrient matrices and QA guard bands. These are not official nutrition specs or feeding recommendations.
- Price stress tests: corn+soy +10%, soy +15%, and oil +20% all increased calculated feed cost as expected.
- No estimated price or synthetic nutrient data was written to live Supabase tables.
- GitHub Actions has not produced a run/status for the newly added test commit via the connected integration; repository tests remain pending CI execution. Do not mark the new regression file as passed.
- No deployment manifest or frontend environment configuration exists in the checked branch; no verified live application URL can be supplied. The UI needs VITE_SUPABASE_URL, VITE_SUPABASE_ANON_KEY, VITE_API_BASE_URL; backend secrets must be set only on a server host.


## Deployment readiness — 2026-12-10

- No public URL is configured or verified on this branch. `vercel.json`, `frontend/vercel.json`, `render.yaml`, `fly.toml`, and `frontend/.env.production` are absent.
- Frontend build-time configuration required: `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, `VITE_API_BASE_URL`. Backend secrets must be set only on the host: `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, optional JWT secret, and exact `CORS_ORIGINS`.
- Free-tier deployment proposal and release checks: `docs/DEPLOYMENT_STATUS_2026-12-10.md`. No hosting service has been provisioned and no cost incurred.
- The unrelated poultry-health app domain must not be presented as the ration app URL.


## Correction from manual-ration CI — 2026-12-10

The first live workflow run for the four synthetic phase cases returned 4 assertion failures and 816 other tests passed. This was not an optimizer crash: all four unrounded LP candidates passed the independent validator, but 5-decimal rounding crossed at least one tightened synthetic requirement. The engine correctly set `CANDIDATE_REQUIRES_PRECISION_OR_REFORMULATION` and withheld a releasable candidate. The test originally expected `CANDIDATE_NOT_APPROVED`, which was an incorrect test expectation. It has been changed to assert raw validation PASS + rounded validation FAIL + safe withheld status. Corrected test commit: `08b7ba8a8754c4893204c36143205d849609e06e`. Fresh workflow run 66 and Root CI run 1722 are pending. Do not describe the four rounded formulas as validated or ready for feeding.


## Final CI status — 2026-12-10

- Root CI run 1729 on head `34bca290025e703ea4b6a30d6c4d41b180e1cc59`: **SUCCESS** — Backend 820 passed; Frontend/Vitest 60 passed; Playwright 2 passed; archive/scientific asset integrity, PWA/HiGHS WASM, production Docker build and hardened-container smoke test all passed.
- v1.6.3 integration/vendor workflow run 70: **SUCCESS** — active-app tests 820 passed; isolated/vendor tests 5 passed; runtime compile, manifests, ingredient bank/vendor SQL validation and Docker build passed.
- The four synthetic ration tests now verify that raw LP solutions pass, while 5-decimal rounded solutions that cross constraints are safely withheld. This is a validated fail-closed behavior, not a released feeding formula.
- CI green confirms automated software checks for this tested head only. Production remains NO-GO pending approved source/requirement/policy data, real lot/COA/assays/prices, operational tenant records, UI/API end-to-end, multi-tenant/offline/device tests, feed-mill validation and scientific/farm review.


## Active work continuation — 2026-12-17 (broiler strain coverage)

- Active branch: `integration/v1.6.3-engine`.
- Current commit at this handoff update: `c600bc573bbe6837aa045fbb508b43e633e5f1f4`.
- Detailed strain research and integration gates: `docs/validation/STRAIN_COVERAGE_ROADMAP_2026-12-17_FA.md`.
- Frontend strain selector now distinguishes resolver-connected profiles (Cobb 500 and Hubbard Efficiency Plus), generic-source/product-scope mappings pending (Ross generic 2022, Ross 308/AP, Arbor Acres generic 2022/Plus), source-backed but not yet operationally connected profiles (Indian River, native Arian 1399, Cobb 700), and registered lines lacking an exact approved nutrition profile (Ross 708, Cobb 800, Hubbard EDGE).
- Removed the misleading Arian => Ross 308 proxy from the formulation selector. Arian is shown as its own identity. The legacy `ARIAN` proxy path remains a separate explicit opt-in API contract; do not silently reuse it for `ARIAN_BROILER`.
- Requirement API now returns HTTP 409 with `STRAIN_PROFILE_NOT_OPERATIONALLY_CONNECTED` for Indian River, Arian native, Cobb 700, Ross 708, Cobb 800, Hubbard EDGE, and also for generic Ross/Arbor Acres sources whose exact product mapping to Ross 308/AP or Arbor Acres Plus is not approved. This is intentionally fail-closed; no NASEM fallback or cross-strain proxy is allowed.
- Frontend now renders structured API block reasons as readable text.
- Added regression test `test_catalogue_strains_without_operational_profiles_fail_closed` in `backend/tests/test_v163_preview_api.py`.
- Public sources reviewed: Aviagen Ross/Arbor Acres/Indian River official nutrition guides; Iranian studies reporting Ross 308, Cobb 500, Arbor Acres, Hubbard, Lohmann and Arian in Iranian commercial use; USDA APHIS portfolio overview.
- CI for commit `c600bc573bbe6837aa045fbb508b43e633e5f1f4` was queued/running at handoff; check GitHub Actions before any merge.
- Important: selector expansion is not operational strain integration. Indian River has a native 4-profile/17-phase preview adapter. The package contains 629 `Nutrient_Data_Long.csv` rows plus 90 `AA_Ratios.csv` rows; the DB now stores 503 requirement values, 306 added supplement specs and 180 profile-specific ideal-AA ratio rows (45 per profile). Arian 1399 has 208 source rows plus 19 Table 19 alternative-premix rows; the DB stores 132 requirement values and 95 added supplement specs. These are all draft/reference-only, with row-level source-version provenance; neither strain is connected to the operational LP/solver. Cobb 700 remains source-backed in the local package but not seeded. Ross 2022 and Arbor Acres 2022 source records in Supabase are generic breeder guides, not exact AP/Plus-specific profiles; they are now blocked pending explicit product-scope resolution. Keep these blocked until source/version/hash, approval, resolver, unit/system semantics, and LP/validator tests are complete.
- Production remains NO-GO; all outputs remain candidate-only.


## Native strain reference integration — latest snapshot 2026-12-17

Working branch: `integration/v1.6.3-engine`.

Documentation:
- `backend/docs/NATIVE_STRAIN_REFERENCE_INTEGRATION_2026-12-17_FA.md`

### Implemented
- Read-only native source preview endpoint: `POST /v1/strain-catalogue/preview`.
- Frontend panel on Standards & Sources page for Arian 1399 and Indian River.
- Arian native source tables 15–19; Table 19 remains a separate single-stage premix alternative. The 1.2 multiplier for days 1–14 is reported, not applied.
- Indian River standard weight classes and separate all-plant program. All-plant has its own five-phase ideal-AA schedule (45 rows total; 9 ratios per phase); the API returns the 9 rows for the selected age/phase. Standard day-52 gap remains blocked.
- Finisher 2 energy conversion conflict remains blocked.
- No proxy conversion: Arian ME and digestible-AA systems remain unspecified.
- Supabase migrations `20261217204000_native_arian_indian_river_reference_profiles.sql`, `20261217210000_indian_river_ideal_aa_ratio_reference_rows.sql` and `20261217211000_requirements_value_source_version_guard.sql` register source docs, versions, strain profiles, 635 requirement values, 401 added supplement specs and row-level `source_version_id` provenance. The column is NOT NULL; a trigger inherits the profile source version for future rows while preserving explicit row-specific versions.

### Safety state
- Source license status remains `unknown`; source versions and profiles remain `draft`.
- All imported requirement rows are `reference_only`; added supplement specs are `draft`.
- `solver_eligible=false` and `production_eligible=false`.
- The generic operational resolver still fails closed for Arian and Indian River. The preview endpoint is not a solver path.
- The migration was validated on a clean local Supabase database; it has **not** been applied to the live Supabase project.

### Latest CI evidence
- Adineh CI push run `50155812112`: backend tests, Frontend/PWA, API image and hardened container smoke test passed.
- Vendor v1.6.3 run `50155812110`: compile/tests, source manifests, vendor SQL and API image build passed; Iranian Ingredient Bank 5 passed.
- Stage 8 local Supabase run `50155812144`: clean migrations including the 180 Indian River ideal-AA ratio rows and source-version trigger, pgTAP, independent-session race tests and backup/restore round-trip passed.

### Remaining release gates
1. Confirm source authenticity and use rights (Arian user-provided guide; Indian River normalized extracts).
2. Independent scientific review and exact page/table reconciliation.
3. Real ingredient/supplement lot COAs, lab analyses and feed-mill feasibility.
4. Farm backtesting and external validation.
5. Update the operational resolver/source manifest to consume row-level `requirement_values.source_version_id` before any source can be approved for solver use.
6. Human approval before any solver adapter or operational eligibility change.

Do not merge the draft PR as a production release or enable these profiles in the solver until the above gates are closed.


## Row-level provenance continuation

- Updated database profile fetch to embed the requirement row's source version via its explicit foreign key.
- RequirementDecision now prefers row-specific source ID, version, hash, approval and license; missing metadata for an explicit FK fails closed. Legacy fixtures without a row FK retain profile provenance.
- Added backend/tests/test_requirement_row_provenance.py. CI for head cf0230d0 is pending/in progress; do not mark it passed until verified.
- Remaining: verify PostgREST embedding against the actual schema, verify CI, propagate row identity into persisted source manifests where applicable, and independently review release gates. No live migrations or production activation performed.

### CI verification — 2026-12-18
- Head 6c69f446: Adineh CI 50157356131, Stage 8 50157356262 and vendor 50157344906 completed successfully.
- These checks do not establish live deployment or scientific approval. Native profiles remain reference-only.


## Continuation checkpoint — 2026-12-18

- Branch: `integration/v1.6.3-engine`; draft PR 4. Do not treat this branch as production.
- Commit `e6d25bcc7e8774bfcde3e3b21508bae154788529` preserves evidence class and license status in the source-manifest deduplication key.
- Commit `32b9d3a3d74354e8c80dca4d1833bd5276becd94` adds regression tests for distinct evidence/license/locator entries and exact duplicates. GitHub Actions push: Adineh CI and vendor workflow SUCCESS for this commit. The previous commit's root CI was cancelled; the later run succeeded.
- Next: trace resolved requirement decisions into actual analysis/formulation persistence, ensuring row-specific source version IDs and locators survive round-trip without accepting client-supplied provenance as authoritative. Add integration tests for mixed source versions and missing explicit FK metadata. Check actual schema and database migration tests before changing contracts.
- Next: reconcile Indian River and Arian native source tables and units, including unresolved energy conversion and day-52 gap; retain reference-only status until independent review. Implement exact source-scope mapping for other strains only where evidence supports it. Do not invent missing values or enable proxy silently.
- Next: run CI on each changed head, verify API/UI and free deployment configuration; record actual run IDs and failures here. No paid resources. Live Supabase migrations and production activation require verified environment and release gates.
- User authorizes independent routine implementation and testing; do not ask for routine decisions. Ask only for genuinely missing external evidence or actions requiring the user's credentials/approval. Update this file after each meaningful checkpoint with commit, tests, blockers and next steps.

## Numeric requirement bounds checkpoint — 2026-12-18
- Commit 2ae50b9 rejects nonfinite, negative and inverted requirement bounds during decision construction.
- Commit ae08ea2 adds six regression cases in backend/tests/test_requirement_numeric_bounds.py. CI for this head has not yet been observed; do not claim tests passed.
- Next: verify CI, trace resolved source_version_id into persisted provenance, and add round-trip tests. Production remains NO-GO; no live deployment changes made.

## Continuation — source identity 2026-12-18
- 430b716 adds optional source_version_id to SourceProvenance; 934c01b includes it in manifest deduplication; 90338b0 adds regression test. CI not yet observed for this head.
- Still required: server-side authoritative resolution and propagation into persisted records; schema support alone does not establish a trusted round trip. Test against database and API before release.
- Remaining priorities: scientific source reconciliation and approvals; operational strain adapters and independent LP validation; real lot/price data; offline and UI/API acceptance; free hosting configuration and live verification. No production activation or live migrations performed.


## Requirement bounds continuation — 2026-12-18
- Commit 27e3cfb validates target values against declared lower and upper bounds in the requirement decision constructor.
- Commit 7f512976 adds five parameterized regression cases for out-of-range and inclusive boundary targets.
- Push workflows 50164594348 (Adineh CI) and 50164594373 (vendor) were queued/pending when checked; no passing result yet observed.
- Still open: trace server-resolved decisions through persisted formulation snapshots and test round trips; reconcile native strain sources and units, independent LP validation, real-lot data and free deployment acceptance. No operational activation or live migration performed.


## اصلاح فوری دکمه‌های تحلیل و ساخت — ۲۰۲۶-۱۲-۱۸
- شاخه فعال: `integration/v1.6.3-engine`.
- Commit: `2310bbb2cb8cf73f0f6095cea4aa14a51805dbe1`.
- در `frontend/src/App.tsx` شرط disabled دکمه عملیات از readiness gateها جدا شد؛ اکنون دکمه فقط هنگام اجرای درخواست disable می‌شود.
- پیام کنار دکمه توضیح می‌دهد که با کلیک، در صورت ناقص بودن داده‌ها علت دقیق نمایش داده خواهد شد.
- کنترل‌های backend و علمی حفظ شده‌اند؛ این تغییر bypass برای پروفایل، قیمت، COA یا آنالیز تأییدشده نیست.
- CI/deploy این commit هنوز بررسی نشده است. ادامه: CI را بخوان، browser test برای هر دو mode اضافه/اجرا کن، سپس handler/API را با خطاهای واقعی end-to-end اصلاح کن. انتشار روی سرویس رایگان و بدون هزینه بماند.


## Verified scientific/operational checkpoint — 2026-12-18

- Current tested code checkpoint: `5817a7777fe0c871a8402b9dc35d76e5602d5a3a` on `integration/v1.6.3-engine`.
- CI: root run `50188229316` SUCCESS (Backend 999; Frontend 64; Playwright 2; production API image/smoke); vendor run `50188219748` SUCCESS (patched core engine 475; Iran bank 5; manifest 275); Stage 8 DB run `50188229283` SUCCESS (clean migration replay, pgTAP, independent-session race, local backup/restore).
- UI now exposes three distinct actions: exact-formula analysis, operational multi-scenario formulation, and a separate research-only preview. Blockers are visible even when no requirement decision exists.
- Cobb 800 canonical ID and strain-specific amino-acid digestibility defaults are corrected and covered by tests. Arian remains blocked from this operational path; no Ross proxy is silently applied.
- Live Supabase was inspected read-only. There are no operational lots, assays, prices, candidates, engine runs or approved ingredient-use policies. Source versions and requirement profiles remain draft; NASEM source license is unknown; current owner is not a platform source reviewer.
- No live data, role, source approval, migration or secret was changed. Do not promote draft data or infer missing inclusion limits.
- Full audit and exact remaining gates: `backend/docs/SCIENTIFIC_OPERATIONAL_FINAL_AUDIT_2026-12-18_FA.md`.
- Next: complete the policy-management frontend using the existing API/RPC under platform-reviewer controls; reconcile source licensing and strain coverage; load only real lot/COA/assay/price data; then deploy the tested frontend commit and attach Railway browser/API verifiers. Production remains NO-GO until all gates pass.


## آخرین تحویل — ۲۰۲۶-۱۲-۱۸
- پروتکل معماری مرجع: `docs/PROJECT_EXECUTION_PROTOCOL_AND_ARCHITECTURE_PROPOSAL_FA_2026-12-18.md`؛ بخش ۹ را برای آخرین اصلاحات بخوانید.
- Branch: `integration/v1.6.3-engine`
- آخرین SHA زمان تحویل: `93fcd78a464c98b522ed7aa0e2c42ea9fa7fdf07` (پس از ثبت این HANDOFF ممکن است SHA جدیدتر ایجاد شود؛ branch HEAD را تازه‌سازی کنید).
- Exact formula analysis به v1.6.3 Manual Workbench متصل شد؛ mass balance سخت‌گیرانه، بدون normalize یا optimize.
- UI و helper فرمولاسیون، v1.6.3 را پیش‌فرض می‌گیرند؛ Legacy compatibility باقی است.
- تست جدید: `backend/tests/test_v163_exact_analysis_api.py`؛ CI هنوز pending/in progress بود، PASS ادعا نشود.
- هیچ deploy یا تغییر Supabase انجام نشده؛ `production_eligible=false`.
- اقدام بعدی: CI را بررسی و خطاها را رفع کنید؛ سپس اتصال research reference data و approval pipeline و تست واقعی authenticated را تکمیل کنید.


## آخرین تحویل — ۲۰۲۶-۱۲-۱۸ — تحلیل دقیق و حل‌گر v1.6.3

**پیش از ادامه، پروتکل کامل را بخوانید:** [PROJECT_EXECUTION_PROTOCOL_AND_ARCHITECTURE_PROPOSAL_FA_2026-12-18.md](docs/PROJECT_EXECUTION_PROTOCOL_AND_ARCHITECTURE_PROPOSAL_FA_2026-12-18.md)، به‌ویژه بخش‌های ۷، ۹ و ۱۰.

- Branch: `integration/v1.6.3-engine`
- SHA کد آزموده‌شده: `e03c951088259494dbb908d2e01d032483d76f50`
- SHAهای مستندات پس از آن: پروتکل `8347314d65ab222c8d14ad526b5e1cf1da4c854a`؛ API contract `dc1e9ab29d708a1392ed9e627d64818bb389c366`.
- مسیر `/v1/rations/analyze` برای سازگاری Legacy باقی است؛ UI اکنون `/v1/rations/analyze/v1.6.3` را برای تحلیل دقیق صدا می‌زند.
- exact analysis از `analyze_manual_formula` استفاده می‌کند؛ inclusions دست‌نخورده، mass balance سخت‌گیرانه، بدون normalize و بدون optimize. پاسخ با قرارداد UI شامل nutrient rows، mass balance و هزینه/ارز سازگار است.
- مسیر پیش‌فرض فرمولاسیون به v1.6.3 preview تغییر کرده؛ Legacy فقط مسیر compatibility/compare است.
- Backend CI: **1011 passed**؛ API image build و hardened container smoke موفق.
- Frontend CI: **64 passed** در 8 فایل؛ PWA build/verify، HiGHS WASM smoke و **4 Playwright E2E passed**.
- Stage 8 local Supabase migrations/seeds و concurrency verification: موفق.
- Vendor v1.6.3 core engine، source manifests، vendor SQL و Iranian Ingredient Bank validation: موفق.
- Run IDs: CI `50317292580`، Stage8 `50317302560`، Vendor `50317292571`.
- هنوز deploy جدید Railway و authenticated JWT/tenant E2E واقعی انجام نشده است. sleep mode باید حفظ شود.
- Live Supabase: 60 source versions draft، 19 requirement profiles draft، 10 strain profile versions draft؛ یک lot unverified؛ صفر ingredient analyses و صفر ingredient-use policies. پس operational solver به‌درستی gate می‌شود.
- گام بعد: deploy SHA نهایی به هر دو Railway service (بدون تغییر sleep/limits)، verifier برای API و frontend، سپس تست JWT/tenant واقعی در صورت دسترسی. برای خروجی operational، ابتدا باید source/profileها توسط reviewer مجاز تأیید شوند و حداقل دو lot با assay و قیمت معتبر و policy مصرف تأییدشده وجود داشته باشد. Research Preview با داده user-entered/literature/lab مسیر جدا و غیرعملیاتی است.
- `production_eligible=false` حفظ شود.


## استقرار آخرین کد آزموده‌شده — ۲۰۲۶-۱۲-۱۸
- API و Frontend روی Railway مستقر شدند؛ commit هر دو: `e03c951088259494dbb908d2e01d032483d76f50`.
- API deployment: `9b7978db-a4b4-447f-b10c-e6f559b93042`؛ `/ready=200`، healthcheck موفق، Supabase REST=200.
- Frontend deployment: `ff4a0789-a0ab-441b-a748-8fbf7347ea12`؛ سرور در لاگ Railway running است.
- هر دو سرویس sleep mode دارند و حفظ شده‌اند؛ هیچ limit/plan/cost تغییر نکرد.
- URL رابط: https://adineh-frontend-production.up.railway.app
- URL API: https://adineh-api-production.up.railway.app
- این بررسی authenticated user/tenant E2E نیست. برای تست کامل تحلیل و ساخت candidate، ورود کاربر مجاز لازم است.
- آخرین SHA branch بعد از ثبت وضعیت استقرار در پروتکل: به‌روزرسانی شود؛ SHA مستقر همان `e03c951088259494dbb908d2e01d032483d76f50` است.
- وضعیت داده عملیاتی unchanged و `production_eligible=false` است.


## تحویل ممیزی کاتالوگ‌های breeder — ۲۰۲۶-۱۲-۱۸
- شاخه فعال: `integration/v1.6.3-engine`.
- HEAD پیش از این commit تحویل: `71ad0692442a2401f0ac366747b914d94e62b04e`.
- PR #4 باز، Draft و merge نشده است.
- ممیزی منابع: `docs/research/BREEDER_CATALOGUE_SOURCE_AUDIT_2026-12-18_FA.md`.
- پروتکل معماری به‌روزرسانی شد؛ بخش ۱۲ را بخوانید: `docs/PROJECT_EXECUTION_PROTOCOL_AND_ARCHITECTURE_PROPOSAL_FA_2026-12-18.md`.
- `backend/vendor/adineh_v163/package/core_engine/data/source_register.csv` با ۹ منبع مستقل تکمیل شد: Indian River numeric 2022 standard/all-plant؛ سه Aviagen Nutrition Supplement 2025؛ سه Aviagen Management Handbook 2025؛ و Cobb700 undated.
- یافته علمی کلیدی: Indian River/Ross/Arbor Acres Nutrition Supplementهای 2025 companion guidance هستند؛ numeric nutrition specificationهای موجود در بسته برای این لاین‌ها 2022 است. این دو نسخه نباید با هم ادغام یا بازبرچسب‌گذاری شوند.
- Cobb700 PDF رسمی تاریخ revision روشن ندارد. Source register اکنون undated/revision-not-confirmed است؛ اما builder و CSV عددی فعلی هنوز برچسب داخلی 2024 دارند. این mismatch یک blocker واقعی است و در گام بعد باید builder، CSV تولیدی، source ID/version و manifestهای core_engine/package/backend با هم اصلاح و regression-tested شوند. تا آن زمان Cobb700 نباید به‌عنوان نسخه 2024 معرفی شود.
- Commitهای تغییر:
  - source register: `d8035ff448a70a86bdf96616a5e27cd63a406237`
  - audit document: `023c320bb238aed478927400a1bdd220c6a38122`
  - Cobb700 mismatch note: `7ae070b7bc5ac541c68fe1c1315d3406b559ceed`
  - architecture/protocol: `71ad0692442a2401f0ac366747b914d94e62b04e`
- CI روی SHA `023c320bb238aed478927400a1bdd220c6a38122` هنگام آخرین بررسی: Vendor run `50333688425` pending و Root CI run `50333688643` in_progress؛ نتیجه نهایی باید دوباره خوانده شود. روی SHA پروتکل `71ad069...` هنوز workflow run در پاسخ push یافت نشد؛ PASS برای این SHA ادعا نشده است.
- هیچ کد اجرایی، builder، CSV numeric، manifest، migration، seed، Supabase live data/approval/role یا Railway deployment تغییر نکرد. هیچ PDF خارجی به مخزن عمومی اضافه نشد.
- هیچ منبع یا profile در Supabase approve نشده؛ همه source/profile draftها draft باقی می‌مانند. هیچ lot/COA/assay/use policy عملیاتی اضافه نشده است.
- Railway sleep/limits/plan و هزینه تغییر نکرده؛ PR #4 merge نشده؛ `production_eligible=false` حفظ شود.
- گام بعد دقیق: اصلاح metadata Cobb700 در builder و regenerate CSV/manifests؛ سپس source-to-resolver parity tests و ماتریس کامل سویه × جنس × سن × وزن × فاز؛ پس از آن اتصال واقعی resolver به LP/independent validator و اجرای golden diets. هیچ fallback بین سویه‌ها و هیچ zero-fill/interpolation پنهان مجاز نیست.


## آخرین تحویل — ممیزی و اصلاح نسخه کاتالوگ‌های گوشتی — ۲۰۲۶-۱۲-۱۸
- Branch: `integration/v1.6.3-engine`.
- HEAD پیش از این commit تحویل: `0d9d1d7f0b52896057bb6c23c9380b0cd4700d13`.
- PR #4 همچنان Draft/open و merge نشده است.
- ممیزی منابع و سال نسخه‌ها: `docs/research/BREEDER_CATALOGUE_SOURCE_AUDIT_2026-12-18_FA.md`.
- پروتکل معماری: بخش‌های ۱۲ و ۱۳ را بخوانید؛ شامل تفاوت 2025 companion guidance و numeric specs 2022 و blockerهای اتصال Indian River است.
- منابع Aviagen: سه Nutrition Supplement و سه Management Handbook سال 2025 به‌صورت جداگانه ثبت شدند. Indian River numeric standard و All-Plant-Protein هر دو 2022 باقی مانده‌اند؛ Ross و Arbor Acres numeric specs نیز 2022 هستند. هیچ عدد 2022 به‌عنوان 2025 بازبرچسب‌گذاری نشده است.
- Source register در overlay پایدار ثبت شده است: `backend/vendor/adineh_v163/overrides/package/core_engine/data/source_register.csv`. Vendor workflow آن را در package نهایی بازسازی کرده است.
- Cobb700 provenance اصلاح شد: PDF رسمی تاریخ revision روشن ندارد؛ builder، source ID/version، CSV عددی و generated، strain registry و tests اکنون `COBB_700_UNDATED / undated` هستند. ۱۸۰ ردیف فقط از نظر شناسه/نسخه provenance تغییر کردند؛ nutrient values دست‌نخورده ماندند. تست منفی، source_version=2024 را رد می‌کند.
- Vendor overlay commit: `a8545b07f3b340df78decdd4c64895ed266097fa`.
- Vendor auto-generated package commit: `663468e64bb03606113fb24665cd84ea50fb50f3`.
- Vendor workflow run `50334900993` SUCCESS:
  - Backend: 1,012 passed.
  - v1.6.3 core engine: 476 passed.
  - Iranian Ingredient Bank: 5 passed.
  - package manifest: 275 files PASS؛ core manifest PASS؛ transfer package validation PASS؛ API image build موفق.
- Root CI run `50335134068` و Stage 8 DB run `50335133771` در وضعیت `action_required` هستند؛ آن‌ها PASS نیستند و برای اجرا نیازمند approval در GitHub هستند. هیچ‌یک را دور نزنید.
- Indian River: source adapter و endpoint پیش‌نمایش بومی وجود دارد؛ اما requirement resolver عملیاتی و LP هنوز آن را مصرف نمی‌کنند. release_guard به‌درستی Table 2 Finisher 2 energy conflict، overlap وزن ۲٫۰ kg، gap نسبت AA روز ۵۲ و سایر blockers را گزارش می‌کند. مسیر بعدی باید adapter 37 nutrient rows را به requirement decisions تبدیل کند، با hard minimum/target/range/added micronutrient/soft guidance جدا و golden tests برای همه profile×phase×age boundaryها؛ ابتدا candidate-only پژوهشی، نه production.
- هیچ Supabase live migration/seed/approval/role change یا Railway deploy انجام نشد. Railway sleep و limits حفظ شدند. `production_eligible=false` حفظ شود.
- گام بعد دقیق: اول CI action_required را با approval مجاز owner اجرا کنید؛ سپس Indian River resolver/LP adapter و مستقل‌سازی validator را با failing tests و regression tests پیاده‌سازی کنید. پس از آن پوشش سویه‌های دیگر (Cobb500/700/800، Ross، Arbor Acres، Hubbard، Arian) را بر اساس exact product/source scope تکمیل کنید. PR #4 را merge نکنید تا همه release gates و تست authenticated E2E پاس شوند.


## Continuation checkpoint — 2026-12-19: strain coverage matrix
- Active branch: `integration/v1.6.3-engine`.
- Branch HEAD after vendor regeneration: `e9210da27f2ed8ac93cdcd61d70aa6bf6dc42599`.
- PR #4 remains Draft/open/unmerged.
- Added source-scoped coverage tests in the reviewed vendor overlay and generated runtime namespace:
  - `backend/vendor/adineh_v163/overrides/package/core_engine/tests/test_strain_coverage_matrix.py`
  - `backend/tests/v1_6_3/test_v163_strain_coverage_matrix.py`
- Vendor run 1383 / 50406077058 SUCCESS on tested SHA `7a21d138811c7b8020afaa50d42c02d366b5749a`: Backend 1,048 passed; v1.6.3 core 486 passed; Iranian bank 5 passed; manifests 278/202 PASS; API image build PASS.
- Root CI run 4164 / 50406083235 SUCCESS on the same tested SHA: Backend 1,038 passed; Frontend 64 passed; Playwright 4 passed; PWA and hardened API image smoke PASS.
- Stage 8 run 878 / 50406083245 SUCCESS on the same tested SHA: clean migrations/seeds, pgTAP, independent-session race tests, local backup/restore round-trip PASS.
- Full coverage interpretation and unresolved scientific gates: `docs/audit/STRAIN_SOURCE_COVERAGE_MATRIX_2026-12-19_FA.md`.
- Only six product IDs have numeric rows in the generic breeder resolver: Ross generic 2022, Arbor Acres generic 2022, Cobb500, Cobb700 undated, Hubbard Efficiency Plus 2022 and Arian 1399. Indian River remains a separate native adapter with four profiles.
- Ten other variants are deliberately protected from silent numeric aliases; see the audit. Product registration/official product-page linkage is not operational coverage.
- No live Supabase writes/migrations/approvals, Railway deploy, plan/cost change or PR merge occurred. `production_eligible=false` remains.
- Next: connect only exact-scope source mappings to Resolver/LP; preserve Indian River blockers; complete independent validator/golden diets and scientific/license/reviewer gates. Never infer missing data or silently use a proxy.


## Continuation checkpoint — 2026-12-19: hard gate for pending strain profiles
- Found and fixed a solver-gate bypass: the frontend requests research-preview values, and the requirement resolver previously appended a pending-product warning without including pending product/source mapping in `source_gates_passed`. A NASEM fallback could therefore look runnable if its own rows appeared approved.
- `backend/src/adineh/main.py` now treats `pending_profile_selected` as an independent hard gate. A READY fallback for a pending product returns `SOURCE_PROFILE_PENDING_OPERATIONAL_CONNECTION`, `source_gates_passed=false`, and `production_eligible=false`. Research values remain viewable only as explicitly labelled preview values.
- Added the missing `ARBOR_ACRES_PLUS_S` pending-profile entry. The 12-ID regression test covers Ross generic/308/308 AP, Arbor Acres generic/Plus/Plus S, Indian River, Arian Broiler, Cobb700, Ross708, Cobb800 and Hubbard EDGE.
- Test-only assertion wording was corrected after the first run; the code assertions themselves passed. Final successful commit: `51b58ceee9fb0c697b8d99de7654429ed7d76b4c`.
- Vendor run 1386 / 50406941542 SUCCESS: backend 1,060 passed; isolated v1.6.3 core 486 passed; Iranian ingredient bank 5 passed; manifest 278 files PASS / core 202 files PASS; API image build PASS.
- Root CI run 4171 / 50406947701 SUCCESS: backend 1,060 passed; frontend/PWA build and browser tests passed; API image and hardened-container smoke passed.
- Stage 8 run 883 / 50406947656 SUCCESS: clean migration/seed replay, pgTAP, independent-session race tests, and local backup/restore round-trip.
- No nutrient values, source numeric rows, database migrations, or production approvals were changed. No live Supabase writes, Railway deploy, plan/cost change, or PR merge.
- Full source matrix and this gate correction are documented in `docs/audit/STRAIN_SOURCE_COVERAGE_MATRIX_2026-12-19_FA.md`. PR #4 remains Draft/open/unmerged; `production_eligible=false`.

 
## Continuation checkpoint — 2026-12-19: solver-boundary strain allowlist and selector parity
- A second independent bypass was found below the requirements-preview endpoint: `engine_guard.resolve_request_requirements` trusted profile approval/provenance but did not independently verify the product identity-to-source mapping. If a generic/variant profile were later approved accidentally, the operational LP boundary could accept a strain whose exact mapping was still pending.
- Added a fail-closed operational allowlist at the shared solver guard. Only the current operational resolver identities `COBB500` and `HUBBARD_EFFICIENCY_PLUS` pass this product-identity gate. Every other known registry variant, the legacy `ARIAN` → Ross 308 proxy (even with explicit acknowledgement), and unknown future IDs are rejected before lot lookup or solver work.
- The allowlist is not a production approval: the two allowlisted source profiles still carry partial coverage and remain subject to profile/source approvals, complete mandatory nutrient coverage, same-tenant lot assays, active prices, ingredient-use policy, and independent validation. `production_eligible=false` remains.
- Closed product-ID coverage gaps: both UI alias `COBB700` and canonical registry ID `COBB_700` are handled; added pending records for `HUBBARD_REDBRO`, `HUBBARD_MINI`, and `COBB_MVx500`. The latter remains research-only and does not inherit Cobb500 nutrition targets.
- Added the three unavailable variants to the Persian selector with explicit non-operational labels. Cross-check confirms every non-operational UI option maps to the backend pending registry; the two operational options are the only exceptions.
- Regression coverage includes every non-operational product ID from `strain_product_registry.csv`, the legacy Arian proxy, and an unknown future strain. The product preview route separately returns HTTP 409 for every unavailable catalogue product.
- Successful validation on commit `5a8934418f8d3d61fd501c7d49e8d587b6188a9f`:
  - Vendor run 1398 / 50412638918 SUCCESS: backend 1,084 passed; isolated v1.6.3 core 486 passed; Iranian ingredient bank 5 passed; manifest 278 files PASS / core manifest 202 files PASS; API image build PASS.
  - Root CI run 4191 / 50412638979 SUCCESS: backend 1,084 passed; frontend 64 passed; Playwright 4 passed; PWA build/verify, API image and hardened-container smoke PASS.
  - Stage 8 run 895 / 50412482276 SUCCESS: clean migrations/seeds, pgTAP, independent-session race tests, and local backup/restore round-trip.
  - PR validation: Root CI run 4192 / 50412646831 SUCCESS; Stage 8 run 896 / 50412646820 SUCCESS.
- No nutrient values, breeder source rows, database migrations, live approvals, Supabase production records, Railway deployment, plan/cost settings, or PR merge were changed.
- PR #4 remains Draft/open/unmerged. Continue with scientific completion of source coverage and resolver-to-LP golden diets; do not promote the two allowlisted profiles to production until all gates pass.


## Continuation checkpoint — 2026-12-19: mandatory nutrient contract audit
- Verified docs-only CI from the previous checkpoint: Root CI run 4193 / 50413059781 SUCCESS; Vendor run 1399 / 50413059790 SUCCESS, both on commit 6cbec63867c37c1f61d0b3a17eebe476bb73b974.
- Audited the operational formulation request path and identified a contract gap: `FormulationRequest.requirements` is client supplied with only a non-empty-list constraint; the current guard resolves and validates the supplied nutrient IDs, while `validate_formulation_coverage()` checks only the decisions present. This does not independently prove completeness against a server-owned mandatory nutrient set.
- Created issue #21 and audit record `docs/audit/FORMULATION_MANDATORY_NUTRIENT_CONTRACT_AUDIT_2026-12-19_FA.md`.
- Remediation must define an exact, versioned server-side mandatory nutrient contract for each supported product × sex × age/phase × market scope, including ratio dependencies and vitamin/mineral/additive semantics. Do not infer this set from client payloads or guess missing nutrient values.
- No code, nutrient values, approvals, migrations, live Supabase state, deployment, or PR merge were changed in this checkpoint. Keep `production_eligible=false` and PR #4 Draft/unmerged until the independent contract and regression suite are implemented.


## 2026-12-19 — server-owned nutrient contract implemented
- Added `eligible_requirement_ids()` in `backend/src/adineh/requirements.py`; it derives the in-scope nutrient IDs from source rows matched by the same product/sex/age/weight/digestibility scope predicates as the resolver and excludes `reference_only` rows.
- Added a formulation-only exact-set gate in `backend/src/adineh/engine_guard.py`: missing or unsupported nutrient IDs are rejected with HTTP 422 / `BLOCKED_INCOMPLETE_REQUIREMENT_SET`. Analysis-only selected-nutrient workflows are not changed.
- Added resolver tests for phase filtering, reference-only exclusion and Hubbard market-weight boundary (2200 g vs 2201 g).
- Important: this is a completeness contract over the available source rows, not a declaration that the source profile is scientifically complete. All four current operational breeder profiles (two Cobb500 market classes and two Hubbard EP weight bands) remain `coverage_status=partial`; the existing complete-coverage gate remains mandatory and blocks candidate generation.
- Profile inventory snapshot: Cobb500 medium/large 85 rows / 16 constraint nutrient IDs / 5 phases; Cobb500 small 68 / 16 / 4; Hubbard EP 1.8–2.2 kg 60 / 11 / 3; Hubbard EP 2.2–3.0 kg 80 / 11 / 4. These counts describe current records only and do not establish completeness.
- No new numeric nutrient values, scientific approvals, DB migrations, Supabase live changes, deployments, or PR merge were made.
- Full audit: `docs/audit/SERVER_OWNED_NUTRIENT_CONTRACT_IMPLEMENTATION_2026-12-19_FA.md`.


- Additional source-system guard: Cobb500 requires `digestible` for breeder/auto policy, but explicit `SID` for `NASEM_minimum`; Hubbard EP requires an explicit `digestible` or `total` choice. No conversion or silent mixture is permitted. Existing UI auto preference sends `digestible` for Cobb500/Hubbard EP.
- Added regression tests for invalid system selections and independent Hubbard total/digestible source columns. Detailed rationale is in `docs/audit/SERVER_OWNED_NUTRIENT_CONTRACT_IMPLEMENTATION_2026-12-19_FA.md`.


- New source audit: official Cobb500 2022 guide contains added vitamin/trace-mineral levels per tonne, but these 20 entries are absent from the current Cobb `supplements` seed; Hubbard's official guide says latest vitamin/mineral recommendations are available on request. Issue #24 and `docs/audit/COBB500_HUBBARD_ADDED_MICRONUTRIENT_SOURCE_AUDIT_2026-12-19_FA.md` record the exact source table, unit conversions, legal/COA caveats, range and cereal-scope requirements, and the immutable seed-versioning limitation.
- No Cobb supplement values were inserted into the live or seed data yet. Vitamin A starter range and the current single-value supplement schema require a range-aware change; no midpoint is permitted. Hubbard micronutrient values must be obtained from Hubbard, not copied from Cobb or NASEM.

- Runtime integration gap for added supplements confirmed: `fetch_requirement_profiles()` loads only `requirement_values`; it does not fetch `added_supplement_specs`, and `engine_guard.py` has no supplement resolver/validator. Seeding Cobb supplement rows alone would not change solver candidates. End-to-end API, product/COA match, pricing, unit handling and independent validation are required before any operational use. See issue #24 and the added micronutrient audit.
