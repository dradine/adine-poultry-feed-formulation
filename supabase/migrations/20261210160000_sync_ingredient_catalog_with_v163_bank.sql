-- Synchronize the visible ingredient catalog with the v1.6.3 research bank.
-- All 41 bank rows have default_solver_eligible=false. This migration enables catalog/lot intake only.
-- It does not create ingredient-use policies, approve reference profiles, or authorize solver use.

insert into public.ingredient_catalog (
    ingredient_id,
    canonical_name,
    ingredient_group,
    is_active
)
values
    ('MAIZE_GRAIN','ذرت دانه‌ای','grains',true),
    ('WHEAT_GRAIN','گندم دانه‌ای','grains',true),
    ('BARLEY_GRAIN','جو دانه‌ای','grains',true),
    ('SORGHUM_GRAIN','سورگوم','grains',true),
    ('WHEAT_BRAN','سبوس گندم','byproducts',true),
    ('RICE_BRAN_LOW_OIL','سبوس برنج کم‌چرب','byproducts',true),
    ('RICE_BRAN_FULLFAT','سبوس برنج پرچرب','byproducts',true),
    ('SOYBEAN_MEAL_44','کنجاله سویا ۴۴٪','protein_meals',true),
    ('SOYBEAN_MEAL_46','کنجاله سویا ۴۶٪','protein_meals',true),
    ('SOYBEAN_MEAL_48','کنجاله سویا ۴۸٪','protein_meals',true),
    ('CANOLA_MEAL','کنجاله کلزا','protein_meals',true),
    ('SUNFLOWER_MEAL','کنجاله آفتابگردان','protein_meals',true),
    ('CORN_GLUTEN_MEAL','گلوتن ذرت','protein_meals',true),
    ('CORN_GLUTEN_FEED','خوراک گلوتن ذرت','protein_meals',true),
    ('CORN_DDGS','دی‌دی‌جی‌اس ذرت','protein_meals',true),
    ('FISH_MEAL_KILKA','پودر ماهی کیلکا','protein_meals',true),
    ('POULTRY_BYPRODUCT_MEAL','پودر ضایعات طیور','protein_meals',true),
    ('MEAT_BONE_MEAL','پودر گوشت و استخوان','protein_meals',true),
    ('SOYBEAN_OIL','روغن سویا','oils',true),
    ('POULTRY_FAT','چربی طیور','oils',true),
    ('LIMESTONE','کربنات کلسیم','minerals',true),
    ('DICALCIUM_PHOSPHATE','دی‌کلسیم فسفات','minerals',true),
    ('MONOCALCIUM_PHOSPHATE','مونوکلسیم فسفات','minerals',true),
    ('SODIUM_CHLORIDE','نمک','minerals',true),
    ('SODIUM_BICARBONATE','بی‌کربنات سدیم','minerals',true),
    ('POTASSIUM_CARBONATE','کربنات پتاسیم','minerals',true),
    ('DL_METHIONINE','دی‌ال متیونین','amino_acids',true),
    ('L_LYSINE_HCL','ال‌لیزین هیدروکلراید','amino_acids',true),
    ('L_THREONINE','ال‌ترئونین','amino_acids',true),
    ('L_TRYPTOPHAN','ال‌تریپتوفان','amino_acids',true),
    ('L_VALINE','ال‌والین','amino_acids',true),
    ('VITAMIN_PREMIX','پرمیکس ویتامینی','premixes',true),
    ('MINERAL_PREMIX','پرمیکس معدنی','premixes',true),
    ('CHOLINE_CHLORIDE','کولین کلراید','additives',true),
    ('PHYTASE','فیتاز','enzymes',true),
    ('XYLANASE','زایلاناز','enzymes',true),
    ('PROTEASE','پروتئاز','enzymes',true),
    ('TOXIN_BINDER','توکسین‌بایندر','additives',true),
    ('BETAINE','بتائین','additives',true),
    ('FISH_MEAL','پودر ماهی','protein_meals',true),
    ('WHEAT_GLUTEN','گلوتن گندم','protein_meals',true)
on conflict (ingredient_id)
do update set
    canonical_name = excluded.canonical_name,
    ingredient_group = excluded.ingredient_group,
    is_active = true;

-- Preserve research/reference records while moving four one-to-one legacy aliases
-- to their canonical bank identifiers. No lot, analysis, price or tenant data exists yet.
update public.ingredient_reference_profiles
set ingredient_id = case ingredient_id
    when 'SALT' then 'SODIUM_CHLORIDE'
    when 'L_THR' then 'L_THREONINE'
    when 'L_TRP' then 'L_TRYPTOPHAN'
    when 'L_VAL' then 'L_VALINE'
    else ingredient_id
end
where ingredient_id in ('SALT', 'L_THR', 'L_TRP', 'L_VAL');

update public.ingredient_inclusion_guidance
set ingredient_id = case ingredient_id
    when 'SALT' then 'SODIUM_CHLORIDE'
    when 'L_THR' then 'L_THREONINE'
    when 'L_TRP' then 'L_TRYPTOPHAN'
    when 'L_VAL' then 'L_VALINE'
    else ingredient_id
end
where ingredient_id in ('SALT', 'L_THR', 'L_TRP', 'L_VAL');

update public.ingredient_specification_limits
set ingredient_id = case ingredient_id
    when 'SALT' then 'SODIUM_CHLORIDE'
    when 'L_THR' then 'L_THREONINE'
    when 'L_TRP' then 'L_TRYPTOPHAN'
    when 'L_VAL' then 'L_VALINE'
    else ingredient_id
end
where ingredient_id in ('SALT', 'L_THR', 'L_TRP', 'L_VAL');

update public.ingredient_quality_markers
set ingredient_id = case ingredient_id
    when 'SALT' then 'SODIUM_CHLORIDE'
    when 'L_THR' then 'L_THREONINE'
    when 'L_TRP' then 'L_TRYPTOPHAN'
    when 'L_VAL' then 'L_VALINE'
    else ingredient_id
end
where ingredient_id in ('SALT', 'L_THR', 'L_TRP', 'L_VAL');

update public.ingredient_use_policies
set ingredient_id = case ingredient_id
    when 'SALT' then 'SODIUM_CHLORIDE'
    when 'L_THR' then 'L_THREONINE'
    when 'L_TRP' then 'L_TRYPTOPHAN'
    when 'L_VAL' then 'L_VALINE'
    else ingredient_id
end
where ingredient_id in ('SALT', 'L_THR', 'L_TRP', 'L_VAL');

-- Hide ambiguous legacy aliases where the bank now has distinct canonical identifiers.
-- Existing reference records are preserved; no rows or foreign-key references are deleted.
update public.ingredient_catalog
set is_active = false
where ingredient_id in (
    'RICE_BRAN',
    'SALT',
    'L_THR',
    'L_TRP',
    'L_VAL',
    'BROILER_VIT_MIN_PREMIX'
);
