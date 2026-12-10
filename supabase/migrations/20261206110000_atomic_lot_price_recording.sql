-- Atomic, tenant-authorized price versioning for ingredient lots.
-- The backend calls this RPC with its service-role credential; the function still
-- verifies the acting user's tenant role before changing any price window.
CREATE OR REPLACE FUNCTION public.adineh_record_lot_price(
    p_tenant_id uuid,
    p_actor_user_id uuid,
    p_lot_id uuid,
    p_operation_id uuid,
    p_price_per_kg_as_fed numeric,
    p_currency text
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = pg_catalog
AS $function$
DECLARE
    v_existing public.ingredient_lot_prices%ROWTYPE;
    v_lot_id uuid;
    v_valid_from timestamptz := clock_timestamp();
    v_latest_valid_from timestamptz;
    v_inserted public.ingredient_lot_prices%ROWTYPE;
BEGIN
    IF p_tenant_id IS NULL OR p_actor_user_id IS NULL OR p_lot_id IS NULL OR p_operation_id IS NULL THEN
        RAISE EXCEPTION 'Missing required price operation identity' USING ERRCODE = '22023';
    END IF;
    IF p_price_per_kg_as_fed IS NULL
       OR p_price_per_kg_as_fed <= 0
       OR p_price_per_kg_as_fed::text IN ('NaN', 'Infinity', '-Infinity') THEN
        RAISE EXCEPTION 'Price must be strictly positive' USING ERRCODE = '22023';
    END IF;
    IF p_currency IS NULL OR p_currency NOT IN ('IRR', 'USD', 'EUR') THEN
        RAISE EXCEPTION 'Unsupported currency' USING ERRCODE = '22023';
    END IF;
    IF NOT EXISTS (
        SELECT 1
        FROM public.tenant_memberships AS membership
        WHERE membership.tenant_id = p_tenant_id
          AND membership.user_id = p_actor_user_id
          AND membership.is_active = true
          AND membership.role IN ('owner', 'nutritionist', 'farm_manager')
    ) THEN
        RAISE EXCEPTION 'Actor is not authorized to record lot prices' USING ERRCODE = '42501';
    END IF;

    SELECT * INTO v_existing
    FROM public.ingredient_lot_prices
    WHERE operation_id = p_operation_id;

    IF FOUND THEN
        IF v_existing.tenant_id <> p_tenant_id
           OR v_existing.lot_id <> p_lot_id
           OR v_existing.price_per_kg_as_fed <> p_price_per_kg_as_fed
           OR v_existing.currency <> p_currency THEN
            RAISE EXCEPTION 'Price operation id was reused with a different payload' USING ERRCODE = '23505';
        END IF;
        RETURN to_jsonb(v_existing);
    END IF;

    -- Serialize concurrent price changes for this lot before closing its active window.
    SELECT lot_id INTO v_lot_id
    FROM public.ingredient_lots
    WHERE tenant_id = p_tenant_id
      AND lot_id = p_lot_id
      AND deleted_at IS NULL
    FOR UPDATE;

    IF v_lot_id IS NULL THEN
        RAISE EXCEPTION 'Ingredient lot not found in this workspace' USING ERRCODE = 'P0002';
    END IF;

    -- Re-check the idempotency key after acquiring the lot lock. A concurrent
    -- identical request may have committed while this transaction was waiting.
    SELECT * INTO v_existing
    FROM public.ingredient_lot_prices
    WHERE operation_id = p_operation_id;

    IF FOUND THEN
        IF v_existing.tenant_id <> p_tenant_id
           OR v_existing.lot_id <> p_lot_id
           OR v_existing.price_per_kg_as_fed <> p_price_per_kg_as_fed
           OR v_existing.currency <> p_currency THEN
            RAISE EXCEPTION 'Price operation id was reused with a different payload' USING ERRCODE = '23505';
        END IF;
        RETURN to_jsonb(v_existing);
    END IF;

    SELECT max(valid_from) INTO v_latest_valid_from
    FROM public.ingredient_lot_prices
    WHERE tenant_id = p_tenant_id AND lot_id = p_lot_id;

    IF v_latest_valid_from IS NOT NULL AND v_valid_from <= v_latest_valid_from THEN
        v_valid_from := v_latest_valid_from + interval '1 microsecond';
    END IF;

    UPDATE public.ingredient_lot_prices
    SET valid_until = v_valid_from
    WHERE tenant_id = p_tenant_id
      AND lot_id = p_lot_id
      AND valid_until IS NULL
      AND valid_from < v_valid_from;

    INSERT INTO public.ingredient_lot_prices (
        tenant_id, lot_id, operation_id, price_per_kg_as_fed,
        currency, valid_from, price_source, created_by
    ) VALUES (
        p_tenant_id, p_lot_id, p_operation_id, p_price_per_kg_as_fed,
        p_currency, v_valid_from, 'user_entered', p_actor_user_id
    )
    RETURNING * INTO v_inserted;

    RETURN to_jsonb(v_inserted);
END;
$function$;

REVOKE ALL ON FUNCTION public.adineh_record_lot_price(uuid, uuid, uuid, uuid, numeric, text) FROM PUBLIC;
REVOKE ALL ON FUNCTION public.adineh_record_lot_price(uuid, uuid, uuid, uuid, numeric, text) FROM anon, authenticated;
GRANT EXECUTE ON FUNCTION public.adineh_record_lot_price(uuid, uuid, uuid, uuid, numeric, text) TO service_role;
