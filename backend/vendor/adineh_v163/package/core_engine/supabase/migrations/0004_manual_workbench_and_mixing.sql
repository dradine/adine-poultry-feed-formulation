-- Adineh v1.5: auditable manual formulation workbench, expert overrides and mixing sheets.
-- Apply after migrations 0001-0003 in a development/staging database first.
begin;

create unique index if not exists formulation_runs_id_org_uq
  on public.formulation_runs(id, organization_id);
create unique index if not exists ingredient_lots_id_org_uq
  on public.ingredient_lots(id, organization_id);
create unique index if not exists formulation_run_options_id_org_uq
  on public.formulation_run_options(id, organization_id);

create table if not exists public.formulation_drafts (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  base_formulation_run_id uuid,
  parent_draft_id uuid,
  draft_version integer not null default 1 check (draft_version > 0),
  status text not null default 'DRAFT'
    check (status in ('DRAFT','ANALYZED','OPTIMIZED','REVIEW_REQUIRED','APPROVED_FOR_REVIEW','CANCELLED')),
  run_mode text not null default 'SCENARIO' check (run_mode in ('OPERATIONAL','SCENARIO')),
  base_snapshot jsonb not null,
  current_snapshot jsonb not null,
  original_constraints jsonb not null,
  active_constraints jsonb not null,
  ratio_constraints jsonb not null default '[]'::jsonb,
  warnings jsonb not null default '[]'::jsonb,
  expert_override_authorized boolean not null default false,
  created_by text not null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  production_eligible boolean not null default false check (production_eligible = false),
  unique(id, organization_id),
  unique(organization_id, base_formulation_run_id, draft_version),
  constraint formulation_drafts_base_run_org_fk
    foreign key (base_formulation_run_id, organization_id)
    references public.formulation_runs(id, organization_id),
  constraint formulation_drafts_parent_org_fk
    foreign key (parent_draft_id, organization_id)
    references public.formulation_drafts(id, organization_id)
);

create table if not exists public.formulation_draft_ingredients (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  draft_id uuid not null,
  ingredient_id text not null references public.ingredient_catalog(id),
  action text not null check (action in ('KEEP','ADD','REMOVE','REPLACE','EDIT','LOCK','FORCE')),
  replaced_ingredient_id text references public.ingredient_catalog(id),
  min_inclusion_fraction numeric(14,10) check (min_inclusion_fraction is null or min_inclusion_fraction between 0 and 1),
  max_inclusion_fraction numeric(14,10) check (max_inclusion_fraction is null or max_inclusion_fraction between 0 and 1),
  locked_inclusion_fraction numeric(14,10) check (locked_inclusion_fraction is null or locked_inclusion_fraction between 0 and 1),
  ingredient_snapshot jsonb not null,
  edit_reason text,
  created_by text not null,
  created_at timestamptz not null default now(),
  foreign key (draft_id, organization_id)
    references public.formulation_drafts(id, organization_id) on delete cascade,
  check (min_inclusion_fraction is null or max_inclusion_fraction is null or min_inclusion_fraction <= max_inclusion_fraction)
);
create index if not exists formulation_draft_ingredients_lookup_idx
  on public.formulation_draft_ingredients(organization_id, draft_id, ingredient_id);

create table if not exists public.formulation_draft_constraints (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  draft_id uuid not null,
  nutrient_id text not null,
  action text not null check (action in ('ADD','UPDATE','REMOVE')),
  original_minimum numeric,
  original_maximum numeric,
  active_minimum numeric,
  active_maximum numeric,
  unit text,
  basis text,
  nutrient_system_id text,
  override_reason text,
  authorized_by text,
  created_by text not null,
  created_at timestamptz not null default now(),
  foreign key (draft_id, organization_id)
    references public.formulation_drafts(id, organization_id) on delete cascade,
  check (active_minimum is null or active_maximum is null or active_minimum <= active_maximum)
);

-- Append-only edit history. Application roles receive SELECT/INSERT, never UPDATE/DELETE.
create table if not exists public.formulation_draft_events (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  draft_id uuid not null,
  sequence_no integer not null check (sequence_no > 0),
  event_type text not null,
  entity_type text not null,
  entity_id text,
  before_snapshot jsonb,
  after_snapshot jsonb,
  reason text,
  authorized_by text,
  created_by text not null,
  created_at timestamptz not null default now(),
  foreign key (draft_id, organization_id)
    references public.formulation_drafts(id, organization_id) on delete cascade,
  unique(draft_id, sequence_no)
);
create index if not exists formulation_draft_events_lookup_idx
  on public.formulation_draft_events(organization_id, draft_id, sequence_no);

create table if not exists public.manual_formula_analyses (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  draft_id uuid,
  formula_snapshot jsonb not null,
  active_profile_validation jsonb not null,
  original_profile_validation jsonb,
  nutrient_totals jsonb not null,
  cost_status text not null check (cost_status in ('COMPLETE','INCOMPLETE')),
  cost_per_kg numeric,
  cost_currency text,
  batch_kg numeric check (batch_kg is null or batch_kg > 0),
  batch_cost numeric,
  accepted_deviations jsonb not null default '[]'::jsonb,
  override_reason text,
  created_by text not null,
  created_at timestamptz not null default now(),
  production_eligible boolean not null default false check (production_eligible = false),
  foreign key (draft_id, organization_id)
    references public.formulation_drafts(id, organization_id)
);

create table if not exists public.mixing_sheets (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  formulation_run_id uuid,
  formulation_run_option_id uuid,
  formulation_draft_id uuid,
  batch_kg numeric(18,3) not null check (batch_kg > 0),
  batch_count integer not null default 1 check (batch_count > 0),
  display_unit text not null default 'kg' check (display_unit in ('kg','g','lb','tonne')),
  decimal_places integer not null default 3 check (decimal_places between 0 and 6),
  scale_increment_kg numeric(18,8) check (scale_increment_kg is null or scale_increment_kg > 0),
  formula_snapshot jsonb not null,
  rounding_report jsonb not null,
  status text not null default 'INSTRUCTIONS_ONLY' check (status in ('INSTRUCTIONS_ONLY','WEIGHING_IN_PROGRESS','WEIGHING_RECONCILED','DEVIATION')),
  created_by text not null,
  created_at timestamptz not null default now(),
  production_eligible boolean not null default false check (production_eligible = false),
  foreign key (formulation_run_id, organization_id)
    references public.formulation_runs(id, organization_id),
  foreign key (formulation_run_option_id, organization_id)
    references public.formulation_run_options(id, organization_id),
  foreign key (formulation_draft_id, organization_id)
    references public.formulation_drafts(id, organization_id)
);

create table if not exists public.mixing_sheet_items (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  mixing_sheet_id uuid not null,
  ingredient_id text not null references public.ingredient_catalog(id),
  variant_id text,
  lot_id uuid,
  sequence_no integer not null check (sequence_no > 0),
  inclusion_percent numeric(12,8) not null check (inclusion_percent between 0 and 100),
  expected_amount_kg numeric(18,6) not null check (expected_amount_kg >= 0),
  rounded_amount_kg numeric(18,6) not null check (rounded_amount_kg >= 0),
  actual_weighed_kg numeric(18,6) check (actual_weighed_kg is null or actual_weighed_kg >= 0),
  weighing_delta_kg numeric(18,6),
  operator_checked boolean not null default false,
  weighed_by text,
  weighed_at timestamptz,
  silo_or_bin text,
  notes text,
  foreign key (mixing_sheet_id, organization_id)
    references public.mixing_sheets(id, organization_id) on delete cascade,
  foreign key (lot_id, organization_id)
    references public.ingredient_lots(id, organization_id),
  unique(mixing_sheet_id, sequence_no),
  unique(mixing_sheet_id, ingredient_id)
);

-- Tenant isolation for all new records.
do $$ declare t text; begin
  foreach t in array array[
    'formulation_drafts','formulation_draft_ingredients','formulation_draft_constraints',
    'formulation_draft_events','manual_formula_analyses','mixing_sheets','mixing_sheet_items'
  ] loop
    execute format('alter table public.%I enable row level security', t);
    execute format('drop policy if exists %I on public.%I', 'tenant_isolation_' || t, t);
    execute format(
      'create policy %I on public.%I using (organization_id = (auth.jwt() ->> ''tenant_id'')::uuid) with check (organization_id = (auth.jwt() ->> ''tenant_id'')::uuid)',
      'tenant_isolation_' || t, t
    );
  end loop;
end $$;

-- Audit events are append-only for authenticated application users.
drop policy if exists tenant_isolation_formulation_draft_events on public.formulation_draft_events;
create policy formulation_draft_events_select_tenant on public.formulation_draft_events
  for select using (organization_id = (auth.jwt() ->> 'tenant_id')::uuid);
create policy formulation_draft_events_insert_tenant on public.formulation_draft_events
  for insert with check (organization_id = (auth.jwt() ->> 'tenant_id')::uuid);
revoke update, delete on public.formulation_draft_events from authenticated;

commit;

-- Application rules:
-- 1) A manual nutrient-matrix edit becomes SCENARIO unless a new same-lot approved COA is reviewed.
-- 2) Removing/relaxing a nutrient or ratio constraint requires authorized role + reason + event row.
-- 3) Acknowledging a deviation never changes the validation result to PASS.
-- 4) A mixing sheet is an instruction document, not evidence of actual production or mixer uniformity.
-- 5) Every new edit creates a new draft version; base runs and prior drafts are immutable.
