# Adineh v0.10.2 — Verification Report

**Verification date:** 2026-12-05  
**Repository:** `dradine/adine-poultry-feed-formulation`  
**Branch:** `feature/v0.10-foundation`  
**Source commit:** `1402b2316772ae3bd4147d16ada014417dc96125`  
**GitHub Actions run:** [47426024296](https://github.com/dradine/adine-poultry-feed-formulation/actions/runs/47426024296)  
**Result:** PASS

## 1. Archive integrity

The CI job verified the original archive files from the repository's `main` branch, not merely the extracted index copies.

- v0.9 MVP ZIP: ZIP CRC test passed; all 55 SHA-256 manifest entries passed.
- v0.8 developer handoff 7z: 7-Zip archive test passed; nested ZIP CRC test passed; all 137 continuity archive SHA-256 manifest entries passed.
- **Total: 192 manifest entries verified.**

## 2. Backend verification

- `pytest`: **248 passed**.
- `pip-audit`: no known vulnerabilities.
- Backend package build: passed.
- OpenAPI export: passed.
- Production Docker image build using `backend/requirements-prod.lock`: passed.
- Hardened container smoke test (`read-only`, temporary `/tmp`, dropped capabilities, `no-new-privileges`): passed.
- Container health response: `status=ok`, service `adineh-ration-api`, version `0.10.2`.

## 3. Frontend and offline verification

- Vitest: **19 passed**.
- Playwright: **2 passed**.
- `npm audit`: **0 vulnerabilities**.
- HiGHS WebAssembly smoke test: passed (`x=2`, `y=2`, objective `10`).
- Production PWA offline test: passed; app shell, solver worker and HiGHS WASM were precached and the app reloaded offline.

## 4. Live Supabase verification

- Applied migration: `20261204210243_license_gated_numeric_source_reads`.
- Local and remote migration histories: **35/35 exact match**.
- Public tables: **26**, all **26/26** with RLS enabled.
- Public policies: **32**.
- Public triggers: **6**.
- Supabase Security Advisor: no findings.
- Authenticated-role read test: zero rows exposed from draft `requirement_profiles`, `requirement_values` and `added_supplement_specs`; six source-document metadata rows remained readable.
- COA Storage bucket: private; 10 MiB limit; PDF/JPEG/PNG allowed.

## 5. Scientific and operational release gates still open

This report verifies software/build integrity; it is **not** scientific or production approval.

- Six source documents, 13 requirement profiles, 1,362 requirement values and 432 added-supplement specifications remain unapproved; source licensing is not cleared.
- The 432 added-supplement values are separate from total dietary requirements and are not optimizer constraints until their semantics and source approvals are resolved.
- Ingredient catalog contains 27 entries and only one premix entry; no real ingredient lots, COAs, laboratory analyses or current prices are registered.
- No live engine runs or formula candidates exist; no tenant memberships are registered for cross-tenant live acceptance testing.
- Current implemented formulation scope is broiler; other poultry product families require their own approved data and validation.
- iOS/Safari device testing, real offline-sync acceptance, feed-mill validation and production deployment remain open.

**Release classification:** research / candidate-only. Do not use outputs as final commercial feed instructions until the scientific, licensing, data and operational gates are closed.
