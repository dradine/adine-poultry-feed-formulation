create index if not exists ingredient_use_policy_reviews_actor_idx
  on public.ingredient_use_policy_reviews (actor_user_id, created_at desc);
create index if not exists ingredient_use_policy_reviews_source_version_idx
  on public.ingredient_use_policy_reviews (source_version_id);
