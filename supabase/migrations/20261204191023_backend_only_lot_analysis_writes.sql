-- v0.10.2: lot verification and analysis review must pass through authenticated backend RPCs.
-- Direct authenticated writes could otherwise bypass idempotency, append-only review state and audit events.
revoke insert, update on table public.ingredient_lots from anon, authenticated;
revoke insert on table public.ingredient_analyses from anon, authenticated;

drop policy if exists ingredient_lots_insert on public.ingredient_lots;
drop policy if exists ingredient_lots_update on public.ingredient_lots;
drop policy if exists ingredient_analyses_insert on public.ingredient_analyses;
