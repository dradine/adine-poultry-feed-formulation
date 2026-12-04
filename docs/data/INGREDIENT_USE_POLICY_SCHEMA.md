# Ingredient-use policy registry and review workflow

Status: implemented, empty by design. Last reviewed: 2026-12-05.

## Purpose

This registry is the only authoritative source of minimum/maximum ingredient inclusion fractions used by the formulation engine. Values supplied by a browser/client are not authoritative. The backend resolves a policy again on every formulation request and replaces client bounds before optimization.

Current authoring scope is **chicken broilers only**. Layer, turkey, duck, breeder and other production classes must not reuse broiler policies.

## Scope contract

Every policy scope must contain:

- `species`: currently `chicken`
- `production_class`: currently `broiler`
- `strain_profile_ids`: one or more exact strain profile IDs; no free-text aliases
- `sex_basis`: one or more of `male`, `female`, `as_hatched`, `mixed`, `any`
- `age_day_min`, `age_day_max`: inclusive integer age interval

Optional scope keys:
- `market_class`: exact market class
- `target_market_weight_min_g`, `target_market_weight_max_g`: finite positive bounds in grams

A policy matches only when its scope matches the formulation request. Missing or ambiguous matches block the formulation.

## Bounds and provenance

- `min_inclusion` and `max_inclusion` are fractions of complete feed, not percentage points. The database enforces 0..1 and min <= max.
- A policy requires an evidence locator (table/page/section), policy label, version, source version, license status, and a reviewer rationale.
- The source version must be approved, hash-pinned to a normalized extract, and its source document license must be `commercial_permitted` or `public_domain` before approval.
- The scope fingerprint is computed server-side as SHA-256 over stable canonical JSON: UTF-8, sorted keys, compact separators, `ensure_ascii=false`, `allow_nan=false`. Clients cannot provide the fingerprint.
- The backend re-computes and verifies the fingerprint at formulation time and snapshots policy ID/version, source ID/version/hash, license, evidence locator, scope fingerprint and resolved bounds.

## Controlled workflow

Only a verified platform source reviewer who also has active owner membership in the selected workspace can use these endpoints:

1. `POST /v1/ingredients/use-policies` — creates a draft policy; it never approves it.
2. `GET /v1/ingredients/use-policies/review-queue` — lists draft/reviewed policies with source and license metadata.
3. `POST /v1/ingredients/use-policies/{policy_id}/review` — approves or blocks with a required review note.

The API checks the reviewer allowlist; the SECURITY DEFINER RPC repeats tenant-owner and reviewer checks. Direct client INSERT/UPDATE/DELETE is denied. Service role has SELECT only on the registry and review log; writes occur only through the restricted RPC functions.

When a policy version supersedes an approved version, the scope fingerprint must be identical. Approval atomically marks the old version superseded, approves the new version and writes immutable review/audit events. Scope changes require a separate policy rather than silently replacing a broader/narrower scope.

Reviewer allowlist bootstrap is an administrative action: verify the person's identity and active workspace-owner membership first, then add the exact Supabase Auth UUID to `private.platform_source_reviewers`. The table is currently empty. Do not infer or invent a reviewer identity.

## Release gate

The live registry currently contains zero policies. This is intentional: no ingredient maximum has been fabricated, and current source-document license statuses are not cleared. Therefore the production formulation API must reject every candidate until all selected ingredients have one valid, approved, license-cleared policy for the exact request scope.

A policy is not scientifically approved merely because a reviewer endpoint exists. The evidence itself must support the specific inclusion range, species, production class, strain, sex, age and any declared market scope. Where the source only supports a range or a specific context, the policy must preserve those limitations.
