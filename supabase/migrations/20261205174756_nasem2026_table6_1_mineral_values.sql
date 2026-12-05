
insert into public.nutrient_definitions(nutrient_id,canonical_name,unit_dimension,description,is_active) values
('FLUORIDE','Fluoride','concentration','Fluoride concentration in ingredient or mineral source.',true),
('SULFUR','Sulfur','concentration','Total sulfur concentration.',true),
('IRON','Iron','concentration','Iron concentration.',true),
('COPPER','Copper','concentration','Copper concentration.',true),
('MANGANESE','Manganese','concentration','Manganese concentration.',true),
('ZINC','Zinc','concentration','Zinc concentration.',true)
on conflict (nutrient_id) do nothing;

insert into public.source_versions(source_document_id,version_label,sha256,locator,approval_status,hash_scope)
select d.source_document_id,'NASEM 2026 Table 6-1 corrected mineral-source extract (Zn header reconstructed)',
       encode(digest(convert_to('entry,feed_name_as_printed,aafco_no,ca_pct,p_pct,na_pct,k_pct,mg_pct,cl_pct,f_pct,s_pct,fe_mg_kg,cu_mg_kg,mn_mg_kg,zn_mg_kg,source_discrepancy_use_restriction
1,"Bone meal, steamed",6-00-400,29.8,12.5,0.04,0.2,0.3,—,—,2.4,—,16,30,100,
2,"Calcium carbonate, CaCO3",6-01-069,38,0,0.02,0.06,0.05,—,0,—,300,24,300,2,
3,Calcium phosphate dibasic from defluorinated phosphoric acid,6-01-080,22,18.7,0.06,0.1,0.6,0.013,0.18,1.11,10000,10,300,100,
4,"Calcium phosphate, mono-dibasic",6-26-137,16,21,0.06,0.07,0.6,—,0.15,1.2,9000,15,300,200,
5,"Calcium sulfate, dihydrate (CaSO4·2H2O)",6-01-090,22.6,—,—,—,—,—,—,18.1,—,—,—,,
6,"Limestone, ground",6-02-632,38,—,0.05,0.1,2.1,0.03,<0.0025,—,2000,—,—,,
7,"Magnesium oxide, MgO",6-02-756,3,0.03,0.015,0.02,55,0.02,0.02,0.04,6000,10,—,10,
8,"Meat with bone, meal rendered",5-00-388,10.3,5.1,0.7,1.3,1.1,0.7,—,0.5,490,2,14,93,
9,"Oyster shells, ground",6-03-481,38,0.1,0.2,0.1,0.3,0.01,—,—,500,—,400,,
10,"Phosphate, defluorinated",6-01-780,32,18,4.9,0.1,0.4,—,0.18,—,8000,20,250,60,
11,"Phosphate, rock curacao, ground",6-05-586,34,14,0.2,—,0.8,—,0.53,—,3500,—,—,,
12,"Phosphate, rock, soft",6-03-947,17,9,0.1,0.3,0.35,0.007,1.25,0.31,15000,64,39,90,
13,"Potassium chloride, KCl",6-03-755,0.05,—,1,50.5,0.34,47.3,—,0.45,600,7,7,90,
14,Potassium and magnesium sulfate,6-06-177,0.06,—,0.76,18.5,11.6,1.25,0.001,22.3,100,2,20,9,
15,"Potassium sulfate, K2SO4",6-08-098,0.15,—,0.09,41,0.6,1.5,—,17.9,700,—,10,,
16,"Sodium carbonate, Na2CO3",6-12-316,—,—,43.39,—,—,—,—,—,—,—,—,,
17,"Sodium bicarbonate, NaHCO3",6-04-272,—,—,27,—,—,—,—,—,—,—,—,,
18,"Sodium chloride, NaCl (common salt)",6-04-152,0.3,—,39,—,0.005,60,—,0.2,50,—,—,,
19,"Sodium phosphate, dibasic, from furnaced phosphoric acid (formula as printed: Na2HPO4)",6-04-286,—,20.8,31,—,—,—,—,—,—,—,—,,
20,"Sodium phosphate, decahydrate (name as printed; chemical formula as printed: Na2SO4·10H2O)",6-04-288,—,21.8,16.2,—,—,—,—,—,—,—,—,,SOURCE CONFLICT: printed name says phosphate but formula Na2SO4·10H2O denotes sodium sulfate decahydrate. Preserve both printed elements; do not normalize or use chemical identity until erratum/publisher confirmation.
21,"Sodium phosphate, decahydrate (chemical formula in scan requires visual verification)",6-04-291,—,—,13.8,—,—,—,—,9.7,—,—,—,,Chemical formula in scan requires visual verification; keep entry blocked pending original-page confirmation.
22,"Phosphoric acid, H3PO4",6-03-707,0.08,23.7,0.05,0.02,0.45,—,0.19,1.1,12000,10,400,100,','UTF8'),'sha256'),'hex'),
       'NASEM 2026 Table 6-1, PDF p.179; corrected extract from ArchitectureReady workbook. Final numeric column interpreted as Zn mg/kg; original page visual confirmation remains pending; entries 20-21 excluded from ingredient mapping.',
       'draft','normalized_extract'
from public.source_documents d where d.source_id='NASEM_2026_POULTRY'
on conflict (source_document_id,version_label,sha256) do nothing;

insert into public.ingredient_reference_profiles
(ingredient_id,profile_code,display_name,product_form,processing,species_scope,production_scope,region_scope,basis,source_version_id,evidence_type,profile_status,observation_count,antinutritional_factors,notes)
select x.ingredient_id,x.profile_code,x.display_name,x.product_form,x.processing,'poultry','poultry_unspecified','global literature table','as_fed',sv.source_version_id,
'feed_table_database_average','partial',null,'{}'::jsonb,
'NASEM Table 6-1 reports common mineral-source concentrations on an as-fed basis. Reference table values, not batch-specific assays; supplier COA takes precedence. The final numeric column was reconstructed as Zn mg/kg after detecting a missing Zn header in the audit workbook; original-page visual confirmation is pending. Source version is draft and license status unknown; not automatically solver-eligible.'
from (values
('DICALCIUM_PHOSPHATE','NASEM2026_TABLE6_1_AS_FED','NASEM 2026 Table 6-1: Calcium phosphate dibasic from defluorinated phosphoric acid','Calcium phosphate dibasic from defluorinated phosphoric acid','Common mineral source; as-fed'),
('MONOCALCIUM_PHOSPHATE','NASEM2026_TABLE6_1_AS_FED','NASEM 2026 Table 6-1: Calcium phosphate, mono-dibasic','Calcium phosphate, mono-dibasic','Common mineral source; as-fed'),
('LIMESTONE','NASEM2026_TABLE6_1_AS_FED','NASEM 2026 Table 6-1: Limestone, ground','Limestone, ground','Common mineral source; as-fed'),
('MEAT_BONE_MEAL','NASEM2026_TABLE6_1_AS_FED','NASEM 2026 Table 6-1: Meat with bone, meal rendered','Meat with bone, meal rendered','Common mineral source; as-fed'),
('SODIUM_BICARBONATE','NASEM2026_TABLE6_1_AS_FED','NASEM 2026 Table 6-1: Sodium bicarbonate, NaHCO3','Sodium bicarbonate, NaHCO3','Common mineral source; as-fed'),
('SALT','NASEM2026_TABLE6_1_AS_FED','NASEM 2026 Table 6-1: Sodium chloride, NaCl (common salt)','Sodium chloride, NaCl (common salt)','Common mineral source; as-fed')
) as x(ingredient_id,profile_code,display_name,product_form,processing)
cross join lateral (select sv.source_version_id from public.source_versions sv join public.source_documents d using(source_document_id)
where d.source_id='NASEM_2026_POULTRY' and sv.version_label='NASEM 2026 Table 6-1 corrected mineral-source extract (Zn header reconstructed)' limit 1) sv
on conflict (ingredient_id,profile_code) do update
set display_name=excluded.display_name,product_form=excluded.product_form,processing=excluded.processing,
source_version_id=excluded.source_version_id,evidence_type=excluded.evidence_type,profile_status='partial',notes=excluded.notes;

insert into public.ingredient_reference_values
(profile_id,nutrient_id,mean_value,unit,basis,sample_count,method,source_locator,notes)
select p.profile_id,x.nutrient_id,x.mean_value,x.unit,'as_fed',null,
'NASEM 2026 Table 6-1; as-fed concentration of common mineral source',
'NASEM 2026 Table 6-1, PDF p.179; entry '||x.entry||'; '||x.product,
'Reference table value; not lot-specific; supplier COA takes precedence. Zn header reconstructed from numeric column sequence; original-page visual confirmation pending. Source version draft/license unknown; not automatically solver-eligible.'
from (values
('DICALCIUM_PHOSPHATE','NASEM2026_TABLE6_1_AS_FED','CALCIUM_TOTAL',22,'%',3,'Calcium phosphate dibasic from defluorinated phosphoric acid'),
('DICALCIUM_PHOSPHATE','NASEM2026_TABLE6_1_AS_FED','PHOSPHORUS_TOTAL',18.7,'%',3,'Calcium phosphate dibasic from defluorinated phosphoric acid'),
('DICALCIUM_PHOSPHATE','NASEM2026_TABLE6_1_AS_FED','SODIUM',0.06,'%',3,'Calcium phosphate dibasic from defluorinated phosphoric acid'),
('DICALCIUM_PHOSPHATE','NASEM2026_TABLE6_1_AS_FED','POTASSIUM',0.1,'%',3,'Calcium phosphate dibasic from defluorinated phosphoric acid'),
('DICALCIUM_PHOSPHATE','NASEM2026_TABLE6_1_AS_FED','MAGNESIUM',0.6,'%',3,'Calcium phosphate dibasic from defluorinated phosphoric acid'),
('DICALCIUM_PHOSPHATE','NASEM2026_TABLE6_1_AS_FED','CHLORIDE',0.013,'%',3,'Calcium phosphate dibasic from defluorinated phosphoric acid'),
('DICALCIUM_PHOSPHATE','NASEM2026_TABLE6_1_AS_FED','FLUORIDE',0.18,'%',3,'Calcium phosphate dibasic from defluorinated phosphoric acid'),
('DICALCIUM_PHOSPHATE','NASEM2026_TABLE6_1_AS_FED','SULFUR',1.11,'%',3,'Calcium phosphate dibasic from defluorinated phosphoric acid'),
('DICALCIUM_PHOSPHATE','NASEM2026_TABLE6_1_AS_FED','IRON',10000,'mg/kg',3,'Calcium phosphate dibasic from defluorinated phosphoric acid'),
('DICALCIUM_PHOSPHATE','NASEM2026_TABLE6_1_AS_FED','COPPER',10,'mg/kg',3,'Calcium phosphate dibasic from defluorinated phosphoric acid'),
('DICALCIUM_PHOSPHATE','NASEM2026_TABLE6_1_AS_FED','MANGANESE',300,'mg/kg',3,'Calcium phosphate dibasic from defluorinated phosphoric acid'),
('DICALCIUM_PHOSPHATE','NASEM2026_TABLE6_1_AS_FED','ZINC',100,'mg/kg',3,'Calcium phosphate dibasic from defluorinated phosphoric acid'),
('MONOCALCIUM_PHOSPHATE','NASEM2026_TABLE6_1_AS_FED','CALCIUM_TOTAL',16,'%',4,'Calcium phosphate, mono-dibasic'),
('MONOCALCIUM_PHOSPHATE','NASEM2026_TABLE6_1_AS_FED','PHOSPHORUS_TOTAL',21,'%',4,'Calcium phosphate, mono-dibasic'),
('MONOCALCIUM_PHOSPHATE','NASEM2026_TABLE6_1_AS_FED','SODIUM',0.06,'%',4,'Calcium phosphate, mono-dibasic'),
('MONOCALCIUM_PHOSPHATE','NASEM2026_TABLE6_1_AS_FED','POTASSIUM',0.07,'%',4,'Calcium phosphate, mono-dibasic'),
('MONOCALCIUM_PHOSPHATE','NASEM2026_TABLE6_1_AS_FED','MAGNESIUM',0.6,'%',4,'Calcium phosphate, mono-dibasic'),
('MONOCALCIUM_PHOSPHATE','NASEM2026_TABLE6_1_AS_FED','FLUORIDE',0.15,'%',4,'Calcium phosphate, mono-dibasic'),
('MONOCALCIUM_PHOSPHATE','NASEM2026_TABLE6_1_AS_FED','SULFUR',1.2,'%',4,'Calcium phosphate, mono-dibasic'),
('MONOCALCIUM_PHOSPHATE','NASEM2026_TABLE6_1_AS_FED','IRON',9000,'mg/kg',4,'Calcium phosphate, mono-dibasic'),
('MONOCALCIUM_PHOSPHATE','NASEM2026_TABLE6_1_AS_FED','COPPER',15,'mg/kg',4,'Calcium phosphate, mono-dibasic'),
('MONOCALCIUM_PHOSPHATE','NASEM2026_TABLE6_1_AS_FED','MANGANESE',300,'mg/kg',4,'Calcium phosphate, mono-dibasic'),
('MONOCALCIUM_PHOSPHATE','NASEM2026_TABLE6_1_AS_FED','ZINC',200,'mg/kg',4,'Calcium phosphate, mono-dibasic'),
('LIMESTONE','NASEM2026_TABLE6_1_AS_FED','CALCIUM_TOTAL',38,'%',6,'Limestone, ground'),
('LIMESTONE','NASEM2026_TABLE6_1_AS_FED','SODIUM',0.05,'%',6,'Limestone, ground'),
('LIMESTONE','NASEM2026_TABLE6_1_AS_FED','POTASSIUM',0.1,'%',6,'Limestone, ground'),
('LIMESTONE','NASEM2026_TABLE6_1_AS_FED','MAGNESIUM',2.1,'%',6,'Limestone, ground'),
('LIMESTONE','NASEM2026_TABLE6_1_AS_FED','CHLORIDE',0.03,'%',6,'Limestone, ground'),
('LIMESTONE','NASEM2026_TABLE6_1_AS_FED','IRON',2000,'mg/kg',6,'Limestone, ground'),
('MEAT_BONE_MEAL','NASEM2026_TABLE6_1_AS_FED','CALCIUM_TOTAL',10.3,'%',8,'Meat with bone, meal rendered'),
('MEAT_BONE_MEAL','NASEM2026_TABLE6_1_AS_FED','PHOSPHORUS_TOTAL',5.1,'%',8,'Meat with bone, meal rendered'),
('MEAT_BONE_MEAL','NASEM2026_TABLE6_1_AS_FED','SODIUM',0.7,'%',8,'Meat with bone, meal rendered'),
('MEAT_BONE_MEAL','NASEM2026_TABLE6_1_AS_FED','POTASSIUM',1.3,'%',8,'Meat with bone, meal rendered'),
('MEAT_BONE_MEAL','NASEM2026_TABLE6_1_AS_FED','MAGNESIUM',1.1,'%',8,'Meat with bone, meal rendered'),
('MEAT_BONE_MEAL','NASEM2026_TABLE6_1_AS_FED','CHLORIDE',0.7,'%',8,'Meat with bone, meal rendered'),
('MEAT_BONE_MEAL','NASEM2026_TABLE6_1_AS_FED','SULFUR',0.5,'%',8,'Meat with bone, meal rendered'),
('MEAT_BONE_MEAL','NASEM2026_TABLE6_1_AS_FED','IRON',490,'mg/kg',8,'Meat with bone, meal rendered'),
('MEAT_BONE_MEAL','NASEM2026_TABLE6_1_AS_FED','COPPER',2,'mg/kg',8,'Meat with bone, meal rendered'),
('MEAT_BONE_MEAL','NASEM2026_TABLE6_1_AS_FED','MANGANESE',14,'mg/kg',8,'Meat with bone, meal rendered'),
('MEAT_BONE_MEAL','NASEM2026_TABLE6_1_AS_FED','ZINC',93,'mg/kg',8,'Meat with bone, meal rendered'),
('SODIUM_BICARBONATE','NASEM2026_TABLE6_1_AS_FED','SODIUM',27,'%',17,'Sodium bicarbonate, NaHCO3'),
('SALT','NASEM2026_TABLE6_1_AS_FED','CALCIUM_TOTAL',0.3,'%',18,'Sodium chloride, NaCl (common salt)'),
('SALT','NASEM2026_TABLE6_1_AS_FED','SODIUM',39,'%',18,'Sodium chloride, NaCl (common salt)'),
('SALT','NASEM2026_TABLE6_1_AS_FED','MAGNESIUM',0.005,'%',18,'Sodium chloride, NaCl (common salt)'),
('SALT','NASEM2026_TABLE6_1_AS_FED','CHLORIDE',60,'%',18,'Sodium chloride, NaCl (common salt)'),
('SALT','NASEM2026_TABLE6_1_AS_FED','SULFUR',0.2,'%',18,'Sodium chloride, NaCl (common salt)'),
('SALT','NASEM2026_TABLE6_1_AS_FED','IRON',50,'mg/kg',18,'Sodium chloride, NaCl (common salt)')
) as x(ingredient_id,profile_code,nutrient_id,mean_value,unit,entry,product)
join public.ingredient_reference_profiles p on p.ingredient_id=x.ingredient_id and p.profile_code=x.profile_code
on conflict (profile_id,nutrient_id,basis) do update
set mean_value=excluded.mean_value,unit=excluded.unit,sample_count=excluded.sample_count,method=excluded.method,
source_locator=excluded.source_locator,notes=excluded.notes;
