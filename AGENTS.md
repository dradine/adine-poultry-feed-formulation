# Adineh Broiler Ration — Mandatory Project Guard

Before any work, read:
1. `docs/PROJECT_ISOLATION_GUARD_FA.md`
2. `docs/CHAT_CONTINUITY_AND_LIVE_RELEASE_RULES_FA.md`
3. `docs/EXISTING_RATION_ANALYSIS_FOCUS_FA.md`

## Absolute project boundary
- This repository is only `dradine/adine-poultry-feed-formulation`.
- Active release branch: `integration/v1.6.3-engine`.
- Only the dedicated Supabase project, Railway project/environment/services, and direct service URLs listed in `docs/PROJECT_ISOLATION_GUARD_FA.md` are authorized.
- Never browse, edit, deploy, query, or change any other repository, Supabase project, Railway project/service, app, DNS zone, or domain.
- `app.adinepoultryhealth.ir` is quarantined: it currently serves the separate clinic website and a different Supabase project. Do not use it, attach it, or change its DNS. Use only the verified direct ration frontend URL in the guard document.
- If any project/service ID, repository, branch, or Supabase ref does not exactly match the guard document, stop before any write operation.
- Read-only observation of an unrelated public page is not permission to change that project.

## Canonical engine and architecture
- Broilers only.
- Use the newest verified canonical v1.6.3 engine package. Never patch or replace the vendored canonical engine with an older ZIP. Keep app-specific orchestration/adapters outside the vendor package.
- Before adding any engine, API, schema, calculation, UI path, table, or migration, inspect the existing repository, engine contracts, data registry, adapters, tests, and source archive. Reuse or complete existing capability; do not build a parallel motor.
- Missing data is unknown, never zero. Do not normalize the user's formula, change inclusions, optimize, or infer a production-ready result from a research preview.
- Exact-formula analysis is not re-optimization. No-lot/no-price analysis may run only as clearly labelled research preview with explicit provenance and `production_eligible=false`.
- Reference priors must be exact-identity, exact-profile-code, as-fed, server-verified and visibly labelled. Product-specific additives/premixes without exact specification or COA remain unknown.

## Current UI/product decision — authoritative 2026-12-25
- The initial page is a minimal dashboard with exactly two primary actions: `تحلیل جیره موجود` and `ساخت جیره جدید`.
- Keep both actions visible. The build action remains an entry option, but do not develop, redesign, or expand the build workflow until the user explicitly confirms that analysis is complete. Any older instruction to hide the dashboard or hide the build entry button is superseded.
- The analysis page itself must not expose build tabs, candidate generation, optimization, or unrelated modules.
- In the analysis form, `نام جیره / نام گله` is required and visible before collapsed details.
- Selecting a saved draft for analysis and saving must update that same draft ID, including legacy drafts with no composition. Starting a fresh analysis from the home dashboard must clear the previously selected draft so a new ration cannot overwrite an old one.
- Draft-save messaging must distinguish local-only storage from a draft queued for workspace synchronization.
- Keep the interface Persian RTL, compact, grouped by ingredient category, and usable on mobile. Preserve weight/percentage conversion and exact inclusions.

## Analysis execution and scientific gates
- Do not disable scientific, source, tenant, provenance, or production gates merely to enable a button.
- When coverage is incomplete, return a partial diagnostic report with known subtotals and explicit missing ingredients/nutrients. Unknown totals stay unknown; do not claim complete adequacy.
- A partial/research report is not a feed-production authorization. Never set `production_eligible=true` unless every existing production gate is independently satisfied.
- Use only exact strain/sex/age/source-version mappings. Never use another strain's requirements as a proxy without an explicit, separately labelled research scenario.

## Release and verification protocol
- A change is complete only after it is on `integration/v1.6.3-engine`, CI and database/archive checks pass, the correct Railway frontend/API deployments are successful, and live service verifiers pass.
- A side branch, report, or successful local test alone is not completion.
- After merge, verify the direct frontend service URL, frontend Supabase project ref, API `/ready`, and the analysis UI. Authenticated end-to-end execution must be verified with a valid workspace session; never invent or request passwords in chat.
- Update the continuity/handoff documents after each completed release so the next chat starts from the actual deployed state.
