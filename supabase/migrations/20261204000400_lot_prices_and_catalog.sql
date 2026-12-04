-- v0.10.3: append-only, time-stamped lot prices and canonical ingredient identities.
create table if not exists public.ingredient_lot_prices (
  price_id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null,
  lot_id uuid not null,
  operation_id uuid not null unique,
  price_per_kg_as_fed numeric not null check (price_per_kg_as_fed >= 0),
  currency text not null check (currency ~ '^[A-Z]{3}$'),
  valid_from timestamptz not null,
  valid_until timestamptz,
  price_source text not null default 'user_entered',
  created_by uuid not null default auth.uid() references auth.users(id),
  created_at timestamptz not null default now(),
  check (valid_until is null or valid_until > valid_from),
  foreign key (tenant_id,lot_id) references public.ingredient_lots(tenant_id,lot_id) on delete restrict
);
create index if not exists ingredient_lot_prices_tenant_lot_valid_idx
  on public.ingredient_lot_prices(tenant_id,lot_id,valid_from desc);
create index if not exists ingredient_lot_prices_created_by_idx
  on public.ingredient_lot_prices(created_by);
alter table public.ingredient_lot_prices enable row level security;
drop policy if exists ingredient_lot_prices_read on public.ingredient_lot_prices;
create policy ingredient_lot_prices_read on public.ingredient_lot_prices for select to authenticated
  using (private.adineh_is_tenant_member(tenant_id));
drop policy if exists ingredient_lot_prices_insert on public.ingredient_lot_prices;
create policy ingredient_lot_prices_insert on public.ingredient_lot_prices for insert to authenticated
  with check (
    created_by = (select auth.uid())
    and private.adineh_has_tenant_role(tenant_id,array['owner','nutritionist','farm_manager'])
  );

insert into public.ingredient_catalog(ingredient_id,canonical_name,ingredient_group,is_active)
values
 ('MAIZE_GRAIN','ذرت دانه‌ای','grains',true),
 ('WHEAT_GRAIN','گندم','grains',true),
 ('BARLEY_GRAIN','جو','grains',true),
 ('SORGHUM_GRAIN','سورگوم','grains',true),
 ('RICE_BRAN','سبوس برنج','byproducts',true),
 ('WHEAT_BRAN','سبوس گندم','byproducts',true),
 ('SOYBEAN_MEAL_46','کنجاله سویا ۴۶٪','protein_meals',true),
 ('SOYBEAN_MEAL_48','کنجاله سویا ۴۸٪','protein_meals',true),
 ('SUNFLOWER_MEAL','کنجاله آفتابگردان','protein_meals',true),
 ('CANOLA_MEAL','کنجاله کانولا','protein_meals',true),
 ('COTTONSEED_MEAL','کنجاله پنبه‌دانه','protein_meals',true),
 ('FISH_MEAL','پودر ماهی','protein_meals',true),
 ('POULTRY_BYPRODUCT_MEAL','پودر ضایعات طیور','protein_meals',true),
 ('VEGETABLE_OIL','روغن گیاهی','oils',true),
 ('SOYBEAN_OIL','روغن سویا','oils',true),
 ('PALM_OIL','روغن پالم','oils',true),
 ('LIMESTONE','کربنات کلسیم','minerals',true),
 ('MONOCALCIUM_PHOSPHATE','مونوکلسیم فسفات','minerals',true),
 ('DICALCIUM_PHOSPHATE','دی‌کلسیم فسفات','minerals',true),
 ('SALT','نمک','minerals',true),
 ('SODIUM_BICARBONATE','بی‌کربنات سدیم','minerals',true),
 ('DL_METHIONINE','دی‌ال متیونین','amino_acids',true),
 ('L_LYSINE_HCL','ال‌لیزین هیدروکلراید','amino_acids',true),
 ('L_THR','ال‌ترئونین','amino_acids',true),
 ('L_TRP','ال‌تریپتوفان','amino_acids',true),
 ('L_VAL','ال‌والین','amino_acids',true),
 ('BROILER_VIT_MIN_PREMIX','پرمیکس ویتامین و مواد معدنی گوشتی','premixes',true)
on conflict (ingredient_id) do update set
 canonical_name=excluded.canonical_name,
 ingredient_group=excluded.ingredient_group,
 is_active=true;

create index if not exists ingredient_lots_coa_reviewed_by_idx on public.ingredient_lots(coa_reviewed_by);
create index if not exists ration_drafts_profile_version_idx on public.ration_drafts(profile_version_id);
create index if not exists ration_drafts_strain_profile_idx on public.ration_drafts(strain_profile_id);
