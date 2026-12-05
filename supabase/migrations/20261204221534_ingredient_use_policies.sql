create table if not exists public.ingredient_use_policies (
  policy_id uuid primary key default gen_random_uuid(),
  ingredient_id text not null references public.ingredient_catalog(ingredient_id) on delete restrict,
  policy_version text not null check (length(btrim(policy_version)) between 1 and 80),
  source_version_id uuid not null references public.source_versions(source_version_id) on delete restrict,
  approval_status text not null default 'draft'
    check (approval_status in ('draft','reviewed','approved','blocked','superseded')),
  scope jsonb not null,
  scope_fingerprint text not null check (scope_fingerprint ~ '^[0-9a-f]{64}$'),
  min_inclusion numeric(12,9) not null check (min_inclusion between 0 and 1),
  max_inclusion numeric(12,9) not null check (max_inclusion between 0 and 1),
  evidence_locator text not null check (length(btrim(evidence_locator)) between 1 and 240),
  policy_label text not null check (length(btrim(policy_label)) between 1 and 240),
  supersedes_policy_id uuid references public.ingredient_use_policies(policy_id) on delete restrict,
  created_at timestamptz not null default now(),
  check (min_inclusion <= max_inclusion),
  check (scope ? 'species' and jsonb_typeof(scope->'species') = 'string'),
  check (scope ? 'production_class' and jsonb_typeof(scope->'production_class') = 'string'),
  check (scope ? 'strain_profile_ids' and jsonb_typeof(scope->'strain_profile_ids') = 'array'),
  check (scope ? 'sex_basis' and jsonb_typeof(scope->'sex_basis') = 'array'),
  check (scope ? 'age_day_min' and jsonb_typeof(scope->'age_day_min') = 'number'),
  check (scope ? 'age_day_max' and jsonb_typeof(scope->'age_day_max') = 'number'),
  check ((scope->>'age_day_min')::integer >= 0),
  check ((scope->>'age_day_max')::integer >= (scope->>'age_day_min')::integer),
  unique (ingredient_id, policy_version, source_version_id, scope_fingerprint)
);

create index if not exists ingredient_use_policies_lookup_idx
  on public.ingredient_use_policies (ingredient_id, approval_status, source_version_id);

alter table public.ingredient_use_policies enable row level security;
revoke all on table public.ingredient_use_policies from anon, authenticated;
grant select on table public.ingredient_use_policies to service_role;

drop policy if exists ingredient_use_policies_service_read on public.ingredient_use_policies;
create policy ingredient_use_policies_service_read
  on public.ingredient_use_policies
  for select to service_role
  using (true);
