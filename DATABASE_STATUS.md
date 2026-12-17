# Database Status — Adineh Poultry Feed Formulation

Last verified: 2026-12-05

## Live project

- Supabase project ID: `rizjpwmyvxvtbyzcnnvr`
- GitHub repository: `dradine/adine-poultry-feed-formulation`
- Working branch: `feature/v0.10-foundation`
- Applied schema migrations: 72
- PR #2: draft, open, not merged
- Latest full CI pass at handoff: run #1179, archive-integrity + backend + frontend all successful

## Live row counts

| Table | Rows |
|---|---:|
| ingredient_catalog | 48 |
| ingredient_reference_profiles | 129 |
| ingredient_reference_values | 483 |
| ingredient_aa_digestibility | 704 |
| ingredient_quality_marker_reference_values | 7 |
| source_documents | 41 |
| source_versions | 47 |

### Profile status

| Status | Profiles |
|---|---:|
| partial | 87 |
| missing | 40 |
| ambiguous_variant | 2 |
| complete | 0 |

The 40 `missing` rows are missing/default baseline profile records; they do not mean 40 catalogue ingredients have no evidence at all. There are 27 active ingredients: 20 have at least one partial source-backed profile, while seven active ingredients still have no source-backed composition profile beyond the missing placeholder:
- BROILER_VIT_MIN_PREMIX
- DL_METHIONINE
- L_LYSINE_HCL
- L_THR
- L_TRP
- L_VAL
- VEGETABLE_OIL

These require product identity, label/specification, or supplier COA. Do not populate them with generic assumed purity or premix composition.

## Data provenance and imports

### NASEM 2026

Primary reference: *Nutrient Requirements of Poultry: Tenth Revised Edition* (2026), DOI https://doi.org/10.17226/25395.

- Table 3-1: 482 AID/SID observations imported (234 AID, 248 SID), including sample counts and available SDs. These are literature aggregates, not lot assays.
- Appendix C Table C-3: 24 normal-font energy values imported (9 AME, 15 AMEn). Four bold-italic guidance values were excluded. AME and AMEn remain distinct. Values with unspecified basis are `as_reported`.
- Table 6-1: 6 partial as-fed profiles and 47 values for DCP, MCP, limestone, meat-and-bone meal, sodium bicarbonate, and salt. The workbook omitted a separate Zn header; the final numeric column was reconstructed as Zn mg/kg. Direct verification against the original page image is still pending. Entries 20 and 21 remain blocked due name/formula conflicts.
- Table 20-2: 94 ingredient identities and AAFCO identifiers; not a nutrient matrix. NASEM directs nutrient-composition users to NANP. NANP commercial terms are not cleared.
- NASEM source document license status remains unknown; all imported NASEM versions are draft. The supplied 701-page working PDF is reported as a third-party watermarked copy, not a verified publisher file.

### Evonik 2025

- 60 total-composition reference values across maize grain, soybean meal 46% CP, DDGS, and corn germ meal; four partial profiles.
- Source basis is “as-fed standardized to 88% DM”. Stored as `as_reported`; not silently treated as as-fed or dry matter.
- Seven quality-marker observations stored in `ingredient_quality_marker_reference_values`, separate from nutrient composition.
- License status unknown; source version draft; values are reference-only and not solver-eligible.
- Original global-prior CSV has an unquoted comma in the notes field (50 rows parse to 17 fields against a 16-field header). The import rejoined the trailing note tokens; numeric observations were unchanged. The archive CSV and bundle validator still need correction.

### Feedipedia and generic digestibility coefficients

- Feedipedia maize and soybean sources are registered as `research_only`; no numeric values were imported because the source register limits use to non-commercial research pending permission.
- Evonik generic poultry digestibility coefficients were not assigned to ingredients and were not relabelled AID or SID because ingredient identity and digestibility system are unspecified.

## Nutrient ontology additions

The database now includes separate nutrient definitions for AME and AMEn, and the additional nutrient IDs used by the mineral and Evonik extracts, including SUGAR, FLUORIDE, SULFUR, IRON, COPPER, MANGANESE, and ZINC. Total amino acids remain separate from AID/SID digestibility coefficients. Available P, total P, and digestible P must not be conflated.

## Access and row-level security

- `ingredient_reference_profiles`, `ingredient_reference_values`, `ingredient_aa_digestibility`, and `ingredient_quality_marker_reference_values` are protected for service-role access. The numeric quality-reference table has no anon/authenticated table grants.
- `source_documents` and `source_versions` retain source metadata, approval state, hash, and license status.
- The backend reference-library API returns source/version/license metadata. The frontend displays source-gated quality reference observations; they are not actual lot test results and are explicitly marked as non-solver reference values.
- Do not expose draft, unknown-license, or research-only data as approved commercial formulation inputs.

## Supabase advisors

Latest check:
- Security: no warnings reported.
- Health: no warnings reported.
- Performance: 46 `unused_index` INFO notices. Do not remove indexes without workload and query-plan evidence.

## Open data gates

1. Obtain product-specific labels/COAs for the seven active ingredients with no source-backed composition profile.
2. Complete proximate, energy, minerals, total AA, SID AA, anti-nutritional, mycotoxin, and oil-quality coverage for active ingredients with partial profiles. Keep local lot assays separate from literature means.
3. Verify the reconstructed Zn column against the original NASEM Table 6-1 page; keep disputed sodium-phosphate entries 20 and 21 blocked.
4. Resolve NASEM, NANP, and Evonik source-use permissions before commercial exposure. Feedipedia values remain unimported.
5. Add local Iranian supplier/lot data and accredited laboratory results. NASEM Table 20-2 is an identity index, not a substitute for local composition analysis.
6. Do not promote any profile to complete without explicit ingredient form, processing, geography, basis, units, method, sample count/uncertainty, source locator, and approval.
7. Do not feed `as_reported` values into the optimizer until a documented basis conversion is implemented and independently tested.

## Engine integration status

The v1.1 engine archive is not yet integrated. Its nutrient IDs, basis enum, ingredient aliases, source/evidence model, and AME/AMEn contract differ from the database. The adapter must map these explicitly and block unknown-license/research-only/`as_reported` records. Operational mode must remain fail-closed and require approved same-lot assay evidence.

The archive lockfile omits a SHA-256 hash for `scipy==1.17.0`; full runtime pytest has not been independently reproduced. The archive's own report states 276 tests passed, but CI currently validates ZIP integrity, bundle structure, and byte-compilation rather than rerunning that full suite.

## Release state

Research/reference stage only. No production formulation release is authorized. Required before release: source licensing, local lot assays, current Iranian regulatory rules, independent engine tests, golden calculations, farm hold-out backtesting, feed-manufacturing feasibility review, external validation, and qualified human sign-off.


## Independent live reconciliation — 2026-12-05 (supersedes earlier counts)

Directly re-queried the connected project `rizjpwmyvxvtbyzcnnvr` after the latest reference-data migrations.

| Object | Live count |
|---|---:|
| Applied migration records | 74 |
| Public base tables | 36 |
| Public tables with RLS enabled | 36/36 |
| Public RLS policies | 42 |
| Ingredient catalogue | 48 |
| Ingredient reference profiles | 133 |
| Ingredient reference values | 483 |
| Ingredient AA digestibility observations | 704 |
| Digestibility summaries | 7 |
| Ingredient inclusion guidance rows | 39 |
| Quality-marker definitions | 57 |
| Quality-marker reference observations | 7 |
| Source documents | 46 |
| Source versions | 52 |

Profile status: 91 partial, 40 missing placeholders, 2 ambiguous variants, 0 complete.

Source-version status: all 52 versions are still `draft`. Their source-document license metadata currently groups as 45 `unknown`, 2 `research_only`, and 5 `public_domain` versions. A public-domain classification does not itself approve the version or its scientific applicability.

The ingredient-use-policy registry and review log each contain zero rows. The live tenant, membership, ingredient-lot, lot-analysis, lot-price, engine-run and formula-candidate tables also each contain zero rows. Thus the backend correctly has no approved inclusion-policy evidence or real tenant/lot data to support an operational formulation.

### Migration-history reconciliation warning

The current Git branch contains 74 SQL migration files and Supabase reports 74 applied migration records. However, only 50 version identifiers match exactly; 24 local filenames use different timestamps from the corresponding remote version records. Migration names align, but timestamp/version alignment does not. Do **not** describe the histories as 74/74 exact matches, run `supabase db push`, or apply any migration until each version/name/content pair has been reconciled. This audit deliberately made no database schema or data changes.

### Security and advisor snapshot

- Security Advisor: no findings.
- Health Advisor: no findings.
- Performance Advisor: 50 `unused_index` INFO notices. Preserve indexes until query plans and production-like workload justify removal.
- All 36 public base tables have RLS enabled. None currently has FORCE ROW LEVEL SECURITY; this is recorded for review, not treated as an automatic defect because privileged backend/service access and table ownership must be assessed separately.


## Live verification update — 2026-12-05 20:20 UTC

This update supersedes earlier migration/profile/advisor counts above where they differ.

- Supabase project: `rizjpwmyvxvtbyzcnnvr` (dedicated feed-formulation project, ACTIVE_HEALTHY).
- Migration history: 74 live records. The feature branch now contains 74 migration files with exact version **and name** matches (74/74). Three NASEM Table 14-3 migrations exist as two separately applied historical version sets; their SQL blob contents are identical and both version sets are preserved. No new migration was applied during this reconciliation.
- Public base tables: 36; RLS enabled: 36/36.
- Ingredient catalogue: 48; reference profiles: 133 (91 partial, 40 missing, 2 ambiguous_variant, 0 complete).
- Source documents: 46; source versions: 52 (52 draft).
- Requirement profiles: 13 (13 draft).
- Ingredient lots: 0; ingredient analyses: 0; ingredient-use policies: 0; policy reviews: 0; tenant memberships: 0; engine runs: 0; formula candidates: 0.
- Security Advisor: no findings. Health Advisor: no findings. Performance Advisor: 50 unused-index INFO notices; retain pending representative workload and query-plan evidence.
- CI workflow had duplicate job mapping keys and was rebuilt. A YAML regression test was added to reject duplicate keys and assert the three required jobs. Full CI is running on the current implementation branch; do not treat an in-progress run as a pass.

Operational conclusion: schema access controls are present, but there is no real tenant/lot/assay/price data and no approved scientific source profile. The solver must remain candidate/research-only and fail closed for production formulation.


## Latest live verification — 2026-12-05 (after migration 20261205203110)

- Local migration files: 75. Remote applied migration versions: 75. Exact version-set comparison: **75/75 match**, with no local-only or remote-only versions. Latest version: `20261205203110_positive_lot_prices_only`.
- Public tables: 36; RLS enabled on all 36.
- `ingredient_lot_prices.price_per_kg_as_fed` has a validated CHECK constraint `price_per_kg_as_fed > 0`. The database rejects zero and negative prices.
- Security Advisor: no lints. Health Advisor: no lints. Performance Advisor: 50 `unused_index` INFO notices only; do not remove indexes without workload evidence.

### Current row counts

| Object | Rows |
|---|---:|
| ingredient_catalog | 48 |
| ingredient_reference_profiles | 133 |
| ingredient_reference_values | 483 |
| ingredient_aa_digestibility | 704 |
| source_documents | 46 |
| source_versions | 52 |
| requirement_profiles | 13 |
| requirement_values | 1,362 |

Ingredient profile statuses: 91 partial, 40 missing, 2 ambiguous variants, 0 complete. There are 27 active catalogue ingredients.

All 52 source versions and all 13 requirement profiles remain `draft`. There are currently zero live ingredient lots, lot prices, ingredient analyses, formula candidates, engine runs, ingredient-use policies, and ingredient-use-policy reviews. The database schema is synchronized, but the live data needed for an actual formulation is not yet present.


## 2026-12-06 source-rights metadata update

- source_documents: 47 (previously 46); one registered NANP Feed Composition Database record has license_status=non_commercial.
- source_versions: 52; approved source_versions: 0. No NANP source version or nutrient values were imported.
- Three NASEM 2026 source records remain license_status=unknown. Their source versions remain draft.
- The NANP record is metadata-only: source_id NANP_FEED_COMPOSITION_DATABASE, source_document_id 276f5300-1668-42e1-9c68-59af2988acc7, canonical URL https://animalnutrition.org/about-feed-comp-database/.
- No schema migration was needed; existing source_documents license constraint already permits non_commercial. No other live database data was changed.


## 2026-12-06 operational assay-cohort gate

No schema or migration changes were made. The active optimizer now shares the v1.1 assay-cohort validator: only verified lots with approved/accepted COA and active approved analyses with reviewer/time, method, sample date and lab can be used. All analyses for a lot must belong to one sample date and one lab; superseded_at is explicitly selected and checked. This prevents cross-date/cross-lab nutrient mixing before solver input construction.

Source registry remains: 47 source_documents (1 non_commercial NANP metadata record), 52 source_versions (all draft, 0 approved), 13 requirement_profiles (all draft). No operational lots, prices or laboratory analyses exist. Migration set remains unchanged at 75/75 and RLS remains 36/36.


## Live reconciliation after free-tier hardening — 2026-12-10

- Supabase project 'rizjpwmyvxvtbyzcnnvr': ACTIVE_HEALTHY, organization Free; no paid branch/project was created.
- Applied migration history: 79. The four v1.6.3 hardening migrations are applied and their version/name records are reconciled to the canonical migration filenames in Git:
  - 20261206110000_atomic_lot_price_recording
  - 20261206120000_assay_cohort_supersession
  - 20261206130000_serialize_assay_cohort_review
  - 20261206140000_reject_nonfinite_numeric_inputs
- Four database numeric constraints are present and validated: finite assay value, finite assay uncertainty, energy/digestibility consistency, and finite lot price.
- RPC functions adineh_record_lot_price and adineh_review_ingredient_analysis exist. Client roles anon and authenticated do not have EXECUTE; service_role has EXECUTE. Price RPC smoke test rejects zero and Infinity without writing data.
- Public tables: 36; RLS enabled: 36/36; RLS disabled: 0.
- Security Advisor: 0 findings. Health Advisor: 0 findings. Performance Advisor: 50 unused_index INFO notices; no indexes were removed because the database has no representative operational workload.
- Live operational counts: tenant_memberships 0, ingredient_lots 0, ingredient_analyses 0, ingredient_lot_prices 0, ingredient_use_policies 0. Approved requirement_profiles 0; approved source_versions 0.
- Therefore schema hardening is live, but there is no real tenant/lot/COA/assay/price/policy dataset to execute an end-to-end operational ration. Keep all formulation results candidate-only and production NO-GO.
- GitHub verification on integration commit a280f7e38759205228369132a96fb850e6daba71: Root CI run 48179421258 SUCCESS; v1.6.3 vendor/validation run 48179421125 SUCCESS.
- Frontend/API parity is not complete: frontend has not yet been connected to /v1/rations/formulate/v1.6.3-preview.


## Security follow-up — backend-only lot price writes (2026-12-10)

A live privilege audit found that `authenticated` still had direct INSERT privilege on `ingredient_lot_prices` despite the new atomic price RPC. This could bypass idempotency and serialized validity-window updates. Migration `20261210005728_backend_only_lot_price_writes` has now revoked INSERT from `anon` and `authenticated` and dropped the direct INSERT RLS policy. Live verification: authenticated SELECT=true, INSERT=false, UPDATE=false; anon INSERT=false; direct INSERT policy count=0. The backend route `/v1/ingredients/lots/{lot_id}/price` calls `record_ingredient_lot_price`, which calls the service-role-only `adineh_record_lot_price` RPC. A backend contract test now asserts this route/RPC invariant.

## UI preview integration — 2026-12-10

The frontend now exposes an explicit v1.6.3 Preview action routed to `/v1/rations/formulate/v1.6.3-preview`. The legacy formulation route remains the default and is not removed. Unit tests cover endpoint selection. The new head CI is pending; do not mark this UI change validated until that run completes successfully.

Live migration history: 80 records. Public RLS: 36/36. Security/Health Advisors: no findings. Performance Advisor: 50 unused-index INFO notices; retain indexes. Operational data and approval blockers remain unchanged: zero tenant memberships/lots/assays/prices/policies and zero approved requirement profiles/source versions.


---

## Latest live database verification — 2026-12-17 13:09 UTC

This section supersedes earlier live counts/statuses in this file.

- Supabase project `rizjpwmyvxvtbyzcnnvr`, PostgreSQL 17.12, ACTIVE_HEALTHY.
- Live migrations: 95; latest `20261217114708_stage8_atomic_stock_snapshot_record_hash`.
- Public tables: 43; RLS enabled 43/43; RLS-disabled public tables: 0.
- Stage 8 live tables: `ingredient_variants`, `inventory_reservation_batches`, `inventory_reservation_batch_events` are present.
- Stage 8 live RPCs: atomic stock snapshot, FEFO reservation batch, and reservation-batch transition are present.
- Security Advisor: no findings. Health Advisor: no findings.
- Performance Advisor: four unindexed-FK INFO findings (ingredient_lots→ingredient_variants, ingredient_variants→ingredient_catalog, inventory_reservation_batches→inventory_sites, inventory_reservation_batches→ingredient_variants) and 42 unused-index INFO notices.
- Branch migration `20261217131000_stage8_fk_covering_indexes.sql` covers the four FK findings and passes clean local migration replay/pgTAP, but is not yet applied to live.
- Ingredient catalogue: 65 entries; ingredient profiles: 91 partial, 40 missing, 2 ambiguous_variant, 0 complete.
- Source versions: 55, all Draft; requirement profiles: 14, all Draft; approved source/requirement profiles: 0.
- Operational records: tenants=0, memberships=0, variants=0, lots=0, inventory sites=0, movements=0, reservations=0, reservation batches=0, ingredient-use policies=0, approved lot analyses=0, lot prices=0.
- No live data was written during this read-only verification.

## Stage 8 CI verification — 2026-12-17

On code HEAD `3aa6454831e77b3857db17e94f469bb0ca925c31`:
- Root CI push `50064137803` and PR `50064149787`: SUCCESS; backend 946, frontend 64, Playwright 2.
- Vendor push `50064137797`: SUCCESS; 946 runtime tests + 5 isolated vendor tests; manifest 275 root / 199 core.
- Stage 8 DB push `50064137823` and PR `50064149814`: SUCCESS; pgTAP 122/122, independent-session reservation/consumption race, and local application-schema backup/restore round-trip all passed.

The local restore drill is not a live Supabase backup/restore. Do not treat it as permission to apply the remaining live migration. Keep `production_eligible=false` until real source/requirement approvals, tenant/lot/COA/assay/price data, two-tenant acceptance, device tests, deployment and human scientific sign-off are complete.
