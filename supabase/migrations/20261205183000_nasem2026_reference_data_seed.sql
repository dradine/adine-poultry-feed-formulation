
-- NASEM 2026 research-reference ingestion. Source license remains unknown; source versions stay draft.
alter table public.ingredient_aa_digestibility add column if not exists sd_pct numeric check (sd_pct is null or sd_pct between 0 and 100);
alter table public.ingredient_reference_profiles drop constraint if exists ingredient_reference_profiles_basis_check;
alter table public.ingredient_reference_profiles add constraint ingredient_reference_profiles_basis_check check (basis in ('as_fed','dry_matter','as_reported'));
alter table public.ingredient_reference_values drop constraint if exists ingredient_reference_values_basis_check;
alter table public.ingredient_reference_values add constraint ingredient_reference_values_basis_check check (basis in ('as_fed','dry_matter','as_reported'));
insert into public.nutrient_definitions(nutrient_id,canonical_name,unit_dimension,description,is_active)
values ('AME','Apparent metabolizable energy','energy','Apparent metabolizable energy, kept distinct from nitrogen-corrected AMEn.',true)
on conflict (nutrient_id) do nothing;
insert into public.ingredient_catalog(ingredient_id,canonical_name,ingredient_group,is_active) values
('FEATHER_MEAL','Feather meal','protein_meals',false),('FIELD_PEAS','Field peas','legumes',false),('MEAT_BONE_MEAL','Meat and bone meal','protein_meals',false),
('SOYBEAN_MEAL_44','Soybean meal, solvent extracted, 44% CP','protein_meals',false),('RYE_GRAIN','Rye grain','grains',false),
('SOYBEAN_MEAL_SOLVENT_EXTRACTED','Soybean meal, solvent extracted, CP unspecified','protein_meals',false),('POULTRY_FAT','Poultry fat','oils',false)
on conflict (ingredient_id) do nothing;
insert into public.source_versions(source_document_id,version_label,sha256,locator,approval_status,hash_scope)
select d.source_document_id,'NASEM 2026 Table 3-1 visual-audited normalized extract',encode(digest(convert_to('﻿NASEM Table 3-1 — visual-audited canonical data,,,,,,,,,,,
"PDF pp.77–80. 14 ingredients × 19 analytes = 266 records. Values are transcribed from the rendered table panels and corrected where OCR dropped decimal points or misaligned wrapped rows. AID and SID remain distinct. Means are literature aggregates, not batch-specific ingredient assays; do not silently use as a universal matrix.",,,,,,,,,,,
,,,,,,,,,,,
PDF page,Ingredient,AAFCO No.,Analyte,AID mean (%),AID n,AID SD,SID mean (%),SID n,SID SD,Transcription provenance,Use restriction
77,"Corn grain, dry",48.4,Crude protein (N × 6.25),79,1,,91.3,1,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn distillers dried grains with solubles,27.6,Crude protein (N × 6.25),,,,70.1,1,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,"Corn grain, dry",48.4,Arginine,85.8,5,1.3,90.3,16,5.04,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn distillers dried grains with solubles,27.6,Arginine,77.9,3,1.81,77.1,12,8.19,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,"Corn grain, dry",48.4,Histidine,84.5,4,2.38,88,15,6.44,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn distillers dried grains with solubles,27.6,Histidine,70.6,3,1.93,71.4,12,8.5,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,"Corn grain, dry",48.4,Isoleucine,82.4,5,2.07,87.2,16,8.64,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn distillers dried grains with solubles,27.6,Isoleucine,71.1,3,1.92,73.6,12,7.96,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,"Corn grain, dry",48.4,Leucine,90,5,1.22,92.2,16,4.12,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn distillers dried grains with solubles,27.6,Leucine,81.3,3,1.91,82.3,12,6.25,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,"Corn grain, dry",48.4,Lysine,75.8,5,4.44,82.6,16,9.35,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn distillers dried grains with solubles,27.6,Lysine,52.2,3,2.62,60.8,11,6.99,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,"Corn grain, dry",48.4,Methionine,88.6,5,1.82,90.7,16,6.36,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn distillers dried grains with solubles,27.6,Methionine,76.4,3,3.67,78.3,12,9.87,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,"Corn grain, dry",48.4,Phenylalanine,86.2,5,1.3,91,16,5.39,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn distillers dried grains with solubles,27.6,Phenylalanine,71.8,3,1.82,78.7,12,6.97,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,"Corn grain, dry",48.4,Threonine,65.4,5,3.65,79.6,16,6.83,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn distillers dried grains with solubles,27.6,Threonine,58,3,2.75,63.8,12,8.7,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,"Corn grain, dry",48.4,Tryptophan,,,,86,5,5.2,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn distillers dried grains with solubles,27.6,Tryptophan,73.6,3,2.96,76.4,8,7.2,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,"Corn grain, dry",48.4,Valine,81,5,2.35,86.9,16,6.44,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn distillers dried grains with solubles,27.6,Valine,71.1,3,1.91,72.8,12,8.76,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,"Corn grain, dry",48.4,Alanine,88.2,5,1.48,90.3,14,4.97,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn distillers dried grains with solubles,27.6,Alanine,78.3,3,1.97,77.3,10,7.25,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,"Corn grain, dry",48.4,Aspartic acid,77.2,5,2.77,83.6,14,8.63,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn distillers dried grains with solubles,27.6,Aspartic acid,61.2,3,2.55,65.1,10,10.36,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,"Corn grain, dry",48.4,Cysteine,71,1,,83.1,11,5.88,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn distillers dried grains with solubles,27.6,Cysteine,64.4,3,3.46,70.7,12,9,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,"Corn grain, dry",48.4,Glutamic acid,90.2,5,0.84,91.5,14,4.96,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn distillers dried grains with solubles,27.6,Glutamic acid,71.3,3,2.34,76.8,10,8.56,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,"Corn grain, dry",48.4,Glycine,75,4,2.45,83.1,11,8.36,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn distillers dried grains with solubles,27.6,Glycine,64.1,3,2.06,68.5,10,10.73,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,"Corn grain, dry",48.4,Proline,,,,85.9,7,6.5,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn distillers dried grains with solubles,27.6,Proline,75.1,3,2.48,74,10,9.05,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,"Corn grain, dry",48.4,Serine,77.4,5,2.61,86,14,6.85,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn distillers dried grains with solubles,27.6,Serine,68.1,3,2.45,73.2,11,8.58,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,"Corn grain, dry",48.4,Tyrosine,77,5,2.35,86.3,14,3.07,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn distillers dried grains with solubles,27.6,Tyrosine,76.7,3,2.8,79.1,10,6.72,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn gluten meal,48.14,Crude protein (N × 6.25),,,,,,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Feather meal,9.15,Crude protein (N × 6.25),59,1,,,,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn gluten meal,48.14,Arginine,94,2,1.41,73.3,6,17.53,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Feather meal,9.15,Arginine,67.8,3,2.36,66.2,6,5.74,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn gluten meal,48.14,Histidine,,,,91.9,6,3.69,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Feather meal,9.15,Histidine,60.9,3,7.07,58.9,6,6.74,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn gluten meal,48.14,Isoleucine,92,2,0,86.5,3,4.5,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Feather meal,9.15,Isoleucine,72.4,3,2.12,72.6,6,2.22,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn gluten meal,48.14,Leucine,95.5,2,2.12,90.5,6,3.93,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Feather meal,9.15,Leucine,67.7,3,3.21,66.8,6,4.2,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn gluten meal,48.14,Lysine,85.5,2,0.71,93.7,6,4.36,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Feather meal,9.15,Lysine,55.5,3,1.29,55.3,6,3.54,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn gluten meal,48.14,Methionine,94,2,1.41,84.6,6,3.34,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Feather meal,9.15,Methionine,61.3,3,6.46,59.1,6,14.8,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn gluten meal,48.14,Phenylalanine,95,2,1.41,93,6,3.39,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Feather meal,9.15,Phenylalanine,72.7,3,0.58,71.4,6,5.53,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn gluten meal,48.14,Threonine,89,2,0,92.9,6,4.13,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Feather meal,9.15,Threonine,54.1,3,3.59,52.6,6,6.34,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn gluten meal,48.14,Tryptophan,83.5,2,0.71,87.1,6,4.7,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Feather meal,9.15,Tryptophan,,,,45,1,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn gluten meal,48.14,Valine,93,2,1.41,79.5,3,11.7,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Feather meal,9.15,Valine,68,3,3,67.4,6,3.61,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn gluten meal,48.14,Alanine,94.5,2,0.71,89.5,6,5.19,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Feather meal,9.15,Alanine,64.7,3,3.11,63.2,5,4.74,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn gluten meal,48.14,Aspartic acid,89.5,2,0.71,92.5,4,4.68,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Feather meal,9.15,Aspartic acid,35.8,3,4.33,32.2,5,8.48,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn gluten meal,48.14,Cysteine,83.5,2,4.95,89.2,5,5.51,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Feather meal,9.15,Cysteine,42.7,2,10.89,42,5,7.57,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn gluten meal,48.14,Glutamic acid,94.5,2,2.12,84.9,6,6.28,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Feather meal,9.15,Glutamic acid,58.1,3,3.77,55.8,5,6.57,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn gluten meal,48.14,Glycine,,,,90.7,5,7.6,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Feather meal,9.15,Glycine,66.4,2,3.32,67.3,2,3.54,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn gluten meal,48.14,Proline,95.5,2,0.71,,,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Feather meal,9.15,Proline,66.5,2,9.26,61,1,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn gluten meal,48.14,Serine,92.5,2,0.71,90.8,4,5.95,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Feather meal,9.15,Serine,63.4,3,2.16,62.5,5,6.47,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Corn gluten meal,48.14,Tyrosine,,,,91.2,5,3.67,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
77,Feather meal,9.15,Tyrosine,67,2,1.41,65.4,4,3.78,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Field peas,none,Crude protein (N × 6.25),78.8,7,4.8,88.3,1,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,"Fish meal, mechanical extracted",51.14,Crude protein (N × 6.25),79,1,,,,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Field peas,none,Arginine,89.1,19,2.75,91.2,12,3.21,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,"Fish meal, mechanical extracted",51.14,Arginine,82,2,2.83,83.7,8,7.86,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Field peas,none,Histidine,83.9,16,5.57,84.6,8,4.38,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,"Fish meal, mechanical extracted",51.14,Histidine,76,2,0,80,8,6.58,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Field peas,none,Isoleucine,80.2,19,4.54,83.8,12,4.84,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,"Fish meal, mechanical extracted",51.14,Isoleucine,83.5,2,3.54,81.7,8,9.52,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Field peas,none,Leucine,81.5,20,4.47,83.9,12,4.91,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,"Fish meal, mechanical extracted",51.14,Leucine,84,2,1.41,82.8,8,8.45,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Field peas,none,Lysine,87.3,20,2.84,89.5,12,2.59,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,"Fish meal, mechanical extracted",51.14,Lysine,85,2,1.41,83.5,8,7.66,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Field peas,none,Methionine,79.9,19,5.27,85.3,12,5.41,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,"Fish meal, mechanical extracted",51.14,Methionine,85,2,2.83,82.9,8,8.37,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Field peas,none,Phenylalanine,81.3,19,5.04,86,12,5.78,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,"Fish meal, mechanical extracted",51.14,Phenylalanine,82,2,1.41,80.9,8,9.67,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Field peas,none,Threonine,76.5,20,4.6,81.9,12,4.73,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,"Fish meal, mechanical extracted",51.14,Threonine,75,2,1.41,78.3,8,8.59,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Field peas,none,Tryptophan,76.5,8,3.97,76.3,2,1.84,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,"Fish meal, mechanical extracted",51.14,Tryptophan,,,,84,2,8.41,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Field peas,none,Valine,79.4,19,4.77,83.2,12,5.4,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,"Fish meal, mechanical extracted",51.14,Valine,82.5,2,0.71,80.4,8,8.67,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Field peas,none,Alanine,80.5,20,4.49,83.8,10,5.79,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,"Fish meal, mechanical extracted",51.14,Alanine,79,2,2.83,79.8,7,8.67,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Field peas,none,Aspartic acid,82.5,19,5.12,83.7,10,4.65,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,"Fish meal, mechanical extracted",51.14,Aspartic acid,72.5,2,3.54,72.6,7,8.41,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Field peas,none,Cysteine,66.7,20,4.53,74.3,12,6.08,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,"Fish meal, mechanical extracted",51.14,Cysteine,57,1,,64.6,7,8.92,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Field peas,none,Glutamic acid,88.1,19,2.96,88.3,10,7.51,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,"Fish meal, mechanical extracted",51.14,Glutamic acid,81,2,1.41,80,7,9.33,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Field peas,none,Glycine,77,11,5.81,84.2,11,5.87,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,"Fish meal, mechanical extracted",51.14,Glycine,71,1,,75.2,2,4.41,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Field peas,none,Proline,77.6,14,7.21,82.8,5,10.6,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,"Fish meal, mechanical extracted",51.14,Proline,,,,81.5,2,5.09,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Field peas,none,Serine,79,19,4.48,83.3,11,4.64,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,"Fish meal, mechanical extracted",51.14,Serine,72,2,2.83,74.6,7,9.16,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Field peas,none,Tyrosine,77.1,6,6.34,83.9,6,4.26,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,"Fish meal, mechanical extracted",51.14,Tyrosine,79.5,2,3.54,78.6,7,9.84,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Meat and bone meal,9.41,Crude protein (N × 6.25),76,8,5.53,,,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Poultry by-product meal,9.1,Crude protein (N × 6.25),,,,,,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Meat and bone meal,9.41,Arginine,73.2,11,7.63,77.3,30,5.54,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Poultry by-product meal,9.1,Arginine,81.2,1,,80.8,2,2.47,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Meat and bone meal,9.41,Histidine,68,11,10.33,72.3,30,8.49,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Poultry by-product meal,9.1,Histidine,75.5,1,,75.6,2,2.19,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Meat and bone meal,9.41,Isoleucine,66.7,11,11.74,71.9,30,9.32,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Poultry by-product meal,9.1,Isoleucine,75.2,1,,76.4,2,1.91,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Meat and bone meal,9.41,Leucine,69.8,11,9.45,74.2,30,8.03,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Poultry by-product meal,9.1,Leucine,71.8,1,,78.4,2,1.91,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Meat and bone meal,9.41,Lysine,70.2,11,9.83,73,30,8.85,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Poultry by-product meal,9.1,Lysine,76.7,1,,74.5,2,4.95,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Meat and bone meal,9.41,Methionine,70.5,11,11.39,73.5,30,9.59,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Poultry by-product meal,9.1,Methionine,80.3,1,,79.4,2,3.32,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Meat and bone meal,9.41,Phenylalanine,72.3,11,9.32,75.5,30,7.94,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Poultry by-product meal,9.1,Phenylalanine,78.2,1,,81.4,2,6.22,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Meat and bone meal,9.41,Threonine,59.5,11,11.53,68.7,30,9.64,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Poultry by-product meal,9.1,Threonine,70.2,1,,73.2,2,3.04,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Meat and bone meal,9.41,Tryptophan,79.6,9,5.9,60.1,2,7.21,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Poultry by-product meal,9.1,Tryptophan,,,,78,1,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Meat and bone meal,9.41,Valine,68.8,11,11.06,72.3,30,8.47,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Poultry by-product meal,9.1,Valine,75.7,1,,76.1,2,2.97,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Meat and bone meal,9.41,Alanine,71.4,11,8.38,75.3,29,6.36,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Poultry by-product meal,9.1,Alanine,78.9,1,,80.2,1,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Meat and bone meal,9.41,Aspartic acid,55,11,11.81,59.7,29,10.37,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Poultry by-product meal,9.1,Aspartic acid,59,1,,61.3,1,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Meat and bone meal,9.41,Cysteine,25.8,8,8.56,45.5,29,16.13,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Poultry by-product meal,9.1,Cysteine,50.6,1,,56.8,2,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Meat and bone meal,9.41,Glutamic acid,70.5,11,10.8,72.6,29,6.65,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Poultry by-product meal,9.1,Glutamic acid,75.8,1,,71.4,1,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Meat and bone meal,9.41,Glycine,67.5,11,8.86,71.1,26,6.14,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Poultry by-product meal,9.1,Glycine,75.7,1,,76.7,1,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Meat and bone meal,9.41,Proline,62.5,9,8.59,68.2,29,7.24,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Poultry by-product meal,9.1,Proline,71.3,1,,73.1,1,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Meat and bone meal,9.41,Serine,57.7,11,10.12,66.8,29,8.3,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Poultry by-product meal,9.1,Serine,68.4,1,,72.1,1,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Meat and bone meal,9.41,Tyrosine,66.8,11,11.55,71.1,22,9.89,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
78,Poultry by-product meal,9.1,Tyrosine,,,,,,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Ground grain sorghum, dry",42.1,Crude protein (N × 6.25),79,1,,,,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 48% CP",84.61,Crude protein (N × 6.25),78.2,3,7.83,89,2,1.7,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Ground grain sorghum, dry",42.1,Arginine,80.6,5,0.89,87.8,7,2.24,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 48% CP",84.61,Arginine,87.8,7,3.03,93.5,4,1.77,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Ground grain sorghum, dry",42.1,Histidine,75,5,2.45,79.8,7,4.33,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 48% CP",84.61,Histidine,86,4,3.13,90.9,4,1.69,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Ground grain sorghum, dry",42.1,Isoleucine,81.2,5,1.64,87.5,7,2.19,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 48% CP",84.61,Isoleucine,82.9,7,5.34,90.1,4,4.25,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Ground grain sorghum, dry",42.1,Leucine,84.6,5,1.67,87.6,7,1.42,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 48% CP",84.61,Leucine,82.7,7,5.14,89.1,4,1.56,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Ground grain sorghum, dry",42.1,Lysine,73,5,4.18,85.4,7,5.55,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 48% CP",84.61,Lysine,86.1,7,4.14,90.9,4,3.39,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Ground grain sorghum, dry",42.1,Methionine,84,5,2.24,88.8,7,2.96,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 48% CP",84.61,Methionine,87.4,7,8.56,91.9,4,4.66,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Ground grain sorghum, dry",42.1,Phenylalanine,83.2,5,1.79,88.8,7,1.78,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 48% CP",84.61,Phenylalanine,83.9,7,4.49,88.3,4,3.76,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Ground grain sorghum, dry",42.1,Threonine,68.4,5,2.51,82.3,7,4.46,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 48% CP",84.61,Threonine,77.5,7,4.92,90.4,4,5.14,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Ground grain sorghum, dry",42.1,Tryptophan,,,,84.1,2,4.1,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 48% CP",84.61,Tryptophan,72,1,,86.5,3,3.27,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Ground grain sorghum, dry",42.1,Valine,79.8,5,2.28,85.8,7,2.89,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 48% CP",84.61,Valine,81.7,7,5.74,89,4,2.89,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Ground grain sorghum, dry",42.1,Alanine,84.8,5,1.3,87.9,6,1.32,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 48% CP",84.61,Alanine,80.8,7,5.57,89,3,2.36,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Ground grain sorghum, dry",42.1,Aspartic acid,79,5,1.58,85.8,6,2.43,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 48% CP",84.61,Aspartic acid,81.3,7,4.13,89,3,2.54,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Ground grain sorghum, dry",42.1,Cysteine,80,1,,81.6,3,9.72,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 48% CP",84.61,Cysteine,66,3,13.06,81.6,3,4.82,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Ground grain sorghum, dry",42.1,Glutamic acid,84.4,5,2.51,87.5,6,2.18,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 48% CP",84.61,Glutamic acid,86.5,7,3.09,91.7,3,0.39,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Ground grain sorghum, dry",42.1,Glycine,73,4,2.71,84.6,5,6.44,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 48% CP",84.61,Glycine,79.5,4,6.41,87.8,3,2.39,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Ground grain sorghum, dry",42.1,Proline,,,,79.1,1,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 48% CP",84.61,Proline,83.7,4,4.41,89.9,3,2.06,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Ground grain sorghum, dry",42.1,Serine,75.8,5,2.59,86.1,6,4.31,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 48% CP",84.61,Serine,80.5,7,4.49,90.2,3,4.23,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Ground grain sorghum, dry",42.1,Tyrosine,75,5,1.58,82.8,6,1.9,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 48% CP",84.61,Tyrosine,86.1,5,1.34,91.7,1,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 44% CP",84.61,Crude protein (N × 6.25),78.2,3,7.83,89,2,1.7,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Sunflower meal, solvent extracted",71.221,Crude protein (N × 6.25),76.1,2,4.1,,,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 44% CP",84.61,Arginine,87.8,7,3.03,93.5,4,1.77,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Sunflower meal, solvent extracted",71.221,Arginine,90.3,3,3.61,92,4,2.99,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 44% CP",84.61,Histidine,86,4,3.13,90.9,4,1.69,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Sunflower meal, solvent extracted",71.221,Histidine,78.1,2,6.93,82.6,3,6.77,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 44% CP",84.61,Isoleucine,82.9,7,5.34,90.1,4,4.25,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Sunflower meal, solvent extracted",71.221,Isoleucine,83.7,3,5.03,86.9,4,4.49,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 44% CP",84.61,Leucine,82.7,7,5.14,89.1,4,1.56,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Sunflower meal, solvent extracted",71.221,Leucine,82.5,3,4.77,85.7,4,4.23,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 44% CP",84.61,Lysine,86.1,7,4.14,90.9,4,3.39,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Sunflower meal, solvent extracted",71.221,Lysine,85.2,3,9.65,87.8,4,7.86,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 44% CP",84.61,Methionine,87.4,7,8.56,91.9,4,4.66,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Sunflower meal, solvent extracted",71.221,Methionine,90,2,7.07,91.7,3,4.93,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 44% CP",84.61,Phenylalanine,83.9,7,4.49,88.3,4,3.76,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Sunflower meal, solvent extracted",71.221,Phenylalanine,82.1,3,8,86,4,7.11,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 44% CP",84.61,Threonine,77.5,7,4.92,90.4,4,5.14,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Sunflower meal, solvent extracted",71.221,Threonine,72.5,3,3.72,78.2,4,3.84,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 44% CP",84.61,Tryptophan,72,1,,86.5,3,3.27,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Sunflower meal, solvent extracted",71.221,Tryptophan,,,,87,1,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 44% CP",84.61,Valine,81.7,7,5.74,89,4,2.89,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Sunflower meal, solvent extracted",71.221,Valine,82.1,3,4.85,85.2,4,4.42,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 44% CP",84.61,Alanine,80.8,7,5.57,89,3,2.36,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Sunflower meal, solvent extracted",71.221,Alanine,82.6,3,4.13,85.3,3,4.11,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 44% CP",84.61,Aspartic acid,81.3,7,4.13,89,3,2.54,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Sunflower meal, solvent extracted",71.221,Aspartic acid,79.1,3,5.8,81.3,3,5.73,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 44% CP",84.61,Cysteine,66,3,13.06,81.6,3,4.82,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Sunflower meal, solvent extracted",71.221,Cysteine,92,1,,87.7,2,10.88,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 44% CP",84.61,Glutamic acid,86.5,7,3.09,91.7,3,0.39,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Sunflower meal, solvent extracted",71.221,Glutamic acid,88.9,3,3.78,90.1,3,3.76,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 44% CP",84.61,Glycine,79.5,4,6.41,87.8,3,2.39,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Sunflower meal, solvent extracted",71.221,Glycine,68.3,2,8.06,71.1,2,7.92,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 44% CP",84.61,Proline,83.7,4,4.41,89.9,3,2.06,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Sunflower meal, solvent extracted",71.221,Proline,,,,,,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 44% CP",84.61,Serine,80.5,7,4.49,90.2,3,4.23,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Sunflower meal, solvent extracted",71.221,Serine,72.6,3,4.22,76.5,3,3.66,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Soybean meal, solvent extracted, 44% CP",84.61,Tyrosine,86.1,5,1.34,91.7,1,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
79,"Sunflower meal, solvent extracted",71.221,Tyrosine,82.9,3,4.8,85.1,3,6.41,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat grain,none,Crude protein (N × 6.25),82,1,,,,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat middlings,96.5,Crude protein (N × 6.25),73,1,,66,1,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat grain,none,Arginine,77.6,5,4.39,83,8,4.59,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat middlings,96.5,Arginine,77,1,,75.2,3,9.06,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat grain,none,Histidine,77.8,5,5.89,84.3,8,5.6,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat middlings,96.5,Histidine,74,1,,75.3,3,7.81,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat grain,none,Isoleucine,81.2,5,3.03,84.6,8,11.12,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat middlings,96.5,Isoleucine,75,1,,77,3,9.33,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat grain,none,Leucine,83.8,5,2.59,89.2,8,4.23,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat middlings,96.5,Leucine,77,1,,77.2,3,8.1,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat grain,none,Lysine,69.2,5,8.81,81.2,5,3.03,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat middlings,96.5,Lysine,74,1,,75.3,3,8.9,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat grain,none,Methionine,81.6,5,6.62,84.4,8,9.86,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat middlings,96.5,Methionine,79,1,,79.1,3,9.19,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat grain,none,Phenylalanine,84.4,5,2.7,90.3,8,4.32,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat middlings,96.5,Phenylalanine,77,1,,78.7,3,5.48,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat grain,none,Threonine,65,5,5.83,79.4,8,10.58,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat middlings,96.5,Threonine,64,1,,68.7,3,11.55,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat grain,none,Tryptophan,,,,86,1,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat middlings,96.5,Tryptophan,,,,79,1,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat grain,none,Valine,78,5,3.81,84.8,8,6.94,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat middlings,96.5,Valine,73,1,,73.5,3,9.49,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat grain,none,Alanine,76.2,5,4.66,79.8,7,11.12,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat middlings,96.5,Alanine,74,1,,69,2,13.28,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat grain,none,Aspartic acid,69.8,5,5.97,73.5,7,13.34,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat middlings,96.5,Aspartic acid,72,1,,69.5,2,10.47,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat grain,none,Cysteine,87,1,,87.3,4,7.19,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat middlings,96.5,Cysteine,71,1,,74.3,3,5.88,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat grain,none,Glutamic acid,93.4,5,2.61,94.8,7,3.24,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat middlings,96.5,Glutamic acid,87,1,,85,2,6.08,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat grain,none,Glycine,74,4,5.35,84.7,4,4.93,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat middlings,96.5,Glycine,69,1,,66.4,2,12.01,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat grain,none,Proline,,,,,,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat middlings,96.5,Proline,,,,77.5,1,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat grain,none,Serine,76.6,5,5.32,84.3,7,7.18,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat middlings,96.5,Serine,72,1,,71.6,2,10.66,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat grain,none,Tyrosine,68.8,5,9.09,80.8,7,5.46,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
80,Wheat middlings,96.5,Tyrosine,70,1,,76.6,1,,Visual comparison to rendered source page; OCR PSM6/PSM4 used as transcription aid; manual image correction applied where documented,Reference literature mean only; not a batch-specific assay; not automatically solver-eligible
','UTF8'),'sha256'),'hex'),
'https://doi.org/10.17226/25395 (Table 3-1, PDF pp.77-80)','draft','normalized_extract'
from public.source_documents d where d.source_id='NASEM_2026_POULTRY'
on conflict (source_document_id,version_label,sha256) do nothing;
insert into public.source_versions(source_document_id,version_label,sha256,locator,approval_status,hash_scope)
select d.source_document_id,'NASEM 2026 Appendix C Table C-3 normal-font normalized extract',encode(digest(convert_to('﻿NASEM Appendix C — Table C-3 ingredient energy estimates,,,,,,,,,,
"PDF pp. 688–690. Four distinct study designs/systems are retained separately: AME regression, AME substitution, AMEn regression, AMEn substitution. Values copied from printed summary table. AME and AMEn are not interchangeable. Missing entries remain blank/NA as printed; do not treat as zero.",,,,,,,,,,
,,,,,,,,,,
Method / table,Ingredient,Number of studies,Average dry matter %,Energy mean kcal/kg,SD kcal/kg,Range kcal/kg,Unit,PDF pages,Source table,Interpretation
C-3a AME regression,"Corn grain, as-fed",,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3a AME regression,"Wheat grain, higher protein",,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3a AME regression,Sorghum,,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3a AME regression,Barley grain,3,,2740,140,2622–2894,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3a AME regression,Rye grain,1,,3053,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3a AME regression,"Soybean meal, solvent extracted",,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3a AME regression,"Canola meal (rapeseed meal), solvent extracted",,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3a AME regression,Sunflower meal,,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3a AME regression,Field peas,,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3a AME regression,Meat and bone meal,6,96,2903,245,2512–3125,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3a AME regression,Meat meal,,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3a AME regression,Poultry by-product meal,,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3a AME regression,"Fish meal, mechanical extracted",,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3a AME regression,Corn distillers dried grains with solubles,1,NA,2800,NA,NA,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3a AME regression,Soy oil,,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3a AME regression,Palm oil,,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3a AME regression,Poultry fat,,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3b AME substitution,"Corn grain, as-fed",7,89.26,3341,75,3213–3408,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3b AME substitution,"Wheat grain, higher protein",9,89.5,3301,142,2958–3470,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3b AME substitution,Sorghum,3,89.9,3099,330,2815–3750,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3b AME substitution,Barley grain,17,,3051,264,2447–3461,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3b AME substitution,Rye grain,,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3b AME substitution,"Soybean meal, solvent extracted",,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3b AME substitution,"Canola meal (rapeseed meal), solvent extracted",8,,3279,129,3061–3411,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3b AME substitution,Sunflower meal,,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3b AME substitution,Field peas,7,87.7,2675,327.8,2245–3296,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3b AME substitution,Meat and bone meal,3,96,2332,151,1353–4070,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3b AME substitution,Meat meal,,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3b AME substitution,Poultry by-product meal,,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3b AME substitution,"Fish meal, mechanical extracted",,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3b AME substitution,Corn distillers dried grains with solubles,0,NA,NA,NA,NA,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3b AME substitution,Soy oil,,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3b AME substitution,Palm oil,,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3b AME substitution,Poultry fat,,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3c AMEn regression,"Corn grain, as-fed",,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3c AMEn regression,"Wheat grain, higher protein",,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3c AMEn regression,Sorghum,,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3c AMEn regression,Barley grain,3,,2629,188,2481–2841,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3c AMEn regression,Rye grain,,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3c AMEn regression,"Soybean meal, solvent extracted",2,,2617,84,2557–2677,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3c AMEn regression,"Canola meal (rapeseed meal), solvent extracted",3,90,2067,115,2000–2200,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3c AMEn regression,Sunflower meal,,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3c AMEn regression,Field peas,,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3c AMEn regression,Meat and bone meal,8,96,2263,718,1088–2887,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3c AMEn regression,Meat meal,,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3c AMEn regression,Poultry by-product meal,,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3c AMEn regression,"Fish meal, mechanical extracted",,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3c AMEn regression,Corn distillers dried grains with solubles,1,NA,2688,NA,NA,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3c AMEn regression,Soy oil,,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3c AMEn regression,Palm oil,,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3c AMEn regression,Poultry fat,,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3d AMEn substitution,"Corn grain, as-fed",12,88.57,3165,175,2911–3370,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3d AMEn substitution,"Wheat grain, higher protein",15,89.6,3241,134.4,2882–3411,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3d AMEn substitution,Sorghum,3,89.9,2975,352,2653–3681,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3d AMEn substitution,Barley grain,17,,2965,270,2371–3377,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3d AMEn substitution,Rye grain,,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3d AMEn substitution,"Soybean meal, solvent extracted",21,90,2477,203,1928–2680,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3d AMEn substitution,"Canola meal (rapeseed meal), solvent extracted",10,90,2821,550,1608–3151,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3d AMEn substitution,Sunflower meal,,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3d AMEn substitution,Field peas,12,87.5,2337,264.9,2109–2938,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3d AMEn substitution,Meat and bone meal,1,96,4070,,4070,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3d AMEn substitution,Meat meal,,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3d AMEn substitution,Poultry by-product meal,,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3d AMEn substitution,"Fish meal, mechanical extracted",,,,,,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3d AMEn substitution,Corn distillers dried grains with solubles,5,NA,2554,351,1869–3634,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3d AMEn substitution,Soy oil,1,NA,8809,302,8470–9049,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3d AMEn substitution,Palm oil,2,NA,6651,1430,5320–8164,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.
C-3d AMEn substitution,Poultry fat,1,NA,8179,304,7837–8418,kcal/kg,PDF pp. 688–690,Table C-3,Dash/blank means no value reported; do not impute zero.

---CELL-STYLES---
﻿Appendix C Table C-3 — cell-level evidence style,,,,,,,,,
PDF pp.688–690. The footnote states normal-font values are from studies meeting Table C-1 rigor specifications; bold-italic values are guidance levels based on estimates where evidence was insufficient. This sheet preserves font style for individual numeric cells; do not treat guidance values as equally strong evidence.,,,,,,,,,
,,,,,,,,,
Subtable,PDF page,Ingredient label as printed / nearest row label,Value column,Printed cell text,PDF font,PDF flags,Evidence class,X center,Y center
C-3a,688,"Corn grain, as-fed",Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,227.48,308
C-3a,688,"Corn grain, as-fed",Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,303.48,308
C-3a,688,"Corn grain, as-fed",Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,387.6,308
C-3a,688,"Corn grain, as-fed",Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,475.79,308
C-3a,688,"Corn grain, as-fed",Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,518.72,308
C-3a,688,"Wheat grain, higher protein",Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,227.48,319.6
C-3a,688,"Wheat grain, higher protein",Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,303.48,319.6
C-3a,688,"Wheat grain, higher protein",Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,387.6,319.6
C-3a,688,"Wheat grain, higher protein",Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,475.79,319.6
C-3a,688,"Wheat grain, higher protein",Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,518.72,319.6
C-3a,688,Sorghum,Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,227.48,331.2
C-3a,688,Sorghum,Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,303.48,331.2
C-3a,688,Sorghum,Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,387.6,331.2
C-3a,688,Sorghum,Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,475.79,331.2
C-3a,688,Sorghum,Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,518.72,331.2
C-3a,688,Barley grain,Number of studies,3,TimesNewRomanPSMT,4,Study_meets_rigor_normal,225.3,342.8
C-3a,688,Barley grain,Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,303.48,342.8
C-3a,688,Barley grain,Energy mean (kcal/kg),"2,740",TimesNewRomanPSMT,4,Study_meets_rigor_normal,392.39,342.8
C-3a,688,Barley grain,Standard deviation,140,TimesNewRomanPSMT,4,Study_meets_rigor_normal,477.67,342.8
C-3a,688,Barley grain,Range,"2,622–2,894",TimesNewRomanPSMT,4,Study_meets_rigor_normal,534.82,342.8
C-3a,688,Rye grain,Number of studies,1,TimesNewRomanPSMT,4,Study_meets_rigor_normal,225.3,354.41
C-3a,688,Rye grain,Energy mean (kcal/kg),"3,053",TimesNewRomanPSMT,4,Study_meets_rigor_normal,392.39,354.41
C-3a,688,"Soybean meal, solvent extracted",Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,227.48,366.01
C-3a,688,"Soybean meal, solvent extracted",Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,303.48,366.01
C-3a,688,"Soybean meal, solvent extracted",Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,387.6,366.01
C-3a,688,"Soybean meal, solvent extracted",Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,475.79,366.01
C-3a,688,"Soybean meal, solvent extracted",Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,518.72,366.01
C-3a,688,"Canola meal (rapeseed meal), solvent extracted",Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,227.48,377.61
C-3a,688,"Canola meal (rapeseed meal), solvent extracted",Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,303.48,377.61
C-3a,688,"Canola meal (rapeseed meal), solvent extracted",Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,387.6,377.61
C-3a,688,"Canola meal (rapeseed meal), solvent extracted",Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,475.79,377.61
C-3a,688,"Canola meal (rapeseed meal), solvent extracted",Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,518.72,377.61
C-3a,688,Sunflower meal,Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,227.48,389.22
C-3a,688,Sunflower meal,Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,303.48,389.22
C-3a,688,Sunflower meal,Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,387.6,389.22
C-3a,688,Sunflower meal,Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,475.79,389.22
C-3a,688,Sunflower meal,Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,518.72,389.22
C-3a,688,Field peas,Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,227.48,400.82
C-3a,688,Field peas,Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,303.48,400.82
C-3a,688,Field peas,Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,387.6,400.82
C-3a,688,Field peas,Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,475.79,400.82
C-3a,688,Field peas,Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,518.72,400.82
C-3a,688,Meat and bone meal,Number of studies,6,TimesNewRomanPSMT,4,Study_meets_rigor_normal,225.3,412.42
C-3a,688,Meat and bone meal,Average dry matter (%),96,TimesNewRomanPSMT,4,Study_meets_rigor_normal,303.33,412.42
C-3a,688,Meat and bone meal,Energy mean (kcal/kg),"2,903",TimesNewRomanPSMT,4,Study_meets_rigor_normal,392.39,412.42
C-3a,688,Meat and bone meal,Standard deviation,245,TimesNewRomanPSMT,4,Study_meets_rigor_normal,477.67,412.42
C-3a,688,Meat and bone meal,Range,"2,512–3,125",TimesNewRomanPSMT,4,Study_meets_rigor_normal,534.82,412.42
C-3a,688,Meat meal,Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,227.48,424.03
C-3a,688,Meat meal,Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,303.48,424.03
C-3a,688,Meat meal,Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,387.6,424.03
C-3a,688,Meat meal,Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,475.79,424.03
C-3a,688,Meat meal,Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,518.72,424.03
C-3a,688,Poultry by-product meal,Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,227.48,435.63
C-3a,688,Poultry by-product meal,Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,303.48,435.63
C-3a,688,Poultry by-product meal,Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,387.6,435.63
C-3a,688,Poultry by-product meal,Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,475.79,435.63
C-3a,688,Poultry by-product meal,Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,518.72,435.63
C-3a,688,"Fish meal, mechanical extracted",Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,227.48,447.23
C-3a,688,"Fish meal, mechanical extracted",Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,303.48,447.23
C-3a,688,"Fish meal, mechanical extracted",Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,387.6,447.23
C-3a,688,"Fish meal, mechanical extracted",Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,475.79,447.23
C-3a,688,"Fish meal, mechanical extracted",Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,518.72,447.23
C-3a,688,Corn distiller’s dried grains with solubles,Number of studies,1,TimesNewRomanPSMT,4,Study_meets_rigor_normal,225.3,458.84
C-3a,688,Corn distiller’s dried grains with solubles,Average dry matter (%),NA,TimesNewRomanPSMT,4,Study_meets_rigor_normal,305.46,458.84
C-3a,688,Corn distiller’s dried grains with solubles,Energy mean (kcal/kg),"2,800",TimesNewRomanPSMT,4,Study_meets_rigor_normal,392.39,458.84
C-3a,688,Corn distiller’s dried grains with solubles,Standard deviation,NA,TimesNewRomanPSMT,4,Study_meets_rigor_normal,477.77,458.84
C-3a,688,Corn distiller’s dried grains with solubles,Range,NA,TimesNewRomanPSMT,4,Study_meets_rigor_normal,520.7,458.84
C-3a,688,Soy oil,Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,227.48,482.62
C-3a,688,Soy oil,Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,303.48,482.62
C-3a,688,Soy oil,Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,387.6,482.62
C-3a,688,Soy oil,Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,475.79,482.62
C-3a,688,Soy oil,Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,518.72,482.62
C-3a,688,Palm oil,Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,227.48,494.22
C-3a,688,Palm oil,Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,303.48,494.22
C-3a,688,Palm oil,Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,387.6,494.22
C-3a,688,Palm oil,Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,475.79,494.22
C-3a,688,Palm oil,Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,518.72,494.22
C-3a,688,Poultry fat,Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,227.48,504.67
C-3a,688,Poultry fat,Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,303.48,504.67
C-3a,688,Poultry fat,Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,387.6,504.67
C-3a,688,Poultry fat,Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,475.79,504.67
C-3a,688,Poultry fat,Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,518.72,504.67
C-3b,688,"Corn grain, as-fed",Number of studies,7,TimesNewRomanPSMT,4,Study_meets_rigor_normal,223.56,607.35
C-3b,688,"Corn grain, as-fed",Average dry matter (%),89.26,TimesNewRomanPSMT,4,Study_meets_rigor_normal,305.66,607.35
C-3b,688,"Corn grain, as-fed",Energy mean (kcal/kg),"3,341",TimesNewRomanPSMT,4,Study_meets_rigor_normal,388.33,607.35
C-3b,688,"Corn grain, as-fed",Standard deviation,75,TimesNewRomanPSMT,4,Study_meets_rigor_normal,471,607.35
C-3b,688,"Corn grain, as-fed",Range,"3,213–3,408",TimesNewRomanPSMT,4,Study_meets_rigor_normal,529.59,607.35
C-3b,688,"Wheat grain, higher protein",Number of studies,9,TimesNewRomanPS-BoldItalicMT,22,Guidance_bold_italic,223.56,619.54
C-3b,688,"Wheat grain, higher protein",Average dry matter (%),89.5,TimesNewRomanPS-BoldItalicMT,22,Guidance_bold_italic,304.21,619.54
C-3b,688,"Wheat grain, higher protein",Energy mean (kcal/kg),"3,301",TimesNewRomanPS-BoldItalicMT,22,Guidance_bold_italic,389.49,619.54
C-3b,688,"Wheat grain, higher protein",Standard deviation,142,TimesNewRomanPS-BoldItalicMT,22,Guidance_bold_italic,473.61,619.54
C-3b,688,"Wheat grain, higher protein",Range,"2,958–3,470",TimesNewRomanPS-BoldItalicMT,22,Guidance_bold_italic,532.21,619.54
C-3b,688,Sorghum,Number of studies,3,TimesNewRomanPSMT,4,Study_meets_rigor_normal,223.56,631.14
C-3b,688,Sorghum,Average dry matter (%),89.9,TimesNewRomanPSMT,4,Study_meets_rigor_normal,303.63,631.14
C-3b,688,Sorghum,Energy mean (kcal/kg),"3,099",TimesNewRomanPSMT,4,Study_meets_rigor_normal,388.33,631.14
C-3b,688,Sorghum,Standard deviation,330,TimesNewRomanPSMT,4,Study_meets_rigor_normal,473.03,631.14
C-3b,688,Sorghum,Range,"2,815–3,750",TimesNewRomanPSMT,4,Study_meets_rigor_normal,529.59,631.14
C-3b,688,Barley grain,Number of studies,17,TimesNewRomanPSMT,4,Study_meets_rigor_normal,225.59,642.74
C-3b,688,Barley grain,Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,300.58,642.74
C-3b,688,Barley grain,Energy mean (kcal/kg),"3,051",TimesNewRomanPSMT,4,Study_meets_rigor_normal,388.33,642.74
C-3b,688,Barley grain,Standard deviation,264,TimesNewRomanPSMT,4,Study_meets_rigor_normal,473.03,642.74
C-3b,688,Barley grain,Range,"2,447–3,461",TimesNewRomanPSMT,4,Study_meets_rigor_normal,529.59,642.74
C-3b,688,Rye grain,Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,225.74,654.35
C-3b,688,Rye grain,Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,300.58,654.35
C-3b,688,Rye grain,Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,383.54,654.35
C-3b,688,Rye grain,Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,471.14,654.35
C-3b,688,"Soybean meal, solvent extracted",Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,225.74,665.95
C-3b,688,"Soybean meal, solvent extracted",Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,300.58,665.95
C-3b,688,"Soybean meal, solvent extracted",Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,383.54,665.95
C-3b,688,"Soybean meal, solvent extracted",Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,471.14,665.95
C-3b,688,"Soybean meal, solvent extracted",Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,513.5,665.95
C-3b,688,"Canola meal (rapeseed meal), solvent extracted",Number of studies,8,TimesNewRomanPSMT,4,Study_meets_rigor_normal,223.56,677.55
C-3b,688,"Canola meal (rapeseed meal), solvent extracted",Energy mean (kcal/kg),"3,279",TimesNewRomanPSMT,4,Study_meets_rigor_normal,388.33,677.55
C-3b,688,"Canola meal (rapeseed meal), solvent extracted",Standard deviation,129,TimesNewRomanPSMT,4,Study_meets_rigor_normal,473.03,677.55
C-3b,688,"Canola meal (rapeseed meal), solvent extracted",Range,"3,061–3,411",TimesNewRomanPSMT,4,Study_meets_rigor_normal,529.3,677.55
C-3b,688,Sunflower meal,Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,225.74,689.16
C-3b,688,Sunflower meal,Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,300.58,689.16
C-3b,688,Sunflower meal,Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,383.54,689.16
C-3b,688,Sunflower meal,Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,471.14,689.16
C-3b,688,Sunflower meal,Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,513.5,689.16
C-3b,688,Field peas,Number of studies,7,TimesNewRomanPS-BoldItalicMT,22,Guidance_bold_italic,223.56,701.34
C-3b,688,Field peas,Average dry matter (%),87.7,TimesNewRomanPS-BoldItalicMT,22,Guidance_bold_italic,304.21,701.34
C-3b,688,Field peas,Energy mean (kcal/kg),"2,675",TimesNewRomanPS-BoldItalicMT,22,Guidance_bold_italic,389.49,701.34
C-3b,688,Field peas,Standard deviation,327.8,TimesNewRomanPS-BoldItalicMT,22,Guidance_bold_italic,477.09,701.34
C-3b,688,Field peas,Range,"2,245–3,296",TimesNewRomanPS-BoldItalicMT,22,Guidance_bold_italic,532.21,701.34
C-3b,688,Meat and bone meal,Number of studies,3,TimesNewRomanPSMT,4,Study_meets_rigor_normal,223.56,712.94
C-3b,688,Meat and bone meal,Average dry matter (%),96,TimesNewRomanPSMT,4,Study_meets_rigor_normal,300.43,712.94
C-3b,688,Meat and bone meal,Energy mean (kcal/kg),"2,332",TimesNewRomanPSMT,4,Study_meets_rigor_normal,388.33,712.94
C-3b,688,Meat and bone meal,Standard deviation,151,TimesNewRomanPSMT,4,Study_meets_rigor_normal,473.03,712.94
C-3b,688,Meat and bone meal,Range,"1,353–4,070",TimesNewRomanPSMT,4,Study_meets_rigor_normal,529.59,712.94
C-3b,688,Meat meal,Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,225.74,724.55
C-3b,688,Meat meal,Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,300.58,724.55
C-3b,688,Meat meal,Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,383.54,724.55
C-3b,688,Meat meal,Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,471.14,724.55
C-3b,688,Meat meal,Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,513.5,724.55
C-3b,688,Poultry by-product meal,Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,225.74,736.15
C-3b,688,Poultry by-product meal,Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,300.58,736.15
C-3b,688,Poultry by-product meal,Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,383.54,736.15
C-3b,688,Poultry by-product meal,Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,471.14,736.15
C-3b,688,Poultry by-product meal,Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,513.5,736.15
C-3b,689,"Fish meal, mechanical extracted",Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,225.74,68.97
C-3b,689,"Fish meal, mechanical extracted",Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,300.58,68.97
C-3b,689,"Fish meal, mechanical extracted",Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,383.54,68.97
C-3b,689,"Fish meal, mechanical extracted",Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,471.14,68.97
C-3b,689,"Fish meal, mechanical extracted",Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,513.5,68.97
C-3b,689,Corn distiller’s dried grains with solubles,Number of studies,0,TimesNewRomanPSMT,4,Study_meets_rigor_normal,223.56,80.58
C-3b,689,Corn distiller’s dried grains with solubles,Average dry matter (%),NA,TimesNewRomanPSMT,4,Study_meets_rigor_normal,302.56,80.58
C-3b,689,Corn distiller’s dried grains with solubles,Energy mean (kcal/kg),NA,TimesNewRomanPSMT,4,Study_meets_rigor_normal,385.52,80.58
C-3b,689,Corn distiller’s dried grains with solubles,Standard deviation,NA,TimesNewRomanPSMT,4,Study_meets_rigor_normal,473.13,80.58
C-3b,689,Corn distiller’s dried grains with solubles,Range,NA,TimesNewRomanPSMT,4,Study_meets_rigor_normal,515.48,80.58
C-3b,689,Soy oil,Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,225.74,104.36
C-3b,689,Soy oil,Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,300.58,104.36
C-3b,689,Soy oil,Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,383.54,104.36
C-3b,689,Soy oil,Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,471.14,104.36
C-3b,689,Soy oil,Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,513.5,104.36
C-3b,689,Palm oil,Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,225.74,115.96
C-3b,689,Palm oil,Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,300.58,115.96
C-3b,689,Palm oil,Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,383.54,115.96
C-3b,689,Palm oil,Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,471.14,115.96
C-3b,689,Palm oil,Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,513.5,115.96
C-3b,689,Poultry fat,Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,225.74,126.41
C-3b,689,Poultry fat,Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,300.58,126.41
C-3b,689,Poultry fat,Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,383.54,126.41
C-3b,689,Poultry fat,Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,471.14,126.41
C-3b,689,Poultry fat,Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,513.5,126.41
C-3c,689,"Corn grain, as-fed",Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,226.9,229.09
C-3c,689,"Corn grain, as-fed",Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,302.32,229.09
C-3c,689,"Corn grain, as-fed",Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,385.86,229.09
C-3c,689,"Corn grain, as-fed",Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,476.95,229.09
C-3c,689,"Corn grain, as-fed",Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,519.3,229.09
C-3c,689,"Wheat grain, higher protein",Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,226.9,240.7
C-3c,689,"Wheat grain, higher protein",Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,302.32,240.7
C-3c,689,"Wheat grain, higher protein",Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,385.86,240.7
C-3c,689,"Wheat grain, higher protein",Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,476.95,240.7
C-3c,689,"Wheat grain, higher protein",Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,519.3,240.7
C-3c,689,Sorghum,Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,226.9,252.3
C-3c,689,Sorghum,Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,302.32,252.3
C-3c,689,Sorghum,Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,385.86,252.3
C-3c,689,Sorghum,Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,476.95,252.3
C-3c,689,Sorghum,Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,519.3,252.3
C-3c,689,Barley grain,Number of studies,3,TimesNewRomanPSMT,4,Study_meets_rigor_normal,224.72,263.9
C-3c,689,Barley grain,Energy mean (kcal/kg),"2,629",TimesNewRomanPSMT,4,Study_meets_rigor_normal,390.65,263.9
C-3c,689,Barley grain,Standard deviation,188,TimesNewRomanPSMT,4,Study_meets_rigor_normal,478.83,263.9
C-3c,689,Barley grain,Range,"2,481–2,841",TimesNewRomanPSMT,4,Study_meets_rigor_normal,535.4,263.9
C-3c,689,Rye grain,Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,226.9,275.51
C-3c,689,Rye grain,Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,302.32,275.51
C-3c,689,Rye grain,Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,385.86,275.51
C-3c,689,Rye grain,Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,476.95,275.51
C-3c,689,Rye grain,Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,519.3,275.51
C-3c,689,"Soybean meal, solvent extracted",Number of studies,2,TimesNewRomanPSMT,4,Study_meets_rigor_normal,224.72,287.11
C-3c,689,"Soybean meal, solvent extracted",Energy mean (kcal/kg),"2,617",TimesNewRomanPSMT,4,Study_meets_rigor_normal,390.65,287.11
C-3c,689,"Soybean meal, solvent extracted",Standard deviation,84,TimesNewRomanPSMT,4,Study_meets_rigor_normal,476.8,287.11
C-3c,689,"Soybean meal, solvent extracted",Range,"2,557–2,677",TimesNewRomanPSMT,4,Study_meets_rigor_normal,535.4,287.11
C-3c,689,"Canola meal (rapeseed meal), solvent extracted",Number of studies,3,TimesNewRomanPSMT,4,Study_meets_rigor_normal,224.72,298.71
C-3c,689,"Canola meal (rapeseed meal), solvent extracted",Average dry matter (%),90,TimesNewRomanPSMT,4,Study_meets_rigor_normal,302.17,298.71
C-3c,689,"Canola meal (rapeseed meal), solvent extracted",Energy mean (kcal/kg),"2,067",TimesNewRomanPSMT,4,Study_meets_rigor_normal,390.65,298.71
C-3c,689,"Canola meal (rapeseed meal), solvent extracted",Standard deviation,115,TimesNewRomanPSMT,4,Study_meets_rigor_normal,478.54,298.71
C-3c,689,"Canola meal (rapeseed meal), solvent extracted",Range,"2,000–2,200",TimesNewRomanPSMT,4,Study_meets_rigor_normal,535.4,298.71
C-3c,689,Sunflower meal,Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,226.9,310.32
C-3c,689,Sunflower meal,Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,302.32,310.32
C-3c,689,Sunflower meal,Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,385.86,310.32
C-3c,689,Sunflower meal,Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,476.95,310.32
C-3c,689,Sunflower meal,Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,519.3,310.32
C-3c,689,Field peas,Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,226.9,321.92
C-3c,689,Field peas,Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,302.32,321.92
C-3c,689,Field peas,Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,385.86,321.92
C-3c,689,Field peas,Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,476.95,321.92
C-3c,689,Field peas,Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,519.3,321.92
C-3c,689,Meat and bone meal,Number of studies,8,TimesNewRomanPSMT,4,Study_meets_rigor_normal,224.72,333.52
C-3c,689,Meat and bone meal,Average dry matter (%),96,TimesNewRomanPSMT,4,Study_meets_rigor_normal,302.17,333.52
C-3c,689,Meat and bone meal,Energy mean (kcal/kg),"2,263",TimesNewRomanPSMT,4,Study_meets_rigor_normal,390.65,333.52
C-3c,689,Meat and bone meal,Standard deviation,718,TimesNewRomanPSMT,4,Study_meets_rigor_normal,478.83,333.52
C-3c,689,Meat and bone meal,Range,"1,088–2,887",TimesNewRomanPSMT,4,Study_meets_rigor_normal,535.4,333.52
C-3c,689,Meat meal,Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,226.9,345.13
C-3c,689,Meat meal,Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,302.32,345.13
C-3c,689,Meat meal,Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,385.86,345.13
C-3c,689,Meat meal,Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,476.95,345.13
C-3c,689,Meat meal,Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,519.3,345.13
C-3c,689,Poultry by-product meal,Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,226.9,356.73
C-3c,689,Poultry by-product meal,Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,302.32,356.73
C-3c,689,Poultry by-product meal,Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,385.86,356.73
C-3c,689,Poultry by-product meal,Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,476.95,356.73
C-3c,689,Poultry by-product meal,Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,519.3,356.73
C-3c,689,"Fish meal, mechanical extracted",Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,226.9,368.33
C-3c,689,"Fish meal, mechanical extracted",Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,302.32,368.33
C-3c,689,"Fish meal, mechanical extracted",Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,385.86,368.33
C-3c,689,"Fish meal, mechanical extracted",Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,476.95,368.33
C-3c,689,"Fish meal, mechanical extracted",Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,519.3,368.33
C-3c,689,Corn distiller’s dried grains with solubles,Number of studies,1,TimesNewRomanPSMT,4,Study_meets_rigor_normal,224.72,379.93
C-3c,689,Corn distiller’s dried grains with solubles,Average dry matter (%),NA,TimesNewRomanPSMT,4,Study_meets_rigor_normal,304.3,379.93
C-3c,689,Corn distiller’s dried grains with solubles,Energy mean (kcal/kg),"2,688",TimesNewRomanPSMT,4,Study_meets_rigor_normal,390.65,379.93
C-3c,689,Corn distiller’s dried grains with solubles,Standard deviation,NA,TimesNewRomanPSMT,4,Study_meets_rigor_normal,478.93,379.93
C-3c,689,Corn distiller’s dried grains with solubles,Range,NA,TimesNewRomanPSMT,4,Study_meets_rigor_normal,521.28,379.93
C-3c,689,Soy oil,Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,226.9,403.72
C-3c,689,Soy oil,Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,302.32,403.72
C-3c,689,Soy oil,Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,385.86,403.72
C-3c,689,Soy oil,Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,476.95,403.72
C-3c,689,Soy oil,Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,519.3,403.72
C-3c,689,Palm oil,Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,226.9,415.32
C-3c,689,Palm oil,Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,302.32,415.32
C-3c,689,Palm oil,Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,385.86,415.32
C-3c,689,Palm oil,Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,476.95,415.32
C-3c,689,Palm oil,Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,519.3,415.32
C-3c,689,Poultry fat,Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,226.9,425.77
C-3c,689,Poultry fat,Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,302.32,425.77
C-3c,689,Poultry fat,Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,385.86,425.77
C-3c,689,Poultry fat,Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,476.95,425.77
C-3c,689,Poultry fat,Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,519.3,425.77
C-3d,689,"Corn grain, as-fed",Number of studies,12,TimesNewRomanPSMT,4,Study_meets_rigor_normal,240.1,538.9
C-3d,689,"Corn grain, as-fed",Average dry matter (%),88.57,TimesNewRomanPSMT,4,Study_meets_rigor_normal,316.68,538.9
C-3d,689,"Corn grain, as-fed",Energy mean (kcal/kg),"3,165",TimesNewRomanPSMT,4,Study_meets_rigor_normal,394.71,538.9
C-3d,689,"Corn grain, as-fed",Standard deviation,175,TimesNewRomanPSMT,4,Study_meets_rigor_normal,477.67,538.9
C-3d,689,"Corn grain, as-fed",Range,"2,911–3,370",TimesNewRomanPSMT,4,Study_meets_rigor_normal,532.21,538.9
C-3d,689,"Wheat grain, higher protein",Number of studies,15,TimesNewRomanPS-BoldItalicMT,22,Guidance_bold_italic,240.39,551.08
C-3d,689,"Wheat grain, higher protein",Average dry matter (%),89.6,TimesNewRomanPS-BoldItalicMT,22,Guidance_bold_italic,315.23,551.08
C-3d,689,"Wheat grain, higher protein",Energy mean (kcal/kg),"3,241",TimesNewRomanPS-BoldItalicMT,22,Guidance_bold_italic,395.87,551.08
C-3d,689,"Wheat grain, higher protein",Standard deviation,134.4,TimesNewRomanPS-BoldItalicMT,22,Guidance_bold_italic,481.73,551.08
C-3d,689,"Wheat grain, higher protein",Range,"2,882–3,411",TimesNewRomanPS-BoldItalicMT,22,Guidance_bold_italic,534.82,551.08
C-3d,689,Sorghum,Number of studies,3,TimesNewRomanPSMT,4,Study_meets_rigor_normal,238.07,562.68
C-3d,689,Sorghum,Average dry matter (%),89.9,TimesNewRomanPSMT,4,Study_meets_rigor_normal,314.65,562.68
C-3d,689,Sorghum,Energy mean (kcal/kg),"2,975",TimesNewRomanPSMT,4,Study_meets_rigor_normal,394.71,562.68
C-3d,689,Sorghum,Standard deviation,352,TimesNewRomanPSMT,4,Study_meets_rigor_normal,477.67,562.68
C-3d,689,Sorghum,Range,"2,653–3,681",TimesNewRomanPSMT,4,Study_meets_rigor_normal,532.5,562.68
C-3d,689,Barley grain,Number of studies,17,TimesNewRomanPSMT,4,Study_meets_rigor_normal,240.1,574.29
C-3d,689,Barley grain,Energy mean (kcal/kg),"2,965",TimesNewRomanPSMT,4,Study_meets_rigor_normal,394.71,574.29
C-3d,689,Barley grain,Standard deviation,270,TimesNewRomanPSMT,4,Study_meets_rigor_normal,477.67,574.29
C-3d,689,Barley grain,Range,"2,371–3,377",TimesNewRomanPSMT,4,Study_meets_rigor_normal,532.5,574.29
C-3d,689,Rye grain,Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,240.24,585.89
C-3d,689,Rye grain,Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,311.6,585.89
C-3d,689,Rye grain,Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,389.92,585.89
C-3d,689,Rye grain,Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,475.79,585.89
C-3d,689,Rye grain,Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,516.4,585.89
C-3d,689,"Soybean meal, solvent extracted",Number of studies,21,TimesNewRomanPSMT,4,Study_meets_rigor_normal,240.1,597.49
C-3d,689,"Soybean meal, solvent extracted",Average dry matter (%),90,TimesNewRomanPSMT,4,Study_meets_rigor_normal,311.46,597.49
C-3d,689,"Soybean meal, solvent extracted",Energy mean (kcal/kg),"2,477",TimesNewRomanPSMT,4,Study_meets_rigor_normal,394.71,597.49
C-3d,689,"Soybean meal, solvent extracted",Standard deviation,203,TimesNewRomanPSMT,4,Study_meets_rigor_normal,477.67,597.49
C-3d,689,"Soybean meal, solvent extracted",Range,"1,928–2,680",TimesNewRomanPSMT,4,Study_meets_rigor_normal,532.5,597.49
C-3d,689,"Canola meal (rapeseed meal), solvent extracted",Number of studies,10,TimesNewRomanPSMT,4,Study_meets_rigor_normal,240.1,609.09
C-3d,689,"Canola meal (rapeseed meal), solvent extracted",Average dry matter (%),90,TimesNewRomanPSMT,4,Study_meets_rigor_normal,311.46,609.09
C-3d,689,"Canola meal (rapeseed meal), solvent extracted",Energy mean (kcal/kg),"2,821",TimesNewRomanPSMT,4,Study_meets_rigor_normal,394.71,609.09
C-3d,689,"Canola meal (rapeseed meal), solvent extracted",Standard deviation,550,TimesNewRomanPSMT,4,Study_meets_rigor_normal,477.67,609.09
C-3d,689,"Canola meal (rapeseed meal), solvent extracted",Range,"1,608–3,151",TimesNewRomanPSMT,4,Study_meets_rigor_normal,532.5,609.09
C-3d,689,Sunflower meal,Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,240.24,620.7
C-3d,689,Sunflower meal,Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,311.6,620.7
C-3d,689,Sunflower meal,Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,389.92,620.7
C-3d,689,Sunflower meal,Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,475.79,620.7
C-3d,689,Sunflower meal,Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,516.4,620.7
C-3d,689,Field peas,Number of studies,12,TimesNewRomanPS-BoldItalicMT,22,Guidance_bold_italic,240.39,632.88
C-3d,689,Field peas,Average dry matter (%),87.5,TimesNewRomanPS-BoldItalicMT,22,Guidance_bold_italic,315.23,632.88
C-3d,689,Field peas,Energy mean (kcal/kg),2337,TimesNewRomanPS-BoldItalicMT,22,Guidance_bold_italic,394.71,632.88
C-3d,689,Field peas,Standard deviation,264.9,TimesNewRomanPS-BoldItalicMT,22,Guidance_bold_italic,481.73,632.88
C-3d,689,Field peas,Range,"2,109–2,938",TimesNewRomanPS-BoldItalicMT,22,Guidance_bold_italic,535.11,632.88
C-3d,689,Meat and bone meal,Number of studies,1,TimesNewRomanPSMT,4,Study_meets_rigor_normal,238.07,644.48
C-3d,689,Meat and bone meal,Average dry matter (%),96,TimesNewRomanPSMT,4,Study_meets_rigor_normal,311.46,644.48
C-3d,689,Meat and bone meal,Energy mean (kcal/kg),"4,070",TimesNewRomanPSMT,4,Study_meets_rigor_normal,394.71,644.48
C-3d,689,Meat and bone meal,Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,475.79,644.48
C-3d,689,Meat and bone meal,Range,"4,070",TimesNewRomanPSMT,4,Study_meets_rigor_normal,521.18,644.48
C-3d,689,Meat meal,Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,240.24,656.09
C-3d,689,Meat meal,Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,311.6,656.09
C-3d,689,Meat meal,Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,389.92,656.09
C-3d,689,Meat meal,Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,475.79,656.09
C-3d,689,Meat meal,Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,516.4,656.09
C-3d,689,Poultry by-product meal,Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,240.24,667.69
C-3d,689,Poultry by-product meal,Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,311.6,667.69
C-3d,689,Poultry by-product meal,Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,389.92,667.69
C-3d,689,Poultry by-product meal,Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,475.79,667.69
C-3d,689,Poultry by-product meal,Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,516.4,667.69
C-3d,689,"Fish meal, mechanical extracted",Number of studies,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,240.24,679.29
C-3d,689,"Fish meal, mechanical extracted",Average dry matter (%),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,311.6,679.29
C-3d,689,"Fish meal, mechanical extracted",Energy mean (kcal/kg),—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,389.92,679.29
C-3d,689,"Fish meal, mechanical extracted",Standard deviation,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,475.79,679.29
C-3d,689,"Fish meal, mechanical extracted",Range,—,TimesNewRomanPSMT,4,Study_meets_rigor_normal,516.4,679.29
C-3d,689,Corn distiller’s dried grains with solubles— 46,Number of studies,5,TimesNewRomanPSMT,4,Study_meets_rigor_normal,238.07,690.9
C-3d,689,Corn distiller’s dried grains with solubles— 46,Average dry matter (%),NA,TimesNewRomanPSMT,4,Study_meets_rigor_normal,313.58,690.9
C-3d,689,Corn distiller’s dried grains with solubles— 46,Energy mean (kcal/kg),"2,554",TimesNewRomanPSMT,4,Study_meets_rigor_normal,394.71,690.9
C-3d,689,Corn distiller’s dried grains with solubles— 46,Standard deviation,351,TimesNewRomanPSMT,4,Study_meets_rigor_normal,477.67,690.9
C-3d,689,Corn distiller’s dried grains with solubles— 46,Range,"1,869–3,634",TimesNewRomanPSMT,4,Study_meets_rigor_normal,532.5,690.9
C-3d,689,Soy oil,Number of studies,1,TimesNewRomanPSMT,4,Study_meets_rigor_normal,238.07,725.13
C-3d,689,Soy oil,Average dry matter (%),NA,TimesNewRomanPSMT,4,Study_meets_rigor_normal,313.58,725.13
C-3d,689,Soy oil,Energy mean (kcal/kg),"8,809",TimesNewRomanPSMT,4,Study_meets_rigor_normal,394.71,725.13
C-3d,689,Soy oil,Standard deviation,302,TimesNewRomanPSMT,4,Study_meets_rigor_normal,477.67,725.13
C-3d,689,Soy oil,Range,"8,470–9,049",TimesNewRomanPSMT,4,Study_meets_rigor_normal,532.5,725.13
C-3d,689,Palm oil,Number of studies,2,TimesNewRomanPSMT,4,Study_meets_rigor_normal,238.07,736.73
C-3d,689,Palm oil,Average dry matter (%),NA,TimesNewRomanPSMT,4,Study_meets_rigor_normal,313.58,736.73
C-3d,689,Palm oil,Energy mean (kcal/kg),"6,651",TimesNewRomanPSMT,4,Study_meets_rigor_normal,394.71,736.73
C-3d,689,Palm oil,Standard deviation,1430,TimesNewRomanPSMT,4,Study_meets_rigor_normal,479.7,736.73
C-3d,689,Palm oil,Range,"5,320–8,164",TimesNewRomanPSMT,4,Study_meets_rigor_normal,532.5,736.73
C-3d,690,Poultry fat,Number of studies,1,TimesNewRomanPSMT,4,Study_meets_rigor_normal,238.07,67.81
C-3d,690,Poultry fat,Average dry matter (%),NA,TimesNewRomanPSMT,4,Study_meets_rigor_normal,313.58,67.81
C-3d,690,Poultry fat,Energy mean (kcal/kg),"8,179",TimesNewRomanPSMT,4,Study_meets_rigor_normal,394.71,67.81
C-3d,690,Poultry fat,Standard deviation,304,TimesNewRomanPSMT,4,Study_meets_rigor_normal,477.67,67.81
C-3d,690,Poultry fat,Range,"7,837–8,418",TimesNewRomanPSMT,4,Study_meets_rigor_normal,532.5,67.81
C-3d,690,Values in normal font are from studies meeting committee rigor specifications listed in,Energy mean (kcal/kg),Table C–1,TimesNewRomanPSMT,4,Study_meets_rigor_normal,366.57,84.64
C-3d,690,Values in normal font are from studies meeting committee rigor specifications listed in,Energy mean (kcal/kg),.,TimesNewRomanPSMT,4,Study_meets_rigor_normal,385.21,84.64
','UTF8'),'sha256'),'hex'),
'https://doi.org/10.17226/25395 (Appendix C Table C-3, PDF pp.688-690; cell styles checked)','draft','normalized_extract'
from public.source_documents d where d.source_id='NASEM_2026_POULTRY'
on conflict (source_document_id,version_label,sha256) do nothing;
insert into public.ingredient_aa_digestibility
(ingredient_id,profile_code,amino_acid_id,digestibility_system,species_scope,production_scope,digestible_content_g_kg,digestibility_pct,range_min_pct,range_max_pct,sample_count,sd_pct,source_version_id,source_locator,method,notes)
select x.ingredient_id,x.profile_code,x.amino_acid_id,x.digestibility_system,'poultry','poultry_unspecified',null,x.mean_value,null,null,x.sample_count,x.sd_pct,sv.source_version_id,
'NASEM 2026 Table 3-1; PDF p.'||x.pdf_page||'; analyte='||x.analyte,
'Visual-audited literature aggregate AID/SID coefficient from NASEM Table 3-1',
'Reference literature mean; not a batch-specific assay. Digestible AA content is not calculated because total AA concentration is a separate input. Not automatically solver-eligible; source version is draft and license status is unknown.'
from (values
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_ARG_TOTAL','AID',85.8,5,1.3,'77','Arginine'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_ARG_TOTAL','SID',90.3,16,5.04,'77','Arginine'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_ARG_TOTAL','AID',77.9,3,1.81,'77','Arginine'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_ARG_TOTAL','SID',77.1,12,8.19,'77','Arginine'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_HIS_TOTAL','AID',84.5,4,2.38,'77','Histidine'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_HIS_TOTAL','SID',88,15,6.44,'77','Histidine'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_HIS_TOTAL','AID',70.6,3,1.93,'77','Histidine'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_HIS_TOTAL','SID',71.4,12,8.5,'77','Histidine'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_ILE_TOTAL','AID',82.4,5,2.07,'77','Isoleucine'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_ILE_TOTAL','SID',87.2,16,8.64,'77','Isoleucine'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_ILE_TOTAL','AID',71.1,3,1.92,'77','Isoleucine'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_ILE_TOTAL','SID',73.6,12,7.96,'77','Isoleucine'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_LEU_TOTAL','AID',90,5,1.22,'77','Leucine'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_LEU_TOTAL','SID',92.2,16,4.12,'77','Leucine'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_LEU_TOTAL','AID',81.3,3,1.91,'77','Leucine'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_LEU_TOTAL','SID',82.3,12,6.25,'77','Leucine'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_LYS_TOTAL','AID',75.8,5,4.44,'77','Lysine'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_LYS_TOTAL','SID',82.6,16,9.35,'77','Lysine'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_LYS_TOTAL','AID',52.2,3,2.62,'77','Lysine'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_LYS_TOTAL','SID',60.8,11,6.99,'77','Lysine'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_MET_TOTAL','AID',88.6,5,1.82,'77','Methionine'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_MET_TOTAL','SID',90.7,16,6.36,'77','Methionine'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_MET_TOTAL','AID',76.4,3,3.67,'77','Methionine'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_MET_TOTAL','SID',78.3,12,9.87,'77','Methionine'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_PHE_TOTAL','AID',86.2,5,1.3,'77','Phenylalanine'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_PHE_TOTAL','SID',91,16,5.39,'77','Phenylalanine'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_PHE_TOTAL','AID',71.8,3,1.82,'77','Phenylalanine'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_PHE_TOTAL','SID',78.7,12,6.97,'77','Phenylalanine'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_THR_TOTAL','AID',65.4,5,3.65,'77','Threonine'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_THR_TOTAL','SID',79.6,16,6.83,'77','Threonine'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_THR_TOTAL','AID',58,3,2.75,'77','Threonine'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_THR_TOTAL','SID',63.8,12,8.7,'77','Threonine'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_TRP_TOTAL','SID',86,5,5.2,'77','Tryptophan'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_TRP_TOTAL','AID',73.6,3,2.96,'77','Tryptophan'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_TRP_TOTAL','SID',76.4,8,7.2,'77','Tryptophan'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_VAL_TOTAL','AID',81,5,2.35,'77','Valine'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_VAL_TOTAL','SID',86.9,16,6.44,'77','Valine'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_VAL_TOTAL','AID',71.1,3,1.91,'77','Valine'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_VAL_TOTAL','SID',72.8,12,8.76,'77','Valine'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_ALA_TOTAL','AID',88.2,5,1.48,'77','Alanine'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_ALA_TOTAL','SID',90.3,14,4.97,'77','Alanine'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_ALA_TOTAL','AID',78.3,3,1.97,'77','Alanine'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_ALA_TOTAL','SID',77.3,10,7.25,'77','Alanine'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_ASP_TOTAL','AID',77.2,5,2.77,'77','Aspartic acid'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_ASP_TOTAL','SID',83.6,14,8.63,'77','Aspartic acid'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_ASP_TOTAL','AID',61.2,3,2.55,'77','Aspartic acid'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_ASP_TOTAL','SID',65.1,10,10.36,'77','Aspartic acid'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_CYS_TOTAL','AID',71,1,NULL,'77','Cysteine'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_CYS_TOTAL','SID',83.1,11,5.88,'77','Cysteine'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_CYS_TOTAL','AID',64.4,3,3.46,'77','Cysteine'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_CYS_TOTAL','SID',70.7,12,9,'77','Cysteine'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_GLU_TOTAL','AID',90.2,5,0.84,'77','Glutamic acid'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_GLU_TOTAL','SID',91.5,14,4.96,'77','Glutamic acid'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_GLU_TOTAL','AID',71.3,3,2.34,'77','Glutamic acid'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_GLU_TOTAL','SID',76.8,10,8.56,'77','Glutamic acid'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_GLY_TOTAL','AID',75,4,2.45,'77','Glycine'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_GLY_TOTAL','SID',83.1,11,8.36,'77','Glycine'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_GLY_TOTAL','AID',64.1,3,2.06,'77','Glycine'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_GLY_TOTAL','SID',68.5,10,10.73,'77','Glycine'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_PRO_TOTAL','SID',85.9,7,6.5,'77','Proline'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_PRO_TOTAL','AID',75.1,3,2.48,'77','Proline'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_PRO_TOTAL','SID',74,10,9.05,'77','Proline'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_SER_TOTAL','AID',77.4,5,2.61,'77','Serine'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_SER_TOTAL','SID',86,14,6.85,'77','Serine'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_SER_TOTAL','AID',68.1,3,2.45,'77','Serine'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_SER_TOTAL','SID',73.2,11,8.58,'77','Serine'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_TYR_TOTAL','AID',77,5,2.35,'77','Tyrosine'),
('MAIZE_GRAIN','NASEM2026_TABLE3_1_MAIZE_GRAIN','AA_TYR_TOTAL','SID',86.3,14,3.07,'77','Tyrosine'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_TYR_TOTAL','AID',76.7,3,2.8,'77','Tyrosine'),
('CORN_DDGS','NASEM2026_TABLE3_1_CORN_DDGS','AA_TYR_TOTAL','SID',79.1,10,6.72,'77','Tyrosine'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_ARG_TOTAL','AID',94,2,1.41,'77','Arginine'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_ARG_TOTAL','SID',73.3,6,17.53,'77','Arginine'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_ARG_TOTAL','AID',67.8,3,2.36,'77','Arginine'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_ARG_TOTAL','SID',66.2,6,5.74,'77','Arginine'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_HIS_TOTAL','SID',91.9,6,3.69,'77','Histidine'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_HIS_TOTAL','AID',60.9,3,7.07,'77','Histidine'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_HIS_TOTAL','SID',58.9,6,6.74,'77','Histidine'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_ILE_TOTAL','AID',92,2,0,'77','Isoleucine'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_ILE_TOTAL','SID',86.5,3,4.5,'77','Isoleucine'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_ILE_TOTAL','AID',72.4,3,2.12,'77','Isoleucine'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_ILE_TOTAL','SID',72.6,6,2.22,'77','Isoleucine'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_LEU_TOTAL','AID',95.5,2,2.12,'77','Leucine'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_LEU_TOTAL','SID',90.5,6,3.93,'77','Leucine'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_LEU_TOTAL','AID',67.7,3,3.21,'77','Leucine'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_LEU_TOTAL','SID',66.8,6,4.2,'77','Leucine'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_LYS_TOTAL','AID',85.5,2,0.71,'77','Lysine'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_LYS_TOTAL','SID',93.7,6,4.36,'77','Lysine'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_LYS_TOTAL','AID',55.5,3,1.29,'77','Lysine'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_LYS_TOTAL','SID',55.3,6,3.54,'77','Lysine'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_MET_TOTAL','AID',94,2,1.41,'77','Methionine'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_MET_TOTAL','SID',84.6,6,3.34,'77','Methionine'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_MET_TOTAL','AID',61.3,3,6.46,'77','Methionine'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_MET_TOTAL','SID',59.1,6,14.8,'77','Methionine'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_PHE_TOTAL','AID',95,2,1.41,'77','Phenylalanine'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_PHE_TOTAL','SID',93,6,3.39,'77','Phenylalanine'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_PHE_TOTAL','AID',72.7,3,0.58,'77','Phenylalanine'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_PHE_TOTAL','SID',71.4,6,5.53,'77','Phenylalanine'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_THR_TOTAL','AID',89,2,0,'77','Threonine'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_THR_TOTAL','SID',92.9,6,4.13,'77','Threonine'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_THR_TOTAL','AID',54.1,3,3.59,'77','Threonine'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_THR_TOTAL','SID',52.6,6,6.34,'77','Threonine'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_TRP_TOTAL','AID',83.5,2,0.71,'77','Tryptophan'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_TRP_TOTAL','SID',87.1,6,4.7,'77','Tryptophan'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_TRP_TOTAL','SID',45,1,NULL,'77','Tryptophan'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_VAL_TOTAL','AID',93,2,1.41,'77','Valine'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_VAL_TOTAL','SID',79.5,3,11.7,'77','Valine'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_VAL_TOTAL','AID',68,3,3,'77','Valine'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_VAL_TOTAL','SID',67.4,6,3.61,'77','Valine'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_ALA_TOTAL','AID',94.5,2,0.71,'77','Alanine'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_ALA_TOTAL','SID',89.5,6,5.19,'77','Alanine'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_ALA_TOTAL','AID',64.7,3,3.11,'77','Alanine'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_ALA_TOTAL','SID',63.2,5,4.74,'77','Alanine'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_ASP_TOTAL','AID',89.5,2,0.71,'77','Aspartic acid'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_ASP_TOTAL','SID',92.5,4,4.68,'77','Aspartic acid'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_ASP_TOTAL','AID',35.8,3,4.33,'77','Aspartic acid'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_ASP_TOTAL','SID',32.2,5,8.48,'77','Aspartic acid'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_CYS_TOTAL','AID',83.5,2,4.95,'77','Cysteine'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_CYS_TOTAL','SID',89.2,5,5.51,'77','Cysteine'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_CYS_TOTAL','AID',42.7,2,10.89,'77','Cysteine'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_CYS_TOTAL','SID',42,5,7.57,'77','Cysteine'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_GLU_TOTAL','AID',94.5,2,2.12,'77','Glutamic acid'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_GLU_TOTAL','SID',84.9,6,6.28,'77','Glutamic acid'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_GLU_TOTAL','AID',58.1,3,3.77,'77','Glutamic acid'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_GLU_TOTAL','SID',55.8,5,6.57,'77','Glutamic acid'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_GLY_TOTAL','SID',90.7,5,7.6,'77','Glycine'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_GLY_TOTAL','AID',66.4,2,3.32,'77','Glycine'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_GLY_TOTAL','SID',67.3,2,3.54,'77','Glycine'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_PRO_TOTAL','AID',95.5,2,0.71,'77','Proline'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_PRO_TOTAL','AID',66.5,2,9.26,'77','Proline'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_PRO_TOTAL','SID',61,1,NULL,'77','Proline'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_SER_TOTAL','AID',92.5,2,0.71,'77','Serine'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_SER_TOTAL','SID',90.8,4,5.95,'77','Serine'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_SER_TOTAL','AID',63.4,3,2.16,'77','Serine'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_SER_TOTAL','SID',62.5,5,6.47,'77','Serine'),
('CORN_GLUTEN_MEAL','NASEM2026_TABLE3_1_CORN_GLUTEN_MEAL','AA_TYR_TOTAL','SID',91.2,5,3.67,'77','Tyrosine'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_TYR_TOTAL','AID',67,2,1.41,'77','Tyrosine'),
('FEATHER_MEAL','NASEM2026_TABLE3_1_FEATHER_MEAL','AA_TYR_TOTAL','SID',65.4,4,3.78,'77','Tyrosine'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_ARG_TOTAL','AID',89.1,19,2.75,'78','Arginine'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_ARG_TOTAL','SID',91.2,12,3.21,'78','Arginine'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_ARG_TOTAL','AID',82,2,2.83,'78','Arginine'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_ARG_TOTAL','SID',83.7,8,7.86,'78','Arginine'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_HIS_TOTAL','AID',83.9,16,5.57,'78','Histidine'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_HIS_TOTAL','SID',84.6,8,4.38,'78','Histidine'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_HIS_TOTAL','AID',76,2,0,'78','Histidine'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_HIS_TOTAL','SID',80,8,6.58,'78','Histidine'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_ILE_TOTAL','AID',80.2,19,4.54,'78','Isoleucine'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_ILE_TOTAL','SID',83.8,12,4.84,'78','Isoleucine'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_ILE_TOTAL','AID',83.5,2,3.54,'78','Isoleucine'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_ILE_TOTAL','SID',81.7,8,9.52,'78','Isoleucine'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_LEU_TOTAL','AID',81.5,20,4.47,'78','Leucine'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_LEU_TOTAL','SID',83.9,12,4.91,'78','Leucine'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_LEU_TOTAL','AID',84,2,1.41,'78','Leucine'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_LEU_TOTAL','SID',82.8,8,8.45,'78','Leucine'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_LYS_TOTAL','AID',87.3,20,2.84,'78','Lysine'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_LYS_TOTAL','SID',89.5,12,2.59,'78','Lysine'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_LYS_TOTAL','AID',85,2,1.41,'78','Lysine'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_LYS_TOTAL','SID',83.5,8,7.66,'78','Lysine'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_MET_TOTAL','AID',79.9,19,5.27,'78','Methionine'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_MET_TOTAL','SID',85.3,12,5.41,'78','Methionine'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_MET_TOTAL','AID',85,2,2.83,'78','Methionine'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_MET_TOTAL','SID',82.9,8,8.37,'78','Methionine'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_PHE_TOTAL','AID',81.3,19,5.04,'78','Phenylalanine'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_PHE_TOTAL','SID',86,12,5.78,'78','Phenylalanine'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_PHE_TOTAL','AID',82,2,1.41,'78','Phenylalanine'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_PHE_TOTAL','SID',80.9,8,9.67,'78','Phenylalanine'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_THR_TOTAL','AID',76.5,20,4.6,'78','Threonine'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_THR_TOTAL','SID',81.9,12,4.73,'78','Threonine'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_THR_TOTAL','AID',75,2,1.41,'78','Threonine'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_THR_TOTAL','SID',78.3,8,8.59,'78','Threonine'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_TRP_TOTAL','AID',76.5,8,3.97,'78','Tryptophan'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_TRP_TOTAL','SID',76.3,2,1.84,'78','Tryptophan'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_TRP_TOTAL','SID',84,2,8.41,'78','Tryptophan'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_VAL_TOTAL','AID',79.4,19,4.77,'78','Valine'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_VAL_TOTAL','SID',83.2,12,5.4,'78','Valine'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_VAL_TOTAL','AID',82.5,2,0.71,'78','Valine'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_VAL_TOTAL','SID',80.4,8,8.67,'78','Valine'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_ALA_TOTAL','AID',80.5,20,4.49,'78','Alanine'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_ALA_TOTAL','SID',83.8,10,5.79,'78','Alanine'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_ALA_TOTAL','AID',79,2,2.83,'78','Alanine'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_ALA_TOTAL','SID',79.8,7,8.67,'78','Alanine'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_ASP_TOTAL','AID',82.5,19,5.12,'78','Aspartic acid'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_ASP_TOTAL','SID',83.7,10,4.65,'78','Aspartic acid'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_ASP_TOTAL','AID',72.5,2,3.54,'78','Aspartic acid'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_ASP_TOTAL','SID',72.6,7,8.41,'78','Aspartic acid'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_CYS_TOTAL','AID',66.7,20,4.53,'78','Cysteine'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_CYS_TOTAL','SID',74.3,12,6.08,'78','Cysteine'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_CYS_TOTAL','AID',57,1,NULL,'78','Cysteine'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_CYS_TOTAL','SID',64.6,7,8.92,'78','Cysteine'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_GLU_TOTAL','AID',88.1,19,2.96,'78','Glutamic acid'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_GLU_TOTAL','SID',88.3,10,7.51,'78','Glutamic acid'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_GLU_TOTAL','AID',81,2,1.41,'78','Glutamic acid'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_GLU_TOTAL','SID',80,7,9.33,'78','Glutamic acid'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_GLY_TOTAL','AID',77,11,5.81,'78','Glycine'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_GLY_TOTAL','SID',84.2,11,5.87,'78','Glycine'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_GLY_TOTAL','AID',71,1,NULL,'78','Glycine'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_GLY_TOTAL','SID',75.2,2,4.41,'78','Glycine'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_PRO_TOTAL','AID',77.6,14,7.21,'78','Proline'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_PRO_TOTAL','SID',82.8,5,10.6,'78','Proline'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_PRO_TOTAL','SID',81.5,2,5.09,'78','Proline'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_SER_TOTAL','AID',79,19,4.48,'78','Serine'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_SER_TOTAL','SID',83.3,11,4.64,'78','Serine'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_SER_TOTAL','AID',72,2,2.83,'78','Serine'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_SER_TOTAL','SID',74.6,7,9.16,'78','Serine'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_TYR_TOTAL','AID',77.1,6,6.34,'78','Tyrosine'),
('FIELD_PEAS','NASEM2026_TABLE3_1_FIELD_PEAS','AA_TYR_TOTAL','SID',83.9,6,4.26,'78','Tyrosine'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_TYR_TOTAL','AID',79.5,2,3.54,'78','Tyrosine'),
('FISH_MEAL','NASEM2026_TABLE3_1_FISH_MEAL','AA_TYR_TOTAL','SID',78.6,7,9.84,'78','Tyrosine'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_ARG_TOTAL','AID',73.2,11,7.63,'78','Arginine'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_ARG_TOTAL','SID',77.3,30,5.54,'78','Arginine'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_ARG_TOTAL','AID',81.2,1,NULL,'78','Arginine'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_ARG_TOTAL','SID',80.8,2,2.47,'78','Arginine'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_HIS_TOTAL','AID',68,11,10.33,'78','Histidine'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_HIS_TOTAL','SID',72.3,30,8.49,'78','Histidine'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_HIS_TOTAL','AID',75.5,1,NULL,'78','Histidine'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_HIS_TOTAL','SID',75.6,2,2.19,'78','Histidine'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_ILE_TOTAL','AID',66.7,11,11.74,'78','Isoleucine'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_ILE_TOTAL','SID',71.9,30,9.32,'78','Isoleucine'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_ILE_TOTAL','AID',75.2,1,NULL,'78','Isoleucine'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_ILE_TOTAL','SID',76.4,2,1.91,'78','Isoleucine'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_LEU_TOTAL','AID',69.8,11,9.45,'78','Leucine'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_LEU_TOTAL','SID',74.2,30,8.03,'78','Leucine'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_LEU_TOTAL','AID',71.8,1,NULL,'78','Leucine'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_LEU_TOTAL','SID',78.4,2,1.91,'78','Leucine'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_LYS_TOTAL','AID',70.2,11,9.83,'78','Lysine'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_LYS_TOTAL','SID',73,30,8.85,'78','Lysine'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_LYS_TOTAL','AID',76.7,1,NULL,'78','Lysine'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_LYS_TOTAL','SID',74.5,2,4.95,'78','Lysine'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_MET_TOTAL','AID',70.5,11,11.39,'78','Methionine'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_MET_TOTAL','SID',73.5,30,9.59,'78','Methionine'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_MET_TOTAL','AID',80.3,1,NULL,'78','Methionine'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_MET_TOTAL','SID',79.4,2,3.32,'78','Methionine'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_PHE_TOTAL','AID',72.3,11,9.32,'78','Phenylalanine'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_PHE_TOTAL','SID',75.5,30,7.94,'78','Phenylalanine'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_PHE_TOTAL','AID',78.2,1,NULL,'78','Phenylalanine'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_PHE_TOTAL','SID',81.4,2,6.22,'78','Phenylalanine'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_THR_TOTAL','AID',59.5,11,11.53,'78','Threonine'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_THR_TOTAL','SID',68.7,30,9.64,'78','Threonine'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_THR_TOTAL','AID',70.2,1,NULL,'78','Threonine'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_THR_TOTAL','SID',73.2,2,3.04,'78','Threonine'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_TRP_TOTAL','AID',79.6,9,5.9,'78','Tryptophan'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_TRP_TOTAL','SID',60.1,2,7.21,'78','Tryptophan'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_TRP_TOTAL','SID',78,1,NULL,'78','Tryptophan'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_VAL_TOTAL','AID',68.8,11,11.06,'78','Valine'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_VAL_TOTAL','SID',72.3,30,8.47,'78','Valine'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_VAL_TOTAL','AID',75.7,1,NULL,'78','Valine'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_VAL_TOTAL','SID',76.1,2,2.97,'78','Valine'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_ALA_TOTAL','AID',71.4,11,8.38,'78','Alanine'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_ALA_TOTAL','SID',75.3,29,6.36,'78','Alanine'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_ALA_TOTAL','AID',78.9,1,NULL,'78','Alanine'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_ALA_TOTAL','SID',80.2,1,NULL,'78','Alanine'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_ASP_TOTAL','AID',55,11,11.81,'78','Aspartic acid'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_ASP_TOTAL','SID',59.7,29,10.37,'78','Aspartic acid'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_ASP_TOTAL','AID',59,1,NULL,'78','Aspartic acid'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_ASP_TOTAL','SID',61.3,1,NULL,'78','Aspartic acid'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_CYS_TOTAL','AID',25.8,8,8.56,'78','Cysteine'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_CYS_TOTAL','SID',45.5,29,16.13,'78','Cysteine'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_CYS_TOTAL','AID',50.6,1,NULL,'78','Cysteine'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_CYS_TOTAL','SID',56.8,2,NULL,'78','Cysteine'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_GLU_TOTAL','AID',70.5,11,10.8,'78','Glutamic acid'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_GLU_TOTAL','SID',72.6,29,6.65,'78','Glutamic acid'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_GLU_TOTAL','AID',75.8,1,NULL,'78','Glutamic acid'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_GLU_TOTAL','SID',71.4,1,NULL,'78','Glutamic acid'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_GLY_TOTAL','AID',67.5,11,8.86,'78','Glycine'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_GLY_TOTAL','SID',71.1,26,6.14,'78','Glycine'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_GLY_TOTAL','AID',75.7,1,NULL,'78','Glycine'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_GLY_TOTAL','SID',76.7,1,NULL,'78','Glycine'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_PRO_TOTAL','AID',62.5,9,8.59,'78','Proline'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_PRO_TOTAL','SID',68.2,29,7.24,'78','Proline'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_PRO_TOTAL','AID',71.3,1,NULL,'78','Proline'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_PRO_TOTAL','SID',73.1,1,NULL,'78','Proline'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_SER_TOTAL','AID',57.7,11,10.12,'78','Serine'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_SER_TOTAL','SID',66.8,29,8.3,'78','Serine'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_SER_TOTAL','AID',68.4,1,NULL,'78','Serine'),
('POULTRY_BYPRODUCT_MEAL','NASEM2026_TABLE3_1_POULTRY_BYPRODUCT_MEAL','AA_SER_TOTAL','SID',72.1,1,NULL,'78','Serine'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_TYR_TOTAL','AID',66.8,11,11.55,'78','Tyrosine'),
('MEAT_BONE_MEAL','NASEM2026_TABLE3_1_MEAT_BONE_MEAL','AA_TYR_TOTAL','SID',71.1,22,9.89,'78','Tyrosine'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_ARG_TOTAL','AID',80.6,5,0.89,'79','Arginine'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_ARG_TOTAL','SID',87.8,7,2.24,'79','Arginine'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_ARG_TOTAL','AID',87.8,7,3.03,'79','Arginine'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_ARG_TOTAL','SID',93.5,4,1.77,'79','Arginine'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_HIS_TOTAL','AID',75,5,2.45,'79','Histidine'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_HIS_TOTAL','SID',79.8,7,4.33,'79','Histidine'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_HIS_TOTAL','AID',86,4,3.13,'79','Histidine'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_HIS_TOTAL','SID',90.9,4,1.69,'79','Histidine'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_ILE_TOTAL','AID',81.2,5,1.64,'79','Isoleucine'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_ILE_TOTAL','SID',87.5,7,2.19,'79','Isoleucine'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_ILE_TOTAL','AID',82.9,7,5.34,'79','Isoleucine'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_ILE_TOTAL','SID',90.1,4,4.25,'79','Isoleucine'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_LEU_TOTAL','AID',84.6,5,1.67,'79','Leucine'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_LEU_TOTAL','SID',87.6,7,1.42,'79','Leucine'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_LEU_TOTAL','AID',82.7,7,5.14,'79','Leucine'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_LEU_TOTAL','SID',89.1,4,1.56,'79','Leucine'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_LYS_TOTAL','AID',73,5,4.18,'79','Lysine'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_LYS_TOTAL','SID',85.4,7,5.55,'79','Lysine'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_LYS_TOTAL','AID',86.1,7,4.14,'79','Lysine'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_LYS_TOTAL','SID',90.9,4,3.39,'79','Lysine'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_MET_TOTAL','AID',84,5,2.24,'79','Methionine'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_MET_TOTAL','SID',88.8,7,2.96,'79','Methionine'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_MET_TOTAL','AID',87.4,7,8.56,'79','Methionine'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_MET_TOTAL','SID',91.9,4,4.66,'79','Methionine'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_PHE_TOTAL','AID',83.2,5,1.79,'79','Phenylalanine'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_PHE_TOTAL','SID',88.8,7,1.78,'79','Phenylalanine'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_PHE_TOTAL','AID',83.9,7,4.49,'79','Phenylalanine'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_PHE_TOTAL','SID',88.3,4,3.76,'79','Phenylalanine'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_THR_TOTAL','AID',68.4,5,2.51,'79','Threonine'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_THR_TOTAL','SID',82.3,7,4.46,'79','Threonine'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_THR_TOTAL','AID',77.5,7,4.92,'79','Threonine'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_THR_TOTAL','SID',90.4,4,5.14,'79','Threonine'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_TRP_TOTAL','SID',84.1,2,4.1,'79','Tryptophan'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_TRP_TOTAL','AID',72,1,NULL,'79','Tryptophan'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_TRP_TOTAL','SID',86.5,3,3.27,'79','Tryptophan'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_VAL_TOTAL','AID',79.8,5,2.28,'79','Valine'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_VAL_TOTAL','SID',85.8,7,2.89,'79','Valine'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_VAL_TOTAL','AID',81.7,7,5.74,'79','Valine'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_VAL_TOTAL','SID',89,4,2.89,'79','Valine'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_ALA_TOTAL','AID',84.8,5,1.3,'79','Alanine'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_ALA_TOTAL','SID',87.9,6,1.32,'79','Alanine'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_ALA_TOTAL','AID',80.8,7,5.57,'79','Alanine'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_ALA_TOTAL','SID',89,3,2.36,'79','Alanine'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_ASP_TOTAL','AID',79,5,1.58,'79','Aspartic acid'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_ASP_TOTAL','SID',85.8,6,2.43,'79','Aspartic acid'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_ASP_TOTAL','AID',81.3,7,4.13,'79','Aspartic acid'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_ASP_TOTAL','SID',89,3,2.54,'79','Aspartic acid'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_CYS_TOTAL','AID',80,1,NULL,'79','Cysteine'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_CYS_TOTAL','SID',81.6,3,9.72,'79','Cysteine'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_CYS_TOTAL','AID',66,3,13.06,'79','Cysteine'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_CYS_TOTAL','SID',81.6,3,4.82,'79','Cysteine'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_GLU_TOTAL','AID',84.4,5,2.51,'79','Glutamic acid'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_GLU_TOTAL','SID',87.5,6,2.18,'79','Glutamic acid'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_GLU_TOTAL','AID',86.5,7,3.09,'79','Glutamic acid'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_GLU_TOTAL','SID',91.7,3,0.39,'79','Glutamic acid'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_GLY_TOTAL','AID',73,4,2.71,'79','Glycine'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_GLY_TOTAL','SID',84.6,5,6.44,'79','Glycine'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_GLY_TOTAL','AID',79.5,4,6.41,'79','Glycine'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_GLY_TOTAL','SID',87.8,3,2.39,'79','Glycine'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_PRO_TOTAL','SID',79.1,1,NULL,'79','Proline'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_PRO_TOTAL','AID',83.7,4,4.41,'79','Proline'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_PRO_TOTAL','SID',89.9,3,2.06,'79','Proline'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_SER_TOTAL','AID',75.8,5,2.59,'79','Serine'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_SER_TOTAL','SID',86.1,6,4.31,'79','Serine'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_SER_TOTAL','AID',80.5,7,4.49,'79','Serine'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_SER_TOTAL','SID',90.2,3,4.23,'79','Serine'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_TYR_TOTAL','AID',75,5,1.58,'79','Tyrosine'),
('SORGHUM_GRAIN','NASEM2026_TABLE3_1_SORGHUM_GRAIN','AA_TYR_TOTAL','SID',82.8,6,1.9,'79','Tyrosine'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_TYR_TOTAL','AID',86.1,5,1.34,'79','Tyrosine'),
('SOYBEAN_MEAL_48','NASEM2026_TABLE3_1_SOYBEAN_MEAL_48','AA_TYR_TOTAL','SID',91.7,1,NULL,'79','Tyrosine'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_ARG_TOTAL','AID',87.8,7,3.03,'79','Arginine'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_ARG_TOTAL','SID',93.5,4,1.77,'79','Arginine'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_ARG_TOTAL','AID',90.3,3,3.61,'79','Arginine'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_ARG_TOTAL','SID',92,4,2.99,'79','Arginine'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_HIS_TOTAL','AID',86,4,3.13,'79','Histidine'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_HIS_TOTAL','SID',90.9,4,1.69,'79','Histidine'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_HIS_TOTAL','AID',78.1,2,6.93,'79','Histidine'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_HIS_TOTAL','SID',82.6,3,6.77,'79','Histidine'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_ILE_TOTAL','AID',82.9,7,5.34,'79','Isoleucine'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_ILE_TOTAL','SID',90.1,4,4.25,'79','Isoleucine'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_ILE_TOTAL','AID',83.7,3,5.03,'79','Isoleucine'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_ILE_TOTAL','SID',86.9,4,4.49,'79','Isoleucine'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_LEU_TOTAL','AID',82.7,7,5.14,'79','Leucine'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_LEU_TOTAL','SID',89.1,4,1.56,'79','Leucine'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_LEU_TOTAL','AID',82.5,3,4.77,'79','Leucine'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_LEU_TOTAL','SID',85.7,4,4.23,'79','Leucine'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_LYS_TOTAL','AID',86.1,7,4.14,'79','Lysine'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_LYS_TOTAL','SID',90.9,4,3.39,'79','Lysine'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_LYS_TOTAL','AID',85.2,3,9.65,'79','Lysine'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_LYS_TOTAL','SID',87.8,4,7.86,'79','Lysine'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_MET_TOTAL','AID',87.4,7,8.56,'79','Methionine'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_MET_TOTAL','SID',91.9,4,4.66,'79','Methionine'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_MET_TOTAL','AID',90,2,7.07,'79','Methionine'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_MET_TOTAL','SID',91.7,3,4.93,'79','Methionine'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_PHE_TOTAL','AID',83.9,7,4.49,'79','Phenylalanine'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_PHE_TOTAL','SID',88.3,4,3.76,'79','Phenylalanine'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_PHE_TOTAL','AID',82.1,3,8,'79','Phenylalanine'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_PHE_TOTAL','SID',86,4,7.11,'79','Phenylalanine'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_THR_TOTAL','AID',77.5,7,4.92,'79','Threonine'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_THR_TOTAL','SID',90.4,4,5.14,'79','Threonine'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_THR_TOTAL','AID',72.5,3,3.72,'79','Threonine'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_THR_TOTAL','SID',78.2,4,3.84,'79','Threonine'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_TRP_TOTAL','AID',72,1,NULL,'79','Tryptophan'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_TRP_TOTAL','SID',86.5,3,3.27,'79','Tryptophan'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_TRP_TOTAL','SID',87,1,NULL,'79','Tryptophan'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_VAL_TOTAL','AID',81.7,7,5.74,'79','Valine'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_VAL_TOTAL','SID',89,4,2.89,'79','Valine'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_VAL_TOTAL','AID',82.1,3,4.85,'79','Valine'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_VAL_TOTAL','SID',85.2,4,4.42,'79','Valine'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_ALA_TOTAL','AID',80.8,7,5.57,'79','Alanine'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_ALA_TOTAL','SID',89,3,2.36,'79','Alanine'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_ALA_TOTAL','AID',82.6,3,4.13,'79','Alanine'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_ALA_TOTAL','SID',85.3,3,4.11,'79','Alanine'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_ASP_TOTAL','AID',81.3,7,4.13,'79','Aspartic acid'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_ASP_TOTAL','SID',89,3,2.54,'79','Aspartic acid'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_ASP_TOTAL','AID',79.1,3,5.8,'79','Aspartic acid'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_ASP_TOTAL','SID',81.3,3,5.73,'79','Aspartic acid'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_CYS_TOTAL','AID',66,3,13.06,'79','Cysteine'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_CYS_TOTAL','SID',81.6,3,4.82,'79','Cysteine'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_CYS_TOTAL','AID',92,1,NULL,'79','Cysteine'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_CYS_TOTAL','SID',87.7,2,10.88,'79','Cysteine'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_GLU_TOTAL','AID',86.5,7,3.09,'79','Glutamic acid'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_GLU_TOTAL','SID',91.7,3,0.39,'79','Glutamic acid'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_GLU_TOTAL','AID',88.9,3,3.78,'79','Glutamic acid'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_GLU_TOTAL','SID',90.1,3,3.76,'79','Glutamic acid'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_GLY_TOTAL','AID',79.5,4,6.41,'79','Glycine'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_GLY_TOTAL','SID',87.8,3,2.39,'79','Glycine'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_GLY_TOTAL','AID',68.3,2,8.06,'79','Glycine'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_GLY_TOTAL','SID',71.1,2,7.92,'79','Glycine'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_PRO_TOTAL','AID',83.7,4,4.41,'79','Proline'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_PRO_TOTAL','SID',89.9,3,2.06,'79','Proline'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_SER_TOTAL','AID',80.5,7,4.49,'79','Serine'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_SER_TOTAL','SID',90.2,3,4.23,'79','Serine'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_SER_TOTAL','AID',72.6,3,4.22,'79','Serine'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_SER_TOTAL','SID',76.5,3,3.66,'79','Serine'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_TYR_TOTAL','AID',86.1,5,1.34,'79','Tyrosine'),
('SOYBEAN_MEAL_44','NASEM2026_TABLE3_1_SOYBEAN_MEAL_44','AA_TYR_TOTAL','SID',91.7,1,NULL,'79','Tyrosine'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_TYR_TOTAL','AID',82.9,3,4.8,'79','Tyrosine'),
('SUNFLOWER_MEAL','NASEM2026_TABLE3_1_SUNFLOWER_MEAL','AA_TYR_TOTAL','SID',85.1,3,6.41,'79','Tyrosine'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_ARG_TOTAL','AID',77.6,5,4.39,'80','Arginine'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_ARG_TOTAL','SID',83,8,4.59,'80','Arginine'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_ARG_TOTAL','AID',77,1,NULL,'80','Arginine'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_ARG_TOTAL','SID',75.2,3,9.06,'80','Arginine'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_HIS_TOTAL','AID',77.8,5,5.89,'80','Histidine'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_HIS_TOTAL','SID',84.3,8,5.6,'80','Histidine'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_HIS_TOTAL','AID',74,1,NULL,'80','Histidine'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_HIS_TOTAL','SID',75.3,3,7.81,'80','Histidine'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_ILE_TOTAL','AID',81.2,5,3.03,'80','Isoleucine'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_ILE_TOTAL','SID',84.6,8,11.12,'80','Isoleucine'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_ILE_TOTAL','AID',75,1,NULL,'80','Isoleucine'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_ILE_TOTAL','SID',77,3,9.33,'80','Isoleucine'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_LEU_TOTAL','AID',83.8,5,2.59,'80','Leucine'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_LEU_TOTAL','SID',89.2,8,4.23,'80','Leucine'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_LEU_TOTAL','AID',77,1,NULL,'80','Leucine'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_LEU_TOTAL','SID',77.2,3,8.1,'80','Leucine'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_LYS_TOTAL','AID',69.2,5,8.81,'80','Lysine'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_LYS_TOTAL','SID',81.2,5,3.03,'80','Lysine'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_LYS_TOTAL','AID',74,1,NULL,'80','Lysine'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_LYS_TOTAL','SID',75.3,3,8.9,'80','Lysine'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_MET_TOTAL','AID',81.6,5,6.62,'80','Methionine'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_MET_TOTAL','SID',84.4,8,9.86,'80','Methionine'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_MET_TOTAL','AID',79,1,NULL,'80','Methionine'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_MET_TOTAL','SID',79.1,3,9.19,'80','Methionine'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_PHE_TOTAL','AID',84.4,5,2.7,'80','Phenylalanine'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_PHE_TOTAL','SID',90.3,8,4.32,'80','Phenylalanine'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_PHE_TOTAL','AID',77,1,NULL,'80','Phenylalanine'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_PHE_TOTAL','SID',78.7,3,5.48,'80','Phenylalanine'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_THR_TOTAL','AID',65,5,5.83,'80','Threonine'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_THR_TOTAL','SID',79.4,8,10.58,'80','Threonine'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_THR_TOTAL','AID',64,1,NULL,'80','Threonine'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_THR_TOTAL','SID',68.7,3,11.55,'80','Threonine'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_TRP_TOTAL','SID',86,1,NULL,'80','Tryptophan'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_TRP_TOTAL','SID',79,1,NULL,'80','Tryptophan'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_VAL_TOTAL','AID',78,5,3.81,'80','Valine'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_VAL_TOTAL','SID',84.8,8,6.94,'80','Valine'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_VAL_TOTAL','AID',73,1,NULL,'80','Valine'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_VAL_TOTAL','SID',73.5,3,9.49,'80','Valine'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_ALA_TOTAL','AID',76.2,5,4.66,'80','Alanine'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_ALA_TOTAL','SID',79.8,7,11.12,'80','Alanine'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_ALA_TOTAL','AID',74,1,NULL,'80','Alanine'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_ALA_TOTAL','SID',69,2,13.28,'80','Alanine'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_ASP_TOTAL','AID',69.8,5,5.97,'80','Aspartic acid'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_ASP_TOTAL','SID',73.5,7,13.34,'80','Aspartic acid'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_ASP_TOTAL','AID',72,1,NULL,'80','Aspartic acid'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_ASP_TOTAL','SID',69.5,2,10.47,'80','Aspartic acid'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_CYS_TOTAL','AID',87,1,NULL,'80','Cysteine'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_CYS_TOTAL','SID',87.3,4,7.19,'80','Cysteine'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_CYS_TOTAL','AID',71,1,NULL,'80','Cysteine'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_CYS_TOTAL','SID',74.3,3,5.88,'80','Cysteine'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_GLU_TOTAL','AID',93.4,5,2.61,'80','Glutamic acid'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_GLU_TOTAL','SID',94.8,7,3.24,'80','Glutamic acid'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_GLU_TOTAL','AID',87,1,NULL,'80','Glutamic acid'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_GLU_TOTAL','SID',85,2,6.08,'80','Glutamic acid'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_GLY_TOTAL','AID',74,4,5.35,'80','Glycine'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_GLY_TOTAL','SID',84.7,4,4.93,'80','Glycine'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_GLY_TOTAL','AID',69,1,NULL,'80','Glycine'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_GLY_TOTAL','SID',66.4,2,12.01,'80','Glycine'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_PRO_TOTAL','SID',77.5,1,NULL,'80','Proline'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_SER_TOTAL','AID',76.6,5,5.32,'80','Serine'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_SER_TOTAL','SID',84.3,7,7.18,'80','Serine'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_SER_TOTAL','AID',72,1,NULL,'80','Serine'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_SER_TOTAL','SID',71.6,2,10.66,'80','Serine'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_TYR_TOTAL','AID',68.8,5,9.09,'80','Tyrosine'),
('WHEAT_GRAIN','NASEM2026_TABLE3_1_WHEAT_GRAIN','AA_TYR_TOTAL','SID',80.8,7,5.46,'80','Tyrosine'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_TYR_TOTAL','AID',70,1,NULL,'80','Tyrosine'),
('WHEAT_MIDDLINGS','NASEM2026_TABLE3_1_WHEAT_MIDDLINGS','AA_TYR_TOTAL','SID',76.6,1,NULL,'80','Tyrosine')
) as x(ingredient_id,profile_code,amino_acid_id,digestibility_system,mean_value,sample_count,sd_pct,pdf_page,analyte)
cross join lateral (select sv.source_version_id from public.source_versions sv join public.source_documents d using(source_document_id)
where d.source_id='NASEM_2026_POULTRY' and sv.version_label='NASEM 2026 Table 3-1 visual-audited normalized extract' limit 1) sv
on conflict (ingredient_id,profile_code,amino_acid_id,digestibility_system,source_version_id)
do update set digestibility_pct=excluded.digestibility_pct,sample_count=excluded.sample_count,sd_pct=excluded.sd_pct,source_locator=excluded.source_locator,method=excluded.method,notes=excluded.notes;
insert into public.ingredient_reference_profiles
(ingredient_id,profile_code,display_name,product_form,processing,species_scope,production_scope,region_scope,basis,source_version_id,evidence_type,profile_status,observation_count,antinutritional_factors,notes)
select x.ingredient_id,x.profile_code,x.display_name,x.product_form,x.processing,'chicken','broiler','global literature database','as_reported',sv.source_version_id,
'feed_table_database_average','partial',x.observation_count,'{}'::jsonb,
'NASEM 2026 Appendix C Table C-3; normal-font cells only (studies meeting Table C-1 rigor). Method-specific energy estimate; not a lot assay. Basis not explicitly identified in the table header; kept as_reported and blocked from automatic solver use pending basis resolution.'
from (values
('BARLEY_GRAIN','NASEM2026_C3_C3a_AME_REGRESSION_BARLEY_GRAIN','NASEM 2026 Barley grain — AME_REGRESSION','Barley grain','AME_REGRESSION',3),
('RYE_GRAIN','NASEM2026_C3_C3a_AME_REGRESSION_RYE_GRAIN','NASEM 2026 Rye grain — AME_REGRESSION','Rye grain','AME_REGRESSION',1),
('MEAT_BONE_MEAL','NASEM2026_C3_C3a_AME_REGRESSION_MEAT_BONE_MEAL','NASEM 2026 Meat and bone meal — AME_REGRESSION','Meat and bone meal','AME_REGRESSION',6),
('CORN_DDGS','NASEM2026_C3_C3a_AME_REGRESSION_CORN_DDGS','NASEM 2026 Corn distillers dried grains with solubles — AME_REGRESSION','Corn distillers dried grains with solubles','AME_REGRESSION',1),
('MAIZE_GRAIN','NASEM2026_C3_C3b_AME_SUBSTITUTION_MAIZE_GRAIN','NASEM 2026 Corn grain, as-fed — AME_SUBSTITUTION','Corn grain, as-fed','AME_SUBSTITUTION',7),
('SORGHUM_GRAIN','NASEM2026_C3_C3b_AME_SUBSTITUTION_SORGHUM_GRAIN','NASEM 2026 Sorghum — AME_SUBSTITUTION','Sorghum','AME_SUBSTITUTION',3),
('BARLEY_GRAIN','NASEM2026_C3_C3b_AME_SUBSTITUTION_BARLEY_GRAIN','NASEM 2026 Barley grain — AME_SUBSTITUTION','Barley grain','AME_SUBSTITUTION',17),
('CANOLA_MEAL','NASEM2026_C3_C3b_AME_SUBSTITUTION_CANOLA_MEAL','NASEM 2026 Canola meal (rapeseed meal), solvent extracted — AME_SUBSTITUTION','Canola meal (rapeseed meal), solvent extracted','AME_SUBSTITUTION',8),
('MEAT_BONE_MEAL','NASEM2026_C3_C3b_AME_SUBSTITUTION_MEAT_BONE_MEAL','NASEM 2026 Meat and bone meal — AME_SUBSTITUTION','Meat and bone meal','AME_SUBSTITUTION',3),
('BARLEY_GRAIN','NASEM2026_C3_C3c_AMEN_REGRESSION_BARLEY_GRAIN','NASEM 2026 Barley grain — AMEN_REGRESSION','Barley grain','AMEN_REGRESSION',3),
('SOYBEAN_MEAL_SOLVENT_EXTRACTED','NASEM2026_C3_C3c_AMEN_REGRESSION_SOYBEAN_MEAL_SOLVENT_EXTRACTED','NASEM 2026 Soybean meal, solvent extracted — AMEN_REGRESSION','Soybean meal, solvent extracted','AMEN_REGRESSION',2),
('CANOLA_MEAL','NASEM2026_C3_C3c_AMEN_REGRESSION_CANOLA_MEAL','NASEM 2026 Canola meal (rapeseed meal), solvent extracted — AMEN_REGRESSION','Canola meal (rapeseed meal), solvent extracted','AMEN_REGRESSION',3),
('MEAT_BONE_MEAL','NASEM2026_C3_C3c_AMEN_REGRESSION_MEAT_BONE_MEAL','NASEM 2026 Meat and bone meal — AMEN_REGRESSION','Meat and bone meal','AMEN_REGRESSION',8),
('CORN_DDGS','NASEM2026_C3_C3c_AMEN_REGRESSION_CORN_DDGS','NASEM 2026 Corn distillers dried grains with solubles — AMEN_REGRESSION','Corn distillers dried grains with solubles','AMEN_REGRESSION',1),
('MAIZE_GRAIN','NASEM2026_C3_C3d_AMEN_SUBSTITUTION_MAIZE_GRAIN','NASEM 2026 Corn grain, as-fed — AMEN_SUBSTITUTION','Corn grain, as-fed','AMEN_SUBSTITUTION',12),
('SORGHUM_GRAIN','NASEM2026_C3_C3d_AMEN_SUBSTITUTION_SORGHUM_GRAIN','NASEM 2026 Sorghum — AMEN_SUBSTITUTION','Sorghum','AMEN_SUBSTITUTION',3),
('BARLEY_GRAIN','NASEM2026_C3_C3d_AMEN_SUBSTITUTION_BARLEY_GRAIN','NASEM 2026 Barley grain — AMEN_SUBSTITUTION','Barley grain','AMEN_SUBSTITUTION',17),
('SOYBEAN_MEAL_SOLVENT_EXTRACTED','NASEM2026_C3_C3d_AMEN_SUBSTITUTION_SOYBEAN_MEAL_SOLVENT_EXTRACTED','NASEM 2026 Soybean meal, solvent extracted — AMEN_SUBSTITUTION','Soybean meal, solvent extracted','AMEN_SUBSTITUTION',21),
('CANOLA_MEAL','NASEM2026_C3_C3d_AMEN_SUBSTITUTION_CANOLA_MEAL','NASEM 2026 Canola meal (rapeseed meal), solvent extracted — AMEN_SUBSTITUTION','Canola meal (rapeseed meal), solvent extracted','AMEN_SUBSTITUTION',10),
('MEAT_BONE_MEAL','NASEM2026_C3_C3d_AMEN_SUBSTITUTION_MEAT_BONE_MEAL','NASEM 2026 Meat and bone meal — AMEN_SUBSTITUTION','Meat and bone meal','AMEN_SUBSTITUTION',1),
('CORN_DDGS','NASEM2026_C3_C3d_AMEN_SUBSTITUTION_CORN_DDGS','NASEM 2026 Corn distillers dried grains with solubles — AMEN_SUBSTITUTION','Corn distillers dried grains with solubles','AMEN_SUBSTITUTION',5),
('SOYBEAN_OIL','NASEM2026_C3_C3d_AMEN_SUBSTITUTION_SOYBEAN_OIL','NASEM 2026 Soy oil — AMEN_SUBSTITUTION','Soy oil','AMEN_SUBSTITUTION',1),
('PALM_OIL','NASEM2026_C3_C3d_AMEN_SUBSTITUTION_PALM_OIL','NASEM 2026 Palm oil — AMEN_SUBSTITUTION','Palm oil','AMEN_SUBSTITUTION',2),
('POULTRY_FAT','NASEM2026_C3_C3d_AMEN_SUBSTITUTION_POULTRY_FAT','NASEM 2026 Poultry fat — AMEN_SUBSTITUTION','Poultry fat','AMEN_SUBSTITUTION',1)
) as x(ingredient_id,profile_code,display_name,product_form,processing,observation_count)
cross join lateral (select sv.source_version_id from public.source_versions sv join public.source_documents d using(source_document_id)
where d.source_id='NASEM_2026_POULTRY' and sv.version_label='NASEM 2026 Appendix C Table C-3 normal-font normalized extract' limit 1) sv
on conflict (ingredient_id,profile_code) do update
set display_name=excluded.display_name,product_form=excluded.product_form,processing=excluded.processing,source_version_id=excluded.source_version_id,
evidence_type=excluded.evidence_type,profile_status='partial',observation_count=excluded.observation_count,notes=excluded.notes;
insert into public.ingredient_reference_values
(profile_id,nutrient_id,mean_value,sd,min_value,max_value,unit,basis,sample_count,method,source_locator,notes)
select p.profile_id,x.nutrient_id,x.mean_value,x.sd,x.min_value,x.max_value,'kcal/kg','as_reported',x.sample_count,x.method,x.source_locator,x.notes
from (values
('BARLEY_GRAIN','NASEM2026_C3_C3a_AME_REGRESSION_BARLEY_GRAIN','AME',2740,140,2622,2894,3,'AME_REGRESSION','NASEM 2026 Appendix C Table C-3a; PDF pp. 688–690','Normal-font NASEM Table C-3 value; study met Table C-1 rigor. Basis is stored as as_reported because the table header does not explicitly identify as-fed vs dry-matter. Literature estimate, not lot-specific; not automatically solver-eligible.'),
('RYE_GRAIN','NASEM2026_C3_C3a_AME_REGRESSION_RYE_GRAIN','AME',3053,NULL,NULL,NULL,1,'AME_REGRESSION','NASEM 2026 Appendix C Table C-3a; PDF pp. 688–690','Normal-font NASEM Table C-3 value; study met Table C-1 rigor. Basis is stored as as_reported because the table header does not explicitly identify as-fed vs dry-matter. Literature estimate, not lot-specific; not automatically solver-eligible. Single-study estimate; low replication.'),
('MEAT_BONE_MEAL','NASEM2026_C3_C3a_AME_REGRESSION_MEAT_BONE_MEAL','AME',2903,245,2512,3125,6,'AME_REGRESSION','NASEM 2026 Appendix C Table C-3a; PDF pp. 688–690','Normal-font NASEM Table C-3 value; study met Table C-1 rigor. Basis is stored as as_reported because the table header does not explicitly identify as-fed vs dry-matter. Literature estimate, not lot-specific; not automatically solver-eligible.'),
('CORN_DDGS','NASEM2026_C3_C3a_AME_REGRESSION_CORN_DDGS','AME',2800,NULL,NULL,NULL,1,'AME_REGRESSION','NASEM 2026 Appendix C Table C-3a; PDF pp. 688–690','Normal-font NASEM Table C-3 value; study met Table C-1 rigor. Basis is stored as as_reported because the table header does not explicitly identify as-fed vs dry-matter. Literature estimate, not lot-specific; not automatically solver-eligible. Single-study estimate; low replication.'),
('MAIZE_GRAIN','NASEM2026_C3_C3b_AME_SUBSTITUTION_MAIZE_GRAIN','AME',3341,75,3213,3408,7,'AME_SUBSTITUTION','NASEM 2026 Appendix C Table C-3b; PDF pp. 688–690','Normal-font NASEM Table C-3 value; study met Table C-1 rigor. Basis is stored as as_reported because the table header does not explicitly identify as-fed vs dry-matter. Literature estimate, not lot-specific; not automatically solver-eligible.'),
('SORGHUM_GRAIN','NASEM2026_C3_C3b_AME_SUBSTITUTION_SORGHUM_GRAIN','AME',3099,330,2815,3750,3,'AME_SUBSTITUTION','NASEM 2026 Appendix C Table C-3b; PDF pp. 688–690','Normal-font NASEM Table C-3 value; study met Table C-1 rigor. Basis is stored as as_reported because the table header does not explicitly identify as-fed vs dry-matter. Literature estimate, not lot-specific; not automatically solver-eligible.'),
('BARLEY_GRAIN','NASEM2026_C3_C3b_AME_SUBSTITUTION_BARLEY_GRAIN','AME',3051,264,2447,3461,17,'AME_SUBSTITUTION','NASEM 2026 Appendix C Table C-3b; PDF pp. 688–690','Normal-font NASEM Table C-3 value; study met Table C-1 rigor. Basis is stored as as_reported because the table header does not explicitly identify as-fed vs dry-matter. Literature estimate, not lot-specific; not automatically solver-eligible.'),
('CANOLA_MEAL','NASEM2026_C3_C3b_AME_SUBSTITUTION_CANOLA_MEAL','AME',3279,129,3061,3411,8,'AME_SUBSTITUTION','NASEM 2026 Appendix C Table C-3b; PDF pp. 688–690','Normal-font NASEM Table C-3 value; study met Table C-1 rigor. Basis is stored as as_reported because the table header does not explicitly identify as-fed vs dry-matter. Literature estimate, not lot-specific; not automatically solver-eligible. High AME estimate retained as printed; verify against Table C-4/primary studies before solver use.'),
('MEAT_BONE_MEAL','NASEM2026_C3_C3b_AME_SUBSTITUTION_MEAT_BONE_MEAL','AME',2332,151,1353,4070,3,'AME_SUBSTITUTION','NASEM 2026 Appendix C Table C-3b; PDF pp. 688–690','Normal-font NASEM Table C-3 value; study met Table C-1 rigor. Basis is stored as as_reported because the table header does not explicitly identify as-fed vs dry-matter. Literature estimate, not lot-specific; not automatically solver-eligible.'),
('BARLEY_GRAIN','NASEM2026_C3_C3c_AMEN_REGRESSION_BARLEY_GRAIN','AMEn',2629,188,2481,2841,3,'AMEN_REGRESSION','NASEM 2026 Appendix C Table C-3c; PDF pp. 688–690','Normal-font NASEM Table C-3 value; study met Table C-1 rigor. Basis is stored as as_reported because the table header does not explicitly identify as-fed vs dry-matter. Literature estimate, not lot-specific; not automatically solver-eligible.'),
('SOYBEAN_MEAL_SOLVENT_EXTRACTED','NASEM2026_C3_C3c_AMEN_REGRESSION_SOYBEAN_MEAL_SOLVENT_EXTRACTED','AMEn',2617,84,2557,2677,2,'AMEN_REGRESSION','NASEM 2026 Appendix C Table C-3c; PDF pp. 688–690','Normal-font NASEM Table C-3 value; study met Table C-1 rigor. Basis is stored as as_reported because the table header does not explicitly identify as-fed vs dry-matter. Literature estimate, not lot-specific; not automatically solver-eligible.'),
('CANOLA_MEAL','NASEM2026_C3_C3c_AMEN_REGRESSION_CANOLA_MEAL','AMEn',2067,115,2000,2200,3,'AMEN_REGRESSION','NASEM 2026 Appendix C Table C-3c; PDF pp. 688–690','Normal-font NASEM Table C-3 value; study met Table C-1 rigor. Basis is stored as as_reported because the table header does not explicitly identify as-fed vs dry-matter. Literature estimate, not lot-specific; not automatically solver-eligible.'),
('MEAT_BONE_MEAL','NASEM2026_C3_C3c_AMEN_REGRESSION_MEAT_BONE_MEAL','AMEn',2263,718,1088,2887,8,'AMEN_REGRESSION','NASEM 2026 Appendix C Table C-3c; PDF pp. 688–690','Normal-font NASEM Table C-3 value; study met Table C-1 rigor. Basis is stored as as_reported because the table header does not explicitly identify as-fed vs dry-matter. Literature estimate, not lot-specific; not automatically solver-eligible.'),
('CORN_DDGS','NASEM2026_C3_C3c_AMEN_REGRESSION_CORN_DDGS','AMEn',2688,NULL,NULL,NULL,1,'AMEN_REGRESSION','NASEM 2026 Appendix C Table C-3c; PDF pp. 688–690','Normal-font NASEM Table C-3 value; study met Table C-1 rigor. Basis is stored as as_reported because the table header does not explicitly identify as-fed vs dry-matter. Literature estimate, not lot-specific; not automatically solver-eligible. Single-study estimate; low replication.'),
('MAIZE_GRAIN','NASEM2026_C3_C3d_AMEN_SUBSTITUTION_MAIZE_GRAIN','AMEn',3165,175,2911,3370,12,'AMEN_SUBSTITUTION','NASEM 2026 Appendix C Table C-3d; PDF pp. 688–690','Normal-font NASEM Table C-3 value; study met Table C-1 rigor. Basis is stored as as_reported because the table header does not explicitly identify as-fed vs dry-matter. Literature estimate, not lot-specific; not automatically solver-eligible.'),
('SORGHUM_GRAIN','NASEM2026_C3_C3d_AMEN_SUBSTITUTION_SORGHUM_GRAIN','AMEn',2975,352,2653,3681,3,'AMEN_SUBSTITUTION','NASEM 2026 Appendix C Table C-3d; PDF pp. 688–690','Normal-font NASEM Table C-3 value; study met Table C-1 rigor. Basis is stored as as_reported because the table header does not explicitly identify as-fed vs dry-matter. Literature estimate, not lot-specific; not automatically solver-eligible.'),
('BARLEY_GRAIN','NASEM2026_C3_C3d_AMEN_SUBSTITUTION_BARLEY_GRAIN','AMEn',2965,270,2371,3377,17,'AMEN_SUBSTITUTION','NASEM 2026 Appendix C Table C-3d; PDF pp. 688–690','Normal-font NASEM Table C-3 value; study met Table C-1 rigor. Basis is stored as as_reported because the table header does not explicitly identify as-fed vs dry-matter. Literature estimate, not lot-specific; not automatically solver-eligible.'),
('SOYBEAN_MEAL_SOLVENT_EXTRACTED','NASEM2026_C3_C3d_AMEN_SUBSTITUTION_SOYBEAN_MEAL_SOLVENT_EXTRACTED','AMEn',2477,203,1928,2680,21,'AMEN_SUBSTITUTION','NASEM 2026 Appendix C Table C-3d; PDF pp. 688–690','Normal-font NASEM Table C-3 value; study met Table C-1 rigor. Basis is stored as as_reported because the table header does not explicitly identify as-fed vs dry-matter. Literature estimate, not lot-specific; not automatically solver-eligible.'),
('CANOLA_MEAL','NASEM2026_C3_C3d_AMEN_SUBSTITUTION_CANOLA_MEAL','AMEn',2821,550,1608,3151,10,'AMEN_SUBSTITUTION','NASEM 2026 Appendix C Table C-3d; PDF pp. 688–690','Normal-font NASEM Table C-3 value; study met Table C-1 rigor. Basis is stored as as_reported because the table header does not explicitly identify as-fed vs dry-matter. Literature estimate, not lot-specific; not automatically solver-eligible.'),
('MEAT_BONE_MEAL','NASEM2026_C3_C3d_AMEN_SUBSTITUTION_MEAT_BONE_MEAL','AMEn',4070,NULL,NULL,NULL,1,'AMEN_SUBSTITUTION','NASEM 2026 Appendix C Table C-3d; PDF pp. 688–690','Normal-font NASEM Table C-3 value; study met Table C-1 rigor. Basis is stored as as_reported because the table header does not explicitly identify as-fed vs dry-matter. Literature estimate, not lot-specific; not automatically solver-eligible. Single-study estimate; low replication. Single-study AMEn value retained as printed; specialist review required.'),
('CORN_DDGS','NASEM2026_C3_C3d_AMEN_SUBSTITUTION_CORN_DDGS','AMEn',2554,351,1869,3634,5,'AMEN_SUBSTITUTION','NASEM 2026 Appendix C Table C-3d; PDF pp. 688–690','Normal-font NASEM Table C-3 value; study met Table C-1 rigor. Basis is stored as as_reported because the table header does not explicitly identify as-fed vs dry-matter. Literature estimate, not lot-specific; not automatically solver-eligible.'),
('SOYBEAN_OIL','NASEM2026_C3_C3d_AMEN_SUBSTITUTION_SOYBEAN_OIL','AMEn',8809,302,8470,9049,1,'AMEN_SUBSTITUTION','NASEM 2026 Appendix C Table C-3d; PDF pp. 688–690','Normal-font NASEM Table C-3 value; study met Table C-1 rigor. Basis is stored as as_reported because the table header does not explicitly identify as-fed vs dry-matter. Literature estimate, not lot-specific; not automatically solver-eligible. Single-study estimate; low replication.'),
('PALM_OIL','NASEM2026_C3_C3d_AMEN_SUBSTITUTION_PALM_OIL','AMEn',6651,1430,5320,8164,2,'AMEN_SUBSTITUTION','NASEM 2026 Appendix C Table C-3d; PDF pp. 688–690','Normal-font NASEM Table C-3 value; study met Table C-1 rigor. Basis is stored as as_reported because the table header does not explicitly identify as-fed vs dry-matter. Literature estimate, not lot-specific; not automatically solver-eligible.'),
('POULTRY_FAT','NASEM2026_C3_C3d_AMEN_SUBSTITUTION_POULTRY_FAT','AMEn',8179,304,7837,8418,1,'AMEN_SUBSTITUTION','NASEM 2026 Appendix C Table C-3d; PDF pp. 688–690','Normal-font NASEM Table C-3 value; study met Table C-1 rigor. Basis is stored as as_reported because the table header does not explicitly identify as-fed vs dry-matter. Literature estimate, not lot-specific; not automatically solver-eligible. Single-study estimate; low replication.')
) as x(ingredient_id,profile_code,nutrient_id,mean_value,sd,min_value,max_value,sample_count,method,source_locator,notes)
join public.ingredient_reference_profiles p on p.ingredient_id=x.ingredient_id and p.profile_code=x.profile_code
on conflict (profile_id,nutrient_id,basis) do update
set mean_value=excluded.mean_value,sd=excluded.sd,min_value=excluded.min_value,max_value=excluded.max_value,sample_count=excluded.sample_count,
method=excluded.method,source_locator=excluded.source_locator,notes=excluded.notes;
