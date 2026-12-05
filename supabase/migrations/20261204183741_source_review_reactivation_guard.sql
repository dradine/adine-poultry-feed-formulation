-- v0.10.2: a superseded source/profile version must never be reactivated by review.
create or replace function public.adineh_review_requirement_profile(
  p_tenant_id uuid,p_actor_user_id uuid,p_requirement_profile_id uuid,
  p_decision text,p_license_status text,p_review_note text
) returns jsonb
language plpgsql security invoker set search_path=pg_catalog
as $$
declare v_profile public.requirement_profiles%rowtype;
        v_version public.source_versions%rowtype;
        v_document public.source_documents%rowtype;
        v_profile_version public.strain_profile_versions%rowtype;
begin
  if not private.adineh_actor_has_tenant_role(p_tenant_id,p_actor_user_id,array['owner']) then
    raise exception 'Only a workspace owner may approve global source profiles' using errcode='42501';
  end if;
  if p_decision not in ('approved','blocked') then raise exception 'Decision must be approved or blocked' using errcode='22023'; end if;
  if p_license_status is not null and p_license_status not in ('unknown','research_only','non_commercial','commercial_permitted','public_domain') then
    raise exception 'Invalid source license status' using errcode='22023';
  end if;
  select * into v_profile from public.requirement_profiles where requirement_profile_id=p_requirement_profile_id for update;
  if not found then raise exception 'Requirement profile not found' using errcode='P0002'; end if;
  select * into v_version from public.source_versions where source_version_id=v_profile.source_version_id for update;
  select * into v_document from public.source_documents where source_document_id=v_version.source_document_id for update;
  select * into v_profile_version from public.strain_profile_versions where profile_version_id=v_profile.profile_version_id for update;

  if p_license_status is not null then
    update public.source_documents set license_status=p_license_status
    where source_document_id=v_document.source_document_id returning * into v_document;
  end if;

  if p_decision='approved' then
    if v_version.approval_status='superseded' or v_profile_version.approval_status='superseded' then
      raise exception 'Superseded source or strain-profile versions cannot be reactivated' using errcode='23514';
    end if;
    if nullif(btrim(p_review_note),'') is null then
      raise exception 'A documented review note is required for source approval' using errcode='22023';
    end if;
    if v_document.license_status='unknown' then
      raise exception 'License classification is required before source approval' using errcode='23514';
    end if;
    if v_version.sha256 is null or v_version.hash_scope<>'normalized_extract' then
      raise exception 'Source hash is not pinned to a normalized extract' using errcode='23514';
    end if;
    update public.source_versions set approval_status='approved'
    where source_version_id=v_version.source_version_id;
    update public.strain_profile_versions set approval_status='approved'
    where profile_version_id=v_profile.profile_version_id;
    update public.requirement_profiles set approval_status='approved'
    where requirement_profile_id=p_requirement_profile_id returning * into v_profile;
  else
    update public.requirement_profiles set approval_status='blocked'
    where requirement_profile_id=p_requirement_profile_id returning * into v_profile;
  end if;

  select * into v_version from public.source_versions where source_version_id=v_profile.source_version_id;
  select * into v_profile_version from public.strain_profile_versions where profile_version_id=v_profile.profile_version_id;
  insert into public.audit_events(tenant_id,actor_user_id,event_type,object_type,object_id,event_payload)
  values(p_tenant_id,p_actor_user_id,'source_profile.'||p_decision,'requirement_profile',p_requirement_profile_id::text,
    jsonb_build_object('source_id',v_document.source_id,'source_version_id',v_version.source_version_id,
      'license_status',v_document.license_status,'review_note',p_review_note));
  return jsonb_build_object('requirement_profile',to_jsonb(v_profile),'source_document',to_jsonb(v_document),
    'source_version',to_jsonb(v_version),'strain_profile_version',to_jsonb(v_profile_version));
end;
$$;
revoke all on function public.adineh_review_requirement_profile(uuid,uuid,uuid,text,text,text) from public,anon,authenticated;
grant execute on function public.adineh_review_requirement_profile(uuid,uuid,uuid,text,text,text) to service_role;
