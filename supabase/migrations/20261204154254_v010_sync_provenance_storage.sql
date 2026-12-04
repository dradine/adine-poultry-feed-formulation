-- v0.10.1: source-aware requirements, offline sync, COA storage, immutable run metadata.
-- Additive migration only. Existing v0.9.1 migration is not modified.

alter table public.source_versions
  add column if not exists hash_scope text not null default 'source_document'
  check (hash_scope in ('source_document','normalized_extract','source_metadata'));

alter table public.requirement_profiles
  add column if not exists market_weight_min_g numeric,
  add column if not exists market_weight_max_g numeric,
  add column if not exists market_class text,
  add column if not exists priority integer not null default 100,
  add column if not exists source_selection_note text;

alter table public.requirement_values
  add column if not exists phase_code text,
  add column if not exists constraint_role text not null default 'constraint'
    check (constraint_role in ('constraint','target','reference_only'));

alter table public.ingredient_lots
  add column if not exists coa_sha256 text
    check (coa_sha256 is null or coa_sha256 ~ '^[0-9a-fA-F]{64}$'),
  add column if not exists coa_file_name text,
  add column if not exists coa_mime_type text,
  add column if not exists coa_uploaded_at timestamptz,
  add column if not exists coa_review_status text not null default 'not_submitted'
    check (coa_review_status in ('not_submitted','pending','accepted','rejected')),
  add column if not exists coa_reviewed_by uuid references auth.users(id),
  add column if not exists coa_reviewed_at timestamptz;

alter table public.engine_runs
  add column if not exists output_snapshot_hash text
    check (output_snapshot_hash is null or output_snapshot_hash ~ '^[0-9a-fA-F]{64}$'),
  add column if not exists source_manifest jsonb not null default '[]'::jsonb,
  add column if not exists validation_snapshot jsonb not null default '{}'::jsonb,
  add column if not exists solver_name text,
  add column if not exists solver_version text;

alter table public.formula_candidates
  add column if not exists candidate_hash text
    check (candidate_hash is null or candidate_hash ~ '^[0-9a-fA-F]{64}$'),
  add column if not exists validation_status text not null default 'not_validated'
    check (validation_status in ('not_validated','valid','invalid','blocked')),
  add column if not exists validation_report jsonb not null default '{}'::jsonb,
  add column if not exists release_blockers text[] not null default array[]::text[];

create table if not exists public.ration_drafts (
  draft_id uuid primary key,
  tenant_id uuid not null references public.tenants(tenant_id) on delete restrict,
  draft_name text not null check (length(btrim(draft_name)) between 1 and 120),
  strain_profile_id text not null references public.strain_profiles(strain_profile_id) on delete restrict,
  profile_version_id uuid references public.strain_profile_versions(profile_version_id) on delete restrict,
  age_day integer not null check (age_day between 0 and 70),
  sex_basis text not null check (sex_basis in ('male','female','as_hatched','mixed','unknown')),
  phase_code text not null,
  target_market_weight_g numeric check (target_market_weight_g is null or target_market_weight_g > 0),
  payload jsonb not null default '{}'::jsonb,
  record_version integer not null default 1 check (record_version > 0),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  deleted_at timestamptz,
  unique (tenant_id, draft_id)
);

create trigger ration_drafts_touch_version
before update on public.ration_drafts
for each row execute function private.touch_record_version();

alter table public.sync_operations drop constraint if exists sync_operations_entity_type_check;
alter table public.sync_operations add constraint sync_operations_entity_type_check
  check (entity_type in ('ingredient_lot','flock','feed_mill_constraint','ration_draft'));

alter table public.ration_drafts enable row level security;
drop policy if exists ration_drafts_read on public.ration_drafts;
create policy ration_drafts_read on public.ration_drafts for select to authenticated
  using (private.adineh_is_tenant_member(tenant_id));

-- The browser never creates a tenant by invoking a SECURITY DEFINER function.
-- Only the trusted backend service-role credential may execute this SECURITY INVOKER RPC.
drop function if exists public.create_tenant_for_current_user(text);
create or replace function public.adineh_create_tenant(p_user_id uuid, p_tenant_name text)
returns uuid
language plpgsql
security invoker
set search_path = pg_catalog
as $$
declare
  v_tenant_id uuid;
begin
  if p_user_id is null then
    raise exception 'User id is required' using errcode = '22023';
  end if;
  if p_tenant_name is null or length(btrim(p_tenant_name)) < 2 or length(btrim(p_tenant_name)) > 120 then
    raise exception 'Workspace name must contain 2 to 120 characters' using errcode = '22023';
  end if;
  insert into public.tenants (tenant_name)
  values (btrim(p_tenant_name))
  returning tenant_id into v_tenant_id;
  insert into public.tenant_memberships (tenant_id, user_id, role)
  values (v_tenant_id, p_user_id, 'owner');
  return v_tenant_id;
end;
$$;
revoke all on function public.adineh_create_tenant(uuid,text) from public, anon, authenticated;
grant execute on function public.adineh_create_tenant(uuid,text) to service_role;

-- Atomic, idempotent sync RPC. It is an invoker function and is executable only by service_role.
create or replace function public.adineh_apply_sync_batch(
  p_tenant_id uuid,
  p_actor_user_id uuid,
  p_operations jsonb
)
returns jsonb
language plpgsql
security invoker
set search_path = pg_catalog
as $$
declare
  v_op jsonb;
  v_payload jsonb;
  v_operation_id uuid;
  v_entity_id uuid;
  v_entity_type text;
  v_action text;
  v_base_version integer;
  v_device_id text;
  v_existing public.sync_operations%rowtype;
  v_record jsonb;
  v_result jsonb;
  v_results jsonb := '[]'::jsonb;
  v_now timestamptz := pg_catalog.now();
begin
  if p_tenant_id is null or p_actor_user_id is null then
    raise exception 'Tenant and actor are required' using errcode = '22023';
  end if;
  if jsonb_typeof(p_operations) <> 'array' or jsonb_array_length(p_operations) < 1
     or jsonb_array_length(p_operations) > 100 then
    raise exception 'Sync batch must contain 1 to 100 operations' using errcode = '22023';
  end if;

  for v_op in select value from jsonb_array_elements(p_operations)
  loop
    v_operation_id := (v_op->>'operation_id')::uuid;
    v_entity_id := (v_op->>'entity_id')::uuid;
    v_entity_type := v_op->>'entity_type';
    v_action := v_op->>'action';
    v_base_version := (v_op->>'base_version')::integer;
    v_device_id := nullif(v_op->>'device_id','');
    v_payload := coalesce(v_op->'payload','{}'::jsonb);

    if v_operation_id is null or v_entity_id is null or v_base_version < 0
       or v_action not in ('upsert','delete')
       or v_entity_type not in ('ingredient_lot','flock','feed_mill_constraint','ration_draft') then
      raise exception 'Invalid sync operation envelope' using errcode = '22023';
    end if;
    if jsonb_typeof(v_payload) <> 'object'
       or v_payload ?| array['tenant_id','record_version','deleted_at','created_at','updated_at'] then
      raise exception 'Invalid or protected sync payload fields' using errcode = '22023';
    end if;

    select * into v_existing
    from public.sync_operations
    where tenant_id = p_tenant_id and operation_id = v_operation_id;

    if found then
      if v_existing.actor_user_id <> p_actor_user_id then
        raise exception 'Idempotency key already belongs to another actor' using errcode = '42501';
      end if;
      v_results := v_results || jsonb_build_array(coalesce(
        v_existing.response_payload,
        jsonb_build_object('operation_id',v_operation_id,'status',v_existing.status)
      ));
      continue;
    end if;

    insert into public.sync_operations (
      tenant_id, operation_id, actor_user_id, device_id, entity_type,
      entity_id, action, base_version, payload, status
    ) values (
      p_tenant_id, v_operation_id, p_actor_user_id, v_device_id, v_entity_type,
      v_entity_id, v_action, v_base_version, v_payload, 'received'
    );

    v_record := null;

    if v_entity_type = 'ingredient_lot' then
      if v_action = 'delete' then
        update public.ingredient_lots t set deleted_at = v_now
        where t.tenant_id = p_tenant_id and t.lot_id = v_entity_id
          and t.record_version = v_base_version and t.deleted_at is null
        returning to_jsonb(t) into v_record;
      elsif v_base_version = 0 then
        if v_payload ?| array['status','coa_review_status','coa_reviewed_by','coa_reviewed_at'] then
          if coalesce(v_payload->>'status','unverified') not in ('unverified','provisional')
             or coalesce(v_payload->>'coa_review_status','not_submitted') <> 'not_submitted' then
            raise exception 'Lot verification must be performed by an authorized review workflow' using errcode = '42501';
          end if;
        end if;
        insert into public.ingredient_lots as t (
          lot_id, tenant_id, ingredient_id, supplier_name, supplier_item_code,
          lot_code, origin_country, sample_id, dry_matter_fraction, coa_document_ref, status
        ) values (
          v_entity_id, p_tenant_id, v_payload->>'ingredient_id',
          v_payload->>'supplier_name', v_payload->>'supplier_item_code',
          v_payload->>'lot_code', v_payload->>'origin_country', v_payload->>'sample_id',
          nullif(v_payload->>'dry_matter_fraction','')::numeric,
          v_payload->>'coa_document_ref', coalesce(v_payload->>'status','unverified')
        ) returning to_jsonb(t) into v_record;
      else
        update public.ingredient_lots t set
          supplier_name = case when v_payload ? 'supplier_name' then v_payload->>'supplier_name' else t.supplier_name end,
          supplier_item_code = case when v_payload ? 'supplier_item_code' then v_payload->>'supplier_item_code' else t.supplier_item_code end,
          origin_country = case when v_payload ? 'origin_country' then v_payload->>'origin_country' else t.origin_country end,
          sample_id = case when v_payload ? 'sample_id' then v_payload->>'sample_id' else t.sample_id end,
          dry_matter_fraction = case when v_payload ? 'dry_matter_fraction' then nullif(v_payload->>'dry_matter_fraction','')::numeric else t.dry_matter_fraction end,
          coa_document_ref = case when v_payload ? 'coa_document_ref' then v_payload->>'coa_document_ref' else t.coa_document_ref end
        where t.tenant_id = p_tenant_id and t.lot_id = v_entity_id
          and t.record_version = v_base_version and t.deleted_at is null
        returning to_jsonb(t) into v_record;
      end if;

    elsif v_entity_type = 'flock' then
      if v_action = 'delete' then
        update public.flocks t set deleted_at = v_now
        where t.tenant_id = p_tenant_id and t.flock_id = v_entity_id
          and t.record_version = v_base_version and t.deleted_at is null
        returning to_jsonb(t) into v_record;
      elsif v_base_version = 0 then
        insert into public.flocks as t (
          flock_id, tenant_id, profile_version_id, flock_name, placement_date,
          sex_basis, target_market_weight_g, status
        ) values (
          v_entity_id, p_tenant_id, (v_payload->>'profile_version_id')::uuid,
          v_payload->>'flock_name', nullif(v_payload->>'placement_date','')::date,
          v_payload->>'sex_basis', nullif(v_payload->>'target_market_weight_g','')::numeric,
          coalesce(v_payload->>'status','active')
        ) returning to_jsonb(t) into v_record;
      else
        update public.flocks t set
          profile_version_id = case when v_payload ? 'profile_version_id' then (v_payload->>'profile_version_id')::uuid else t.profile_version_id end,
          flock_name = case when v_payload ? 'flock_name' then v_payload->>'flock_name' else t.flock_name end,
          placement_date = case when v_payload ? 'placement_date' then nullif(v_payload->>'placement_date','')::date else t.placement_date end,
          sex_basis = case when v_payload ? 'sex_basis' then v_payload->>'sex_basis' else t.sex_basis end,
          target_market_weight_g = case when v_payload ? 'target_market_weight_g' then nullif(v_payload->>'target_market_weight_g','')::numeric else t.target_market_weight_g end,
          status = case when v_payload ? 'status' then v_payload->>'status' else t.status end
        where t.tenant_id = p_tenant_id and t.flock_id = v_entity_id
          and t.record_version = v_base_version and t.deleted_at is null
        returning to_jsonb(t) into v_record;
      end if;

    elsif v_entity_type = 'feed_mill_constraint' then
      if v_action = 'delete' then
        update public.feed_mill_constraints t set deleted_at = v_now
        where t.tenant_id = p_tenant_id and t.mill_constraint_id = v_entity_id
          and t.record_version = v_base_version and t.deleted_at is null
        returning to_jsonb(t) into v_record;
      elsif v_base_version = 0 then
        if coalesce(v_payload->>'status','unverified') <> 'unverified' then
          raise exception 'Mill constraints require independent verification' using errcode = '42501';
        end if;
        insert into public.feed_mill_constraints as t (
          mill_constraint_id, tenant_id, mill_name, batch_size_kg, min_inclusion_pct,
          max_inclusion_pct, max_ingredients, constraint_version, status
        ) values (
          v_entity_id, p_tenant_id, v_payload->>'mill_name',
          nullif(v_payload->>'batch_size_kg','')::numeric,
          coalesce(v_payload->'min_inclusion_pct','{}'::jsonb),
          coalesce(v_payload->'max_inclusion_pct','{}'::jsonb),
          nullif(v_payload->>'max_ingredients','')::integer,
          v_payload->>'constraint_version', 'unverified'
        ) returning to_jsonb(t) into v_record;
      else
        update public.feed_mill_constraints t set
          mill_name = case when v_payload ? 'mill_name' then v_payload->>'mill_name' else t.mill_name end,
          batch_size_kg = case when v_payload ? 'batch_size_kg' then nullif(v_payload->>'batch_size_kg','')::numeric else t.batch_size_kg end,
          min_inclusion_pct = case when v_payload ? 'min_inclusion_pct' then v_payload->'min_inclusion_pct' else t.min_inclusion_pct end,
          max_inclusion_pct = case when v_payload ? 'max_inclusion_pct' then v_payload->'max_inclusion_pct' else t.max_inclusion_pct end,
          max_ingredients = case when v_payload ? 'max_ingredients' then nullif(v_payload->>'max_ingredients','')::integer else t.max_ingredients end,
          constraint_version = case when v_payload ? 'constraint_version' then v_payload->>'constraint_version' else t.constraint_version end
        where t.tenant_id = p_tenant_id and t.mill_constraint_id = v_entity_id
          and t.record_version = v_base_version and t.deleted_at is null
        returning to_jsonb(t) into v_record;
      end if;

    elsif v_entity_type = 'ration_draft' then
      if v_action = 'delete' then
        update public.ration_drafts t set deleted_at = v_now
        where t.tenant_id = p_tenant_id and t.draft_id = v_entity_id
          and t.record_version = v_base_version and t.deleted_at is null
        returning to_jsonb(t) into v_record;
      elsif v_base_version = 0 then
        insert into public.ration_drafts as t (
          draft_id, tenant_id, draft_name, strain_profile_id, profile_version_id,
          age_day, sex_basis, phase_code, target_market_weight_g, payload
        ) values (
          v_entity_id, p_tenant_id, v_payload->>'draft_name',
          v_payload->>'strain_profile_id', nullif(v_payload->>'profile_version_id','')::uuid,
          (v_payload->>'age_day')::integer, v_payload->>'sex_basis',
          v_payload->>'phase_code', nullif(v_payload->>'target_market_weight_g','')::numeric,
          coalesce(v_payload->'payload','{}'::jsonb)
        ) returning to_jsonb(t) into v_record;
      else
        update public.ration_drafts t set
          draft_name = case when v_payload ? 'draft_name' then v_payload->>'draft_name' else t.draft_name end,
          profile_version_id = case when v_payload ? 'profile_version_id' then nullif(v_payload->>'profile_version_id','')::uuid else t.profile_version_id end,
          age_day = case when v_payload ? 'age_day' then (v_payload->>'age_day')::integer else t.age_day end,
          sex_basis = case when v_payload ? 'sex_basis' then v_payload->>'sex_basis' else t.sex_basis end,
          phase_code = case when v_payload ? 'phase_code' then v_payload->>'phase_code' else t.phase_code end,
          target_market_weight_g = case when v_payload ? 'target_market_weight_g' then nullif(v_payload->>'target_market_weight_g','')::numeric else t.target_market_weight_g end,
          payload = case when v_payload ? 'payload' then v_payload->'payload' else t.payload end
        where t.tenant_id = p_tenant_id and t.draft_id = v_entity_id
          and t.record_version = v_base_version and t.deleted_at is null
        returning to_jsonb(t) into v_record;
      end if;
    end if;

    if v_record is null then
      if v_entity_type = 'ingredient_lot' then
        select to_jsonb(t) into v_record from public.ingredient_lots t
        where t.tenant_id = p_tenant_id and t.lot_id = v_entity_id;
      elsif v_entity_type = 'flock' then
        select to_jsonb(t) into v_record from public.flocks t
        where t.tenant_id = p_tenant_id and t.flock_id = v_entity_id;
      elsif v_entity_type = 'feed_mill_constraint' then
        select to_jsonb(t) into v_record from public.feed_mill_constraints t
        where t.tenant_id = p_tenant_id and t.mill_constraint_id = v_entity_id;
      else
        select to_jsonb(t) into v_record from public.ration_drafts t
        where t.tenant_id = p_tenant_id and t.draft_id = v_entity_id;
      end if;
      v_result := jsonb_build_object(
        'operation_id',v_operation_id,'entity_id',v_entity_id,
        'status','conflict','server_record',v_record,
        'current_version',coalesce((v_record->>'record_version')::integer,0)
      );
      update public.sync_operations set status='conflict', response_payload=v_result, processed_at=v_now
      where tenant_id=p_tenant_id and operation_id=v_operation_id;
    else
      v_result := jsonb_build_object(
        'operation_id',v_operation_id,'entity_id',v_entity_id,
        'status','applied','server_record',v_record,
        'current_version',coalesce((v_record->>'record_version')::integer,1)
      );
      update public.sync_operations set status='applied', response_payload=v_result, processed_at=v_now
      where tenant_id=p_tenant_id and operation_id=v_operation_id;
      insert into public.audit_events (
        tenant_id, actor_user_id, event_type, object_type, object_id, event_payload
      ) values (
        p_tenant_id, p_actor_user_id, 'sync.' || v_action, v_entity_type, v_entity_id::text,
        jsonb_build_object('operation_id',v_operation_id,'base_version',v_base_version,
                           'current_version',coalesce((v_record->>'record_version')::integer,1))
      );
    end if;
    v_results := v_results || jsonb_build_array(v_result);
  end loop;

  return v_results;
end;
$$;
revoke all on function public.adineh_apply_sync_batch(uuid,uuid,jsonb) from public, anon, authenticated;
grant execute on function public.adineh_apply_sync_batch(uuid,uuid,jsonb) to service_role;

-- Private COA object storage: object path must start with tenant UUID / lot UUID.
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('ingredient-coa','ingredient-coa',false,10485760,
        array['application/pdf','image/jpeg','image/png'])
on conflict (id) do update set
  public=false, file_size_limit=10485760,
  allowed_mime_types=array['application/pdf','image/jpeg','image/png'];

drop policy if exists ingredient_coa_read on storage.objects;
create policy ingredient_coa_read on storage.objects for select to authenticated
  using (
    bucket_id='ingredient-coa'
    and private.adineh_is_tenant_member(((storage.foldername(name))[1])::uuid)
  );
drop policy if exists ingredient_coa_insert on storage.objects;
create policy ingredient_coa_insert on storage.objects for insert to authenticated
  with check (
    bucket_id='ingredient-coa'
    and private.adineh_has_tenant_role(((storage.foldername(name))[1])::uuid,
      array['owner','nutritionist','lab_technician'])
  );
drop policy if exists ingredient_coa_update on storage.objects;
create policy ingredient_coa_update on storage.objects for update to authenticated
  using (
    bucket_id='ingredient-coa'
    and private.adineh_has_tenant_role(((storage.foldername(name))[1])::uuid,
      array['owner','nutritionist','lab_technician'])
  )
  with check (
    bucket_id='ingredient-coa'
    and private.adineh_has_tenant_role(((storage.foldername(name))[1])::uuid,
      array['owner','nutritionist','lab_technician'])
  );

-- Cover every FK used by tenant-scoped lookups and deletes.
create index if not exists audit_events_actor_idx on public.audit_events(actor_user_id);
create index if not exists audit_events_tenant_idx on public.audit_events(tenant_id);
create index if not exists engine_runs_engine_version_idx on public.engine_runs(engine_version_id);
create index if not exists flock_observations_tenant_flock_idx on public.flock_observations(tenant_id,flock_id);
create index if not exists flocks_profile_version_idx on public.flocks(profile_version_id);
create index if not exists formula_candidates_approved_by_idx on public.formula_candidates(approved_by);
create index if not exists formula_candidates_tenant_engine_idx on public.formula_candidates(tenant_id,engine_run_id);
create index if not exists formula_lines_ingredient_idx on public.formula_lines(ingredient_id);
create index if not exists formula_lines_tenant_candidate_idx on public.formula_lines(tenant_id,formula_candidate_id);
create index if not exists formula_lines_tenant_lot_idx on public.formula_lines(tenant_id,lot_id);
create index if not exists ingredient_analyses_nutrient_idx on public.ingredient_analyses(nutrient_id);
create index if not exists ingredient_analyses_source_version_idx on public.ingredient_analyses(source_version_id);
create index if not exists ingredient_analyses_tenant_lot_idx on public.ingredient_analyses(tenant_id,lot_id);
create index if not exists ingredient_lots_ingredient_idx on public.ingredient_lots(ingredient_id);
create index if not exists model_parameters_model_idx on public.model_parameters(model_id);
create index if not exists model_parameters_profile_version_idx on public.model_parameters(profile_version_id);
create index if not exists model_parameters_source_version_idx on public.model_parameters(source_version_id);
create index if not exists requirement_profiles_profile_version_idx on public.requirement_profiles(profile_version_id);
create index if not exists requirement_profiles_source_version_idx on public.requirement_profiles(source_version_id);
create index if not exists requirement_values_nutrient_idx on public.requirement_values(nutrient_id);
create index if not exists requirement_values_profile_idx on public.requirement_values(requirement_profile_id);
create index if not exists strain_profile_versions_source_version_idx on public.strain_profile_versions(source_version_id);
create index if not exists strain_profiles_proxy_source_idx on public.strain_profiles(proxy_source_profile_id);
create index if not exists sync_operations_actor_idx on public.sync_operations(actor_user_id);
create index if not exists ration_drafts_tenant_updated_idx on public.ration_drafts(tenant_id,updated_at desc);

drop policy if exists memberships_read_self on public.tenant_memberships;
create policy memberships_read_self on public.tenant_memberships for select to authenticated
  using (user_id = (select auth.uid()));
