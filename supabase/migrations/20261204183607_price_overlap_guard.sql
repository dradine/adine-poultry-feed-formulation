-- v0.10.2: prohibit overlapping active price validity windows for the same tenant lot.
create extension if not exists btree_gist with schema extensions;

alter table public.ingredient_lot_prices
  add constraint ingredient_lot_prices_no_overlapping_validity
  exclude using gist (
    tenant_id extensions.gist_uuid_ops with =,
    lot_id extensions.gist_uuid_ops with =,
    tstzrange(valid_from, coalesce(valid_until, 'infinity'::timestamptz), '[)') with &&
  );
