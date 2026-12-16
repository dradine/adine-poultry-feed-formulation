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
