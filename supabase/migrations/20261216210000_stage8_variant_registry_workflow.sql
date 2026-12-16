
-- Explicit reviewer assignment and controlled draft revisions.
alter table public.ingredient_variants
  add column if not exists reviewer_assigned_to uuid,
  add column if not exists reviewer_assigned_by uuid,
  add column if not exists reviewer_assigned_at timestamptz;


-- Stage 8.4: auditable ingredient-variant authoring, independent review and evidence-backed lot binding.
-- No legacy lot is auto-bound. All write RPCs are service_role-only and validate the human actor's tenant role.

alter table public.ingredient_lots
  add column if not exists variant_binding_provenance jsonb;

alter table public.ingredient_lots
  drop constraint if exists ingredient_lots_variant_binding_provenance_object;
alter table public.ingredient_lots
  add constraint ingredient_lots_variant_binding_provenance_object
  check (variant_binding_provenance is null or (
    jsonb_typeof(variant_binding_provenance) = 'object'
    and variant_binding_provenance <> '{}'::jsonb
    and coalesce(variant_binding_provenance->>'source_id','') <> ''
    and coalesce(variant_binding_provenance->>'source_hash','') ~ '^[0-9a-fA-F]{64}

create table if not exists public.ingredient_variant_events (
  event_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references public.tenants(tenant_id) on delete restrict,
  variant_id uuid not null,
  operation_id uuid not null,
  actor_user_id uuid not null,
  event_type text not null check (event_type in ('created','updated','approved','blocked','superseded','lot_bound')),
  payload jsonb not null default '{}'::jsonb check (jsonb_typeof(payload) = 'object'),
  created_at timestamptz not null default now(),
  constraint ingredient_variant_events_tenant_operation_unique unique (tenant_id, operation_id),
  constraint ingredient_variant_events_variant_fk foreign key (tenant_id, variant_id)
    references public.ingredient_variants(tenant_id, variant_id) on delete restrict
);

alter table public.ingredient_variant_events
  drop constraint if exists ingredient_variant_events_event_type_check;
alter table public.ingredient_variant_events
  add constraint ingredient_variant_events_event_type_check
  check (event_type in ('created','updated','reviewer_assigned','approved','blocked','superseded','lot_bound'));

create index if not exists ingredient_variant_events_tenant_variant_idx
  on public.ingredient_variant_events(tenant_id, variant_id, created_at);

alter table public.ingredient_variant_events enable row level security;
alter table public.ingredient_variant_events force row level security;
drop policy if exists ingredient_variant_events_tenant_read on public.ingredient_variant_events;
create policy ingredient_variant_events_tenant_read on public.ingredient_variant_events
  for select to authenticated using (private.adineh_is_tenant_member(tenant_id));
grant select on public.ingredient_variant_events to authenticated;
grant all on public.ingredient_variant_events to service_role;

create or replace function private.adineh_reject_ingredient_variant_event_mutation()
returns trigger
language plpgsql
set search_path = pg_catalog
as $function$
begin
  raise exception 'Ingredient variant events are immutable; append a new event'
    using errcode = '55000';
end;
$function$;
revoke all on function private.adineh_reject_ingredient_variant_event_mutation() from public,anon,authenticated,service_role;
drop trigger if exists ingredient_variant_events_immutable on public.ingredient_variant_events;
create trigger ingredient_variant_events_immutable
before update or delete on public.ingredient_variant_events
for each row execute function private.adineh_reject_ingredient_variant_event_mutation();


create or replace function public.adineh_create_ingredient_variant(
  p_tenant_id uuid, p_actor_user_id uuid, p_operation_id uuid,
  p_ingredient_id text, p_variant_code text, p_variant_name text,
  p_specification jsonb, p_source_provenance jsonb
) returns jsonb
language plpgsql security definer set search_path = pg_catalog
as $function$
declare v_variant public.ingredient_variants%rowtype; v_event public.ingredient_variant_events%rowtype;
begin
  if not private.adineh_actor_has_tenant_role(p_tenant_id,p_actor_user_id,array['owner','nutritionist']::text[]) then
    raise exception 'Variant author is not authorized for this tenant' using errcode='42501';
  end if;
  if p_operation_id is null or p_ingredient_id is null or p_variant_code !~ '^[A-Z0-9][A-Z0-9._-]{0,63}$'
     or p_variant_name is null or length(btrim(p_variant_name)) not between 2 and 160
     or jsonb_typeof(p_specification) is distinct from 'object' or jsonb_typeof(p_source_provenance) is distinct from 'object'
     or coalesce(p_source_provenance->>'source_id','') = ''
     or coalesce(p_source_provenance->>'source_version','') = ''
     or coalesce(p_source_provenance->>'source_hash','') !~ '^[0-9a-fA-F]{64}$'
     or coalesce(p_source_provenance->>'locator','') = ''
     or coalesce(p_source_provenance->>'evidence_class','') not in
       ('COA','laboratory','breeder_recommendation','literature_prior','farm_observation','user_entered')
     or coalesce(p_source_provenance->>'license_status','unknown') not in
       ('unknown','research_only','non_commercial','commercial_permitted','public_domain') then
    raise exception 'Variant fields or source provenance are invalid' using errcode='22023';
  end if;
  perform pg_advisory_xact_lock(hashtextextended(p_tenant_id::text||':'||p_operation_id::text,0));
  select * into v_event from public.ingredient_variant_events
    where tenant_id=p_tenant_id and operation_id=p_operation_id for update;
  if found then
    if v_event.actor_user_id=p_actor_user_id and v_event.event_type='created'
       and v_event.payload->>'ingredient_id'=p_ingredient_id
       and v_event.payload->>'variant_code'=p_variant_code then
      select * into v_variant from public.ingredient_variants
        where tenant_id=p_tenant_id and variant_id=v_event.variant_id;
      if v_variant.variant_name=btrim(p_variant_name) and v_variant.specification=p_specification
         and v_variant.source_provenance=p_source_provenance then
        return jsonb_build_object('variant',to_jsonb(v_variant),'idempotent_replay',true);
      end if;
      raise exception 'Variant create idempotency key was reused with different input' using errcode='23505';
    end if;
    raise exception 'Variant operation idempotency key collision' using errcode='23505';
  end if;
  insert into public.ingredient_variants(
    tenant_id,ingredient_id,variant_code,variant_name,specification,source_provenance,
    approval_status,is_active,created_by
  ) values (
    p_tenant_id,p_ingredient_id,p_variant_code,btrim(p_variant_name),p_specification,p_source_provenance,
    'draft',true,p_actor_user_id
  ) returning * into v_variant;
  insert into public.ingredient_variant_events(tenant_id,variant_id,operation_id,actor_user_id,event_type,payload)
  values(p_tenant_id,v_variant.variant_id,p_operation_id,p_actor_user_id,'created',
    jsonb_build_object('ingredient_id',p_ingredient_id,'variant_code',p_variant_code));
  return jsonb_build_object('variant',to_jsonb(v_variant),'idempotent_replay',false);
end;
$function$;



create or replace function public.adineh_update_ingredient_variant_draft(
  p_tenant_id uuid, p_actor_user_id uuid, p_variant_id uuid, p_operation_id uuid,
  p_variant_name text, p_specification jsonb, p_source_provenance jsonb
) returns jsonb
language plpgsql security definer set search_path = pg_catalog
as $function$
declare
  v_variant public.ingredient_variants%rowtype;
  v_event public.ingredient_variant_events%rowtype;
begin
  if not private.adineh_actor_has_tenant_role(p_tenant_id,p_actor_user_id,array['owner','nutritionist']::text[]) then
    raise exception 'Variant editor is not authorized for this tenant' using errcode='42501';
  end if;
  if p_variant_id is null or p_operation_id is null
     or length(btrim(coalesce(p_variant_name,''))) not between 2 and 160
     or jsonb_typeof(p_specification) is distinct from 'object'
     or jsonb_typeof(p_source_provenance) is distinct from 'object'
     or coalesce(p_source_provenance->>'source_id','')=''
     or coalesce(p_source_provenance->>'source_version','')=''
     or coalesce(p_source_provenance->>'source_hash','') !~ '^[0-9a-fA-F]{64}$'
     or coalesce(p_source_provenance->>'locator','')=''
     or coalesce(p_source_provenance->>'evidence_class','') not in
       ('COA','laboratory','breeder_recommendation','literature_prior','farm_observation','user_entered')
     or coalesce(p_source_provenance->>'license_status','unknown') not in
       ('unknown','research_only','non_commercial','commercial_permitted','public_domain') then
    raise exception 'Variant draft fields or source provenance are invalid' using errcode='22023';
  end if;
  perform pg_advisory_xact_lock(hashtextextended(p_tenant_id::text||':'||p_operation_id::text,0));
  select * into v_event from public.ingredient_variant_events
    where tenant_id=p_tenant_id and operation_id=p_operation_id for update;
  if found then
    if v_event.variant_id=p_variant_id and v_event.actor_user_id=p_actor_user_id
       and v_event.event_type='updated'
       and v_event.payload->>'variant_name'=btrim(p_variant_name)
       and v_event.payload->'specification'=p_specification
       and v_event.payload->'source_provenance'=p_source_provenance then
      select * into v_variant from public.ingredient_variants
        where tenant_id=p_tenant_id and variant_id=p_variant_id;
      return jsonb_build_object('variant',to_jsonb(v_variant),'idempotent_replay',true);
    end if;
    raise exception 'Variant update idempotency key collision' using errcode='23505';
  end if;
  select * into v_variant from public.ingredient_variants
    where tenant_id=p_tenant_id and variant_id=p_variant_id for update;
  if not found then raise exception 'Variant not found for tenant' using errcode='P0002'; end if;
  if v_variant.created_by<>p_actor_user_id or v_variant.approval_status<>'draft'
     or not v_variant.is_active then
    raise exception 'Only the original author may edit an active draft variant' using errcode='42501';
  end if;
  update public.ingredient_variants set variant_name=btrim(p_variant_name),
    specification=p_specification,source_provenance=p_source_provenance,updated_at=now()
    where tenant_id=p_tenant_id and variant_id=p_variant_id returning * into v_variant;
  insert into public.ingredient_variant_events(tenant_id,variant_id,operation_id,actor_user_id,event_type,payload)
  values(p_tenant_id,p_variant_id,p_operation_id,p_actor_user_id,'updated',
    jsonb_build_object('variant_name',btrim(p_variant_name),'specification',p_specification,'source_provenance',p_source_provenance));
  return jsonb_build_object('variant',to_jsonb(v_variant),'idempotent_replay',false);
end;
$function$;

create or replace function public.adineh_assign_ingredient_variant_reviewer(
  p_tenant_id uuid, p_actor_user_id uuid, p_variant_id uuid, p_reviewer_user_id uuid,
  p_operation_id uuid, p_assignment_note text
) returns jsonb
language plpgsql security definer set search_path = pg_catalog
as $function$
declare
  v_variant public.ingredient_variants%rowtype;
  v_event public.ingredient_variant_events%rowtype;
begin
  if not private.adineh_actor_has_tenant_role(p_tenant_id,p_actor_user_id,array['owner']::text[]) then
    raise exception 'Only a tenant owner may assign a variant reviewer' using errcode='42501';
  end if;
  if p_variant_id is null or p_reviewer_user_id is null or p_operation_id is null
     or length(btrim(coalesce(p_assignment_note,''))) < 8 then
    raise exception 'Reviewer assignment input is invalid' using errcode='22023';
  end if;
  if not private.adineh_actor_has_tenant_role(p_tenant_id,p_reviewer_user_id,array['owner','nutritionist']::text[]) then
    raise exception 'Assigned reviewer is not an authorized tenant reviewer' using errcode='42501';
  end if;
  perform pg_advisory_xact_lock(hashtextextended(p_tenant_id::text||':'||p_operation_id::text,0));
  select * into v_event from public.ingredient_variant_events
    where tenant_id=p_tenant_id and operation_id=p_operation_id for update;
  if found then
    if v_event.variant_id=p_variant_id and v_event.actor_user_id=p_actor_user_id
       and v_event.event_type='reviewer_assigned'
       and v_event.payload->>'reviewer_user_id'=p_reviewer_user_id::text
       and v_event.payload->>'assignment_note'=btrim(p_assignment_note) then
      select * into v_variant from public.ingredient_variants
        where tenant_id=p_tenant_id and variant_id=p_variant_id;
      return jsonb_build_object('variant',to_jsonb(v_variant),'idempotent_replay',true);
    end if;
    raise exception 'Reviewer assignment idempotency key collision' using errcode='23505';
  end if;
  select * into v_variant from public.ingredient_variants
    where tenant_id=p_tenant_id and variant_id=p_variant_id for update;
  if not found then raise exception 'Variant not found for tenant' using errcode='P0002'; end if;
  if v_variant.approval_status<>'draft' or not v_variant.is_active
     or v_variant.created_by=p_reviewer_user_id then
    raise exception 'Reviewer must be independent of the author and variant must be an active draft' using errcode='23514';
  end if;
  update public.ingredient_variants set reviewer_assigned_to=p_reviewer_user_id,
    reviewer_assigned_by=p_actor_user_id,reviewer_assigned_at=now(),updated_at=now()
    where tenant_id=p_tenant_id and variant_id=p_variant_id returning * into v_variant;
  insert into public.ingredient_variant_events(tenant_id,variant_id,operation_id,actor_user_id,event_type,payload)
  values(p_tenant_id,p_variant_id,p_operation_id,p_actor_user_id,'reviewer_assigned',
    jsonb_build_object('reviewer_user_id',p_reviewer_user_id,'assignment_note',btrim(p_assignment_note)));
  return jsonb_build_object('variant',to_jsonb(v_variant),'idempotent_replay',false);
end;
$function$;

create or replace function public.adineh_review_ingredient_variant(
  p_tenant_id uuid, p_actor_user_id uuid, p_variant_id uuid, p_operation_id uuid,
  p_decision text, p_review_note text
) returns jsonb
language plpgsql security definer set search_path = pg_catalog
as $function$
declare
  v_variant public.ingredient_variants%rowtype;
  v_event public.ingredient_variant_events%rowtype;
  v_event_type text;
begin
  if not private.adineh_actor_has_tenant_role(p_tenant_id,p_actor_user_id,array['owner','nutritionist']::text[]) then
    raise exception 'Variant reviewer is not authorized for this tenant' using errcode='42501';
  end if;
  if p_operation_id is null or p_variant_id is null or p_decision not in ('approve','block','supersede')
     or length(btrim(coalesce(p_review_note,''))) < 8 then
    raise exception 'Variant review input is invalid' using errcode='22023';
  end if;
  perform pg_advisory_xact_lock(hashtextextended(p_tenant_id::text||':'||p_operation_id::text,0));
  select * into v_event from public.ingredient_variant_events
    where tenant_id=p_tenant_id and operation_id=p_operation_id for update;
  if found then
    if v_event.variant_id=p_variant_id and v_event.actor_user_id=p_actor_user_id
       and v_event.payload->>'decision'=p_decision
       and v_event.payload->>'review_note'=btrim(p_review_note) then
      select * into v_variant from public.ingredient_variants
        where tenant_id=p_tenant_id and variant_id=p_variant_id;
      return jsonb_build_object('variant',to_jsonb(v_variant),'idempotent_replay',true);
    end if;
    raise exception 'Variant review idempotency key collision' using errcode='23505';
  end if;
  select * into v_variant from public.ingredient_variants
    where tenant_id=p_tenant_id and variant_id=p_variant_id for update;
  if not found then raise exception 'Variant not found for tenant' using errcode='P0002'; end if;
  if v_variant.created_by=p_actor_user_id then
    raise exception 'Variant author cannot review or approve their own variant' using errcode='42501';
  end if;
  if v_variant.reviewer_assigned_to is null or v_variant.reviewer_assigned_to<>p_actor_user_id then
    raise exception 'Variant review must be performed by the assigned independent reviewer' using errcode='42501';
  end if;
  if v_variant.approval_status not in ('draft','reviewed') or not v_variant.is_active then
    raise exception 'Only active draft/reviewed variants can be reviewed' using errcode='23514';
  end if;
  if p_decision='approve' then
    update public.ingredient_variants set approval_status='approved',reviewed_by=p_actor_user_id,
      reviewed_at=now(),updated_at=now() where tenant_id=p_tenant_id and variant_id=p_variant_id returning * into v_variant;
    v_event_type:='approved';
  elsif p_decision='block' then
    update public.ingredient_variants set approval_status='blocked',reviewed_by=p_actor_user_id,
      reviewed_at=now(),updated_at=now() where tenant_id=p_tenant_id and variant_id=p_variant_id returning * into v_variant;
    v_event_type:='blocked';
  else
    update public.ingredient_variants set approval_status='superseded',is_active=false,
      reviewed_by=p_actor_user_id,reviewed_at=now(),updated_at=now()
      where tenant_id=p_tenant_id and variant_id=p_variant_id returning * into v_variant;
    v_event_type:='superseded';
  end if;
  insert into public.ingredient_variant_events(tenant_id,variant_id,operation_id,actor_user_id,event_type,payload)
  values(p_tenant_id,p_variant_id,p_operation_id,p_actor_user_id,v_event_type,
    jsonb_build_object('decision',p_decision,'review_note',btrim(p_review_note)));
  return jsonb_build_object('variant',to_jsonb(v_variant),'idempotent_replay',false);
end;
$function$;

create or replace function public.adineh_bind_ingredient_lot_variant(
  p_tenant_id uuid, p_actor_user_id uuid, p_lot_id uuid, p_variant_id uuid,
  p_operation_id uuid, p_binding_provenance jsonb
) returns jsonb
language plpgsql security definer set search_path = pg_catalog
as $function$
declare
  v_lot public.ingredient_lots%rowtype;
  v_variant public.ingredient_variants%rowtype;
  v_event public.ingredient_variant_events%rowtype;
begin
  if not private.adineh_actor_has_tenant_role(p_tenant_id,p_actor_user_id,array['owner','nutritionist','farm_manager']::text[]) then
    raise exception 'Lot binding actor is not authorized for this tenant' using errcode='42501';
  end if;
  if p_operation_id is null or p_lot_id is null or p_variant_id is null
     or jsonb_typeof(p_binding_provenance) is distinct from 'object'
     or coalesce(p_binding_provenance->>'source_id','')=''
     or coalesce(p_binding_provenance->>'source_hash','') !~ '^[0-9a-fA-F]{64}$'
     or coalesce(p_binding_provenance->>'evidence_class','') not in ('COA','laboratory','user_entered')
     or coalesce(p_binding_provenance->>'locator','')='' then
    raise exception 'Lot binding evidence is invalid' using errcode='22023';
  end if;
  perform pg_advisory_xact_lock(hashtextextended(p_tenant_id::text||':'||p_operation_id::text,0));
  select * into v_event from public.ingredient_variant_events
    where tenant_id=p_tenant_id and operation_id=p_operation_id for update;
  if found then
    if v_event.event_type='lot_bound' and v_event.actor_user_id=p_actor_user_id
       and v_event.payload->>'lot_id'=p_lot_id::text
       and v_event.payload->>'variant_id'=p_variant_id::text
       and v_event.payload->'binding_provenance'=p_binding_provenance then
      select * into v_lot from public.ingredient_lots where tenant_id=p_tenant_id and lot_id=p_lot_id;
      return jsonb_build_object('lot_id',p_lot_id,'variant_id',p_variant_id,'idempotent_replay',true);
    end if;
    raise exception 'Lot binding idempotency key collision' using errcode='23505';
  end if;
  select * into v_variant from public.ingredient_variants
    where tenant_id=p_tenant_id and variant_id=p_variant_id
      and approval_status='approved' and is_active for share;
  if not found then raise exception 'Only an active approved variant can be bound to a lot' using errcode='23514'; end if;
  select * into v_lot from public.ingredient_lots
    where tenant_id=p_tenant_id and lot_id=p_lot_id and deleted_at is null for update;
  if not found then raise exception 'Lot not found for tenant' using errcode='P0002'; end if;
  if v_lot.ingredient_id<>v_variant.ingredient_id or v_lot.status<>'verified'
     or v_lot.coa_review_status<>'approved' then
    raise exception 'Lot ingredient, verification or COA status does not match approved variant' using errcode='23514';
  end if;
  if v_lot.variant_id is not null then
    raise exception 'Lot is already bound; variant evidence bindings are immutable' using errcode='23514';
  end if;
  update public.ingredient_lots set variant_id=p_variant_id,variant_binding_provenance=p_binding_provenance
    where tenant_id=p_tenant_id and lot_id=p_lot_id returning * into v_lot;
  insert into public.ingredient_variant_events(tenant_id,variant_id,operation_id,actor_user_id,event_type,payload)
  values(p_tenant_id,p_variant_id,p_operation_id,p_actor_user_id,'lot_bound',
    jsonb_build_object('lot_id',p_lot_id,'binding_provenance',p_binding_provenance));
  return jsonb_build_object('lot_id',p_lot_id,'variant_id',p_variant_id,'idempotent_replay',false);
end;
$function$;

revoke all on function public.adineh_create_ingredient_variant(uuid,uuid,uuid,text,text,text,jsonb,jsonb) from public,anon,authenticated;
revoke all on function public.adineh_update_ingredient_variant_draft(uuid,uuid,uuid,uuid,text,jsonb,jsonb) from public,anon,authenticated;
revoke all on function public.adineh_assign_ingredient_variant_reviewer(uuid,uuid,uuid,uuid,uuid,text) from public,anon,authenticated;
revoke all on function public.adineh_review_ingredient_variant(uuid,uuid,uuid,uuid,text,text) from public,anon,authenticated;
revoke all on function public.adineh_bind_ingredient_lot_variant(uuid,uuid,uuid,uuid,uuid,jsonb) from public,anon,authenticated;
grant execute on function public.adineh_create_ingredient_variant(uuid,uuid,uuid,text,text,text,jsonb,jsonb) to service_role;
grant execute on function public.adineh_update_ingredient_variant_draft(uuid,uuid,uuid,uuid,text,jsonb,jsonb) to service_role;
grant execute on function public.adineh_assign_ingredient_variant_reviewer(uuid,uuid,uuid,uuid,uuid,text) to service_role;
grant execute on function public.adineh_review_ingredient_variant(uuid,uuid,uuid,uuid,text,text) to service_role;
grant execute on function public.adineh_bind_ingredient_lot_variant(uuid,uuid,uuid,uuid,uuid,jsonb) to service_role;

    and coalesce(variant_binding_provenance->>'locator','') <> ''
    and coalesce(variant_binding_provenance->>'evidence_class','') in ('COA','laboratory')
  ));
alter table public.ingredient_lots
  drop constraint if exists ingredient_lots_variant_binding_evidence_pair;
alter table public.ingredient_lots
  add constraint ingredient_lots_variant_binding_evidence_pair
  check ((variant_id is null and variant_binding_provenance is null)
      or (variant_id is not null and variant_binding_provenance is not null));

create table if not exists public.ingredient_variant_events (
  event_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references public.tenants(tenant_id) on delete restrict,
  variant_id uuid not null,
  operation_id uuid not null,
  actor_user_id uuid not null,
  event_type text not null check (event_type in ('created','updated','approved','blocked','superseded','lot_bound')),
  payload jsonb not null default '{}'::jsonb check (jsonb_typeof(payload) = 'object'),
  created_at timestamptz not null default now(),
  constraint ingredient_variant_events_tenant_operation_unique unique (tenant_id, operation_id),
  constraint ingredient_variant_events_variant_fk foreign key (tenant_id, variant_id)
    references public.ingredient_variants(tenant_id, variant_id) on delete restrict
);

alter table public.ingredient_variant_events
  drop constraint if exists ingredient_variant_events_event_type_check;
alter table public.ingredient_variant_events
  add constraint ingredient_variant_events_event_type_check
  check (event_type in ('created','updated','reviewer_assigned','approved','blocked','superseded','lot_bound'));

create index if not exists ingredient_variant_events_tenant_variant_idx
  on public.ingredient_variant_events(tenant_id, variant_id, created_at);

alter table public.ingredient_variant_events enable row level security;
alter table public.ingredient_variant_events force row level security;
drop policy if exists ingredient_variant_events_tenant_read on public.ingredient_variant_events;
create policy ingredient_variant_events_tenant_read on public.ingredient_variant_events
  for select to authenticated using (private.adineh_is_tenant_member(tenant_id));
grant select on public.ingredient_variant_events to authenticated;
grant all on public.ingredient_variant_events to service_role;

create or replace function public.adineh_create_ingredient_variant(
  p_tenant_id uuid, p_actor_user_id uuid, p_operation_id uuid,
  p_ingredient_id text, p_variant_code text, p_variant_name text,
  p_specification jsonb, p_source_provenance jsonb
) returns jsonb
language plpgsql security definer set search_path = pg_catalog
as $function$
declare v_variant public.ingredient_variants%rowtype; v_event public.ingredient_variant_events%rowtype;
begin
  if not private.adineh_actor_has_tenant_role(p_tenant_id,p_actor_user_id,array['owner','nutritionist']::text[]) then
    raise exception 'Variant author is not authorized for this tenant' using errcode='42501';
  end if;
  if p_operation_id is null or p_ingredient_id is null or p_variant_code !~ '^[A-Z0-9][A-Z0-9._-]{0,63}$'
     or p_variant_name is null or length(btrim(p_variant_name)) not between 2 and 160
     or jsonb_typeof(p_specification) is distinct from 'object' or jsonb_typeof(p_source_provenance) is distinct from 'object'
     or coalesce(p_source_provenance->>'source_id','') = ''
     or coalesce(p_source_provenance->>'source_version','') = ''
     or coalesce(p_source_provenance->>'source_hash','') !~ '^[0-9a-fA-F]{64}$'
     or coalesce(p_source_provenance->>'locator','') = ''
     or coalesce(p_source_provenance->>'evidence_class','') not in
       ('COA','laboratory','breeder_recommendation','literature_prior','farm_observation','user_entered')
     or coalesce(p_source_provenance->>'license_status','unknown') not in
       ('unknown','research_only','non_commercial','commercial_permitted','public_domain') then
    raise exception 'Variant fields or source provenance are invalid' using errcode='22023';
  end if;
  perform pg_advisory_xact_lock(hashtextextended(p_tenant_id::text||':'||p_operation_id::text,0));
  select * into v_event from public.ingredient_variant_events
    where tenant_id=p_tenant_id and operation_id=p_operation_id for update;
  if found then
    if v_event.actor_user_id=p_actor_user_id and v_event.event_type='created'
       and v_event.payload->>'ingredient_id'=p_ingredient_id
       and v_event.payload->>'variant_code'=p_variant_code then
      select * into v_variant from public.ingredient_variants
        where tenant_id=p_tenant_id and variant_id=v_event.variant_id;
      if v_variant.variant_name=btrim(p_variant_name) and v_variant.specification=p_specification
         and v_variant.source_provenance=p_source_provenance then
        return jsonb_build_object('variant',to_jsonb(v_variant),'idempotent_replay',true);
      end if;
      raise exception 'Variant create idempotency key was reused with different input' using errcode='23505';
    end if;
    raise exception 'Variant operation idempotency key collision' using errcode='23505';
  end if;
  insert into public.ingredient_variants(
    tenant_id,ingredient_id,variant_code,variant_name,specification,source_provenance,
    approval_status,is_active,created_by
  ) values (
    p_tenant_id,p_ingredient_id,p_variant_code,btrim(p_variant_name),p_specification,p_source_provenance,
    'draft',true,p_actor_user_id
  ) returning * into v_variant;
  insert into public.ingredient_variant_events(tenant_id,variant_id,operation_id,actor_user_id,event_type,payload)
  values(p_tenant_id,v_variant.variant_id,p_operation_id,p_actor_user_id,'created',
    jsonb_build_object('ingredient_id',p_ingredient_id,'variant_code',p_variant_code));
  return jsonb_build_object('variant',to_jsonb(v_variant),'idempotent_replay',false);
end;
$function$;



create or replace function public.adineh_update_ingredient_variant_draft(
  p_tenant_id uuid, p_actor_user_id uuid, p_variant_id uuid, p_operation_id uuid,
  p_variant_name text, p_specification jsonb, p_source_provenance jsonb
) returns jsonb
language plpgsql security definer set search_path = pg_catalog
as $function$
declare
  v_variant public.ingredient_variants%rowtype;
  v_event public.ingredient_variant_events%rowtype;
begin
  if not private.adineh_actor_has_tenant_role(p_tenant_id,p_actor_user_id,array['owner','nutritionist']::text[]) then
    raise exception 'Variant editor is not authorized for this tenant' using errcode='42501';
  end if;
  if p_variant_id is null or p_operation_id is null
     or length(btrim(coalesce(p_variant_name,''))) not between 2 and 160
     or jsonb_typeof(p_specification) is distinct from 'object'
     or jsonb_typeof(p_source_provenance) is distinct from 'object'
     or coalesce(p_source_provenance->>'source_id','')=''
     or coalesce(p_source_provenance->>'source_version','')=''
     or coalesce(p_source_provenance->>'source_hash','') !~ '^[0-9a-fA-F]{64}$'
     or coalesce(p_source_provenance->>'locator','')=''
     or coalesce(p_source_provenance->>'evidence_class','') not in
       ('COA','laboratory','breeder_recommendation','literature_prior','farm_observation','user_entered')
     or coalesce(p_source_provenance->>'license_status','unknown') not in
       ('unknown','research_only','non_commercial','commercial_permitted','public_domain') then
    raise exception 'Variant draft fields or source provenance are invalid' using errcode='22023';
  end if;
  perform pg_advisory_xact_lock(hashtextextended(p_tenant_id::text||':'||p_operation_id::text,0));
  select * into v_event from public.ingredient_variant_events
    where tenant_id=p_tenant_id and operation_id=p_operation_id for update;
  if found then
    if v_event.variant_id=p_variant_id and v_event.actor_user_id=p_actor_user_id
       and v_event.event_type='updated'
       and v_event.payload->>'variant_name'=btrim(p_variant_name)
       and v_event.payload->'specification'=p_specification
       and v_event.payload->'source_provenance'=p_source_provenance then
      select * into v_variant from public.ingredient_variants
        where tenant_id=p_tenant_id and variant_id=p_variant_id;
      return jsonb_build_object('variant',to_jsonb(v_variant),'idempotent_replay',true);
    end if;
    raise exception 'Variant update idempotency key collision' using errcode='23505';
  end if;
  select * into v_variant from public.ingredient_variants
    where tenant_id=p_tenant_id and variant_id=p_variant_id for update;
  if not found then raise exception 'Variant not found for tenant' using errcode='P0002'; end if;
  if v_variant.created_by<>p_actor_user_id or v_variant.approval_status<>'draft'
     or not v_variant.is_active then
    raise exception 'Only the original author may edit an active draft variant' using errcode='42501';
  end if;
  update public.ingredient_variants set variant_name=btrim(p_variant_name),
    specification=p_specification,source_provenance=p_source_provenance,updated_at=now()
    where tenant_id=p_tenant_id and variant_id=p_variant_id returning * into v_variant;
  insert into public.ingredient_variant_events(tenant_id,variant_id,operation_id,actor_user_id,event_type,payload)
  values(p_tenant_id,p_variant_id,p_operation_id,p_actor_user_id,'updated',
    jsonb_build_object('variant_name',btrim(p_variant_name),'specification',p_specification,'source_provenance',p_source_provenance));
  return jsonb_build_object('variant',to_jsonb(v_variant),'idempotent_replay',false);
end;
$function$;

create or replace function public.adineh_assign_ingredient_variant_reviewer(
  p_tenant_id uuid, p_actor_user_id uuid, p_variant_id uuid, p_reviewer_user_id uuid,
  p_operation_id uuid, p_assignment_note text
) returns jsonb
language plpgsql security definer set search_path = pg_catalog
as $function$
declare
  v_variant public.ingredient_variants%rowtype;
  v_event public.ingredient_variant_events%rowtype;
begin
  if not private.adineh_actor_has_tenant_role(p_tenant_id,p_actor_user_id,array['owner']::text[]) then
    raise exception 'Only a tenant owner may assign a variant reviewer' using errcode='42501';
  end if;
  if p_variant_id is null or p_reviewer_user_id is null or p_operation_id is null
     or length(btrim(coalesce(p_assignment_note,''))) < 8 then
    raise exception 'Reviewer assignment input is invalid' using errcode='22023';
  end if;
  if not private.adineh_actor_has_tenant_role(p_tenant_id,p_reviewer_user_id,array['owner','nutritionist']::text[]) then
    raise exception 'Assigned reviewer is not an authorized tenant reviewer' using errcode='42501';
  end if;
  perform pg_advisory_xact_lock(hashtextextended(p_tenant_id::text||':'||p_operation_id::text,0));
  select * into v_event from public.ingredient_variant_events
    where tenant_id=p_tenant_id and operation_id=p_operation_id for update;
  if found then
    if v_event.variant_id=p_variant_id and v_event.actor_user_id=p_actor_user_id
       and v_event.event_type='reviewer_assigned'
       and v_event.payload->>'reviewer_user_id'=p_reviewer_user_id::text
       and v_event.payload->>'assignment_note'=btrim(p_assignment_note) then
      select * into v_variant from public.ingredient_variants
        where tenant_id=p_tenant_id and variant_id=p_variant_id;
      return jsonb_build_object('variant',to_jsonb(v_variant),'idempotent_replay',true);
    end if;
    raise exception 'Reviewer assignment idempotency key collision' using errcode='23505';
  end if;
  select * into v_variant from public.ingredient_variants
    where tenant_id=p_tenant_id and variant_id=p_variant_id for update;
  if not found then raise exception 'Variant not found for tenant' using errcode='P0002'; end if;
  if v_variant.approval_status<>'draft' or not v_variant.is_active
     or v_variant.created_by=p_reviewer_user_id then
    raise exception 'Reviewer must be independent of the author and variant must be an active draft' using errcode='23514';
  end if;
  update public.ingredient_variants set reviewer_assigned_to=p_reviewer_user_id,
    reviewer_assigned_by=p_actor_user_id,reviewer_assigned_at=now(),updated_at=now()
    where tenant_id=p_tenant_id and variant_id=p_variant_id returning * into v_variant;
  insert into public.ingredient_variant_events(tenant_id,variant_id,operation_id,actor_user_id,event_type,payload)
  values(p_tenant_id,p_variant_id,p_operation_id,p_actor_user_id,'reviewer_assigned',
    jsonb_build_object('reviewer_user_id',p_reviewer_user_id,'assignment_note',btrim(p_assignment_note)));
  return jsonb_build_object('variant',to_jsonb(v_variant),'idempotent_replay',false);
end;
$function$;

create or replace function public.adineh_review_ingredient_variant(
  p_tenant_id uuid, p_actor_user_id uuid, p_variant_id uuid, p_operation_id uuid,
  p_decision text, p_review_note text
) returns jsonb
language plpgsql security definer set search_path = pg_catalog
as $function$
declare
  v_variant public.ingredient_variants%rowtype;
  v_event public.ingredient_variant_events%rowtype;
  v_event_type text;
begin
  if not private.adineh_actor_has_tenant_role(p_tenant_id,p_actor_user_id,array['owner','nutritionist']::text[]) then
    raise exception 'Variant reviewer is not authorized for this tenant' using errcode='42501';
  end if;
  if p_operation_id is null or p_variant_id is null or p_decision not in ('approve','block','supersede')
     or length(btrim(coalesce(p_review_note,''))) < 8 then
    raise exception 'Variant review input is invalid' using errcode='22023';
  end if;
  perform pg_advisory_xact_lock(hashtextextended(p_tenant_id::text||':'||p_operation_id::text,0));
  select * into v_event from public.ingredient_variant_events
    where tenant_id=p_tenant_id and operation_id=p_operation_id for update;
  if found then
    if v_event.variant_id=p_variant_id and v_event.actor_user_id=p_actor_user_id
       and v_event.payload->>'decision'=p_decision
       and v_event.payload->>'review_note'=btrim(p_review_note) then
      select * into v_variant from public.ingredient_variants
        where tenant_id=p_tenant_id and variant_id=p_variant_id;
      return jsonb_build_object('variant',to_jsonb(v_variant),'idempotent_replay',true);
    end if;
    raise exception 'Variant review idempotency key collision' using errcode='23505';
  end if;
  select * into v_variant from public.ingredient_variants
    where tenant_id=p_tenant_id and variant_id=p_variant_id for update;
  if not found then raise exception 'Variant not found for tenant' using errcode='P0002'; end if;
  if v_variant.created_by=p_actor_user_id then
    raise exception 'Variant author cannot review or approve their own variant' using errcode='42501';
  end if;
  if v_variant.reviewer_assigned_to is null or v_variant.reviewer_assigned_to<>p_actor_user_id then
    raise exception 'Variant review must be performed by the assigned independent reviewer' using errcode='42501';
  end if;
  if v_variant.approval_status not in ('draft','reviewed') or not v_variant.is_active then
    raise exception 'Only active draft/reviewed variants can be reviewed' using errcode='23514';
  end if;
  if p_decision='approve' then
    update public.ingredient_variants set approval_status='approved',reviewed_by=p_actor_user_id,
      reviewed_at=now(),updated_at=now() where tenant_id=p_tenant_id and variant_id=p_variant_id returning * into v_variant;
    v_event_type:='approved';
  elsif p_decision='block' then
    update public.ingredient_variants set approval_status='blocked',reviewed_by=p_actor_user_id,
      reviewed_at=now(),updated_at=now() where tenant_id=p_tenant_id and variant_id=p_variant_id returning * into v_variant;
    v_event_type:='blocked';
  else
    update public.ingredient_variants set approval_status='superseded',is_active=false,
      reviewed_by=p_actor_user_id,reviewed_at=now(),updated_at=now()
      where tenant_id=p_tenant_id and variant_id=p_variant_id returning * into v_variant;
    v_event_type:='superseded';
  end if;
  insert into public.ingredient_variant_events(tenant_id,variant_id,operation_id,actor_user_id,event_type,payload)
  values(p_tenant_id,p_variant_id,p_operation_id,p_actor_user_id,v_event_type,
    jsonb_build_object('decision',p_decision,'review_note',btrim(p_review_note)));
  return jsonb_build_object('variant',to_jsonb(v_variant),'idempotent_replay',false);
end;
$function$;

create or replace function public.adineh_bind_ingredient_lot_variant(
  p_tenant_id uuid, p_actor_user_id uuid, p_lot_id uuid, p_variant_id uuid,
  p_operation_id uuid, p_binding_provenance jsonb
) returns jsonb
language plpgsql security definer set search_path = pg_catalog
as $function$
declare
  v_lot public.ingredient_lots%rowtype;
  v_variant public.ingredient_variants%rowtype;
  v_event public.ingredient_variant_events%rowtype;
begin
  if not private.adineh_actor_has_tenant_role(p_tenant_id,p_actor_user_id,array['owner','nutritionist','farm_manager']::text[]) then
    raise exception 'Lot binding actor is not authorized for this tenant' using errcode='42501';
  end if;
  if p_operation_id is null or p_lot_id is null or p_variant_id is null
     or jsonb_typeof(p_binding_provenance) is distinct from 'object'
     or coalesce(p_binding_provenance->>'source_id','')=''
     or coalesce(p_binding_provenance->>'source_hash','') !~ '^[0-9a-fA-F]{64}$'
     or coalesce(p_binding_provenance->>'evidence_class','') not in ('COA','laboratory','user_entered')
     or coalesce(p_binding_provenance->>'locator','')='' then
    raise exception 'Lot binding evidence is invalid' using errcode='22023';
  end if;
  perform pg_advisory_xact_lock(hashtextextended(p_tenant_id::text||':'||p_operation_id::text,0));
  select * into v_event from public.ingredient_variant_events
    where tenant_id=p_tenant_id and operation_id=p_operation_id for update;
  if found then
    if v_event.event_type='lot_bound' and v_event.actor_user_id=p_actor_user_id
       and v_event.payload->>'lot_id'=p_lot_id::text
       and v_event.payload->>'variant_id'=p_variant_id::text
       and v_event.payload->'binding_provenance'=p_binding_provenance then
      select * into v_lot from public.ingredient_lots where tenant_id=p_tenant_id and lot_id=p_lot_id;
      return jsonb_build_object('lot_id',p_lot_id,'variant_id',p_variant_id,'idempotent_replay',true);
    end if;
    raise exception 'Lot binding idempotency key collision' using errcode='23505';
  end if;
  select * into v_variant from public.ingredient_variants
    where tenant_id=p_tenant_id and variant_id=p_variant_id
      and approval_status='approved' and is_active for share;
  if not found then raise exception 'Only an active approved variant can be bound to a lot' using errcode='23514'; end if;
  select * into v_lot from public.ingredient_lots
    where tenant_id=p_tenant_id and lot_id=p_lot_id and deleted_at is null for update;
  if not found then raise exception 'Lot not found for tenant' using errcode='P0002'; end if;
  if v_lot.ingredient_id<>v_variant.ingredient_id or v_lot.status<>'verified'
     or v_lot.coa_review_status<>'approved' then
    raise exception 'Lot ingredient, verification or COA status does not match approved variant' using errcode='23514';
  end if;
  if v_lot.variant_id is not null then
    raise exception 'Lot is already bound; variant evidence bindings are immutable' using errcode='23514';
  end if;
  update public.ingredient_lots set variant_id=p_variant_id,variant_binding_provenance=p_binding_provenance
    where tenant_id=p_tenant_id and lot_id=p_lot_id returning * into v_lot;
  insert into public.ingredient_variant_events(tenant_id,variant_id,operation_id,actor_user_id,event_type,payload)
  values(p_tenant_id,p_variant_id,p_operation_id,p_actor_user_id,'lot_bound',
    jsonb_build_object('lot_id',p_lot_id,'binding_provenance',p_binding_provenance));
  return jsonb_build_object('lot_id',p_lot_id,'variant_id',p_variant_id,'idempotent_replay',false);
end;
$function$;

revoke all on function public.adineh_create_ingredient_variant(uuid,uuid,uuid,text,text,text,jsonb,jsonb) from public,anon,authenticated;
revoke all on function public.adineh_update_ingredient_variant_draft(uuid,uuid,uuid,uuid,text,jsonb,jsonb) from public,anon,authenticated;
revoke all on function public.adineh_assign_ingredient_variant_reviewer(uuid,uuid,uuid,uuid,uuid,text) from public,anon,authenticated;
revoke all on function public.adineh_review_ingredient_variant(uuid,uuid,uuid,uuid,text,text) from public,anon,authenticated;
revoke all on function public.adineh_bind_ingredient_lot_variant(uuid,uuid,uuid,uuid,uuid,jsonb) from public,anon,authenticated;
grant execute on function public.adineh_create_ingredient_variant(uuid,uuid,uuid,text,text,text,jsonb,jsonb) to service_role;
grant execute on function public.adineh_update_ingredient_variant_draft(uuid,uuid,uuid,uuid,text,jsonb,jsonb) to service_role;
grant execute on function public.adineh_assign_ingredient_variant_reviewer(uuid,uuid,uuid,uuid,uuid,text) to service_role;
grant execute on function public.adineh_review_ingredient_variant(uuid,uuid,uuid,uuid,text,text) to service_role;
grant execute on function public.adineh_bind_ingredient_lot_variant(uuid,uuid,uuid,uuid,uuid,jsonb) to service_role;
