# Stage 7 Automated Test Evidence — 2026-12-16

Repository: dradine/adine-poultry-feed-formulation
Branch: qa/stage6-security-catalog-audit-2026-12-15
Tested code commit: 8a0db2da6530beb0334c39d199c77cf91c70486d
GitHub Actions workflow: Adineh CI
Workflow run: 2638
Workflow run ID: 49663413302
Overall conclusion: SUCCESS

Verified checks:
- Backend: 1,032 tests passed.
- Frontend: 71 tests passed across 10 test files.
- Playwright browser tests: 2 passed.
- Backend dependency audit: no known vulnerabilities.
- Backend compile and OpenAPI export: passed.
- Production API container build and smoke test: passed.
- Archive and scientific asset integrity: passed.
- Supabase migrations and deterministic seeds: replayed successfully.
- Database regression tests (pgTAP): passed.
- Authenticated JWT, PostgREST and Storage HTTP end-to-end tests: passed.

Scope and limitations:
This report proves automated software and integration checks for the referenced code commit only. It does not constitute scientific approval, feed-mill validation, farm/device validation, clinical authorization, or production approval. Engine registry status is test_passed only; candidate outputs remain non-approved.
