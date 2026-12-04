# Adineh Broiler Ration MVP — Code Handoff v0.9

**Status:** implementation starter for GitHub + Supabase staging.  
**Not a commercial feed recommendation release.**

This repository contains:
- FastAPI service for ration analysis and continuous least-cost LP candidate generation.
- Strict Pydantic request schemas with provenance, units, basis, digestibility and energy-system metadata.
- Independent recomputation of LP objective and nutrient supply.
- Mandatory post-rounding validation.
- Explicit Arian → Ross 308 proxy disclosure and acknowledgement.
- Supabase PostgreSQL migration with tenant-scoped composite foreign keys and RLS.
- Regression tests from the previous v0.7 reference suite plus new MVP tests.

## Important boundaries

1. NASEM minimums and breeder recommendations are separate policies. A request may use only one evidence class at a time.
2. Missing nutrient values are unknown, never zero.
3. Total/AID/SID and ME/AME/AMEn/NE are not implicitly converted.
4. Arian must declare a Ross 308 proxy; the output carries a warning. Ross 308 and Ross 308 AP are separate profile identifiers.
5. Ingredient literature values are priors. They do not verify a delivered lot; use COA/laboratory evidence for lot verification.
6. Feed-mill feasibility is `NOT_ASSESSED` until verified plant constraints are supplied.
7. Sakomura Model 1/2, biological allometry, realized growth, compensatory growth, economics and robust optimization are not production features in this MVP.

## Local setup

Python 3.11+ is required.

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate

python -m pip install --upgrade pip
pip install -e ".[dev]"
cp .env.example .env
```

Set `API_KEY` in `.env` to a long random value. Do not commit `.env`.

## Run tests

```bash
pytest -q
```

The test command includes:
- 114 legacy reference tests (scientific kernels and source-scope guards).
- 42 new MVP tests (API, analysis, LP candidate, provenance and safety gates).

A clean run in the build environment passed **156 tests, 0 failures**. This is code-level testing only; it is not biological validation, farm validation, live Supabase/RLS testing or production acceptance.

## Run API locally

```bash
uvicorn adineh.main:app --app-dir src --host 127.0.0.1 --port 8000 --reload
```

Health:
`GET http://127.0.0.1:8000/health`

OpenAPI:
`http://127.0.0.1:8000/docs`

Protected endpoints require `X-API-Key`:
- `POST /v1/rations/analyze`
- `POST /v1/rations/formulate`

The API key is an internal staging guard only. Before a public frontend, integrate Supabase Auth JWT verification and tenant authorization. Never put the Supabase service-role key in the browser.

## Supabase staging

1. Create a new **staging** Supabase project.
2. Review `supabase/migrations/202612040001_initial_schema.sql`.
3. Apply using Supabase CLI or the SQL editor only after backup and review.
4. Create test users and tenants via trusted backend/service role.
5. Run cross-tenant read/write integration tests before deploying.
6. The migration is not represented as live-tested in this repository.

Supabase CLI example:

```bash
supabase login
supabase link --project-ref YOUR_STAGING_PROJECT_REF
supabase db push
```

Do not run against production on first deployment.

## Example request

See `examples/formulate_synthetic.json`. It is synthetic and must not be used as a real broiler diet.

## GitHub initial push

```bash
git init
git add .
git commit -m "Initial Adineh MVP codebase v0.9"
git branch -M main
git remote add origin https://github.com/YOUR_ORG/YOUR_PRIVATE_REPO.git
git push -u origin main
```

Keep the repository private until licensing and source-data redistribution rights have been checked.

## Release verification

```bash
python scripts/check_release.py
python scripts/export_openapi.py
```

The first command runs all tests and checks critical artifacts. The second writes `openapi.json`.

## Handoff rule

This codebase is a **starter implementation**. The receiving account must:
- review every file,
- run tests in a clean environment,
- review the SQL migration,
- implement Supabase Auth/JWT and integration tests,
- create staging, apply migrations, and report actual results,
- never claim that unexecuted live checks passed.
