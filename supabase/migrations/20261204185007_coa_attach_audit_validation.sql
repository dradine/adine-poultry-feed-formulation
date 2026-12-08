-- v0.10.2: reject null COA metadata explicitly before any state transition.
create or replace function public.adineh_attach_coa_metadata(
  p_tenant_id uuid,p_actor_user_id uuid,p_lot_id uuid,
  p_object_path text,p_sha256 text,p_file_name text,p_mime_type text
) returns jsonb
language plpgsql security invoker set search_path=pg_catalog
as $$
declare v_row public.ingredient_lots%rowtype;
        v_previous_ref text;
        v_previous_sha text;
begin
  if not private.adineh_actor_has_tenant_role(p_tenant_id,p_actor_user_id,array['owner','nutritionist','lab_technician']) then
    raise exception 'Role cannot register a COA' using errcode='42501';
  end if;
  if p_object_path is null or p_sha256 is null or p_file_name is null or p_mime_type is null then
    raise exception 'COA object path, digest, file name and MIME type are required' using errcode='22023';
  end if;
  if p_sha256 !~ '^[0-9a-f]{64}$' then
    raise exception 'COA SHA-256 must be a lowercase 64-character digest' using errcode='22023';
  end if;
  if p_mime_type not in ('application/pdf','image/jpeg','image/png') then
    raise exception 'Unsupported COA MIME type' using errcode='22023';
  end if;
  if p_file_name='' or length(p_file_name)>255
     or position('/' in p_file_name)>0 or position(chr(92) in p_file_name)>0 then
    raise exception 'COA file name must be a plain file name' using errcode='22023';
  end if;
  if array_length(string_to_array(p_object_path,'/'),1)<>3
     or split_part(p_object_path,'/',1)<>p_tenant_id::text
     or split_part(p_object_path,'/',2)<>p_lot_id::text
     or split_part(p_object_path,'/',3) !~ ('^'||p_sha256||'_.+$') then
    raise exception 'COA object path must be tenant/lot/content-hash scoped' using errcode='22023';
  end if;

  select * into v_row from public.ingredient_lots
  where tenant_id=p_tenant_id and lot_id=p_lot_id and deleted_at is null
  for update;
  if not found then raise exception 'Ingredient lot not found in this workspace' using errcode='P0002'; end if;

  if v_row.coa_document_ref=p_object_path and v_row.coa_sha256=p_sha256 then
    return to_jsonb(v_row);
  end if;

  v_previous_ref:=v_row.coa_document_ref;
  v_previous_sha:=v_row.coa_sha256;
  update public.ingredient_lots set
    coa_document_ref=p_object_path,
    coa_sha256=p_sha256,
    coa_file_name=p_file_name,
    coa_mime_type=p_mime_type,
    coa_uploaded_at=now(),
    coa_review_status='pending',
    coa_reviewed_by=null,
    coa_reviewed_at=null,
    status='provisional',
    verified_by=null,
    verified_at=null,
    verification_note='New COA uploaded; review and lot verification required'
  where tenant_id=p_tenant_id and lot_id=p_lot_id
  returning * into v_row;

  insert into public.audit_events(
    tenant_id,actor_user_id,event_type,object_type,object_id,before_hash,after_hash,event_payload
  ) values (
    p_tenant_id,p_actor_user_id,'coa.uploaded','ingredient_lot',p_lot_id::text,
    v_previous_sha,p_sha256,
    jsonb_build_object('previous_object_ref',v_previous_ref,'object_ref',p_object_path,
      'file_name',p_file_name,'mime_type',p_mime_type,
      'lot_status','provisional','coa_review_status','pending')
  );
  return to_jsonb(v_row);
end;
$$;
revoke all on function public.adineh_attach_coa_metadata(uuid,uuid,uuid,text,text,text,text) from public,anon,authenticated;
grant execute on function public.adineh_attach_coa_metadata(uuid,uuid,uuid,text,text,text,text) to service_role;
