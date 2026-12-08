-- v0.10.2: atomic immutable engine-run and candidate persistence.

insert into public.engine_versions (engine_id, semantic_version, approval_status)
values
  ('ration_analysis','0.10.0','draft'),
  ('ration_lp','0.10.0','draft')
on conflict (engine_id,semantic_version) do nothing;

create or replace function public.adineh_persist_engine_run(
  p_tenant_id uuid,
  p_actor_user_id uuid,
  p_engine_id text,
  p_semantic_version text,
  p_source_snapshot_hash text,
  p_output_snapshot_hash text,
  p_input_snapshot jsonb,
  p_output_snapshot jsonb,
  p_source_manifest jsonb,
  p_validation_snapshot jsonb,
  p_result_class text,
  p_solver_name text default null,
  p_solver_version text default null,
  p_candidate jsonb default null
)
returns jsonb
language plpgsql
security invoker
set search_path = pg_catalog
as $$
declare
  v_engine_version_id uuid;
  v_engine_run_id uuid;
  v_candidate_id uuid;
  v_line jsonb;
  v_fraction_sum numeric := 0;
  v_candidate_hash text;
begin
  if p_tenant_id is null or p_actor_user_id is null then
    raise exception 'Tenant and actor are required' using errcode = '22023';
  end if;
  if p_source_snapshot_hash !~ '^[0-9a-fA-F]{64}$'
     or p_output_snapshot_hash !~ '^[0-9a-fA-F]{64}$' then
    raise exception 'Snapshot hashes must be SHA-256' using errcode = '22023';
  end if;
  if p_result_class not in ('analysis','candidate_only') then
    raise exception 'Invalid engine result class' using errcode = '22023';
  end if;

  select ev.engine_version_id into v_engine_version_id
  from public.engine_versions ev
  where ev.engine_id = p_engine_id
    and ev.semantic_version = p_semantic_version
    and ev.approval_status in ('test_passed','approved')
  limit 1;

  if v_engine_version_id is null then
    raise exception 'Engine version has not passed CI release gate' using errcode = '55000';
  end if;

  insert into public.engine_runs (
    tenant_id, engine_version_id, source_snapshot_hash, input_snapshot,
    output_snapshot, status, result_class, completed_at, output_snapshot_hash,
    source_manifest, validation_snapshot, solver_name, solver_version
  ) values (
    p_tenant_id, v_engine_version_id, p_source_snapshot_hash, p_input_snapshot,
    p_output_snapshot, 'completed', p_result_class, pg_catalog.now(),
    p_output_snapshot_hash, coalesce(p_source_manifest,'[]'::jsonb),
    coalesce(p_validation_snapshot,'{}'::jsonb), p_solver_name, p_solver_version
  ) returning engine_run_id into v_engine_run_id;

  if p_candidate is not null then
    if p_result_class <> 'candidate_only'
       or coalesce((p_candidate->>'validation_status') = 'valid', false) is not true then
      raise exception 'Only independently validated candidate-only results may be persisted as candidates'
        using errcode = '55000';
    end if;
    if jsonb_typeof(p_candidate->'lines') <> 'array'
       or jsonb_array_length(p_candidate->'lines') < 1 then
      raise exception 'Candidate lines are required' using errcode = '22023';
    end if;

    v_candidate_hash := p_candidate->>'candidate_hash';
    if v_candidate_hash !~ '^[0-9a-fA-F]{64}$' then
      raise exception 'Candidate hash must be SHA-256' using errcode = '22023';
    end if;

    insert into public.formula_candidates (
      tenant_id, engine_run_id, formula_name, status, cost_currency,
      cost_per_kg_as_fed, candidate_hash, validation_status, validation_report,
      release_blockers
    ) values (
      p_tenant_id, v_engine_run_id,
      left(coalesce(nullif(p_candidate->>'formula_name',''),'فرمول کاندیدا'),120),
      'candidate', p_candidate->>'cost_currency',
      nullif(p_candidate->>'cost_per_kg_as_fed','')::numeric,
      v_candidate_hash, 'valid',
      coalesce(p_candidate->'validation_report','{}'::jsonb),
      coalesce(array(select jsonb_array_elements_text(p_candidate->'release_blockers')),array[]::text[])
    ) returning formula_candidate_id into v_candidate_id;

    for v_line in select value from jsonb_array_elements(p_candidate->'lines')
    loop
      if (v_line->>'inclusion_fraction') is null then
        raise exception 'Candidate line is missing inclusion_fraction' using errcode = '22023';
      end if;
      v_fraction_sum := v_fraction_sum + (v_line->>'inclusion_fraction')::numeric;
      insert into public.formula_lines (
        tenant_id, formula_candidate_id, ingredient_id, lot_id, inclusion_fraction
      ) values (
        p_tenant_id, v_candidate_id, v_line->>'ingredient_id',
        nullif(v_line->>'lot_id','')::uuid,
        (v_line->>'inclusion_fraction')::numeric
      );
    end loop;

    if abs(v_fraction_sum - 1.0) > 0.00000001 then
      raise exception 'Candidate mass balance failed during persistence' using errcode = '22023';
    end if;
  end if;

  insert into public.audit_events (
    tenant_id, actor_user_id, event_type, object_type, object_id, after_hash, event_payload
  ) values (
    p_tenant_id, p_actor_user_id, 'engine_run.persisted', 'engine_run',
    v_engine_run_id::text, p_output_snapshot_hash,
    jsonb_build_object('engine_id',p_engine_id,'semantic_version',p_semantic_version,
                       'result_class',p_result_class,'candidate_id',v_candidate_id)
  );

  return jsonb_build_object(
    'engine_run_id',v_engine_run_id,
    'formula_candidate_id',v_candidate_id,
    'output_snapshot_hash',p_output_snapshot_hash,
    'persisted',true
  );
end;
$$;
revoke all on function public.adineh_persist_engine_run(
  uuid,uuid,text,text,text,text,jsonb,jsonb,jsonb,jsonb,text,text,text,jsonb
) from public, anon, authenticated;
grant execute on function public.adineh_persist_engine_run(
  uuid,uuid,text,text,text,text,jsonb,jsonb,jsonb,jsonb,text,text,text,jsonb
) to service_role;

create or replace function private.prevent_engine_run_mutation()
returns trigger
language plpgsql
security invoker
set search_path = pg_catalog
as $$
begin
  raise exception 'Engine run snapshots are immutable' using errcode = '55000';
end;
$$;
revoke all on function private.prevent_engine_run_mutation() from public;
drop trigger if exists engine_runs_immutable on public.engine_runs;
create trigger engine_runs_immutable
before update or delete on public.engine_runs
for each row execute function private.prevent_engine_run_mutation();
