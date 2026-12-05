-- v0.10.12: preserve supersession links and reviewer metadata accurately.
create or replace function public.adineh_review_ingredient_analysis(
  p_tenant_id uuid,p_actor_user_id uuid,p_lot_id uuid,p_analysis_id uuid,
  p_decision text,p_replace_existing boolean,p_review_note text
) returns jsonb
language plpgsql security invoker set search_path=pg_catalog
as $$
declare v_target public.ingredient_analyses%rowtype; v_existing public.ingredient_analyses%rowtype;
begin
  if not private.adineh_actor_has_tenant_role(p_tenant_id,p_actor_user_id,array['owner','nutritionist','lab_technician']) then
    raise exception 'Role cannot review ingredient analysis' using errcode='42501';
  end if;
  if p_decision not in ('approved','rejected') then raise exception 'Decision must be approved or rejected' using errcode='22023'; end if;
  select * into v_target from public.ingredient_analyses where tenant_id=p_tenant_id and lot_id=p_lot_id and analysis_id=p_analysis_id for update;
  if not found or v_target.review_status<>'pending' then raise exception 'Pending analysis not found' using errcode='P0002'; end if;
  if p_decision='approved' then
    select * into v_existing from public.ingredient_analyses
    where tenant_id=p_tenant_id and lot_id=p_lot_id and nutrient_id=v_target.nutrient_id
      and review_status='approved' and superseded_at is null limit 1 for update;
    if found then
      if not p_replace_existing then raise exception 'APPROVED_ANALYSIS_EXISTS: explicit replacement confirmation required' using errcode='23505'; end if;
      update public.ingredient_analyses set review_status='superseded',superseded_at=now(),reviewed_by=p_actor_user_id,
        reviewed_at=now(),review_note='Superseded by analysis '||p_analysis_id::text where analysis_id=v_existing.analysis_id;
      update public.ingredient_analyses set supersedes_analysis_id=v_existing.analysis_id where analysis_id=p_analysis_id;
    end if;
  end if;
  update public.ingredient_analyses set review_status=p_decision,reviewed_by=p_actor_user_id,reviewed_at=now(),review_note=p_review_note
  where analysis_id=p_analysis_id returning * into v_target;
  insert into public.audit_events(tenant_id,actor_user_id,event_type,object_type,object_id,event_payload)
  values(p_tenant_id,p_actor_user_id,'analysis.'||p_decision,'ingredient_analysis',p_analysis_id::text,jsonb_build_object('lot_id',p_lot_id,'nutrient_id',v_target.nutrient_id,'replace_existing',p_replace_existing,'supersedes_analysis_id',v_target.supersedes_analysis_id));
  return to_jsonb(v_target);
end;
$$;
revoke all on function public.adineh_review_ingredient_analysis(uuid,uuid,uuid,uuid,text,boolean,text) from public,anon,authenticated;
grant execute on function public.adineh_review_ingredient_analysis(uuid,uuid,uuid,uuid,text,boolean,text) to service_role;

create or replace function public.adineh_review_ingredient_lot(
  p_tenant_id uuid,p_actor_user_id uuid,p_lot_id uuid,p_decision text,p_review_note text
) returns jsonb
language plpgsql security invoker set search_path=pg_catalog
as $$
declare v_row public.ingredient_lots%rowtype;
begin
  if not private.adineh_actor_has_tenant_role(p_tenant_id,p_actor_user_id,array['owner','nutritionist','lab_technician']) then raise exception 'Role cannot verify ingredient lot' using errcode='42501'; end if;
  if p_decision not in ('verified','rejected','provisional') then raise exception 'Invalid lot decision' using errcode='22023'; end if;
  select * into v_row from public.ingredient_lots where tenant_id=p_tenant_id and lot_id=p_lot_id and deleted_at is null for update;
  if not found then raise exception 'Ingredient lot not found' using errcode='P0002'; end if;
  if p_decision='verified' and v_row.coa_document_ref is not null and v_row.coa_review_status not in ('approved','accepted') then
    raise exception 'COA must be approved before lot verification' using errcode='23514';
  end if;
  update public.ingredient_lots set status=p_decision,
    verified_by=case when p_decision='verified' then p_actor_user_id else null end,
    verified_at=case when p_decision='verified' then now() else null end,
    verification_note=p_review_note
  where tenant_id=p_tenant_id and lot_id=p_lot_id returning * into v_row;
  insert into public.audit_events(tenant_id,actor_user_id,event_type,object_type,object_id,event_payload)
  values(p_tenant_id,p_actor_user_id,'lot.'||p_decision,'ingredient_lot',p_lot_id::text,jsonb_build_object('review_note',p_review_note));
  return to_jsonb(v_row);
end;
$$;
revoke all on function public.adineh_review_ingredient_lot(uuid,uuid,uuid,text,text) from public,anon,authenticated;
grant execute on function public.adineh_review_ingredient_lot(uuid,uuid,uuid,text,text) to service_role;
