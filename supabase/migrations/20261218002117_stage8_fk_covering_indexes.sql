-- Stage 8 performance hardening: cover child-side foreign keys used by
-- variant, lot and reservation-batch lifecycle operations.
-- These are additive indexes; no rows or constraints are changed.

CREATE INDEX IF NOT EXISTS ingredient_lots_tenant_variant_ingredient_fk_idx
  ON public.ingredient_lots (tenant_id, variant_id, ingredient_id);

CREATE INDEX IF NOT EXISTS ingredient_variants_ingredient_id_fk_idx
  ON public.ingredient_variants (ingredient_id);

CREATE INDEX IF NOT EXISTS inventory_reservation_batches_tenant_site_fk_idx
  ON public.inventory_reservation_batches (tenant_id, site_id);

CREATE INDEX IF NOT EXISTS inventory_reservation_batches_tenant_variant_ingredient_fk_idx
  ON public.inventory_reservation_batches (tenant_id, variant_id, ingredient_id);
