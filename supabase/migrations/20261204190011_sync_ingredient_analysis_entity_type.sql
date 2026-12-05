-- v0.10.3: allow the append-only ingredient-analysis sync RPC to record its operation.
alter table public.sync_operations
  drop constraint if exists sync_operations_entity_type_check;

alter table public.sync_operations
  add constraint sync_operations_entity_type_check
  check (entity_type = any (array[
    'ingredient_lot',
    'ingredient_analysis',
    'flock',
    'feed_mill_constraint',
    'ration_draft'
  ]::text[]));
