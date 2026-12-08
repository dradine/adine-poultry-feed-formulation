-- Numeric columns in PostgreSQL accept special values such as NaN and Infinity.
-- Ordinary >= 0 / > 0 checks do not reject NaN, so enforce finiteness at the database boundary.
ALTER TABLE public.ingredient_analyses
    ADD CONSTRAINT ingredient_analyses_value_finite_check
    CHECK (value IS NULL OR value::text NOT IN ('NaN', 'Infinity', '-Infinity')) NOT VALID;

ALTER TABLE public.ingredient_analyses
    ADD CONSTRAINT ingredient_analyses_uncertainty_finite_check
    CHECK (uncertainty IS NULL OR uncertainty::text NOT IN ('NaN', 'Infinity', '-Infinity')) NOT VALID;

ALTER TABLE public.ingredient_analyses
    ADD CONSTRAINT ingredient_analyses_energy_digestibility_consistency_check
    CHECK (energy_system IS NULL OR digestibility_system = 'not_applicable') NOT VALID;

ALTER TABLE public.ingredient_lot_prices
    ADD CONSTRAINT ingredient_lot_prices_price_finite_check
    CHECK (price_per_kg_as_fed::text NOT IN ('NaN', 'Infinity', '-Infinity')) NOT VALID;

ALTER TABLE public.ingredient_analyses
    VALIDATE CONSTRAINT ingredient_analyses_value_finite_check;
ALTER TABLE public.ingredient_analyses
    VALIDATE CONSTRAINT ingredient_analyses_uncertainty_finite_check;
ALTER TABLE public.ingredient_analyses
    VALIDATE CONSTRAINT ingredient_analyses_energy_digestibility_consistency_check;
ALTER TABLE public.ingredient_lot_prices
    VALIDATE CONSTRAINT ingredient_lot_prices_price_finite_check;
