-- Prices used in operational least-cost formulation must be real, positive observations.
-- Missing prices remain NULL and are blocked by the application; zero is not a valid proxy.
ALTER TABLE public.ingredient_lot_prices
    DROP CONSTRAINT ingredient_lot_prices_price_per_kg_as_fed_check;

ALTER TABLE public.ingredient_lot_prices
    ADD CONSTRAINT ingredient_lot_prices_price_per_kg_as_fed_check
    CHECK (price_per_kg_as_fed > 0) NOT VALID;

ALTER TABLE public.ingredient_lot_prices
    VALIDATE CONSTRAINT ingredient_lot_prices_price_per_kg_as_fed_check;
