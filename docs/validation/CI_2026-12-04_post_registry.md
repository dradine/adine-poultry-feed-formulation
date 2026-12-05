# Post-registry CI Verification — v0.10.1
Date: 2026-12-04
Repository: dradine/adine-poultry-feed-formulation
Branch: feature/v0.10-foundation
Verified commit: 43ab000b52134a533ee3c26967165c06c5e9b0fe

## GitHub Actions
- Workflow runs: 47394959551 and 47394948853 — both successful.
- Backend job: 145257929809 — success.
- Frontend job: 145257930608 — success.

## Results
- Backend: compileall, 196 pytest tests and OpenAPI export passed.
- Frontend: 10 Vitest tests, TypeScript, Vite production build and PWA output checks passed.
- npm audit: 0 vulnerabilities at moderate severity threshold.
- pip-audit: no known vulnerabilities.
- Manual service worker: generated; app shell, manifest, API/Auth/Storage exclusion and HiGHS precache checks passed.
- Supabase: 18/18 local/remote migrations; ration_analysis@0.10.1 and ration_lp@0.10.1 registered as test_passed.

## Release limitations
- This is automated CI and database migration verification, not scientific or production approval.
- Source license classifications remain unknown; 13 requirement profiles remain draft/partial.
- 432 added supplement specifications are not yet integrated into LP constraints using real premix composition.
- No live tenant/lot/COA/price data exists for cross-tenant or end-to-end testing.
- Real-browser HiGHS WASM execution and physical-device offline PWA behavior remain unverified.
