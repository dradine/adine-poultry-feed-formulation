-- v0.10.9: append-only ingredient analysis ingestion and explicit review workflows.
alter table public.ingredient_analyses
  add column if not exists review_status text not null default 'pending',
  add column if not exists reviewed_by uuid references auth.users(id),
  add column if not exists reviewed_at timestamptz,
  add column if not exists review_note text,
  add column if not exists supersedes_analysis_id uuid references public.ingredient_analyses(analysis_id),
  add column if not exists superseded_at timestamptz,
  add column if not exists created_by uuid references auth.users(id) default auth.uid();

alter table public.ingredient_analyses drop constraint if exists ingredient_analyses_review_status_check;
alter table public.ingredient_analyses add constraint ingredient_analyses_review_status_check
  check (review_status = any (array['pending','approved','rejected','superseded']::text[]));
create index if not exists ingredient_analyses_lot_nutrient_review_idx
  on public.ingredient_analyses(tenant_id,lot_id,nutrient_id,review_status,sample_date desc);
create unique index if not exists ingredient_analyses_one_active_approved_idx
  on public.ingredient_analyses(tenant_id,lot_id,nutrient_id)
  where review_status='approved' and superseded_at is null;

alter table public.ingredient_lots
  add column if not exists verified_by uuid references auth.users(id),
  add column if not exists verified_at timestamptz,
  add column if not exists verification_note text;

create or replace function public.adineh_apply_ingredient_analysis_operation(
  p_tenant_id uuid,
  p_actor_user_id uuid,
  p_operation_id uuid,
  p_analysis_id uuid,
  p_base_version integer,
  p_payload jsonb
)
returns jsonb
language plpgsql
security invoker
set search_path = pg_catalog
as $$
declare
  v_existing public.sync_operations%rowtype;
  v_row public.ingredient_analyses%rowtype;
  v_result jsonb;
  v_lot_id uuid;
begin
  if p_tenant_id is null or p_actor_user_id is null or p_operation_id is null or p_analysis_id is null then
    raise exception 'Tenant, actor, operation and analysis IDs are required' using errcode='22023';
  end if;
  if p_base_version <> 0 or jsonb_typeof(p_payload) <> 'object'
     or p_payload ?| array['tenant_id','analysis_id','review_status','reviewed_by','reviewed_at','superseded_at','created_by','created_at'] then
    raise exception 'Ingredient analysis is append-only and cannot carry protected fields' using errcode='22023';
  end if;
  if not private.adineh_has_tenant_role(p_tenant_id,array['owner','nutritionist','lab_technician']) then
    raise exception 'Role cannot submit ingredient analysis' using errcode='42501';
  end if;

  select * into v_existing from public.sync_operations
  where tenant_id=p_tenant_id and operation_id=p_operation_id for update;
  if found then
    if v_existing.actor_user_id <> p_actor_user_id then
      raise exception 'Idempotency key belongs to another actor' using errcode='42501';
    end if;
    return coalesce(v_existing.response_payload,jsonb_build_object('operation_id',p_operation_id,'status',v_existing.status));
  end if;

  v_lot_id := (p_payload->>'lot_id')::uuid;
  if not exists (
    select 1 from public.ingredient_lots
    where tenant_id=p_tenant_id and lot_id=v_lot_id and deleted_at is null
  ) then
    raise exception 'Ingredient lot not found in workspace' using errcode='P0002';
  end if;
  if nullif(p_payload->>'nutrient_id','') is null
     or nullif(p_payload->>'unit','') is null
     or nullif(p_payload->>'basis','') is null
     or nullif(p_payload->>'digestibility_system','') is null
     or nullif(p_payload->>'method','') is null
     or nullif(p_payload->>'value','') is null then
    raise exception 'Analysis nutrient, value, unit, basis, digestibility system and method are required' using errcode='22023';
  end if;

  insert into public.sync_operations(
    tenant_id,operation_id,actor_user_id,device_id,entity_type,entity_id,action,base_version,payload,status
  ) values (
    p_tenant_id,p_operation_id,p_actor_user_id,nullif(p_payload->>'device_id',''),
    'ingredient_analysis',p_analysis_id,'upsert',0,p_payload,'received'
  );

  insert into public.ingredient_analyses as t(
    analysis_id,tenant_id,lot_id,nutrient_id,value,unit,basis,digestibility_system,
    energy_system,method,lab_name,uncertainty,sample_date,source_version_id,
    review_status,created_by
  ) values (
    p_analysis_id,p_tenant_id,v_lot_id,p_payload->>'nutrient_id',
    (p_payload->>'value')::numeric,p_payload->>'unit',p_payload->>'basis',
    p_payload->>'digestibility_system',nullif(p_payload->>'energy_system',''),
    p_payload->>'method',nullif(p_payload->>'lab_name',''),
    nullif(p_payload->>'uncertainty','')::numeric,
    nullif(p_payload->>'sample_date','')::date,
    nullif(p_payload->>'source_version_id','')::uuid,'pending',p_actor_user_id
  ) returning * into v_row;

  v_result := jsonb_build_object(
    'operation_id',p_operation_id,'entity_id',p_analysis_id,'status','applied',
    'server_record',to_jsonb(v_row),'current_version',1
  );
  update public.sync_operations set status='applied',response_payload=v_result,processed_at=now()
  where tenant_id=p_tenant_id and operation_id=p_operation_id;
  insert into public.audit_events(tenant_id,actor_user_id,event_type,object_type,object_id,event_payload)
  values(p_tenant_id,p_actor_user_id,'sync.upsert','ingredient_analysis',p_analysis_id::text,
    jsonb_build_object('operation_id',p_operation_id,'review_status','pending'));
  return v_result;
end;
$$;
revoke all on function public.adineh_apply_ingredient_analysis_operation(uuid,uuid,uuid,uuid,integer,jsonb) from public,anon,authenticated;
grant execute on function public.adineh_apply_ingredient_analysis_operation(uuid,uuid,uuid,uuid,integer,jsonb) to service_role;

create or replace function public.adineh_review_ingredient_analysis(
  p_tenant_id uuid,p_actor_user_id uuid,p_lot_id uuid,p_analysis_id uuid,
  p_decision text,p_replace_existing boolean,p_review_note text
) returns jsonb
language plpgsql security invoker set search_path=pg_catalog
as $$
declare v_target public.ingredient_analyses%rowtype; v_existing public.ingredient_analyses%rowtype;
begin
  if not private.adineh_has_tenant_role(p_tenant_id,array['owner','nutritionist','lab_technician']) then
    raise exception 'Role cannot review ingredient analysis' using errcode='42501';
  end if;
  if p_decision not in ('approved','rejected') then
    raise exception 'Decision must be approved or rejected' using errcode='22023';
  end if;
  select * into v_target from public.ingredient_analyses
  where tenant_id=p_tenant_id and lot_id=p_lot_id and analysis_id=p_analysis_id for update;
  if not found or v_target.review_status <> 'pending' then
    raise exception 'Pending analysis not found' using errcode='P0002';
  end if;
  if p_decision='approved' then
    select * into v_existing from public.ingredient_analyses
    where tenant_id=p_tenant_id and lot_id=p_lot_id and nutrient_id=v_target.nutrient_id
      and review_status='approved' and superseded_at is null
    limit 1 for update;
    if found then
      if not p_replace_existing then
        raise exception 'APPROVED_ANALYSIS_EXISTS: explicit replacement confirmation required' using errcode='23505';
      end if;
      update public.ingredient_analyses set review_status='superseded',superseded_at=now(),
        reviewed_by=p_actor_user_id,reviewed_at=now(),review_note='Superseded by analysis '||p_analysis_id::text
      where analysis_id=v_existing.analysis_id;
    end if;
  end if;
  update public.ingredient_analyses set review_status=p_decision,reviewed_by=p_actor_user_id,
    reviewed_at=now(),review_note=p_review_note
  where analysis_id=p_analysis_id returning * into v_target;
  insert into public.audit_events(tenant_id,actor_user_id,event_type,object_type,object_id,event_payload)
  values(p_tenant_id,p_actor_user_id,'analysis.'||p_decision,'ingredient_analysis',p_analysis_id::text,
    jsonb_build_object('lot_id',p_lot_id,'nutrient_id',v_target.nutrient_id,'replace_existing',p_replace_existing));
  return to_jsonb(v_target);
end;
$$;
revoke all on function public.adineh_review_ingredient_analysis(uuid,uuid,uuid,uuid,text,boolean,text) from public,anon,authenticated;
grant execute on function public.adineh_review_ingredient_analysis(uuid,uuid,uuid,uuid,text,boolean,text) to service_role;

create or replace function public.adineh_review_lot_coa(
  p_tenant_id uuid,p_actor_user_id uuid,p_lot_id uuid,p_decision text,p_review_note text
) returns jsonb
language plpgsql security invoker set search_path=pg_catalog
as $$
declare v_row public.ingredient_lots%rowtype;
begin
  if not private.adineh_has_tenant_role(p_tenant_id,array['owner','nutritionist','lab_technician']) then
    raise exception 'Role cannot review COA' using errcode='42501';
  end if;
  if p_decision not in ('approved','rejected') then raise exception 'Invalid COA decision' using errcode='22023'; end if;
  update public.ingredient_lots set coa_review_status=p_decision,coa_reviewed_by=p_actor_user_id,
    coa_reviewed_at=now(),verification_note=coalesce(p_review_note,verification_note)
  where tenant_id=p_tenant_id and lot_id=p_lot_id and deleted_at is null
    and coa_document_ref is not null and coa_sha256 is not null
  returning * into v_row;
  if not found then raise exception 'COA document is not registered for this lot' using errcode='P0002'; end if;
  insert into public.audit_events(tenant_id,actor_user_id,event_type,object_type,object_id,event_payload)
  values(p_tenant_id,p_actor_user_id,'coa.'||p_decision,'ingredient_lot',p_lot_id::text,jsonb_build_object('review_note',p_review_note));
  return to_jsonb(v_row);
end;
$$;
revoke all on function public.adineh_review_lot_coa(uuid,uuid,uuid,text,text) from public,anon,authenticated;
grant execute on function public.adineh_review_lot_coa(uuid,uuid,uuid,text,text) to service_role;

create or replace function public.adineh_review_ingredient_lot(
  p_tenant_id uuid,p_actor_user_id uuid,p_lot_id uuid,p_decision text,p_review_note text
) returns jsonb
language plpgsql security invoker set search_path=pg_catalog
as $$
declare v_row public.ingredient_lots%rowtype;
begin
  if not private.adineh_has_tenant_role(p_tenant_id,array['owner','nutritionist','lab_technician']) then
    raise exception 'Role cannot verify ingredient lot' using errcode='42501';
  end if;
  if p_decision not in ('verified','rejected','provisional') then raise exception 'Invalid lot decision' using errcode='22023'; end if;
  select * into v_row from public.ingredient_lots
  where tenant_id=p_tenant_id and lot_id=p_lot_id and deleted_at is null for update;
  if not found then raise exception 'Ingredient lot not found' using errcode='P0002'; end if;
  if p_decision='verified' and v_row.coa_document_ref is not null and v_row.coa_review_status <> 'approved' then
    raise exception 'COA must be approved before lot verification' using errcode='23514';
  end if;
  update public.ingredient_lots set status=p_decision,verified_by=p_actor_user_id,
    verified_at=now(),verification_note=p_review_note
  where tenant_id=p_tenant_id and lot_id=p_lot_id returning * into v_row;
  insert into public.audit_events(tenant_id,actor_user_id,event_type,object_type,object_id,event_payload)
  values(p_tenant_id,p_actor_user_id,'lot.'||p_decision,'ingredient_lot',p_lot_id::text,jsonb_build_object('review_note',p_review_note));
  return to_jsonb(v_row);
end;
$$;
revoke all on function public.adineh_review_ingredient_lot(uuid,uuid,uuid,text,text) from public,anon,authenticated;
grant execute on function public.adineh_review_ingredient_lot(uuid,uuid,uuid,text,text) to service_role;
