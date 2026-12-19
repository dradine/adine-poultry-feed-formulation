-- Adineh v1.5: robust interval data, exact provenance, multi-blend procurement and LP sensitivity.
begin;

alter table public.ingredient_price_quotes
  add column if not exists unit_status text not null default 'EXPLICIT'
    check (unit_status in ('EXPLICIT','USER_CONFIRMED','PORTAL_UNIT_NOT_EXPLICIT','CROSS_CHECKED_ASSUMPTION_REQUIRES_REVIEW')),
  add column if not exists valid_until date,
  add column if not exists observed_at timestamptz,
  add column if not exists delivery_cost_included boolean not null default false;

-- Public ITPNews table labels do not establish currency/weight units. Never retain old approvals.
update public.ingredient_price_quotes
set unit_status = 'PORTAL_UNIT_NOT_EXPLICIT',
    status = case when status = 'APPROVED' then 'PENDING_REVIEW' else status end
where source_id in ('ITPNEWS_PUBLIC_PRICE_PORTAL','ITPNEWS_PUBLIC_PORTAL')
  and quote_kind = 'MARKET_REFERENCE';

alter table public.ingredient_price_quotes
  drop constraint if exists ingredient_price_quotes_unit_approval_check;
alter table public.ingredient_price_quotes
  add constraint ingredient_price_quotes_unit_approval_check
  check (status <> 'APPROVED' or unit_status in ('EXPLICIT','USER_CONFIRMED'));

alter table public.ingredient_price_snapshots
  add column if not exists requested_variants jsonb not null default '{}'::jsonb,
  add column if not exists allow_generic_variant_quote boolean not null default false,
  add column if not exists ambiguous_quotes jsonb not null default '[]'::jsonb;

create unique index if not exists ingredient_price_quotes_id_org_uq
  on public.ingredient_price_quotes(id, organization_id);
create unique index if not exists ingredient_price_snapshots_id_org_uq
  on public.ingredient_price_snapshots(id, organization_id);
create unique index if not exists ingredient_availability_snapshots_id_org_uq
  on public.ingredient_availability_snapshots(id, organization_id);
create unique index if not exists ingredient_lots_id_org_uq
  on public.ingredient_lots(id, organization_id);

-- Enforce tenant consistency on snapshot/quote references.
alter table public.formulation_runs
  drop constraint if exists formulation_runs_price_snapshot_id_fkey;
alter table public.formulation_runs
  add constraint formulation_runs_price_snapshot_org_fk
  foreign key (price_snapshot_id, organization_id)
  references public.ingredient_price_snapshots(id, organization_id);
alter table public.ingredient_price_snapshot_items
  drop constraint if exists ingredient_price_snapshot_items_price_snapshot_id_fkey;
alter table public.ingredient_price_snapshot_items
  drop constraint if exists ingredient_price_snapshot_items_price_quote_id_fkey;
alter table public.ingredient_price_snapshot_items
  add constraint price_snapshot_items_snapshot_org_fk
  foreign key (price_snapshot_id, organization_id)
  references public.ingredient_price_snapshots(id, organization_id) on delete cascade,
  add constraint price_snapshot_items_quote_org_fk
  foreign key (price_quote_id, organization_id)
  references public.ingredient_price_quotes(id, organization_id);
alter table public.formulation_run_options
  drop constraint if exists formulation_run_options_formulation_run_id_fkey;
alter table public.formulation_run_options
  add constraint formulation_run_options_run_org_fk
  foreign key (formulation_run_id, organization_id)
  references public.formulation_runs(id, organization_id) on delete cascade;

alter table public.ingredient_price_quotes add column if not exists lot_id uuid;
alter table public.ingredient_price_quotes
  add constraint ingredient_price_quotes_lot_org_fk
  foreign key (lot_id, organization_id) references public.ingredient_lots(id, organization_id);

alter table public.ingredient_availability_snapshots
  add column if not exists lot_id uuid,
  add column if not exists pack_size_kg numeric(18,6) check (pack_size_kg is null or pack_size_kg > 0),
  add column if not exists stock_source_locator text,
  add column if not exists supplier_offer_quote_id uuid;

alter table public.ingredient_availability_snapshots
  drop constraint if exists ingredient_availability_snapshots_supplier_offer_quote_id_fkey;
alter table public.ingredient_availability_snapshots
  add constraint ingredient_availability_supplier_quote_org_fk
  foreign key (supplier_offer_quote_id, organization_id)
  references public.ingredient_price_quotes(id, organization_id);
alter table public.ingredient_availability_snapshots
  add constraint ingredient_availability_lot_org_fk
  foreign key (lot_id, organization_id) references public.ingredient_lots(id, organization_id);

alter table public.ingredient_quality_scores
  add column if not exists scope_type text not null default 'INGREDIENT'
    check (scope_type in ('INGREDIENT','VARIANT','LOT')),
  add column if not exists lot_id uuid,
  add column if not exists sample_date date,
  add column if not exists direction text not null default 'HIGHER_IS_BETTER'
    check (direction = 'HIGHER_IS_BETTER'),
  add column if not exists score_unit text not null default 'SCORE_0_100'
    check (score_unit = 'SCORE_0_100');
alter table public.ingredient_quality_scores
  add constraint ingredient_quality_scores_lot_org_fk
  foreign key (lot_id, organization_id) references public.ingredient_lots(id, organization_id);
alter table public.ingredient_quality_scores
  add constraint ingredient_quality_scores_lot_scope_check
  check (scope_type <> 'LOT' or (lot_id is not null and sample_date is not null));

create table if not exists public.ingredient_nutrient_intervals (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  ingredient_id text not null references public.ingredient_catalog(id),
  variant_id text,
  lot_id uuid,
  nutrient_id text not null,
  lower_per_kg numeric not null check (lower_per_kg >= 0),
  upper_per_kg numeric not null check (upper_per_kg >= lower_per_kg),
  unit text not null,
  basis text not null,
  nutrient_system_id text not null,
  scope_type text not null check (scope_type in ('INGREDIENT','VARIANT','LOT')),
  interval_semantics text not null check (interval_semantics in ('HARD_BOUNDS','MIN_MAX_OBSERVED')),
  method text not null,
  replicate_n integer not null check (replicate_n > 0),
  sample_date date,
  source_id text not null,
  source_locator text not null,
  status text not null default 'PENDING_REVIEW' check (status in ('PENDING_REVIEW','APPROVED','REJECTED','EXPIRED')),
  approved_by text,
  approved_at timestamptz,
  notes text,
  created_at timestamptz not null default now(),
  check ((scope_type <> 'LOT') or lot_id is not null),
  check ((status <> 'APPROVED') or (approved_by is not null and approved_at is not null)),
  foreign key (lot_id, organization_id) references public.ingredient_lots(id, organization_id)
);
create index if not exists ingredient_nutrient_intervals_lookup_idx
  on public.ingredient_nutrient_intervals(organization_id, ingredient_id, variant_id, lot_id, nutrient_id, sample_date desc);

alter table public.formulation_runs
  add column if not exists budget_currency text,
  add column if not exists availability_mode text not null default 'IGNORE'
    check (availability_mode in ('IGNORE','IN_STOCK','MARKET_CONFIRMED')),
  add column if not exists allow_generic_variant_availability boolean not null default false,
  add column if not exists max_quality_score_age_days integer
    check (max_quality_score_age_days is null or max_quality_score_age_days >= 0),
  add column if not exists price_sensitivity_case text,
  add column if not exists robust_mode text,
  add column if not exists robust_as_of_date date,
  add column if not exists robust_max_sample_age_days integer
    check (robust_max_sample_age_days is null or robust_max_sample_age_days >= 0),
  add column if not exists requested_option_profiles jsonb not null default '[]'::jsonb;

alter table public.formulation_run_options
  add column if not exists sensitivity_report jsonb,
  add column if not exists procurement_summary jsonb,
  add column if not exists option_warnings jsonb not null default '[]'::jsonb,
  add column if not exists ingredient_amounts_kg jsonb,
  add column if not exists nutrient_margins jsonb not null default '{}'::jsonb;

create unique index if not exists formulation_run_options_id_org_uq
  on public.formulation_run_options(id, organization_id);

create table if not exists public.procurement_plans (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  formulation_run_id uuid,
  formulation_run_option_id uuid,
  price_snapshot_id uuid,
  as_of_date date not null,
  plan_status text not null check (plan_status in ('STOCK_SUFFICIENT','PURCHASES_REQUIRED','PROCUREMENT_INFEASIBLE','INCOMPLETE')),
  currency text,
  total_purchase_cost numeric,
  cost_status text not null default 'INCOMPLETE' check (cost_status in ('COMPLETE','INCOMPLETE')),
  warnings jsonb not null default '[]'::jsonb,
  created_by text not null,
  created_at timestamptz not null default now(),
  production_eligible boolean not null default false check (production_eligible = false),
  unique(id, organization_id),
  foreign key (formulation_run_id, organization_id)
    references public.formulation_runs(id, organization_id),
  foreign key (formulation_run_option_id, organization_id)
    references public.formulation_run_options(id, organization_id),
  foreign key (price_snapshot_id, organization_id)
    references public.ingredient_price_snapshots(id, organization_id)
);

create table if not exists public.procurement_plan_items (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  procurement_plan_id uuid not null,
  ingredient_id text not null references public.ingredient_catalog(id),
  variant_id text,
  required_kg numeric not null check (required_kg >= 0),
  stock_kg numeric not null default 0 check (stock_kg >= 0),
  shortage_kg numeric not null default 0 check (shortage_kg >= 0),
  minimum_order_kg numeric not null default 0 check (minimum_order_kg >= 0),
  max_purchase_kg numeric check (max_purchase_kg is null or max_purchase_kg >= 0),
  pack_size_kg numeric check (pack_size_kg is null or pack_size_kg > 0),
  suggested_purchase_kg numeric not null default 0 check (suggested_purchase_kg >= 0),
  uncovered_shortage_kg numeric not null default 0 check (uncovered_shortage_kg >= 0),
  price_per_kg numeric check (price_per_kg is null or price_per_kg > 0),
  purchase_cost numeric,
  supplier text,
  supplier_offer_quote_id uuid,
  availability_snapshot_id uuid,
  notes text,
  foreign key (procurement_plan_id, organization_id)
    references public.procurement_plans(id, organization_id) on delete cascade,
  foreign key (supplier_offer_quote_id, organization_id)
    references public.ingredient_price_quotes(id, organization_id),
  foreign key (availability_snapshot_id, organization_id)
    references public.ingredient_availability_snapshots(id, organization_id),
  unique(procurement_plan_id, ingredient_id, variant_id)
);

-- Seed distinct source types; retain legacy aliases for old rows.
insert into public.price_source_registry
  (source_id, source_name, domain, source_type, access_status,
   default_quote_status, auto_apply_to_solver, refresh_policy, limitations, lineage_notes)
values
  ('USER_MANUAL_PRICE','User-entered manual price','internal','MANUAL_OVERRIDE','ACTIVE',
   'PENDING_REVIEW',false,'Reviewer approval required',
   'Must include exact unit, currency, date, grade/variant and responsible user.',
   'User-entered quote; preserve the audit trail.'),
  ('SUPPLIER_OFFER','Direct supplier offer/proforma','internal','SUPPLIER_OFFER','ACTIVE',
   'PENDING_REVIEW',false,'On quote receipt; expire by validity date',
   'Must include supplier, exact grade/variant, terms, freight, validity and quote reference.',
   'A supplier offer is not stock until availability is separately confirmed.'),
  ('INVOICE_HISTORY','Historical purchase invoice','internal','INVOICE_HISTORY','ACTIVE',
   'PENDING_REVIEW',false,'On invoice import',
   'Historical cost is not necessarily a current offer; adjust date, grade, freight and terms.',
   'Never infer current inventory from an old invoice.'),
  ('ITPNEWS_PUBLIC_PRICE_PORTAL','ITPNews domestic price portal','price.itpnews.com','MARKET_REFERENCE','ACTIVE',
   'PENDING_REVIEW',false,'User-triggered refresh',
   'Public table unit/currency is not explicit; requires human confirmation. Not stock or supplier offer.',
   'Possible overlap with other publishers; preserve source lineage.'),
  ('DANAPP_PUBLIC_MARKET_REFERENCE','DanApp public market price pages','dangram.ir','MARKET_REFERENCE','ACTIVE',
   'PENDING_REVIEW',false,'User-triggered refresh; apply freshness policy',
   'Public observations do not establish exact grade, stock, delivery, freight or transaction terms.',
   'Possible source overlap; preserve lineage.'),
  ('SUPPLIER_QUOTATION','Legacy combined supplier quotation/invoice source ID','internal','LEGACY_ALIAS','LEGACY',
   'PENDING_REVIEW',false,'Legacy identifier; do not create new quotes',
   'New offers use SUPPLIER_OFFER; historical invoices use INVOICE_HISTORY.',
   'Legacy alias retained for migration compatibility.'),
  ('ITPNEWS_PUBLIC_PORTAL','Legacy ITPNews source ID','price.itpnews.com','LEGACY_ALIAS','LEGACY',
   'PENDING_REVIEW',false,'Legacy identifier; do not create new quotes',
   'Legacy source identifier retained for compatibility.',
   'Alias of ITPNEWS_PUBLIC_PRICE_PORTAL.')
on conflict (source_id) do update set
  source_name=excluded.source_name,
  domain=excluded.domain,
  source_type=excluded.source_type,
  access_status=excluded.access_status,
  default_quote_status=excluded.default_quote_status,
  auto_apply_to_solver=false,
  refresh_policy=excluded.refresh_policy,
  limitations=excluded.limitations,
  lineage_notes=excluded.lineage_notes;

-- Tenant isolation for new interval and procurement tables.
do $$ declare t text; begin
  foreach t in array array['ingredient_nutrient_intervals','procurement_plans','procurement_plan_items'] loop
    execute format('alter table public.%I enable row level security', t);
    execute format('drop policy if exists %I on public.%I', 'tenant_isolation_' || t, t);
    execute format(
      'create policy %I on public.%I using (organization_id = (auth.jwt() ->> ''tenant_id'')::uuid) with check (organization_id = (auth.jwt() ->> ''tenant_id'')::uuid)',
      'tenant_isolation_' || t, t
    );
  end loop;
end $$;

commit;

-- Operational application gates:
-- * exact variant/lot linkage for assays, intervals, quality scores, prices and availability.
-- * public market references are never operational supplier offers or inventory facts.
-- * a procurement plan belongs to one formulation option; do not aggregate alternative formulas.
-- * deterministic interval robustness is not a probability/chance constraint.
-- * every output remains production_eligible=false pending farm/factory/COA release gates.
