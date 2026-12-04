alter table public.ingredient_use_policies
  add column if not exists created_by uuid references auth.users(id) on delete restrict,
  add column if not exists creation_note text;

create index if not exists ingredient_use_policies_created_by_idx
  on public.ingredient_use_policies (created_by) where created_by is not null;

alter table public.ingredient_use_policy_reviews
  drop constraint if exists ingredient_use_policy_reviews_decision_check;
alter table public.ingredient_use_policy_reviews
  add constraint ingredient_use_policy_reviews_decision_check
  check (decision in ('approved','blocked','superseded'));

create or replace function public.adineh_create_ingredient_use_policy(
  p_tenant_id uuid,
  p_actor_user_id uuid,
  p_ingredient_id text,
  p_policy_version text,
  p_source_version_id uuid,
  p_scope jsonb,
  p_scope_fingerprint text,
  p_min_inclusion numeric,
  p_max_inclusion numeric,
  p_evidence_locator text,
  p_policy_label text,
  p_creation_note text,
  p_supersedes_policy_id uuid default null
) returns jsonb
language plpgsql
security definer
set search_path=pg_catalog
as $$
declare
  v_policy public.ingredient_use_policies%rowtype;
  v_previous public.ingredient_use_policies%rowtype;
begin
  if p_tenant_id is null or p_actor_user_id is null then
    raise exception 'Tenant and actor IDs are required' using errcode='22023';
  end if;
  if not private.adineh_actor_has_tenant_role(p_tenant_id,p_actor_user_id,array['owner']) then
    raise exception 'An active workspace owner membership is required' using errcode='42501';
  end if;
  if not private.adineh_actor_is_platform_source_reviewer(p_actor_user_id) then
    raise exception 'Ingredient-use policy creation requires a platform source reviewer' using errcode='42501';
  end if;
  if p_creation_note is null or length(btrim(p_creation_note)) < 5 or length(p_creation_note) > 2000 then
    raise exception 'A creation rationale of 5 to 2000 characters is required' using errcode='22023';
  end if;
  if p_scope_fingerprint !~ '^[0-9a-f]{64}$' then
    raise exception 'Scope fingerprint must be a lowercase SHA-256 hash' using errcode='22023';
  end if;
  if p_min_inclusion < 0 or p_max_inclusion > 1 or p_min_inclusion > p_max_inclusion then
    raise exception 'Inclusion bounds must satisfy 0 <= minimum <= maximum <= 1' using errcode='22023';
  end if;
  if not exists (
    select 1 from public.ingredient_catalog
    where ingredient_id=p_ingredient_id and is_active=true
  ) then
    raise exception 'Active ingredient catalog entry not found' using errcode='P0002';
  end if;
  if not exists (
    select 1 from public.source_versions
    where source_version_id=p_source_version_id
  ) then
    raise exception 'Source version not found' using errcode='P0002';
  end if;
  if p_supersedes_policy_id is not null then
    select * into v_previous
    from public.ingredient_use_policies
    where policy_id=p_supersedes_policy_id
    for update;
    if not found or v_previous.ingredient_id<>p_ingredient_id or v_previous.approval_status<>'approved' then
      raise exception 'Superseded policy must be an approved policy for the same ingredient' using errcode='23514';
    end if;
  end if;

  insert into public.ingredient_use_policies(
    ingredient_id,policy_version,source_version_id,approval_status,scope,scope_fingerprint,
    min_inclusion,max_inclusion,evidence_locator,policy_label,supersedes_policy_id,
    created_by,creation_note
  ) values (
    p_ingredient_id,p_policy_version,p_source_version_id,'draft',p_scope,p_scope_fingerprint,
    p_min_inclusion,p_max_inclusion,p_evidence_locator,p_policy_label,p_supersedes_policy_id,
    p_actor_user_id,p_creation_note
  ) returning * into v_policy;

  insert into public.audit_events(
    tenant_id,actor_user_id,event_type,object_type,object_id,event_payload
  ) values (
    p_tenant_id,p_actor_user_id,'ingredient_use_policy.created',
    'ingredient_use_policy',v_policy.policy_id::text,
    jsonb_build_object(
      'ingredient_id',v_policy.ingredient_id,
      'policy_version',v_policy.policy_version,
      'source_version_id',v_policy.source_version_id,
      'scope_fingerprint',v_policy.scope_fingerprint,
      'supersedes_policy_id',v_policy.supersedes_policy_id,
      'creation_note',p_creation_note
    )
  );
  return to_jsonb(v_policy);
end;
$$;

revoke all on function public.adineh_create_ingredient_use_policy(
  uuid,uuid,text,text,uuid,jsonb,text,numeric,numeric,text,text,text,uuid
) from public,anon,authenticated;
grant execute on function public.adineh_create_ingredient_use_policy(
  uuid,uuid,text,text,uuid,jsonb,text,numeric,numeric,text,text,text,uuid
) to service_role;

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
  v_previous public.ingredient_use_policies%rowtype;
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

    if v_policy.supersedes_policy_id is not null then
      select * into v_previous
      from public.ingredient_use_policies
      where policy_id=v_policy.supersedes_policy_id
      for update;
      if not found or v_previous.ingredient_id<>v_policy.ingredient_id or v_previous.approval_status<>'approved' then
        raise exception 'Superseded policy must still be approved for the same ingredient' using errcode='23514';
      end if;
      update public.ingredient_use_policies
      set approval_status='superseded', reviewed_by=p_actor_user_id, reviewed_at=now(),
          review_note='Superseded by policy '||v_policy.policy_id::text
      where policy_id=v_previous.policy_id returning * into v_previous;
      insert into public.ingredient_use_policy_reviews(
        policy_id,tenant_id,actor_user_id,policy_version,source_version_id,
        scope_fingerprint,decision,review_note
      ) values (
        v_previous.policy_id,p_tenant_id,p_actor_user_id,v_previous.policy_version,
        v_previous.source_version_id,v_previous.scope_fingerprint,'superseded',
        'Superseded by policy '||v_policy.policy_id::text
      );
      insert into public.audit_events(
        tenant_id,actor_user_id,event_type,object_type,object_id,event_payload
      ) values (
        p_tenant_id,p_actor_user_id,'ingredient_use_policy.superseded',
        'ingredient_use_policy',v_previous.policy_id::text,
        jsonb_build_object('superseded_by_policy_id',v_policy.policy_id,'review_note',p_review_note)
      );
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
