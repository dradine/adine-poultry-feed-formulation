# ADINEH — Developer Handoff v0.5 (GitHub + Supabase)

## Release boundary
This is a **restricted implementation handoff**, not authorization to release a production nutrition recommender.
Implement the shared data layer, nutrient ontology, ration analyzer, LP/MILP foundation, and independent validator against synthetic/golden fixtures.
Any module with `OPEN`, `BLOCKED`, `EXPERIMENTAL_ONLY`, or `NOT_CONFIGURED` status must return an explicit status; never invent coefficients or silently fall back.

## User-facing engines
1. **Ration Analysis Engine**: recomputes nutrient supply from ingredient/lot snapshots, compares it with a selected target policy, and returns deficiencies, excesses, ratios, warnings and source trace.
2. **Formulation Engine**: solves least-cost LP/MILP against a frozen requirement policy and frozen ingredient-lot snapshot.
3. **Independent Validator**: separate calculation path; checks mass balance, nutrient supply, inclusion bounds, ratios, price, rounding and solver status.
4. **Coordinator**: schedules the two engines and combines their results; it must not override calculations.

## Runtime architecture
- Supabase: Auth, Postgres, RLS, Storage, immutable reference records, run/job metadata.
- GitHub: source control, migrations, tests, CI and release tags.
- Python compute service (container/worker): Pyomo model builder + HiGHS solver; executes LP/MILP and reference calculations.
- Supabase Edge Function: thin request validation/authentication/job enqueue only. Current hosted Edge Functions have a 2-second CPU limit; do not run the optimizer inside the Edge Function.
- Do not expose `service_role` or solver credentials to clients.

## Required repository layout
```text
/src/domain/                 nutrient ontology, units, provenance
/src/engines/analyzer/       ration analysis
/src/engines/formulator/     LP/MILP model construction
/src/engines/validator/      independent recalculation
/src/engines/coordinator/    job orchestration and release states
/src/solver/                 Pyomo + HiGHS adapter
/supabase/migrations/        versioned schema migrations
/supabase/tests/             RLS and database tests
/tests/unit/                 mathematical/unit tests
/tests/golden/               immutable fixtures
/tests/integration/          API + database tests
/docs/                       versioned model contracts
```

## Core API contracts
- `POST /v1/analysis/run`
- `POST /v1/formulation/solve`
- `GET /v1/jobs/{job_id}`
- `POST /v1/validation/run`

Every request must include:
`strain_profile_id`, `strain_profile_version`, `sex_basis`, `age_day`, `body_weight_g`,
`requirement_policy_id`, `ingredient_snapshot_id`, `energy_system`, `nutrient_basis`,
`phase_id`, `formula_version`.

Every response must include:
`run_id`, `status`, `input_hash`, `formula_version`, `source_versions`, `solver_name`,
`solver_version`, `objective_value`, `nutrient_results`, `warnings`, `infeasibility_diagnostics`,
`independent_validation`, `rounding_validation`.

Allowed terminal statuses:
`VALID`, `VALID_WITH_WARNINGS`, `INVALID`, `INFEASIBLE`, `INSUFFICIENT_DATA`,
`OUT_OF_DOMAIN`, `SOURCE_CONFLICT`, `NOT_CONFIGURED`, `SOLVER_ERROR`.

## Solver contract
- Primary: LP, Pyomo modeling layer, HiGHS solver.
- MILP: only when discrete batch sizes, integer bags or binary ingredient selection are required.
- Do not introduce MINLP in v1.
- Ratio `A/B >= r` becomes `A-rB >= 0`; enforce `B >= epsilon`.
- No silent relaxation of hard constraints.
- Infeasibility diagnosis uses a Phase-I/elastic model and reports each violated hard constraint.
- The solver's success flag is not a nutritional validation result.
- Recalculate the final rounded recipe independently.

## Data model (minimum tables)
`source_documents`, `source_versions`, `nutrient_definitions`, `unit_definitions`,
`strain_profiles`, `strain_profile_versions`, `requirement_policies`, `requirement_values`,
`ingredient_catalog`, `ingredient_lots`, `ingredient_analyses`, `enzyme_products`,
`enzyme_matrices`, `flocks`, `flock_observations`, `ration_versions`, `ration_items`,
`analysis_runs`, `formulation_runs`, `solver_jobs`, `validation_reports`, `audit_events`.

Use immutable version rows. Never update historical source coefficients in place.

## Supabase security
- Enable RLS on every table exposed through the Data API.
- Add operation-specific policies for SELECT/INSERT/UPDATE/DELETE.
- Test allow and deny cases for `anon` and `authenticated` with `supabase test db`.
- Keep service-role access server-only.
- Separate tenant-owned operational data from global reference data.
- Log every change to a requirement policy, ingredient lot, formula version and release state.

## Release gate
A formulation can be `VALID` only when:
1. All required source/profile data exist and are in-domain.
2. Solver status is optimal.
3. Independent validator passes.
4. Rounded recipe passes again.
5. Hard safety and manufacturing constraints pass.
6. No unresolved source conflict affects an active nutrient.

## Explicit non-goals for this handoff
- No automatic Iranian legal-compliance module is required for this project scope.
- Feed-mill-specific constraints may be manually entered later.
- Arian may use Ross 308 as a clearly labelled proxy only.
- Model 2 feather-loss coefficient, NE production mode, compensatory growth, and farm calibration remain blocked.
