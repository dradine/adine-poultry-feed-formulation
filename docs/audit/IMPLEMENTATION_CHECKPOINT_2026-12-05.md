# Implementation checkpoint — 2026-12-05

## GitHub changes

- Active branch: `feature/v0.10-foundation`
- PR: #2, Draft
- CI workflow rebuilt to contain unique `archive-integrity`, `backend`, and `frontend` jobs.
- A workflow-contract regression test now rejects duplicate YAML keys, checks the expected job set and dependencies, and verifies feature-branch push triggers.
- All migration file versions and names now match the connected Supabase migration history: 74/74 exact matches.
- No Supabase migration was applied in this checkpoint.

## Live Supabase verification

Project `rizjpwmyvxvtbyzcnnvr`, status `ACTIVE_HEALTHY`.

| Measure | Verified value |
|---|---:|
| Applied migration records | 74 |
| Local migration files | 74 |
| Exact version + name matches | 74 |
| Public base tables with RLS | 36/36 |
| Ingredient catalogue | 48 |
| Ingredient reference profiles | 133 |
| Partial / missing / ambiguous / complete profiles | 91 / 40 / 2 / 0 |
| Source documents | 46 |
| Source versions (draft) | 52 (52) |
| Requirement profiles (draft) | 13 (13) |
| Lots / analyses | 0 / 0 |
| Tenant memberships | 0 |
| Ingredient-use policies / reviews | 0 / 0 |
| Engine runs / formula candidates | 0 / 0 |

Security and Health Advisors: no findings. Performance Advisor: 50 unused-index INFO notices; no indexes were removed.

## Current release boundary

The platform remains research/candidate-only. No approved ingredient profile, requirement profile, real lot assay or live lot price currently supports an operational least-cost ration. The solver must remain fail-closed for production use.

## Open engineering gates

1. Confirm a fresh complete CI run on the repaired workflow head.
2. Extract and inspect the v1.1 engine archive in a real runtime environment; repair its SciPy lock hash and malformed Evonik CSV; run the full tests independently.
3. Implement and test the typed, provenance-preserving v1.1/database adapter.
4. Complete ingredient identity, units, basis, energy-system and amino-acid digestibility mapping without silent aliases.
5. Review and approve source versions and requirement profiles only with exact evidence scope and source rights.
6. Obtain actual Iranian supplier lots, laboratory COAs and valid prices.
7. Test two-user tenant isolation, RLS, idempotent sync, conflicts, offline recovery, iOS/Safari, Android and feed-mill feasibility.
8. Keep PR #2 Draft until scientific, legal, technical and field acceptance is complete.
