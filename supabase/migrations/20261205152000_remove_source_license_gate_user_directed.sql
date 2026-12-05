begin;
drop policy if exists added_supplement_specs_read on public.added_supplement_specs;
create policy added_supplement_specs_read on public.added_supplement_specs for select to authenticated using (((approval_status = 'approved'::text) AND (EXISTS ( SELECT 1
   FROM source_versions sv
  WHERE ((sv.source_version_id = added_supplement_specs.source_version_id) AND (sv.approval_status = 'approved'::text)))) AND (EXISTS ( SELECT 1
   FROM strain_profile_versions spv
  WHERE ((spv.profile_version_id = added_supplement_specs.profile_version_id) AND (spv.approval_status = 'approved'::text))))));
drop policy if exists requirement_profiles_read on public.requirement_profiles;
create policy requirement_profiles_read on public.requirement_profiles for select to authenticated using (((approval_status = 'approved'::text) AND (EXISTS ( SELECT 1
   FROM source_versions sv
  WHERE ((sv.source_version_id = requirement_profiles.source_version_id) AND (sv.approval_status = 'approved'::text)))) AND (EXISTS ( SELECT 1
   FROM strain_profile_versions spv
  WHERE ((spv.profile_version_id = requirement_profiles.profile_version_id) AND (spv.approval_status = 'approved'::text))))));
drop policy if exists requirement_values_read on public.requirement_values;
create policy requirement_values_read on public.requirement_values for select to authenticated using ((EXISTS ( SELECT 1
   FROM ((requirement_profiles rp
     JOIN source_versions sv ON ((sv.source_version_id = rp.source_version_id)))
     JOIN strain_profile_versions spv ON ((spv.profile_version_id = rp.profile_version_id)))
  WHERE ((rp.requirement_profile_id = requirement_values.requirement_profile_id) AND (rp.approval_status = 'approved'::text) AND (sv.approval_status = 'approved'::text) AND (spv.approval_status = 'approved'::text)))));
CREATE OR REPLACE FUNCTION public.adineh_review_ingredient_use_policy(p_tenant_id uuid, p_actor_user_id uuid, p_policy_id uuid, p_decision text, p_review_note text)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'pg_catalog'
AS $function$
declare v_policy public.ingredient_use_policies%rowtype; v_previous public.ingredient_use_policies%rowtype;
 v_version public.source_versions%rowtype; v_review public.ingredient_use_policy_reviews%rowtype;
begin
 if p_tenant_id is null or p_actor_user_id is null or p_policy_id is null then raise exception 'Tenant, actor and policy IDs are required' using errcode='22023'; end if;
 if not private.adineh_actor_has_tenant_role(p_tenant_id,p_actor_user_id,array['owner']) then raise exception 'An active workspace owner membership is required' using errcode='42501'; end if;
 if not private.adineh_actor_is_platform_source_reviewer(p_actor_user_id) then raise exception 'Ingredient-use policy approval requires a platform source reviewer' using errcode='42501'; end if;
 if p_decision not in ('approved','blocked') then raise exception 'Decision must be approved or blocked' using errcode='22023'; end if;
 if p_review_note is null or length(btrim(p_review_note))<5 or length(p_review_note)>2000 then raise exception 'A review note of 5 to 2000 characters is required' using errcode='22023'; end if;
 select * into v_policy from public.ingredient_use_policies where policy_id=p_policy_id for update;
 if not found then raise exception 'Ingredient-use policy not found' using errcode='P0002'; end if;
 if v_policy.approval_status not in ('draft','reviewed') then raise exception 'Only draft or reviewed policies can receive a decision; create a new version instead' using errcode='23514'; end if;
 select * into v_version from public.source_versions where source_version_id=v_policy.source_version_id for update;
 if not found then raise exception 'Policy source version not found' using errcode='P0002'; end if;
 if p_decision='approved' then
  if v_version.approval_status<>'approved' or v_version.hash_scope<>'normalized_extract' or v_version.sha256 !~ '^[0-9a-fA-F]{64}$' then
   raise exception 'Policy source version must be scientifically approved and hash-pinned to a normalized extract' using errcode='23514'; end if;
  if v_policy.supersedes_policy_id is not null then
   select * into v_previous from public.ingredient_use_policies where policy_id=v_policy.supersedes_policy_id for update;
   if not found or v_previous.ingredient_id<>v_policy.ingredient_id or v_previous.approval_status<>'approved' or v_previous.scope_fingerprint<>v_policy.scope_fingerprint then
    raise exception 'Superseded policy must be approved for same ingredient and identical scope' using errcode='23514'; end if;
   update public.ingredient_use_policies set approval_status='superseded',reviewed_by=p_actor_user_id,reviewed_at=now(),
    review_note='Superseded by policy '||v_policy.policy_id::text where policy_id=v_previous.policy_id returning * into v_previous;
   insert into public.ingredient_use_policy_reviews(policy_id,tenant_id,actor_user_id,policy_version,source_version_id,scope_fingerprint,decision,review_note)
   values(v_previous.policy_id,p_tenant_id,p_actor_user_id,v_previous.policy_version,v_previous.source_version_id,v_previous.scope_fingerprint,'superseded','Superseded by policy '||v_policy.policy_id::text);
  end if;
  update public.ingredient_use_policies set approval_status='approved',reviewed_by=p_actor_user_id,reviewed_at=now(),review_note=p_review_note,approved_by=p_actor_user_id,approved_at=now()
  where policy_id=p_policy_id returning * into v_policy;
 else
  update public.ingredient_use_policies set approval_status='blocked',reviewed_by=p_actor_user_id,reviewed_at=now(),review_note=p_review_note,approved_by=null,approved_at=null
  where policy_id=p_policy_id returning * into v_policy;
 end if;
 insert into public.ingredient_use_policy_reviews(policy_id,tenant_id,actor_user_id,policy_version,source_version_id,scope_fingerprint,decision,review_note)
 values(v_policy.policy_id,p_tenant_id,p_actor_user_id,v_policy.policy_version,v_policy.source_version_id,v_policy.scope_fingerprint,p_decision,p_review_note) returning * into v_review;
 insert into public.audit_events(tenant_id,actor_user_id,event_type,object_type,object_id,event_payload)
 values(p_tenant_id,p_actor_user_id,'ingredient_use_policy.'||p_decision,'ingredient_use_policy',p_policy_id::text,
 jsonb_build_object('policy_version',v_policy.policy_version,'ingredient_id',v_policy.ingredient_id,'source_version_id',v_policy.source_version_id,
 'scope_fingerprint',v_policy.scope_fingerprint,'review_note',p_review_note));
 return jsonb_build_object('policy',to_jsonb(v_policy),'review',to_jsonb(v_review));
end;
$function$
;
CREATE OR REPLACE FUNCTION public.adineh_review_requirement_profile(p_tenant_id uuid, p_actor_user_id uuid, p_requirement_profile_id uuid, p_decision text, p_license_status text, p_review_note text)
 RETURNS jsonb
 LANGUAGE plpgsql
 SET search_path TO 'pg_catalog'
AS $function$
declare v_profile public.requirement_profiles%rowtype; v_version public.source_versions%rowtype;
 v_document public.source_documents%rowtype; v_profile_version public.strain_profile_versions%rowtype;
begin
 if not private.adineh_actor_has_tenant_role(p_tenant_id,p_actor_user_id,array['owner']) then raise exception 'An active workspace owner membership is required' using errcode='42501'; end if;
 if not private.adineh_actor_is_platform_source_reviewer(p_actor_user_id) then raise exception 'Global source approval requires a platform source reviewer' using errcode='42501'; end if;
 if p_decision not in ('approved','blocked') then raise exception 'Decision must be approved or blocked' using errcode='22023'; end if;
 select * into v_profile from public.requirement_profiles where requirement_profile_id=p_requirement_profile_id for update;
 if not found then raise exception 'Requirement profile not found' using errcode='P0002'; end if;
 select * into v_version from public.source_versions where source_version_id=v_profile.source_version_id for update;
 select * into v_document from public.source_documents where source_document_id=v_version.source_document_id for update;
 select * into v_profile_version from public.strain_profile_versions where profile_version_id=v_profile.profile_version_id for update;
 if p_decision='approved' then
  if v_version.sha256 is null or v_version.hash_scope<>'normalized_extract' then raise exception 'Source hash is not pinned to a normalized extract' using errcode='23514'; end if;
  update public.source_versions set approval_status='approved' where source_version_id=v_version.source_version_id;
  update public.strain_profile_versions set approval_status='approved' where profile_version_id=v_profile.profile_version_id;
  update public.requirement_profiles set approval_status='approved' where requirement_profile_id=p_requirement_profile_id returning * into v_profile;
 else
  update public.requirement_profiles set approval_status='blocked' where requirement_profile_id=p_requirement_profile_id returning * into v_profile;
 end if;
 select * into v_version from public.source_versions where source_version_id=v_profile.source_version_id;
 select * into v_profile_version from public.strain_profile_versions where profile_version_id=v_profile.profile_version_id;
 insert into public.audit_events(tenant_id,actor_user_id,event_type,object_type,object_id,event_payload)
 values(p_tenant_id,p_actor_user_id,'source_profile.'||p_decision,'requirement_profile',p_requirement_profile_id::text,
 jsonb_build_object('source_id',v_document.source_id,'source_version_id',v_version.source_version_id,
 'license_status','not_evaluated_user_directed','review_note',p_review_note));
 return jsonb_build_object('requirement_profile',to_jsonb(v_profile),'source_document',to_jsonb(v_document),
 'source_version',to_jsonb(v_version),'strain_profile_version',to_jsonb(v_profile_version));
end;
$function$
;
commit;
