-- Stage 6 hardening: defense-in-depth for service-role engine persistence.
-- The API verifies the Supabase JWT and tenant membership before calling this RPC.
-- Re-check membership here because the RPC itself is service_role-only and bypasses RLS.

CREATE OR REPLACE FUNCTION public.adineh_persist_engine_run(
  p_tenant_id uuid,
  p_actor_user_id uuid,
  p_engine_id text,
  p_semantic_version text,
  p_source_snapshot_hash text,
  p_output_snapshot_hash text,
  p_input_snapshot jsonb,
  p_output_snapshot jsonb,
  p_source_manifest jsonb,
  p_validation_snapshot jsonb,
  p_result_class text,
  p_solver_name text DEFAULT NULL,
  p_solver_version text DEFAULT NULL,
  p_candidate jsonb DEFAULT NULL
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = pg_catalog
AS $$
DECLARE
  v_engine_version_id uuid;
  v_engine_run_id uuid;
  v_candidate_id uuid;
  v_line jsonb;
  v_lot_id uuid;
  v_fraction_sum numeric := 0;
  v_inclusion_fraction numeric;
  v_candidate_hash text;
BEGIN
  IF p_tenant_id IS NULL OR p_actor_user_id IS NULL THEN
    RAISE EXCEPTION 'Tenant and actor are required' USING errcode = '22023';
  END IF;

  IF NOT EXISTS (
    SELECT 1
    FROM public.tenant_memberships AS membership
    WHERE membership.tenant_id = p_tenant_id
      AND membership.user_id = p_actor_user_id
      AND membership.is_active = TRUE
  ) THEN
    RAISE EXCEPTION 'Engine actor is not an active member of this tenant'
      USING errcode = '42501';
  END IF;

  IF p_source_snapshot_hash !~ '^[0-9a-fA-F]{64}$'
     OR p_output_snapshot_hash !~ '^[0-9a-fA-F]{64}$' THEN
    RAISE EXCEPTION 'Snapshot hashes must be SHA-256' USING errcode = '22023';
  END IF;
  IF p_result_class NOT IN ('analysis','candidate_only') THEN
    RAISE EXCEPTION 'Invalid engine result class' USING errcode = '22023';
  END IF;

  IF p_result_class = 'candidate_only' AND NOT EXISTS (
    SELECT 1
    FROM public.tenant_memberships AS membership
    WHERE membership.tenant_id = p_tenant_id
      AND membership.user_id = p_actor_user_id
      AND membership.is_active = TRUE
      AND membership.role IN ('owner','nutritionist')
  ) THEN
    RAISE EXCEPTION 'Only owners and nutritionists may persist formulation candidates'
      USING errcode = '42501';
  END IF;

  SELECT ev.engine_version_id INTO v_engine_version_id
  FROM public.engine_versions AS ev
  WHERE ev.engine_id = p_engine_id
    AND ev.semantic_version = p_semantic_version
    AND ev.approval_status IN ('test_passed','approved')
  LIMIT 1;

  IF v_engine_version_id IS NULL THEN
    RAISE EXCEPTION 'Engine version has not passed CI release gate' USING errcode = '55000';
  END IF;

  INSERT INTO public.engine_runs (
    tenant_id, engine_version_id, source_snapshot_hash, input_snapshot,
    output_snapshot, status, result_class, completed_at, output_snapshot_hash,
    source_manifest, validation_snapshot, solver_name, solver_version
  ) VALUES (
    p_tenant_id, v_engine_version_id, p_source_snapshot_hash, p_input_snapshot,
    p_output_snapshot, 'completed', p_result_class, pg_catalog.now(),
    p_output_snapshot_hash, coalesce(p_source_manifest,'[]'::jsonb),
    coalesce(p_validation_snapshot,'{}'::jsonb), p_solver_name, p_solver_version
  ) RETURNING engine_run_id INTO v_engine_run_id;

  IF p_candidate IS NOT NULL THEN
    IF p_result_class <> 'candidate_only'
       OR coalesce((p_candidate->>'validation_status') = 'valid', false) IS NOT TRUE THEN
      RAISE EXCEPTION 'Only independently validated candidate-only results may be persisted as candidates'
        USING errcode = '55000';
    END IF;
    IF jsonb_typeof(p_candidate->'lines') <> 'array'
       OR jsonb_array_length(p_candidate->'lines') < 1 THEN
      RAISE EXCEPTION 'Candidate lines are required' USING errcode = '22023';
    END IF;

    v_candidate_hash := p_candidate->>'candidate_hash';
    IF v_candidate_hash !~ '^[0-9a-fA-F]{64}$' THEN
      RAISE EXCEPTION 'Candidate hash must be SHA-256' USING errcode = '22023';
    END IF;

    INSERT INTO public.formula_candidates (
      tenant_id, engine_run_id, formula_name, status, cost_currency,
      cost_per_kg_as_fed, candidate_hash, validation_status, validation_report,
      release_blockers
    ) VALUES (
      p_tenant_id, v_engine_run_id,
      left(coalesce(nullif(p_candidate->>'formula_name',''),'فرمول کاندیدا'),120),
      'candidate', p_candidate->>'cost_currency',
      nullif(p_candidate->>'cost_per_kg_as_fed','')::numeric,
      v_candidate_hash, 'valid',
      coalesce(p_candidate->'validation_report','{}'::jsonb),
      coalesce(array(select jsonb_array_elements_text(p_candidate->'release_blockers')),array[]::text[])
    ) RETURNING formula_candidate_id INTO v_candidate_id;

    FOR v_line IN SELECT value FROM jsonb_array_elements(p_candidate->'lines')
    LOOP
      IF nullif(btrim(v_line->>'ingredient_id'),'') IS NULL
         OR nullif(btrim(v_line->>'lot_id'),'') IS NULL THEN
        RAISE EXCEPTION 'Candidate line requires ingredient_id and tenant-scoped lot_id'
          USING errcode = '22023';
      END IF;

      v_lot_id := (v_line->>'lot_id')::uuid;

      IF NOT EXISTS (
        SELECT 1
        FROM public.ingredient_lots AS lot
        WHERE lot.tenant_id = p_tenant_id
          AND lot.lot_id = v_lot_id
          AND lot.ingredient_id = v_line->>'ingredient_id'
          AND lot.status = 'verified'
          AND lot.deleted_at IS NULL
          AND (
            lot.coa_document_ref IS NULL
            OR lot.coa_review_status IN ('approved','accepted')
          )
      ) THEN
        RAISE EXCEPTION 'Candidate line lot is not verified, approved or ingredient-matched within this tenant'
          USING errcode = '42501';
      END IF;

      IF NOT EXISTS (
        SELECT 1
        FROM public.ingredient_analyses AS assay
        WHERE assay.tenant_id = p_tenant_id
          AND assay.lot_id = v_lot_id
          AND assay.review_status = 'approved'
          AND assay.superseded_at IS NULL
      ) THEN
        RAISE EXCEPTION 'Candidate line lot has no active approved assay cohort'
          USING errcode = '55000';
      END IF;

      IF v_line->>'inclusion_fraction' IS NULL THEN
        RAISE EXCEPTION 'Candidate line is missing inclusion_fraction' USING errcode = '22023';
      END IF;

      v_inclusion_fraction := (v_line->>'inclusion_fraction')::numeric;
      IF v_inclusion_fraction::text IN ('NaN','Infinity','-Infinity')
         OR v_inclusion_fraction <= 0
         OR v_inclusion_fraction > 1 THEN
        RAISE EXCEPTION 'Candidate inclusion fraction must be finite and in (0,1]'
          USING errcode = '22023';
      END IF;
      v_fraction_sum := v_fraction_sum + v_inclusion_fraction;

      INSERT INTO public.formula_lines (
        tenant_id, formula_candidate_id, ingredient_id, lot_id, inclusion_fraction
      ) VALUES (
        p_tenant_id, v_candidate_id, v_line->>'ingredient_id',
        v_lot_id, v_inclusion_fraction
      );
    END LOOP;

    IF abs(v_fraction_sum - 1.0) > 0.00000001 THEN
      RAISE EXCEPTION 'Candidate mass balance failed during persistence' USING errcode = '22023';
    END IF;
  END IF;

  INSERT INTO public.audit_events (
    tenant_id, actor_user_id, event_type, object_type, object_id, after_hash, event_payload
  ) VALUES (
    p_tenant_id, p_actor_user_id, 'engine_run.persisted', 'engine_run',
    v_engine_run_id::text, p_output_snapshot_hash,
    jsonb_build_object('engine_id',p_engine_id,'semantic_version',p_semantic_version,
                       'result_class',p_result_class,'candidate_id',v_candidate_id)
  );

  RETURN jsonb_build_object(
    'engine_run_id',v_engine_run_id,
    'formula_candidate_id',v_candidate_id,
    'output_snapshot_hash',p_output_snapshot_hash,
    'persisted',true
  );
END;
$$;

REVOKE ALL ON FUNCTION public.adineh_persist_engine_run(
  uuid,uuid,text,text,text,text,jsonb,jsonb,jsonb,jsonb,text,text,text,jsonb
) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.adineh_persist_engine_run(
  uuid,uuid,text,text,text,text,jsonb,jsonb,jsonb,jsonb,text,text,text,jsonb
) TO service_role;


-- Sync operations are inserted before any entity mutation in adineh_apply_sync_batch.
-- This trigger makes the actor/tenant membership invariant hold inside the database too.
CREATE OR REPLACE FUNCTION private.adineh_assert_sync_actor_membership()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = pg_catalog
AS $$
BEGIN
  IF NEW.tenant_id IS NULL OR NEW.actor_user_id IS NULL OR NOT EXISTS (
    SELECT 1
    FROM public.tenant_memberships AS membership
    WHERE membership.tenant_id = NEW.tenant_id
      AND membership.user_id = NEW.actor_user_id
      AND membership.is_active = TRUE
  ) THEN
    RAISE EXCEPTION 'Sync actor is not an active member of this tenant'
      USING errcode = '42501';
  END IF;
  RETURN NEW;
END;
$$;

REVOKE ALL ON FUNCTION private.adineh_assert_sync_actor_membership() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION private.adineh_assert_sync_actor_membership() TO service_role;
DROP TRIGGER IF EXISTS sync_operations_actor_membership_guard ON public.sync_operations;
CREATE TRIGGER sync_operations_actor_membership_guard
BEFORE INSERT ON public.sync_operations
FOR EACH ROW EXECUTE FUNCTION private.adineh_assert_sync_actor_membership();


-- Re-check membership before idempotency lookup. The audit-row trigger alone is
-- insufficient because a replay of an existing operation does not insert a row.
CREATE OR REPLACE FUNCTION public.adineh_apply_sync_batch_guarded(
  p_tenant_id uuid,
  p_actor_user_id uuid,
  p_operations jsonb
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = pg_catalog
AS $$
BEGIN
  IF p_tenant_id IS NULL OR p_actor_user_id IS NULL OR NOT EXISTS (
    SELECT 1
    FROM public.tenant_memberships AS membership
    WHERE membership.tenant_id = p_tenant_id
      AND membership.user_id = p_actor_user_id
      AND membership.is_active = TRUE
  ) THEN
    RAISE EXCEPTION 'Sync actor is not an active member of this tenant'
      USING errcode = '42501';
  END IF;

  RETURN public.adineh_apply_sync_batch(
    p_tenant_id,
    p_actor_user_id,
    p_operations
  );
END;
$$;

REVOKE ALL ON FUNCTION public.adineh_apply_sync_batch_guarded(uuid,uuid,jsonb)
  FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.adineh_apply_sync_batch_guarded(uuid,uuid,jsonb)
  TO service_role;
