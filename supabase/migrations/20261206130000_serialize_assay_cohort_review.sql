-- Serialize approvals at the lot row so concurrent first approvals cannot
-- create two simultaneously active assay cohorts when no approved rows exist yet.
CREATE OR REPLACE FUNCTION public.adineh_review_ingredient_analysis(
    p_tenant_id uuid,
    p_actor_user_id uuid,
    p_lot_id uuid,
    p_analysis_id uuid,
    p_decision text,
    p_replace_existing boolean,
    p_review_note text
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = pg_catalog
AS $function$
DECLARE
    v_target public.ingredient_analyses%ROWTYPE;
    v_lot_id uuid;
    v_cohort_mismatch boolean := false;
    v_same_nutrient_exists boolean := false;
    v_superseded_count integer := 0;
BEGIN
    IF NOT private.adineh_actor_has_tenant_role(
        p_tenant_id, p_actor_user_id, ARRAY['owner', 'nutritionist', 'lab_technician']::text[]
    ) THEN
        RAISE EXCEPTION 'Role cannot review ingredient analysis' USING ERRCODE = '42501';
    END IF;
    IF p_decision NOT IN ('approved', 'rejected') THEN
        RAISE EXCEPTION 'Decision must be approved or rejected' USING ERRCODE = '22023';
    END IF;

    -- Lock the parent lot first, consistently, for every approval transaction.
    -- This also serializes the empty-cohort case where SELECT ... FOR UPDATE
    -- on existing approved analyses would otherwise lock zero rows.
    SELECT lot_id INTO v_lot_id
    FROM public.ingredient_lots
    WHERE tenant_id = p_tenant_id
      AND lot_id = p_lot_id
      AND deleted_at IS NULL
    FOR UPDATE;

    IF v_lot_id IS NULL THEN
        RAISE EXCEPTION 'Ingredient lot not found in this workspace' USING ERRCODE = 'P0002';
    END IF;

    SELECT * INTO v_target
    FROM public.ingredient_analyses
    WHERE tenant_id = p_tenant_id
      AND lot_id = p_lot_id
      AND analysis_id = p_analysis_id
    FOR UPDATE;

    IF NOT FOUND OR v_target.review_status <> 'pending' THEN
        RAISE EXCEPTION 'Pending analysis not found' USING ERRCODE = 'P0002';
    END IF;
    IF p_decision = 'approved' THEN
        IF v_target.value IS NULL
           OR v_target.value < 0
           OR v_target.value::text IN ('NaN', 'Infinity', '-Infinity')
           OR (v_target.uncertainty IS NOT NULL AND (
               v_target.uncertainty < 0
               OR v_target.uncertainty::text IN ('NaN', 'Infinity', '-Infinity')
           ))
           OR v_target.sample_date IS NULL
           OR v_target.sample_date > current_date
           OR NULLIF(btrim(v_target.lab_name), '') IS NULL
           OR NULLIF(btrim(v_target.unit), '') IS NULL
           OR NULLIF(btrim(v_target.method), '') IS NULL
           OR (v_target.energy_system IS NOT NULL AND v_target.digestibility_system <> 'not_applicable') THEN
            RAISE EXCEPTION 'Assay value, uncertainty, sample date, lab, unit and method must be valid before approval' USING ERRCODE = '22023';
        END IF;

        PERFORM 1
        FROM public.ingredient_analyses
        WHERE tenant_id = p_tenant_id
          AND lot_id = p_lot_id
          AND review_status = 'approved'
          AND superseded_at IS NULL
        FOR UPDATE;

        SELECT EXISTS (
            SELECT 1
            FROM public.ingredient_analyses
            WHERE tenant_id = p_tenant_id
              AND lot_id = p_lot_id
              AND review_status = 'approved'
              AND superseded_at IS NULL
              AND (
                  sample_date IS DISTINCT FROM v_target.sample_date
                  OR lab_name IS DISTINCT FROM v_target.lab_name
              )
        ) INTO v_cohort_mismatch;

        SELECT EXISTS (
            SELECT 1
            FROM public.ingredient_analyses
            WHERE tenant_id = p_tenant_id
              AND lot_id = p_lot_id
              AND nutrient_id = v_target.nutrient_id
              AND review_status = 'approved'
              AND superseded_at IS NULL
        ) INTO v_same_nutrient_exists;

        IF v_cohort_mismatch OR v_same_nutrient_exists THEN
            IF NOT p_replace_existing THEN
                RAISE EXCEPTION 'APPROVED_ANALYSIS_EXISTS: explicit cohort or analyte replacement confirmation required'
                    USING ERRCODE = '23505';
            END IF;

            UPDATE public.ingredient_analyses
            SET review_status = 'superseded',
                superseded_at = now(),
                review_note = concat_ws(chr(10), NULLIF(review_note, ''), CASE
                    WHEN v_cohort_mismatch THEN 'Superseded by new lot assay cohort analysis ' || p_analysis_id::text
                    ELSE 'Superseded by replacement analysis ' || p_analysis_id::text
                END)
            WHERE tenant_id = p_tenant_id
              AND lot_id = p_lot_id
              AND review_status = 'approved'
              AND superseded_at IS NULL
              AND (v_cohort_mismatch OR nutrient_id = v_target.nutrient_id);

            GET DIAGNOSTICS v_superseded_count = ROW_COUNT;
        END IF;
    END IF;

    UPDATE public.ingredient_analyses
    SET review_status = p_decision,
        reviewed_by = p_actor_user_id,
        reviewed_at = now(),
        review_note = p_review_note
    WHERE tenant_id = p_tenant_id
      AND lot_id = p_lot_id
      AND analysis_id = p_analysis_id
    RETURNING * INTO v_target;

    INSERT INTO public.audit_events (
        tenant_id, actor_user_id, event_type, object_type, object_id, event_payload
    ) VALUES (
        p_tenant_id, p_actor_user_id, 'analysis.' || p_decision,
        'ingredient_analysis', p_analysis_id::text,
        jsonb_build_object(
            'lot_id', p_lot_id,
            'nutrient_id', v_target.nutrient_id,
            'replace_existing', p_replace_existing,
            'replacement_scope', CASE WHEN v_cohort_mismatch THEN 'entire_lot_cohort' ELSE 'same_nutrient' END,
            'superseded_count', v_superseded_count,
            'sample_date', v_target.sample_date,
            'lab_name', v_target.lab_name
        )
    );

    RETURN to_jsonb(v_target);
END;
$function$;

REVOKE ALL ON FUNCTION public.adineh_review_ingredient_analysis(uuid, uuid, uuid, uuid, text, boolean, text) FROM PUBLIC;
REVOKE ALL ON FUNCTION public.adineh_review_ingredient_analysis(uuid, uuid, uuid, uuid, text, boolean, text) FROM anon, authenticated;
GRANT EXECUTE ON FUNCTION public.adineh_review_ingredient_analysis(uuid, uuid, uuid, uuid, text, boolean, text) TO service_role;
