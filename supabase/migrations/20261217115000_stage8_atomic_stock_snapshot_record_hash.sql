-- Atomic tenant/site/variant-bound stock snapshot.
-- One STABLE RPC statement observes a single MVCC snapshot across variants, lots,
-- inventory movements and active reservations. Procurement remains blocked until
-- separately reviewed procurement settings and supplier price evidence exist.

CREATE OR REPLACE FUNCTION public.adineh_get_inventory_stock_snapshot(
  p_tenant_id uuid,
  p_actor_user_id uuid,
  p_site_id uuid,
  p_ingredient_ids text[],
  p_variant_ids jsonb DEFAULT '{}'::jsonb
)
RETURNS jsonb
LANGUAGE plpgsql
STABLE
SECURITY DEFINER
SET search_path = pg_catalog
AS $$
DECLARE
  v_actor_role text;
  v_site_timezone text;
  v_site_today date;
  v_ingredient_id text;
  v_requested_variant uuid;
  v_variant_id uuid;
  v_variant_count integer;
  v_variant_ids jsonb := '{}'::jsonb;
  v_records jsonb := '{}'::jsonb;
  v_lots jsonb;
  v_lot record;
  v_stock numeric;
  v_available numeric;
  v_snapshot_material jsonb;
  v_snapshot_hash text;
  v_snapshot_version bigint;
  v_generated_at timestamptz := statement_timestamp();
BEGIN
  IF p_tenant_id IS NULL OR p_actor_user_id IS NULL OR p_site_id IS NULL THEN
    RAISE EXCEPTION 'Tenant, actor and inventory site are required' USING errcode = '22023';
  END IF;
  IF p_ingredient_ids IS NULL OR cardinality(p_ingredient_ids) < 1 OR cardinality(p_ingredient_ids) > 500 THEN
    RAISE EXCEPTION 'One to 500 ingredient ids are required' USING errcode = '22023';
  END IF;
  IF EXISTS (SELECT 1 FROM unnest(p_ingredient_ids) AS x WHERE x IS NULL OR btrim(x) = '') THEN
    RAISE EXCEPTION 'Ingredient ids cannot be null or blank' USING errcode = '22023';
  END IF;
  IF cardinality(p_ingredient_ids) <> (SELECT count(DISTINCT x) FROM unnest(p_ingredient_ids) AS x) THEN
    RAISE EXCEPTION 'Ingredient ids must be unique' USING errcode = '22023';
  END IF;
  IF p_variant_ids IS NULL THEN
    p_variant_ids := '{}'::jsonb;
  END IF;
  IF jsonb_typeof(p_variant_ids) <> 'object' THEN
    RAISE EXCEPTION 'Variant selection must be a JSON object' USING errcode = '22023';
  END IF;
  IF EXISTS (
    SELECT 1 FROM jsonb_object_keys(p_variant_ids) AS k
    WHERE NOT (k = ANY(p_ingredient_ids))
  ) THEN
    RAISE EXCEPTION 'Variant selection references an ingredient outside the production plan' USING errcode = '22023';
  END IF;

  SELECT membership.role INTO v_actor_role
  FROM public.tenant_memberships AS membership
  WHERE membership.tenant_id = p_tenant_id
    AND membership.user_id = p_actor_user_id
    AND membership.is_active = TRUE;

  IF NOT FOUND OR v_actor_role NOT IN ('owner','nutritionist','farm_manager') THEN
    RAISE EXCEPTION 'Inventory snapshot actor is not an authorized active tenant member'
      USING errcode = '42501';
  END IF;

  SELECT site.timezone INTO v_site_timezone
  FROM public.inventory_sites AS site
  WHERE site.tenant_id = p_tenant_id
    AND site.site_id = p_site_id
    AND site.status = 'active'
    AND site.deleted_at IS NULL;

  IF NOT FOUND THEN
    RAISE EXCEPTION 'Active tenant inventory site was not found' USING errcode = '42501';
  END IF;
  v_site_today := pg_catalog.timezone(v_site_timezone, v_generated_at)::date;

  FOREACH v_ingredient_id IN ARRAY p_ingredient_ids LOOP
    v_requested_variant := NULL;
    IF p_variant_ids ? v_ingredient_id THEN
      BEGIN
        v_requested_variant := (p_variant_ids ->> v_ingredient_id)::uuid;
      EXCEPTION WHEN invalid_text_representation THEN
        RAISE EXCEPTION 'Selected ingredient variant id is not a UUID' USING errcode = '22023';
      END;
    END IF;

    SELECT count(*), (array_agg(iv.variant_id ORDER BY iv.variant_id))[1]
      INTO v_variant_count, v_variant_id
    FROM public.ingredient_variants AS iv
    WHERE iv.tenant_id = p_tenant_id
      AND iv.ingredient_id = v_ingredient_id
      AND iv.approval_status = 'approved'
      AND iv.is_active = TRUE
      AND (v_requested_variant IS NULL OR iv.variant_id = v_requested_variant);

    IF v_variant_count <> 1 THEN
      RAISE EXCEPTION 'Ingredient % requires exactly one selected active approved variant; found %',
        v_ingredient_id, v_variant_count USING errcode = '55000';
    END IF;
    v_variant_ids := v_variant_ids || jsonb_build_object(v_ingredient_id, v_variant_id::text);

    v_lots := '[]'::jsonb;
    v_stock := 0;

    FOR v_lot IN
      SELECT
        lot.lot_id,
        lot.variant_id,
        lot.received_date,
        lot.expiry_date,
        coalesce(movement_totals.physical_kg, 0)::numeric AS physical_kg,
        coalesce(reservation_totals.reserved_kg, 0)::numeric AS reserved_kg
      FROM public.ingredient_lots AS lot
      LEFT JOIN LATERAL (
        SELECT sum(
          CASE
            WHEN movement.movement_type IN ('receipt','adjustment_in','return') THEN movement.quantity_kg
            WHEN movement.movement_type IN ('adjustment_out','consumption') THEN -movement.quantity_kg
            ELSE 0
          END
        ) AS physical_kg
        FROM public.inventory_movements AS movement
        WHERE movement.tenant_id = p_tenant_id
          AND movement.site_id = p_site_id
          AND movement.lot_id = lot.lot_id
          AND movement.occurred_at <= v_generated_at
      ) AS movement_totals ON TRUE
      LEFT JOIN LATERAL (
        SELECT sum(reservation.quantity_kg) AS reserved_kg
        FROM public.inventory_reservations AS reservation
        WHERE reservation.tenant_id = p_tenant_id
          AND reservation.site_id = p_site_id
          AND reservation.lot_id = lot.lot_id
          AND reservation.status = 'reserved'
          AND (reservation.expires_at IS NULL OR reservation.expires_at > v_generated_at)
      ) AS reservation_totals ON TRUE
      WHERE lot.tenant_id = p_tenant_id
        AND lot.ingredient_id = v_ingredient_id
        AND lot.variant_id = v_variant_id
        AND lot.status = 'verified'
        AND lot.coa_review_status = 'approved'
        AND lot.deleted_at IS NULL
      ORDER BY lot.expiry_date ASC NULLS LAST, lot.received_date ASC NULLS LAST, lot.lot_id ASC
    LOOP
      IF v_lot.received_date IS NULL OR v_lot.expiry_date IS NULL THEN
        RAISE EXCEPTION 'Verified lot % lacks received/expiry date evidence', v_lot.lot_id
          USING errcode = '23514';
      END IF;
      IF v_lot.received_date > v_site_today OR v_lot.expiry_date < v_lot.received_date THEN
        RAISE EXCEPTION 'Verified lot % has invalid date evidence', v_lot.lot_id
          USING errcode = '23514';
      END IF;
      IF v_lot.physical_kg < -0.000001 OR v_lot.reserved_kg > v_lot.physical_kg + 0.000001 THEN
        RAISE EXCEPTION 'Inventory ledger is inconsistent for lot %', v_lot.lot_id
          USING errcode = '23514';
      END IF;
      IF v_lot.expiry_date < v_site_today THEN
        IF v_lot.reserved_kg > 0.000001 THEN
          RAISE EXCEPTION 'Expired lot % still has an active reservation', v_lot.lot_id
            USING errcode = '23514';
        END IF;
        CONTINUE;
      END IF;

      v_available := greatest(v_lot.physical_kg - v_lot.reserved_kg, 0);
      v_stock := v_stock + v_available;
      v_lots := v_lots || jsonb_build_array(jsonb_build_object(
        'lot_id', v_lot.lot_id,
        'variant_id', v_variant_id,
        'quantity_kg', round(v_available, 6),
        'expires_on', v_lot.expiry_date,
        'received_on', v_lot.received_date,
        'status', 'verified'
      ));
    END LOOP;

    v_records := v_records || jsonb_build_object(
      v_ingredient_id,
      jsonb_build_object(
        'tenant_id', p_tenant_id,
        'site_id', p_site_id,
        'variant_id', v_variant_id,
        'stock_kg', round(v_stock, 6),
        'checked_date', v_site_today,
        'availability_status', CASE WHEN v_stock > 0.000001 THEN 'IN_STOCK' ELSE 'OUT_OF_STOCK' END,
        'snapshot_verified', TRUE,
        'lot_balances', v_lots,
        'procurement_settings_status', 'MISSING'
      )
    );
  END LOOP;

  v_snapshot_material := jsonb_build_object(
    'tenant_id', p_tenant_id,
    'site_id', p_site_id,
    'checked_date', v_site_today,
    'variant_ids', v_variant_ids,
    'records', v_records,
    'generated_at', v_generated_at
  );
  v_snapshot_hash := pg_catalog.encode(
    extensions.digest(pg_catalog.convert_to(v_snapshot_material::text, 'UTF8'), 'sha256'),
    'hex'
  );
  v_snapshot_version := (pg_catalog.date_part('epoch', v_generated_at) * 1000)::bigint;

  FOREACH v_ingredient_id IN ARRAY p_ingredient_ids LOOP
    v_records := pg_catalog.jsonb_set(
      v_records,
      ARRAY[v_ingredient_id],
      (v_records -> v_ingredient_id) || pg_catalog.jsonb_build_object(
        'snapshot_hash', v_snapshot_hash,
        'snapshot_version', v_snapshot_version
      ),
      TRUE
    );
  END LOOP;

  RETURN jsonb_build_object(
    'status', 'STOCK_SNAPSHOT_VERIFIED',
    'tenant_id', p_tenant_id,
    'site_id', p_site_id,
    'checked_date', v_site_today,
    'snapshot_generated_at', v_generated_at,
    'snapshot_hash', v_snapshot_hash,
    'snapshot_version', v_snapshot_version,
    'records', v_records,
    'purchase_recommendations_eligible', FALSE,
    'production_eligible', FALSE,
    'warnings', jsonb_build_array('PROCUREMENT_SETTINGS_REQUIRED','APPROVED_SUPPLIER_PRICE_REQUIRED')
  );
END;
$$;

REVOKE ALL ON FUNCTION public.adineh_get_inventory_stock_snapshot(uuid,uuid,uuid,text[],jsonb)
  FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.adineh_get_inventory_stock_snapshot(uuid,uuid,uuid,text[],jsonb)
  TO service_role;
