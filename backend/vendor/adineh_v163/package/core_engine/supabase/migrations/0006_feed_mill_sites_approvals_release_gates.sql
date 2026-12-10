-- Adineh v1.5: feed-mill/site isolation, staged approvals and release-gate evidence.
begin;

create table if not exists public.feed_mill_sites (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  site_code text not null,
  site_name text not null,
  region text,
  country text not null default 'IR',
  timezone text not null default 'Asia/Tehran',
  is_active boolean not null default true,
  created_by text not null,
  created_at timestamptz not null default now(),
  unique(id, organization_id),
  unique(organization_id, site_code)
);

-- A null site_id means organization-wide/global data. Site-specific data must never leak to another mill.
alter table public.ingredient_price_quotes add column if not exists site_id uuid;
alter table public.ingredient_price_snapshots add column if not exists site_id uuid;
alter table public.ingredient_availability_snapshots add column if not exists site_id uuid;
alter table public.formulation_runs add column if not exists site_id uuid;
alter table public.procurement_plans add column if not exists site_id uuid;
alter table public.mixing_sheets add column if not exists site_id uuid;

alter table public.ingredient_price_quotes
  add constraint ingredient_price_quotes_site_org_fk
  foreign key (site_id, organization_id) references public.feed_mill_sites(id, organization_id);
alter table public.ingredient_price_snapshots
  add constraint ingredient_price_snapshots_site_org_fk
  foreign key (site_id, organization_id) references public.feed_mill_sites(id, organization_id);
alter table public.ingredient_availability_snapshots
  add constraint ingredient_availability_site_org_fk
  foreign key (site_id, organization_id) references public.feed_mill_sites(id, organization_id);
alter table public.formulation_runs
  add constraint formulation_runs_site_org_fk
  foreign key (site_id, organization_id) references public.feed_mill_sites(id, organization_id);
alter table public.procurement_plans
  add constraint procurement_plans_site_org_fk
  foreign key (site_id, organization_id) references public.feed_mill_sites(id, organization_id);
alter table public.mixing_sheets
  add constraint mixing_sheets_site_org_fk
  foreign key (site_id, organization_id) references public.feed_mill_sites(id, organization_id);

create index if not exists ingredient_price_quotes_site_date_idx
  on public.ingredient_price_quotes(organization_id, site_id, ingredient_id, quote_date desc);
create index if not exists ingredient_availability_site_date_idx
  on public.ingredient_availability_snapshots(organization_id, site_id, ingredient_id, checked_at desc);
create index if not exists formulation_runs_site_created_idx
  on public.formulation_runs(organization_id, site_id, created_at desc);

alter table public.formulation_runs
  add column if not exists internal_approval_status text not null default 'NOT_SUBMITTED'
    check (internal_approval_status in ('NOT_SUBMITTED','IN_REVIEW','APPROVED','REJECTED','RETURNED')),
  add column if not exists release_gate_status text not null default 'NOT_RELEASED'
    check (release_gate_status in ('NOT_RELEASED','BLOCKED','READY_FOR_EXTERNAL_VALIDATION','RELEASED')),
  add column if not exists release_gate_summary jsonb not null default '{}'::jsonb;

alter table public.formulation_run_options
  add column if not exists internal_approval_status text not null default 'NOT_SUBMITTED'
    check (internal_approval_status in ('NOT_SUBMITTED','IN_REVIEW','APPROVED','REJECTED','RETURNED')),
  add column if not exists release_gate_status text not null default 'NOT_RELEASED'
    check (release_gate_status in ('NOT_RELEASED','BLOCKED','READY_FOR_EXTERNAL_VALIDATION','RELEASED'));

create table if not exists public.formulation_approvals (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  formulation_run_id uuid,
  formulation_run_option_id uuid,
  formulation_draft_id uuid,
  formula_version text not null,
  approval_stage text not null check (approval_stage in ('NUTRITIONIST','QA','OWNER','CUSTOMER','PRODUCTION')),
  decision text not null check (decision in ('APPROVED','REJECTED','RETURNED')),
  approver_user_id text not null,
  approver_role text not null,
  decision_at timestamptz not null default now(),
  comments text,
  formula_snapshot_sha256 text not null,
  supersedes_approval_id uuid,
  created_at timestamptz not null default now(),
  unique(id, organization_id),
  foreign key (formulation_run_id, organization_id)
    references public.formulation_runs(id, organization_id),
  foreign key (formulation_run_option_id, organization_id)
    references public.formulation_run_options(id, organization_id),
  foreign key (formulation_draft_id, organization_id)
    references public.formulation_drafts(id, organization_id),
  foreign key (supersedes_approval_id, organization_id)
    references public.formulation_approvals(id, organization_id),
  check (num_nonnulls(formulation_run_id, formulation_run_option_id, formulation_draft_id) = 1)
);
create index if not exists formulation_approvals_lookup_idx
  on public.formulation_approvals(organization_id, formula_version, approval_stage, decision_at desc);

-- Rule-level release checks: CRITICAL failures block release; warnings remain visible.
create table if not exists public.formulation_release_checks (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  formulation_run_id uuid,
  formulation_run_option_id uuid,
  formula_version text not null,
  rule_id text not null,
  rule_version text not null,
  severity text not null check (severity in ('INFO','WARNING','CRITICAL')),
  result text not null check (result in ('PASS','FAIL','NOT_APPLICABLE','REVIEW_REQUIRED')),
  details jsonb not null default '{}'::jsonb,
  checked_by text not null,
  checked_at timestamptz not null default now(),
  foreign key (formulation_run_id, organization_id)
    references public.formulation_runs(id, organization_id),
  foreign key (formulation_run_option_id, organization_id)
    references public.formulation_run_options(id, organization_id),
  check (num_nonnulls(formulation_run_id, formulation_run_option_id) = 1)
);
create index if not exists formulation_release_checks_lookup_idx
  on public.formulation_release_checks(organization_id, formula_version, severity, result);

-- Tenant RLS. The application/backend must additionally enforce role-based write permissions.
do $$ declare t text; begin
  foreach t in array array['feed_mill_sites','formulation_approvals','formulation_release_checks'] loop
    execute format('alter table public.%I enable row level security', t);
    execute format('drop policy if exists %I on public.%I', 'tenant_isolation_' || t, t);
    execute format(
      'create policy %I on public.%I using (organization_id = (auth.jwt() ->> ''tenant_id'')::uuid) with check (organization_id = (auth.jwt() ->> ''tenant_id'')::uuid)',
      'tenant_isolation_' || t, t
    );
  end loop;
end $$;

drop policy if exists tenant_isolation_formulation_approvals on public.formulation_approvals;
create policy formulation_approvals_select_tenant on public.formulation_approvals
  for select using (organization_id = (auth.jwt() ->> 'tenant_id')::uuid);
create policy formulation_approvals_insert_tenant on public.formulation_approvals
  for insert with check (organization_id = (auth.jwt() ->> 'tenant_id')::uuid);
revoke update, delete on public.formulation_approvals from authenticated;

drop policy if exists tenant_isolation_formulation_release_checks on public.formulation_release_checks;
create policy formulation_release_checks_select_tenant on public.formulation_release_checks
  for select using (organization_id = (auth.jwt() ->> 'tenant_id')::uuid);
create policy formulation_release_checks_insert_tenant on public.formulation_release_checks
  for insert with check (organization_id = (auth.jwt() ->> 'tenant_id')::uuid);
revoke update, delete on public.formulation_release_checks from authenticated;

commit;

-- Mandatory backend authorization rules:
-- * Never trust client-supplied authorized_expert_override; derive it from authenticated role.
-- * NUTRITIONIST may edit/submit formula drafts; only authorized nutritionists may sign NUTRITIONIST approval.
-- * QA may approve QC/release checks; production users may record weigh sheets, not alter nutrient specs.
-- * OWNER/MANAGER controls site setup and approval policy; VIEWER is read-only.
-- * A RELEASED state requires all configured approvals, no CRITICAL FAIL, no unresolved REVIEW_REQUIRED,
--   and the separate laboratory/factory/farm validation gates. This handoff build never sets production_eligible=true.
-- * Site-specific price/availability snapshots must match the selected feed_mill_sites.id. Global rows are opt-in only.
