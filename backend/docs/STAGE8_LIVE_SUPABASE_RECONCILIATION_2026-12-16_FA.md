# Stage 8 — live Supabase reconciliation snapshot
Date: 2026-12-16
Repository: dradine/adine-poultry-feed-formulation
Branch: integration/v1.6.3-engine
Supabase project ref: rizjpwmyvxvtbyzcnnvr

## Read-only verification performed
The connected project is ACTIVE_HEALTHY on PostgreSQL 17.12. This inspection used read-only project metadata, migration history, information_schema/catalog queries, row counts, and Supabase issue checks. No SQL DDL, data writes, migration application, or deployment was performed.

## Live migration history
The latest applied migration records are:
- 20261215230402_stage8_inventory_ledger
- 20261215233049_stage8_inventory_fk_indexes

The live history does not contain the branch's later Stage 8 variant-registry and reservation-batch migrations. Do not run `db push` or apply the branch migrations blindly.

## Actual live schema
Present:
- public.inventory_sites
- public.inventory_movements
- public.inventory_reservations
- public.ingredient_lots

Absent at inspection time:
- public.ingredient_variants
- public.inventory_reservation_batches
- public.inventory_reservation_batch_events
- public.feed_mill_sites
- public.ingredient_lots.variant_id

Live lot date columns are `received_date` and `expiry_date`. The live site table is `inventory_sites`, not `feed_mill_sites`.

The following live RPC contracts were read from pg_catalog:
- `adineh_create_inventory_site(p_tenant_id uuid, p_actor_user_id uuid, p_site_code text, p_site_name text, p_operation_id uuid, p_timezone text DEFAULT 'Asia/Tehran') RETURNS jsonb`
- `adineh_record_inventory_movement(p_tenant_id uuid, p_actor_user_id uuid, p_site_id uuid, p_lot_id uuid, p_movement_type text, p_quantity_kg numeric, p_operation_id uuid, p_reference_type text DEFAULT NULL, p_reference_id uuid DEFAULT NULL, p_notes text DEFAULT NULL, p_occurred_at timestamptz DEFAULT now()) RETURNS jsonb`
- `adineh_reserve_inventory_stock(p_tenant_id uuid, p_actor_user_id uuid, p_site_id uuid, p_lot_id uuid, p_quantity_kg numeric, p_operation_id uuid, p_reference_type text DEFAULT 'manual', p_reference_id uuid DEFAULT NULL, p_expires_at timestamptz DEFAULT NULL) RETURNS jsonb`
- `adineh_release_inventory_reservation(p_tenant_id uuid, p_actor_user_id uuid, p_reservation_id uuid, p_operation_id uuid) RETURNS jsonb`
- `adineh_consume_inventory_reservation(p_tenant_id uuid, p_actor_user_id uuid, p_reservation_id uuid, p_operation_id uuid, p_occurred_at timestamptz DEFAULT now()) RETURNS jsonb`

All five inspected RPCs are SECURITY DEFINER. Their exact grants, owner, search_path, authorization checks and behavior still require explicit contract verification before production use.

## Live data counts
- ingredient_lots: 0
- inventory_sites: 0
- inventory_movements: 0
- inventory_reservations: 0

No operational lot/site/movement/reservation data currently exists, so real FEFO, stock projection, purchasing, or mixing reconciliation cannot be accepted against live operational records.

## Advisor snapshot
Security, performance and health checks completed. The returned findings at INFO severity were 43 unused-index notices only. Do not drop indexes without representative workload evidence.

## Required safe reconciliation sequence
1. Freeze remote migration application until local and remote version/name/SQL are reconciled.
2. Produce a schema-only backup/snapshot and verify a restorable recovery path before any live DDL.
3. Reconcile the branch's variant registry and reservation-batch migrations against the actual live schema; preserve the live `inventory_sites`, `received_date`, and `expiry_date` contract or provide explicit, tested compatibility migrations.
4. Verify RPC argument names, return shape, grants, SECURITY mode, owner, fixed search_path, tenant/actor authorization, idempotency, and cross-tenant rejection.
5. Apply only an additive, reviewed migration in a controlled maintenance window after a clean replay and integration tests pass.
6. Re-read schema and migration history after deployment; do not infer success from local Supabase CI.

## Stage 8 gate decision
Stage 8 remains **IN PROGRESS — NOT PASS**. The local CI evidence recorded in the Stage 8 checkpoint does not override the live-schema gaps above. Variant-to-lot binding, production Multi-Blend/Robust integration, FEFO multi-lot reservation, stock projection/procurement, mixing sheets, complete Persian UI, real PostgreSQL concurrency and tenant-isolation acceptance remain open. Keep `production_eligible=false`; do not start Stage 9.


## Second live security/contract inspection — 2026-12-16

A second read-only inspection was performed against the connected PostgreSQL 17.12 project after the initial schema reconciliation.

### SECURITY DEFINER RPC review
The five existing inventory RPCs are owned by `postgres`, use `SECURITY DEFINER`, pin `search_path=pg_catalog`, and their observed ACL grants EXECUTE only to `postgres` and `service_role` (no PUBLIC, anon, or authenticated grant). Their bodies call `private.adineh_actor_has_tenant_role` with the tenant ID, supplied actor ID, and an explicit role allowlist. That helper checks an active row in `public.tenant_memberships`. This is a privileged backend-only pattern; the API must authenticate the caller, derive actor identity from the verified JWT subject, and must never trust a caller-supplied actor ID independently. Do not expose these RPCs directly to browser clients.

### RLS and integrity observations
- SELECT-only RLS policies were observed on `inventory_sites`, `inventory_movements`, `inventory_reservations`, and `ingredient_lots`; each policy scopes rows through `private.adineh_is_tenant_member(tenant_id)`.
- Composite tenant foreign keys bind movements/reservations to a lot and site in the same tenant.
- Tenant-scoped unique operation IDs exist for site creation, movement creation, and reservation creation.
- Lot status, COA review status, positive quantities, metadata object type, and SHA-256 shape have database constraints.
- Tenant membership row counts were not validated in this query; the prior snapshot found no operational lot/site/movement/reservation rows. Cross-tenant behavior remains unverified with two real authenticated users.

### Remaining security acceptance
1. Inspect the API route handlers and prove the actor ID is always sourced from verified authentication, never request JSON/header overrides.
2. Add integration tests with two authenticated tenants, including attempts to read/modify another tenant's site, lot, movement, reservation and batch.
3. Add two independent PostgreSQL sessions racing reserve/adjust/consume against the same lot; assert no negative free stock, no duplicate consumption, and stable idempotent replay.
4. Verify function EXECUTE ACL and RLS after every canonical migration replay and after any controlled deployment.
5. Keep SECURITY DEFINER only for the backend-only RPCs with fixed search_path, least-privilege EXECUTE ACL, and explicit membership/role checks. Do not convert to public browser-callable RPCs.

### Deployment decision
No writes or DDL were performed. The live schema is still not aligned with the branch's variant/batch migrations. No deploy is approved from this inspection. The safe next action is a reproducible migration reconciliation and a clean local/staging replay, followed by backup/restore validation; only then can a separately reviewed additive production migration be considered.

Stage 8 remains **IN PROGRESS — NOT PASS**. `production_eligible=false` remains mandatory.


## Branch contract recheck after compatibility work — 2026-12-16

A fresh code review against the current integration branch corrects part of the initial mismatch assessment:

- The active adapter now reads `public.inventory_sites`, not `feed_mill_sites`.
- Site creation calls the observed live RPC `adineh_create_inventory_site` with the live parameter names, including `p_timezone`.
- Movement recording calls the live `adineh_record_inventory_movement` contract with `p_notes`; non-empty structured metadata is rejected rather than silently discarded.
- The current migration chain uses the live canonical names `inventory_sites`, `received_date`, and `expiry_date`. Migration `20261216120000_stage8_inventory_ledger_fefo.sql` is a compatibility gate that checks those prerequisites and the existing RPC signatures; it does not create a second site/date schema.

Therefore, the earlier concern about the branch introducing a parallel `feed_mill_sites` / `received_on` schema has been corrected in the current branch and should be treated as a historical finding, not the current blocker.

### Remaining live gap

The connected project still has not applied the later Stage 8 migrations that introduce:
- `ingredient_variants`
- `ingredient_lots.variant_id` and its tenant/ingredient-scoped FK
- `inventory_reservation_batches`
- `inventory_reservation_batch_events`
- atomic FEFO batch reservation and batch lifecycle RPCs

The current API deliberately blocks stock projection until verified lot-to-variant binding and migration parity exist. The FEFO batch path also depends on the new RPC and tables, which are absent from the live project at the last read-only inspection.

No SQL or DDL was run on the connected project. Before applying the remaining additive migrations, obtain and validate a schema-only backup with a restorable recovery path, replay the full chain on a clone of the live schema, and review the exact migration plan. Local pgTAP success does not replace that process.


## Direct read-only recheck after inventory lot-list API — 2026-12-16

A fresh SQL read-only query on the connected project returned the following exact row counts:
- `ingredient_lots = 0`
- `inventory_sites = 0`
- `inventory_movements = 0`
- `inventory_reservations = 0`
- `tenant_memberships = 0`

A second read-only catalog query returned NULL for:
- `public.ingredient_variants`
- `public.inventory_reservation_batches`
- `public.inventory_reservation_batch_events`
- `public.adineh_reserve_inventory_fefo_batch(...)`
- `public.adineh_transition_inventory_reservation_batch(...)`

It also confirmed that `ingredient_lots.variant_id` is absent.

The application branch now exposes `GET /v1/inventory/lots` with mandatory tenant filtering and stable expiry/received/lot ordering. It intentionally reports `409 LIVE_DATABASE_VARIANT_MIGRATION_REQUIRED` when the connected schema lacks the variant column; the variant-list adapter returns the same explicit migration gate when the registry table is absent. The UI can display sites while separately warning that lot/variant reads are blocked.

This is a code-side compatibility improvement only. It does not change the connected schema, create test data, or enable stock projection. No migration, DDL, or data write was executed.

### Current acceptance status
- Root CI on `7341f624`: SUCCESS; 938 backend, 63 frontend, 2 Playwright.
- Vendor CI on `7341f624`: SUCCESS; 938 backend/vendor tests and 5 Iran Ingredient Bank checks.
- Local Supabase clean replay on the same SQL migration set: SUCCESS; pgTAP 108/108 (run `49900765113`). The subsequent replay on current HEAD was queued/running at report time.
- Connected project remains schema-incompatible for variant/batch workflows and has no tenant membership or inventory rows.

**Decision remains NOT PASS.** Do not apply the pending migrations to the connected database without a verified schema-only backup/recovery path and a replay against a clone of the actual live schema. Keep stock projection, FEFO multi-lot, procurement recommendations and mixing consumption blocked until the schema, evidence-backed lot bindings, real tenant membership, and operational data are present and tested.


## Read-only revalidation — 2026-12-17

The connected project was rechecked through Supabase project metadata, migration history, table metadata, read-only SQL, and issue checks. No DDL, migration, seed, write, or deployment was performed.

- Project remains ACTIVE_HEALTHY on PostgreSQL 17.12.
- Latest live migration remains `20261215233049_stage8_inventory_fk_indexes`; the later branch migrations for variant registry and reservation batches remain unapplied.
- Current row counts: `tenant_memberships=0`, `ingredient_lots=0`, `inventory_sites=0`, `inventory_movements=0`, `inventory_reservations=0`.
- Still absent: `ingredient_variants`, `inventory_reservation_batches`, `inventory_reservation_batch_events`, `ingredient_lots.variant_id`, and the FEFO batch reservation/transition RPCs.
- Supabase issue checks completed. The returned findings were 43 INFO-level unused-index notices; no indexes were removed because there is no representative operational workload.

### Branch verification as of 2026-12-17

For HEAD `a2a1dbb4fbd9e58938e2e6ee3f915052d5d00e6c`:
- Root CI push run `49902045936`: SUCCESS.
- Root CI pull-request run `49902057571`: SUCCESS; backend log reports 938 passed. Frontend install, Chromium, audit and PWA build steps succeeded; no unverified test count is claimed here.
- Vendor v1.6.3 run `49902045961`: SUCCESS; 938 runtime tests passed, 5 Iran Ingredient Bank tests passed, manifests validated (275 root / 199 core files), production API image built.
- Local Supabase clean replay on code/migration-equivalent commit `7341f6242926ab72ad07f118f960ba80495912d4`, run `49901395082`: SUCCESS; all branch migrations replayed from an empty local database, including the variant-registry and reservation-batch migrations; pgTAP 108/108 passed. No SQL or migration changed between that replay and the documentation-only HEAD above.

### Gate decision

These results confirm branch build/test integrity and local migration behavior only. They do not establish live schema parity, tenant isolation with real accounts, race safety under independent concurrent PostgreSQL sessions, or real lot/COA/inventory/mixing operation. A restorable schema-only snapshot and clone-based migration replay are still unavailable through the connected tools. **Stage 8 remains IN PROGRESS — NOT PASS; keep production_eligible=false and do not start Stage 9.**


## Revalidation after UI lifecycle changes — 2026-12-17

Branch HEAD: `cdb67f2ae602b806f10a5ea28a09a1cbdd6e534a`.

The inventory UI now exposes controlled variant lifecycle actions: owner assignment of an independent reviewer, reviewer-only approval/block/supersede decisions, and evidence-backed lot binding. Binding choices are restricted in the UI to active approved variants and verified lots with approved COA; evidence classes are restricted to COA/laboratory to match the database RPC. Lifecycle requests retain idempotency keys, validate response identity, and discard stale async responses after tenant changes.

Final CI evidence:
- Root push run `49906543484`: SUCCESS.
- Root pull-request run `49906554584`: SUCCESS — backend 938 passed; frontend/Vitest 63 passed across 8 files; Playwright 2 passed; PWA precache 8 files verified; HiGHS WASM smoke test passed; production API image and hardened-container smoke test passed.
- Vendor run `49906543530`: SUCCESS — 938 runtime tests, 5 Iran Ingredient Bank tests, 275 root / 199 core manifest files, production API image.
- Local Supabase run `49906543679`: SUCCESS — clean replay of all branch migrations and pgTAP 108/108.

No DDL, migration, seed, write, or deployment was performed against the connected Supabase project. Its latest migration remains `20261215233049_stage8_inventory_fk_indexes`; variant registry, reservation batch tables, `ingredient_lots.variant_id`, and FEFO batch RPCs remain absent. The live tenant-membership, lot, site, movement and reservation tables remain empty. Advisor output still contains 43 INFO unused-index notices only; no index was dropped.

**Stage 8 remains IN PROGRESS — NOT PASS.** The remaining gates are operational Multi-Blend/Robust integration, verified stock projection and procurement, real mixing/reconciliation workflow, independent-session race tests, and live schema compatibility/recovery proof. Keep `production_eligible=false`; do not start Stage 9.
