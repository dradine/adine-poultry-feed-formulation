
insert into public.ingredient_reference_profiles
(ingredient_id,profile_code,display_name,product_form,processing,species_scope,production_scope,region_scope,basis,source_version_id,evidence_type,profile_status,observation_count,antinutritional_factors,notes)
select x.ingredient_id,x.profile_code,x.display_name,x.product_form,x.processing,'poultry','poultry_unspecified','global literature database','as_reported',sv.source_version_id,
'feed_table_database_average','partial',null,'{}'::jsonb,
'Digestibility-only literature aggregate (AID/SID). Table 3-1 does not provide a complete proximate matrix or digestible amino-acid content in g/kg. Sample n and SD vary by analyte; values are not lot-specific and are not automatically solver-eligible. Source version remains draft; license status unknown.'
from (values
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','NASEM 2026 Table 3-1: Corn grain, dry','dry grain','dry, as printed'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','NASEM 2026 Table 3-1: Corn distillers dried grains with solubles','DDGS with solubles','dried distillers grains with solubles'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','NASEM 2026 Table 3-1: Corn gluten meal','corn gluten meal','protein concentrate; processing details not further specified'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','NASEM 2026 Table 3-1: Feather meal','feather meal','rendered feather meal; processing details not further specified'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','NASEM 2026 Table 3-1: Field peas','field peas','whole field pea ingredient; cultivar not specified'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','NASEM 2026 Table 3-1: Fish meal, mechanical extracted','mechanically extracted fish meal','mechanical extraction'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','NASEM 2026 Table 3-1: Meat and bone meal','meat and bone meal','rendered animal by-product meal'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','NASEM 2026 Table 3-1: Poultry by-product meal','poultry by-product meal','rendered poultry by-product meal'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','NASEM 2026 Table 3-1: Ground grain sorghum, dry','dry ground sorghum grain','ground, dry'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','NASEM 2026 Table 3-1: Soybean meal, solvent extracted, 48% CP','solvent-extracted soybean meal, 48% CP','solvent extracted'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','NASEM 2026 Table 3-1: Soybean meal, solvent extracted, 44% CP','solvent-extracted soybean meal, 44% CP','solvent extracted'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','NASEM 2026 Table 3-1: Sunflower meal, solvent extracted','solvent-extracted sunflower meal','solvent extracted'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','NASEM 2026 Table 3-1: Wheat grain','wheat grain','grain; protein class not specified'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','NASEM 2026 Table 3-1: Wheat middlings','wheat middlings','milling by-product')
) as x(ingredient_id,profile_code,display_name,product_form,processing)
cross join lateral (select sv.source_version_id from public.source_versions sv join public.source_documents d using(source_document_id)
where d.source_id='NASEM_2026_POULTRY' and sv.version_label='NASEM 2026 Table 3-1 visual-audited normalized extract' limit 1) sv
on conflict (ingredient_id,profile_code) do update
set display_name=excluded.display_name,product_form=excluded.product_form,processing=excluded.processing,
source_version_id=excluded.source_version_id,evidence_type=excluded.evidence_type,profile_status='partial',
observation_count=null,notes=excluded.notes;
