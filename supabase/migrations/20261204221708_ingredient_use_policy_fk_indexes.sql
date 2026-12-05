create index if not exists ingredient_use_policies_source_version_idx
  on public.ingredient_use_policies (source_version_id);

create index if not exists ingredient_use_policies_supersedes_idx
  on public.ingredient_use_policies (supersedes_policy_id)
  where supersedes_policy_id is not null;
