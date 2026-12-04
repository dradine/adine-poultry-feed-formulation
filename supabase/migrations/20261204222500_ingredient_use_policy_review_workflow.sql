alter table public.ingredient_use_policies
  add column if not exists reviewed_by uuid references auth.users(id) on delete restrict,
  add column if not exists reviewed_at timestamptz,
  add column if not exists review_note text,
  add column if not exists approved_by uuid references auth.users(id) on delete restrict,
  add column if not exists approved_at timestamptz;

create index if not exists ingredient_use_policies_reviewed_by_idx
  on public.ingredient_use_policies (reviewed_by) where reviewed_by is not null;
create index if not exists ingredient_use_policies_approved_by_idx
  on public.ingredient_use_policies (approved_by) where approved_by is not null;

create table if not exists public.ingredient_use_policy_reviews (
  review_id uuid primary key default gen_random_uuid(),
  policy_id uuid not null references public.ingredient_use_policies(policy_id) on delete restrict,
  tenant_id uuid not null references public.tenants(tenant_id) on delete restrict,
  actor_user_id uuid not null references auth.users(id) on delete restrict,
  policy_version text not null,
  source_version_id uuid not null references public.source_versions(source_version_id) on delete restrict,
  scope_fingerprint text not null check (scope_fingerprint ~ '^[0-9a-f]{64}$'),
  decision text not null check (decision in ('approved','blocked')),
  review_note text not null check (length(btrim(review_note)) >= 5),
  created_at timestamptz not null default now()
);
create index if not exists ingredient_use_policy_reviews_policy_idx
  on public.ingredient_use_policy_reviews (policy_id, created_at desc);
create index if not exists ingredient_use_policy_reviews_tenant_idx
  on public.ingredient_use_policy_reviews (tenant_id, created_at desc);

alter table public.ingredient_use_policy_reviews enable row level security;
revoke all on table public.ingredient_use_policy_reviews from anon, authenticated, service_role;
grant select on table public.ingredient_use_policy_reviews to service_role;
drop policy if exists ingredient_use_policy_reviews_service_read on public.ingredient_use_policy_reviews;
create policy ingredient_use_policy_reviews_service_read
  on public.ingredient_use_policy_reviews for select to service_role using (true);

create or replace function public.adineh_review_ingredient_use_policy(
  p_tenant_id uuid,
  p_actor_user_id uuid,
  p_policy_id uuid,
  p_decision text,
  p_review_note text
) returns jsonb
language plpgsql
security definer
set search_path=pg_catalog
as $$
declare
  v_policy public.ingredient_use_policies%rowtype;
  v_version public.source_versions%rowtype;
  v_document public.source_documents%rowtype;
  v_review public.ingredient_use_policy_reviews%rowtype;
begin
  if p_tenant_id is null or p_actor_user_id is null or p_policy_id is null then
    raise exception 'Tenant, actor and policy IDs are required' using errcode='22023';
  end if;
  if not private.adineh_actor_has_tenant_role(p_tenant_id,p_actor_user_id,array['owner']) then
    raise exception 'An active workspace owner membership is required' using errcode='42501';
  end if;
  if not private.adineh_actor_is_platform_source_reviewer(p_actor_user_id) then
    raise exception 'Ingredient-use policy approval requires a platform source reviewer' using errcode='42501';
  end if;
  if p_decision not in ('approved','blocked') then
    raise exception 'Decision must be approved or blocked' using errcode='22023';
  end if;
  if p_review_note is null or length(btrim(p_review_note)) < 5 or length(p_review_note) > 2000 then
    raise exception 'A review note of 5 to 2000 characters is required' using errcode='22023';
  end if;

  select * into v_policy
  from public.ingredient_use_policies
  where policy_id=p_policy_id
  for update;
  if not found then raise exception 'Ingredient-use policy not found' using errcode='P0002'; end if;
  if v_policy.approval_status not in ('draft','reviewed') then
    raise exception 'Only draft or reviewed policies can receive a decision; create a new version instead' using errcode='23514';
  end if;

  select * into v_version
  from public.source_versions
  where source_version_id=v_policy.source_version_id
  for update;
  if not found then raise exception 'Policy source version not found' using errcode='P0002'; end if;
  select * into v_document
  from public.source_documents
  where source_document_id=v_version.source_document_id
  for update;

  if p_decision='approved' then
    if v_version.approval_status<>'approved'
       or v_version.hash_scope<>'normalized_extract'
       or v_version.sha256 !~ '^[0-9a-fA-F]{64}$'
       or v_document.license_status not in ('commercial_permitted','public_domain') then
      raise exception 'Policy source version must be approved, hash-pinned to a normalized extract and license-cleared' using errcode='23514';
    end if;
    update public.ingredient_use_policies
    set approval_status='approved', reviewed_by=p_actor_user_id, reviewed_at=now(),
        review_note=p_review_note, approved_by=p_actor_user_id, approved_at=now()
    where policy_id=p_policy_id returning * into v_policy;
  else
    update public.ingredient_use_policies
    set approval_status='blocked', reviewed_by=p_actor_user_id, reviewed_at=now(),
        review_note=p_review_note, approved_by=null, approved_at=null
    where policy_id=p_policy_id returning * into v_policy;
  end if;

  insert into public.ingredient_use_policy_reviews(
    policy_id,tenant_id,actor_user_id,policy_version,source_version_id,
    scope_fingerprint,decision,review_note
  ) values (
    v_policy.policy_id,p_tenant_id,p_actor_user_id,v_policy.policy_version,
    v_policy.source_version_id,v_policy.scope_fingerprint,p_decision,p_review_note
  ) returning * into v_review;

  insert into public.audit_events(
    tenant_id,actor_user_id,event_type,object_type,object_id,event_payload
  ) values (
    p_tenant_id,p_actor_user_id,'ingredient_use_policy.'||p_decision,
    'ingredient_use_policy',p_policy_id::text,
    jsonb_build_object(
      'policy_version',v_policy.policy_version,
      'ingredient_id',v_policy.ingredient_id,
      'source_version_id',v_policy.source_version_id,
      'scope_fingerprint',v_policy.scope_fingerprint,
      'review_note',p_review_note
    )
  );

  return jsonb_build_object('policy',to_jsonb(v_policy),'review',to_jsonb(v_review));
end;
$$;

revoke all on function public.adineh_review_ingredient_use_policy(uuid,uuid,uuid,text,text)
  from public, anon, authenticated;
grant execute on function public.adineh_review_ingredient_use_policy(uuid,uuid,uuid,text,text)
  to service_role;
