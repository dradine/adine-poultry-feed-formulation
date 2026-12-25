# CI Test Report — Adineh Broiler Ration Builder Research Preview

- Date: 2026-12-26
- Tested code commit: `47d6cef5107803254ed7d49acfbde7708c02f6b1`
- Pull request: #71
- Branch: `feat/broiler-ration-builder-research-preview-2026-12-26`
- Target release branch: `integration/v1.6.3-engine`

## Successful workflows

### Existing ration analysis PR validation
- Workflow run: `51853156651`
- Event: `pull_request`
- Tested commit: `47d6cef5107803254ed7d49acfbde7708c02f6b1`
- Overall conclusion: `success`
- Frontend typecheck, unit tests, build and browser tests: `success`
- Backend tests and v1.6.3 adapter: `success`

### Adineh CI
- Workflow run: `51853156612`
- Event: `pull_request`
- Tested commit: `47d6cef5107803254ed7d49acfbde7708c02f6b1`
- Overall conclusion: `success`
- Archive and scientific asset integrity: `success`
- Frontend PWA and offline browser tests: `success`
- Backend tests and API image build/smoke test: `success`
- Optional repaired v1.1 research bundle publication: `skipped` (not applicable to this change)

### Stage 8 inventory database verification
- Workflow run: `51853156603`
- Event: `pull_request`
- Tested commit: `47d6cef5107803254ed7d49acfbde7708c02f6b1`
- Overall conclusion: `success`
- Clean local Supabase migration and seed application: `success`
- pgTAP database tests: `success`
- Independent-session reservation/consumption race tests: `success`
- PostgreSQL backup/restore round-trip: `success`
- Local Supabase cleanup: `success`

## Release scope and safety boundary

This report supports registration of the `ration_lp_research_preview` engine at backend semantic version `0.10.2` with status `test_passed`.

It does not approve scientific requirement sources, ingredient nutrient profiles, ingredient-use policies, or any production release. The research-preview route remains non-operational and `production_eligible` must remain `false`. Existing operational session/workspace, scientific source, policy, lot, assay and price gates remain unchanged.
