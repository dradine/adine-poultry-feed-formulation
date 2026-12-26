-- Adineh v1.3: multi-scenario formulation, price book, market imports and availability.
-- Apply after 0001_scientific_registry.sql and 0002_iran_ingredient_bank.sql.
-- Review tenant JWT claim handling and RLS policies before deployment.
begin;

alter table public.ingredient_catalog
  add column if not exists costing_role text,
  add column if not exists default_optional boolean not null default false,
  add column if not exists requires_product_label boolean not null default false,
  add column if not exists price_required_when_enabled boolean not null default true,
  add column if not exists dose_unit text;

create table if not exists public.price_source_registry (
  source_id text primary key,
  source_name text not null,
  domain text,
  source_type text not null,
  access_status text not null,
  default_quote_status text not null check (default_quote_status in ('PENDING_REVIEW','APPROVED')),
  auto_apply_to_solver boolean not null default false check (auto_apply_to_solver = false),
  refresh_policy text,
  limitations text,
  lineage_notes text,
  created_at timestamptz not null default now()
);

create table if not exists public.ingredient_price_quotes (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  ingredient_id text not null references public.ingredient_catalog(id),
  variant_id text references public.ingredient_variants(variant_id),
  quote_kind text not null check (quote_kind in ('MANUAL_OVERRIDE','SUPPLIER_OFFER','MARKET_REFERENCE','INVOICE_HISTORY')),
  source_id text references public.price_source_registry(source_id),
  source_name text not null,
  source_url text,
  source_locator text,
  source_lineage text,
  supplier text,
  origin_country text,
  origin_region text,
  region text,
  price_value numeric(24,6) not null check (price_value > 0),
  price_unit text not null check (price_unit in ('IRR_PER_KG','TOMAN_PER_KG','IRR_PER_TONNE','TOMAN_PER_TONNE','IRR_PER_BAG','TOMAN_PER_BAG')),
  pack_weight_kg numeric(18,6) check (pack_weight_kg is null or pack_weight_kg > 0),
  normalized_price_irr_per_kg numeric(24,4) check (normalized_price_irr_per_kg is null or normalized_price_irr_per_kg > 0),
  landed_adjustment_irr_per_kg numeric(24,4) not null default 0,
  market_min_irr_per_kg numeric(24,4),
  market_max_irr_per_kg numeric(24,4),
  quote_date date not null,
  fetched_at timestamptz,
  delivery_terms text,
  payment_terms text,
  minimum_order_kg numeric(18,3) check (minimum_order_kg is null or minimum_order_kg >= 0),
  status text not null default 'PENDING_REVIEW' check (status in ('PENDING_REVIEW','APPROVED','REJECTED','EXPIRED')),
  approved_by text,
  approved_at timestamptz,
  raw_payload jsonb not null default '{}'::jsonb,
  notes text,
  created_at timestamptz not null default now(),
  check (market_min_irr_per_kg is null or market_max_irr_per_kg is null or market_min_irr_per_kg <= market_max_irr_per_kg),
  check ((status <> 'APPROVED') or (approved_by is not null and approved_at is not null)),
  check ((price_unit not in ('IRR_PER_BAG','TOMAN_PER_BAG')) or pack_weight_kg is not null)
);
create index if not exists ingredient_price_quotes_lookup_idx
  on public.ingredient_price_quotes(organization_id, ingredient_id, variant_id, quote_date desc, status);

create table if not exists public.ingredient_price_snapshots (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  as_of_date date not null,
  currency text not null default 'IRR' check (currency = 'IRR'),
  price_unit text not null default 'IRR_PER_KG' check (price_unit = 'IRR_PER_KG'),
  selection_policy text not null,
  status text not null check (status in ('COMPLETE','INCOMPLETE','APPROVED','REJECTED')),
  missing_ingredient_ids jsonb not null default '[]'::jsonb,
  warnings jsonb not null default '[]'::jsonb,
  created_by text,
  created_at timestamptz not null default now()
);

create table if not exists public.ingredient_price_snapshot_items (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  price_snapshot_id uuid not null references public.ingredient_price_snapshots(id) on delete cascade,
  ingredient_id text not null references public.ingredient_catalog(id),
  variant_id text references public.ingredient_variants(variant_id),
  price_quote_id uuid not null references public.ingredient_price_quotes(id),
  price_per_kg_irr numeric(24,4) not null check (price_per_kg_irr > 0),
  created_at timestamptz not null default now(),
  unique(price_snapshot_id, ingredient_id, variant_id)
);

create table if not exists public.ingredient_availability_snapshots (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  ingredient_id text not null references public.ingredient_catalog(id),
  variant_id text references public.ingredient_variants(variant_id),
  availability_status text not null check (availability_status in ('AVAILABLE_FOR_PURCHASE','IN_STOCK','LIMITED','UNAVAILABLE','UNKNOWN')),
  stock_kg numeric(18,3) check (stock_kg is null or stock_kg >= 0),
  max_purchase_kg numeric(18,3) check (max_purchase_kg is null or max_purchase_kg >= 0),
  minimum_order_kg numeric(18,3) not null default 0 check (minimum_order_kg >= 0),
  supplier text,
  region text,
  checked_at timestamptz not null,
  source text,
  note text,
  created_at timestamptz not null default now(),
  check ((availability_status <> 'IN_STOCK') or stock_kg is not null),
  check ((availability_status <> 'LIMITED') or (stock_kg is not null or max_purchase_kg is not null))
);
create index if not exists ingredient_availability_lookup_idx
  on public.ingredient_availability_snapshots(organization_id, ingredient_id, checked_at desc);

create table if not exists public.ingredient_quality_scores (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  ingredient_id text not null references public.ingredient_catalog(id),
  variant_id text references public.ingredient_variants(variant_id),
  score numeric(6,3) not null check (score >= 0 and score <= 100),
  score_type text not null,
  method_version text not null,
  source_id text,
  source_locator text not null,
  approved_by text not null,
  approved_at timestamptz not null,
  active boolean not null default true,
  notes text,
  created_at timestamptz not null default now()
);
create index if not exists ingredient_quality_scores_lookup_idx
  on public.ingredient_quality_scores(organization_id, ingredient_id, variant_id, active, approved_at desc);

alter table public.formulation_runs
  add column if not exists request_mode text,
  add column if not exists target_price_per_kg numeric(24,4),
  add column if not exists total_budget numeric(24,4),
  add column if not exists batch_size_kg numeric(18,3),
  add column if not exists price_snapshot_id uuid references public.ingredient_price_snapshots(id),
  add column if not exists alternatives_count integer not null default 0,
  add column if not exists availability_snapshot_ids jsonb not null default '[]'::jsonb;

create table if not exists public.formulation_run_options (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  formulation_run_id uuid not null references public.formulation_runs(id) on delete cascade,
  option_label text not null,
  status text not null,
  objective_name text,
  objective_value numeric(24,8),
  cost_per_kg numeric(24,4),
  batch_cost numeric(24,4),
  quality_score numeric(12,6),
  cost_cap_per_kg numeric(24,4),
  formula_snapshot jsonb not null,
  nutrient_validation jsonb not null,
  price_provenance jsonb not null default '{}'::jsonb,
  availability_warnings jsonb not null default '[]'::jsonb,
  production_eligible boolean not null default false check (production_eligible = false),
  created_at timestamptz not null default now(),
  unique(formulation_run_id, option_label)
);

-- Tenant isolation for all price, availability, score and alternative records.
do $$ declare t text; begin
  foreach t in array array[
    'ingredient_price_quotes',
    'ingredient_price_snapshots',
    'ingredient_price_snapshot_items',
    'ingredient_availability_snapshots',
    'ingredient_quality_scores',
    'formulation_run_options'
  ] loop
    execute format('alter table public.%I enable row level security', t);
    execute format('drop policy if exists %I on public.%I', 'tenant_isolation_' || t, t);
    execute format(
      'create policy %I on public.%I using (organization_id = (auth.jwt() ->> ''tenant_id'')::uuid) with check (organization_id = (auth.jwt() ->> ''tenant_id'')::uuid)',
      'tenant_isolation_' || t, t
    );
  end loop;
end $$;

alter table public.price_source_registry enable row level security;
drop policy if exists read_price_source_registry on public.price_source_registry;
create policy read_price_source_registry on public.price_source_registry
  for select to authenticated using (true);

commit;

-- Application import rules:
-- 1) Normalize every quote to IRR/kg; keep raw amount/unit and source provenance.
-- 2) ITPNews public pages are indicative market references; import as PENDING_REVIEW.
-- 3) A market reference is not proof of supplier, stock, grade, delivery or payment terms.
-- 4) Missing price is never zero. Exclude unpriced optional ingredients or block if required/enabled.
-- 5) Price snapshots are immutable per formulation run; later price edits create a new snapshot.
-- 6) Formulation alternatives are child rows of one run and each must pass independent validation.
-- 7) User-marked unavailable ingredients are excluded and the entire formula is re-optimized.
