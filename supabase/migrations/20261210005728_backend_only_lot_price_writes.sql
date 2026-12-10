-- All lot-price writes must pass through the tenant-authorized, idempotent backend RPC.
-- The browser uses POST /v1/ingredients/lots/{lot_id}/price; it never inserts directly.
REVOKE INSERT ON TABLE public.ingredient_lot_prices FROM anon, authenticated;
DROP POLICY IF EXISTS ingredient_lot_prices_insert ON public.ingredient_lot_prices;
