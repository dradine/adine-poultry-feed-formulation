# v1.1 Engine Integration Gap Analysis

Date: 2026-12-05  
Status: analysis only; engine code has not been merged into the active backend.

## Architecture contract from the v0.5.5 source workbook

The source workbook defines independently versioned engines connected through immutable, versioned data contracts. The intended services are:

1. Reference and Provenance Registry
2. Flock Context Service
3. Growth Potential Engine
4. Realized Growth Response Engine
5. Compensatory Growth Engine
6. Requirement Engine
7. Ingredient Matrix Engine
8. Ration Analysis Engine
9. Formulation Optimizer
10. Independent Validator
11. Economic Scenario Engine
12. Decision Orchestrator / Policy Engine

The two top-level user workflows remain distinct:
- Ration analysis: accept a supplied formula, calculate nutrient supply, compare with a selected applicable requirement profile, and report deviations.
- Automatic formulation: build a candidate formula from flock context, requirements, ingredient lots, constraints, and prices; then run an independent validator.

The orchestrator may sequence bounded scenarios, but calculation engines must not call each other recursively or share mutable calculation state. The independent validator must not rely only on the optimizer's internal calculations.

## Database-to-engine contract mismatches

### Nutrient identifiers

The v1.1 `IngredientMatrix` uses names such as:

`AMEn`, `ME`, `CP`, `EE`, `CF`, `NDF`, `Ca`, `P_total`, `P_available`, `Na`, `Cl`, `K`, `Mg`, `Lys_total`, `Met_total`, `MetCys_total`, `Thr_total`, `Trp_total`, `Arg_total`, `Ile_total`, `Leu_total`, `Val_total`, `His_total`, `Phe_total`, `Gly_total`, `Ser_total`, `Tyr_total`, `Ala_total`, `Asp_total`, `Glu_total`, `Pro_total`.

The database uses canonical IDs including:

| Engine key | Database nutrient ID | Adapter rule |
|---|---|---|
| CP | CRUDE_PROTEIN | Map only when unit and basis match |
| EE | ETHER_EXTRACT | Map only when unit and basis match |
| CF | CRUDE_FIBRE | Map only when unit and basis match |
| Ca | CALCIUM_TOTAL | Map only when unit and basis match |
| P_total | PHOSPHORUS_TOTAL | Keep distinct from available/digestible P |
| P_available | AVAILABLE_P_BROILER | Map only if the source's available-P method matches the database definition |
| Na | SODIUM | Map only when unit and basis match |
| Cl | CHLORIDE | Map only when unit and basis match |
| K | POTASSIUM | Map only when unit and basis match |
| Mg | MAGNESIUM | Map only when unit and basis match |
| Lys_total | AA_LYS_TOTAL | Total lysine only; never relabel as SID lysine |
| Met_total | AA_MET_TOTAL | Total methionine only |
| MetCys_total | AA_MET_CYS_TOTAL | Total methionine+cystine only |
| Thr_total | AA_THR_TOTAL | Total threonine only |
| Trp_total | AA_TRP_TOTAL | Total tryptophan only |
| Arg_total | AA_ARG_TOTAL | Total arginine only |
| Ile_total | AA_ILE_TOTAL | Total isoleucine only |
| Leu_total | AA_LEU_TOTAL | Total leucine only |
| Val_total | AA_VAL_TOTAL | Total valine only |
| His_total | AA_HIS_TOTAL | Total histidine only |
| Phe_total | AA_PHE_TOTAL | Total phenylalanine only |
| AMEn | AMEn | Map only after unit, basis, assay method, and nitrogen-correction scope match |
| AME | no current engine key | Add an explicit AME contract; never map AME to AMEn or ME |
| NDF | no current canonical DB nutrient in the reviewed mapping | Add a distinct NDF definition and data only when source-supported |
| ME | ambiguous without energy-system definition | Block until the exact ME system is specified |
| Gly/Ser/Tyr/Ala/Asp/Glu/Pro total | check canonical DB IDs before mapping | Do not silently drop or alias missing amino acids |

Starch, sugar, ash, trace minerals, and quality markers are present in the database but are not all represented in the v1.1 ingredient-matrix nutrient union. Decide explicitly whether each is a matrix input, quality constraint, or display-only attribute.

Total amino-acid concentration and digestibility coefficients are separate data. The adapter may derive SID content only when the total-AA value and SID coefficient match ingredient identity, processing, bird population, and compatible basis. Never multiply a total-AA value by an unspecified generic digestibility coefficient.

## Basis and evidence gates

- v1.1 currently accepts only `as_fed` and `dry_matter`.
- The database also stores `as_reported`. These values must be rejected by the optimizer until an explicit, tested basis normalization is supplied.
- Evonik 2025 values are reported as “as-fed standardized to 88% DM”; they are stored as `as_reported`, not converted.
- NASEM C-3 energy values with unspecified basis are `as_reported`.
- NASEM Table 6-1 mineral-source values are stored as `as_fed`, but remain draft and the Zn header reconstruction still requires original-page verification.

The engine's evidence classes include `APPROVED_SAME_LOT_ASSAY`, `OFFICIAL_SPECIFICATION`, `LITERATURE_PRIOR`, and `RESEARCH_ONLY`. The database instead stores `evidence_type`, `profile_status`, source-version approval, and source-document license status. The adapter must map all of these fields explicitly.

Required policy:
- Operational formulation: fail closed; require approved same-lot assay evidence, correct ingredient lot identity, compatible basis, approved source version, and appropriate license state.
- Scenario/research formulation: may expose literature priors only when their source rights and applicability permit it; show uncertainty and warnings; never label a prior as a measured lot value.
- Unknown-license, research-only, draft, ambiguous-variant, missing, or `as_reported` records must not become operational solver inputs.

## Ingredient identity mapping

- Engine key `DDGS` maps to database canonical ID `CORN_DDGS`; keep the alias explicit.
- Engine and database identifiers must be reconciled for every ingredient, including soybean meal protein classes, corn gluten feed versus corn gluten meal, animal meals, and oil sources.
- Do not collapse SBM 44%, 46%, 48%, or protein-unspecified soybean meal into one ingredient identity.
- Do not collapse corn gluten feed and corn gluten meal.
- The NASEM Table 20-2 AAFCO identifier index should be used for a controlled crosswalk, not as nutrient composition.

## Provenance adapter

Database source chain:
- `source_documents`: source identity, publisher, year, canonical URL, license status.
- `source_versions`: version label, SHA-256, locator, approval status, hash scope.
- `ingredient_reference_profiles`: ingredient variant, species/production/region scope, basis, evidence type, profile status.
- `ingredient_reference_values` and `ingredient_aa_digestibility`: analyte values, unit, basis, sample count, method, source locator.
- `ingredient_quality_marker_reference_values`: method-specific quality observations, source/version, basis, uncertainty, and solver gate.

The adapter should emit an immutable engine snapshot containing source ID, version, locator, license, approval, evidence class, ingredient variant, lot ID (if applicable), basis, units, and uncertainty. It must not infer missing metadata.

## Requirement-engine source scope

The workbook's NASEM broiler tables are not universal strain requirements:
- Table 14-1: Cobb 500 early-developing broilers, male/female, 1–56 days; preserve its feed-intake and ME assumptions.
- Table 14-2: amino-acid ratios are relative to digestible lysine.
- Table 14-3: male Ross/Cobb regression domain 108–4,306 g; do not extrapolate outside the domain or generalize to females/other strains.
- Table 14-4/14-7 title/body discrepancy must be preserved; use observed body content and retain printed titles until publisher confirmation.
- Table 14-5 contains 125 numeric cells with font/evidence classes; preserve empirical, guidance, and NRC 1994 classes.
- Table 14-6 and 14-7 are evidence/response records, not universal target matrices; unresolved sequences remain blocked.
- Table 14-1 has a documented ME unit discrepancy and day-47 residual issue; do not silently repair.
- Table 6-6 chronic maximum-tolerable levels are not Iranian legal limits.
- Ross 2022 performance objectives inspected in the audit end at day 56. A 2025 resource is listed by Aviagen, but the exact 2025 numeric PDF was not inspected; do not label 2022 values as 2025.
- Ross fallback is an explicit proxy only, with source/version/sex/phase/market-weight context and specialist approval.
- A 70–75 day grow-out requires a separately validated growth model and local farm data; do not extrapolate Ross objectives beyond day 56.

## Engine archive defects and validation

- `requirements-lock.txt` omits a SHA-256 hash for `scipy==1.17.0`; strict hash installation fails. Repair the lock rather than bypassing `--require-hashes`.
- `evonik_2025_global_ingredient_priors.csv` has an unquoted comma in the notes field; 50 rows parse to 17 fields against a 16-field header.
- The bundle validator did not detect the malformed CSV. Extend it to parse every CSV, enforce exact row width, required headers, types, and allowed enumerations.
- The NASEM Table 6-1 audit workbook has a missing Zn header; the active branch now has a corrected extract, but the original page image is still required for final verification.
- The archive's test report claims 276 tests passed and 92% coverage. This is self-reported until the locked environment is repaired and the suite is independently rerun.
- Current CI verifies ZIP integrity, bundle structure, and byte-compilation; it does not yet reproduce the full v1.1 runtime test suite.

## Implementation order

1. Finish the active ingredient bank and local-lot assay schema.
2. Freeze nutrient ontology, units, basis conversion, and source/evidence mappings.
3. Build the reference/provenance adapter and immutable ingredient matrix snapshot.
4. Implement requirement profiles with strain/sex/age/BW scope and source-specific gates.
5. Implement growth potential, realized response, and compensatory recovery as separate models.
6. Implement ration analysis and automatic formulation as separate workflows.
7. Add independent validator with a separate calculation path.
8. Add economics and a bounded decision orchestrator.
9. Build hand-calculated golden tests, source-conflict tests, unit/basis tests, infeasibility tests, and farm hold-out backtests.
10. Require external professional review and local farm validation before production use.

No production release is authorized by this gap analysis.


## Branch asset and CI reconciliation — 2026-12-05

The exact `Adineh_Internal_Research_Engine_v1_1_Final.zip` binary, the NASEM 2026 working PDF and the R&D continuity archive are now present on `feature/v0.10-foundation`, copied by Git blob identity from the repository's `main` branch. The archive is still a research input, not an integrated or production engine.

CI now validates the v1.1 ZIP from the exact PR revision. It still runs `validate_bundle.py` and byte-compilation only; full locked installation and pytest are intentionally blocked until the missing SciPy 1.17.0 SHA-256 is repaired. The malformed Evonik CSV and complete row-schema validation remain open.

The live database also confirms that all 52 source versions are draft and the ingredient-use-policy/review tables are empty. Therefore, the adapter must remain fail-closed. No numeric source values or ingredient-use policies are to be promoted automatically during integration.


## Integration checkpoint — 2026-12-05

The v1.1 package is no longer merely a ZIP-level static review. It is now independently revalidated and bundled into the backend runtime, but it is **not yet the active optimizer**.

### Verified repairs and package
- Corrected 24 malformed Evonik CSV notes cells in the patched copy; numeric observations were not changed.
- Generated a SHA-256 dependency lock and ran the package suite under a pinned runtime: 279 passed.
- Patched bundle: `backend/vendor/Adineh_Internal_Research_Engine_v1_1_Patched.zip`; SHA-256 `42854c2c3822561d3545df0c3de4d986a6853edefee8220a3d1101b26a24c1f7`. The original user-provided ZIP remains unchanged.
- Backend Docker build verifies the pinned archive hash, validates the bundle manifest, loads the namespaced package, and self-checks NASEM Table 14-1.

### Controlled API preview
- Authenticated preview routes: `/v1/research/nasem2026/table14-1`, `table14-2`, `table14-3`, and `table14-5`.
- Restricted to workspace owners/nutritionists. Table 14-3 preserves its male Ross/Cobb evidence scope; Table 14-5 returns empirical-minimum cells only and excludes guidance by default.
- Every response is marked `preview_only=true`, `operational_use_allowed=false`, `approval_status=draft`, and `license_status=unknown`.
- The Persian profiles page currently exposes Table 14-1 preview only. Preview values do not enter the requirement resolver or optimizer.

### Remaining integration work
1. Freeze a versioned database-to-v1.1 adapter for ingredient IDs, nutrient IDs, unit/basis, AME/AMEn, total vs SID amino acids, evidence, source/version/license, uncertainty and lot identity.
2. Keep `as_reported`, unknown-license, draft, research-only and ambiguous-variant data blocked from operational solver inputs.
3. Add golden tests that compare v1.1 and backend contracts with explicit source scopes and units.
4. Only after ingredient profiles and requirement profiles are approved may the v1.1 engine be connected to the optimizer.

Live Supabase still has 133 ingredient reference profiles (91 partial, 40 missing, 2 ambiguous, 0 complete), 52 draft source versions, 13 draft requirement profiles, and no live lots/prices/analyses/candidates/engine runs. No production formulation is authorized.


## 2026-12-05 implementation update — strict lot-matrix preview

The first database-to-v1.1 adapter and a read-only runtime integration are implemented.

- Crosswalk is based on actual live nutrient_definition IDs, not guessed aliases.
- Only exact system matches are mapped: SID, generic digestible, total, available-P method, ME, and AMEn remain distinct.
- Only supported as-fed units are normalized. No dry-matter inference or unvalidated unit conversions.
- Same lot, approved COA, active approved assays, reviewer/time, sample date, laboratory and current positive price are required.
- Analysis row IDs, source-version IDs and SHA-256 row hashes are retained in a sidecar manifest.
- The actual v1.1 LotMatrixBuilder is executed in preview-only mode; the UI and endpoint expose its result.
- API: GET /v1/research/v1-1/lot-matrix-preview. Tenant-scoped; owner/nutritionist only.
- No optimizer call, requirement resolution, ingredient-use policy evaluation, formula persistence or production eligibility.

Remaining: the active v0.10.2 solver still uses its own ingredient/requirement contract. A profile-specific v1.1 requirement and optimizer adapter must be built and golden-tested separately. The live database currently contains zero lots/prices/analyses, 0 complete ingredient profiles, and all 13 requirement profiles remain draft. Do not infer production readiness from a successful synthetic matrix test.


## Optimizer parity decision — 2026-12-06

The v1.1 package's own solve_least_cost interface currently supports nutrient-to-nutrient RatioConstraint with matching unit/basis/system metadata. It does not implement the backend's energy-normalized requirement contract (for example g/1000kcal_ME). The active backend v0.10.2 solver supports this correctly through NutrientRequirement.ratio_energy_nutrient_id, ratio_numerator_unit and ratio_denominator_unit, and test_ratio_requirements.py verifies the weighted nutrient/weighted energy calculation plus agreement with the independent validator.

**Architecture decision:** do not replace the active optimizer with the v1.1 solver until energy-ratio parity and golden tests are implemented in v1.1. Continue using the v1.1 LotMatrixBuilder as the strict lot-assay matrix validator/preview and the backend optimizer as the candidate least-cost solver. Do not silently convert g/1000kcal requirements into fixed g/kg bounds.


## Runtime integration findings — 2026-12-06 (supersedes the conceptual crosswalk above where they conflict)

The earlier table describes conceptual `IngredientMatrix` field names from the workbook. It must not be used as the literal `LotAssay.analyte_id` contract. The exact bundled `LotMatrixBuilder` was exercised by backend golden tests, and its behavior takes precedence over static field names.

### Confirmed runtime identifiers
- Calcium total: database `CALCIUM_TOTAL` → runtime analyte `TOTAL_CA` → final matrix field `Ca`.
- Available phosphorus: `AVAILABLE_P_BROILER` → `AVAILABLE_P` → `P_available`.
- Sodium: `SODIUM` → `NA` → `Na`.
- Chloride: `CHLORIDE` → `CL` → `Cl`.
- Crude protein: `CRUDE_PROTEIN` → `CP`.
- Energy: `ME`/ `AMEn` only with the matching energy-system metadata.
- Potassium and linoleic acid were verified to survive into the final builder output using runtime IDs `K` and `LINOLEIC_ACID`.
- Legacy digestible amino-acid IDs are passed only with compatible SID/digestible metadata and remain distinct from total composition.

### Inputs the current builder silently drops
Golden integration tests showed that the current builder can return an approved matrix while omitting the following inputs from `nutrients_per_kg`: `ETHER_EXTRACT` (EE), `CRUDE_FIBRE` (CF), `NDF`, `PHOSPHORUS_TOTAL` (P_total), `MAGNESIUM` (Mg), and all canonical total-amino-acid IDs such as `AA_LYS_TOTAL`.

Therefore:
- These values may still be stored as measured lot data in the database.
- They are **not** to be passed as supported v1.1 formulation inputs until a new runtime version demonstrably retains them in the final matrix.
- The adapter now reports them as excluded instead of silently forwarding values that the engine drops.
- Total amino acids must never be renamed or treated as SID. The UI explicitly warns that total-AA records are stored but excluded from the current v1.1 preview.
- The database now has a distinct canonical `NDF` nutrient, but database existence does not imply engine support.

### Current code/CI checkpoint
- Code revision: `c338e45df376115b1b1283dfc0b157aaafa064d7`.
- CI: [run 47592401165](https://github.com/dradine/adine-poultry-feed-formulation/actions/runs/47592401165), all jobs green.
- 356 backend tests, 58 frontend tests, 2 Playwright tests; archive integrity, OpenAPI, Compose, PWA, HiGHS WASM, Docker image and hardened container smoke all passed. Dependency audit found no known vulnerabilities.
- Cloud pull endpoint `GET /v1/sync/snapshot` now returns tenant-scoped lots, prices, all assay records (including superseded), ration drafts and catalog data. It is private/no-store and uses stable primary-key pagination with a 10,000-row-per-table safety cap.
- IndexedDB merge is atomic with outbox reads; pending/conflicted/failed local operations, newer local versions, and lots with pending assay uploads are preserved. Multiple active prices or unknown currency are not silently selected.
- Private COA download is wired to the `ingredient-coa` bucket with client-side tenant/lot path validation and independent Storage RLS membership checks; the original filename is restored from the content-addressed path. Unit tests cover success, storage failure, empty reference and cross-tenant path rejection.

### Non-negotiable scientific and release boundaries
- NASEM 2026 numeric values already extracted and scientifically validated by the user remain unchanged; do not re-extract or revalidate them. Continue only technical compatibility checks.
- User-entered lot-specific analysis, COA and prices must not be blocked by source-license metadata. Keep manual lot data separate from reference data.
- The v1.1 LotMatrixBuilder remains preview-only; it is not the active optimizer. Do not replace active v0.10.2 until energy-ratio parity and golden tests pass.
- PR #2 remains Draft. Production remains NO-GO pending independent formulation alternatives, live application of migration `20261206130000_serialize_assay_cohort_review.sql`, real two-tenant/two-device tests, COA retrieval on a second device, real lot data and farm validation.

