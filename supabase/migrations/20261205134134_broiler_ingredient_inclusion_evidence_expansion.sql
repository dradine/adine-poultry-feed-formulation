
insert into public.source_documents(source_id,title,publisher,publication_year,canonical_url,license_status) values
('JANG_2022_DDGS_META','A systematic review and meta-analysis of the growth performance effects of feeding diets containing corn distillers dried grains with solubles and feed enzymes to broiler chickens','Animal Feed Science and Technology',2022,'https://doi.org/10.1016/j.anifeedsci.2022.115464','unknown'),
('KIM_2021_DON_DDGS','Effect of feeding corn distillers dried grains with solubles naturally contaminated with deoxynivalenol on growth performance, meat quality, intestinal permeability, and utilization of energy and nutrients in broiler chickens','Poultry Science',2021,'https://doi.org/10.1016/j.psj.2021.101215','unknown'),
('LEE_2024_COPRA_MANNANASE','Effect of increasing beta-mannanase supplementation in diets containing copra meal on growth performance, meat quality, liver health, intestinal morphology, and nutrient utilization in broiler chickens','Animal Bioscience',2024,'https://doi.org/10.5713/ab.24.0301','unknown'),
('KHANONGNUCH_2006_COPRA','Nutritive Quality of beta-Mannanase Treated Copra Meal in Broiler Diets and Effectiveness on Some Fecal Bacteria','International Journal of Poultry Science',2006,'https://doi.org/10.3923/ijps.2006.1087.1091','unknown'),
('KIRKPINAR_2004_PBM','Effects of inclusion of poultry by-product meal and enzyme-prebiotic supplementation in grower diets on performance and feed digestibility of broilers','British Poultry Science',2004,'https://doi.org/10.1080/00071660410001715885','unknown'),
('SOYHULLS_2024','Effect of soy hulls as alternative ingredient on growth performance, carcase quality, nutrients digestibility and intestinal histological features in broilers','Italian Journal of Animal Science',2024,'https://doi.org/10.1080/1828051X.2024.2397495','unknown'),
('ABDOLLAHI_2016_PKM','Influence of Palm Kernel Meal Inclusion and Exogenous Enzyme Supplementation on Growth Performance, Energy Utilization, and Nutrient Digestibility in Young Broilers','Asian-Australasian Journal of Animal Sciences',2016,'https://doi.org/10.5713/ajas.15.0224','unknown'),
('MARTINEZ_2020_PKM','Effect of Palm Kernel Meal Inclusion on Growth Performance, Immune and Visceral Organ Weights and Cecal Lactic Acid Bacteria in Neonatal Broilers','International Journal of Poultry Science',2020,'https://doi.org/10.3923/ijps.2020.257.264','unknown'),
('COTTONSEED_DCSM_2016','Utilization of decorticated cottonseed meal with or without protease in diets of broiler chicken','Indian Journal of Animal Sciences',2016,'https://doi.org/10.56093/ijans.v86i4.57787','unknown'),
('OKON_2026_BSFL_META','Black soldier fly larvae meal effects on broiler performance, carcass, and meat traits: A meta-analysis of rearing substrates','Poultry Science',2026,'https://doi.org/10.1016/j.psj.2026.107379','unknown'),
('SWE_2022_ANIMAL_BYPRODUCTS','Effect of animal by-products on the growth performance of broiler chickens','Journal of Livestock Science',2022,'https://doi.org/10.33259/JLivestSci.2022.58-66','unknown')
on conflict(source_id) do update set title=excluded.title,publisher=excluded.publisher,publication_year=excluded.publication_year,canonical_url=excluded.canonical_url;
insert into public.source_versions(source_document_id,version_label,sha256,locator,approval_status,hash_scope)
select d.source_document_id,'2026-12-05 metadata snapshot',
encode(digest(convert_to(d.source_id||'|'||d.canonical_url||'|'||d.title||'|retrieved-2026-12-05','UTF8'),'sha256'),'hex'),
d.canonical_url,'draft','source_metadata'
from public.source_documents d where d.source_id in ('JANG_2022_DDGS_META','KIM_2021_DON_DDGS','LEE_2024_COPRA_MANNANASE','KHANONGNUCH_2006_COPRA','KIRKPINAR_2004_PBM','SOYHULLS_2024','ABDOLLAHI_2016_PKM','MARTINEZ_2020_PKM','COTTONSEED_DCSM_2016','OKON_2026_BSFL_META','SWE_2022_ANIMAL_BYPRODUCTS')
and not exists(select 1 from public.source_versions sv where sv.source_document_id=d.source_document_id and sv.version_label='2026-12-05 metadata snapshot');

insert into public.ingredient_inclusion_guidance
(ingredient_id,product_form,processing,phase_code,strain_profile_ids,sex_basis,age_day_min,age_day_max,tested_inclusion_fraction,interpretation,evidence_grade,source_version_id,source_locator,evidence_summary,limitations)
select 'CORN_DDGS','maize DDGS','corn DDGS; balanced isoenergetic/AA diet','ALL','{}'::text[],'{as_hatched,male,female,mixed}'::text[],1,42,0.20,'performance_tradeoff','high',sv.source_version_id,d.canonical_url,
 'Systematic review/meta-analysis of published broiler studies: recommended 10–20% cDDGS across the entire feeding period; increasing inclusion was associated with reduced growth performance, with greater penalty in starter than finisher.',
 '20% is a context-specific upper range from pooled studies, not a universal maximum. DDGS energy and amino-acid digestibility vary substantially among sources; use lot AMEn and digestible AA values.'
from public.source_documents d join public.source_versions sv using(source_document_id) where d.source_id='JANG_2022_DDGS_META'
union all
select 'CORN_DDGS','maize DDGS naturally contaminated with DON','DON-contaminated DDGS','STARTER_7_28','{ROSS_308}'::text[],'{as_hatched}'::text[],7,28,0.05,'performance_decline','high',sv.source_version_id,d.canonical_url,
 'Ross 308 trial tested 0, 5, 10, 15 and 20% DON-contaminated DDGS for 21 d. Increasing inclusion reduced BW gain and feed efficiency; authors suggested possibly less than 5% when DDGS was contaminated with DON.',
 'This is a contamination-specific warning, not a general DDGS limit. Test DON and other mycotoxins; do not apply the 5% level to clean DDGS.'
from public.source_documents d join public.source_versions sv using(source_document_id) where d.source_id='KIM_2021_DON_DDGS'
union all
select 'COPRA_MEAL','conventional copra meal','commercial copra meal; no enzyme hydrolysis','GROWER_FINISHER_3_35','{ROSS_308}'::text[],'{as_hatched}'::text[],3,35,0.10,'performance_decline','high',sv.source_version_id,d.canonical_url,
 '1,600 Ross 308 broilers; 10% commercial copra meal tested with 0, 400, 800 and 1,600 U beta-mannanase/kg for 32 d. The 10% copra meal diets impaired FCR versus control; increasing beta-mannanase did not improve performance or nutrient utilization.',
 'Do not assume beta-mannanase alone removes the performance penalty. Product mannan, residual oil, fibre, AMEn and digestible AA are material.'
from public.source_documents d join public.source_versions sv using(source_document_id) where d.source_id='LEE_2024_COPRA_MANNANASE'
union all
select 'COPRA_MEAL','enzyme-hydrolyzed copra meal (ETCM)','bacterial beta-mannanase hydrolyzed copra meal','ALL','{}'::text[],'{as_hatched,male,female,mixed}'::text[],0,null,0.20,'no_major_growth_effect','limited',sv.source_version_id,d.canonical_url,
 'Enzymatically treated copra meal tested at 15% and 20%; BWG did not differ significantly among treatments, and 20% ETCM showed better FCR than non-enzymatically treated copra meal.',
 'This is a distinct enzyme-hydrolyzed product, not conventional copra meal. Do not transfer the 20% value to untreated meal.'
from public.source_documents d join public.source_versions sv using(source_document_id) where d.source_id='KHANONGNUCH_2006_COPRA'
union all
select 'POULTRY_BYPRODUCT_MEAL','poultry by-product meal','rendered poultry by-product meal','GROWER_21_42','{}'::text[],'{male}'::text[],21,42,0.04,'no_major_growth_effect','moderate',sv.source_version_id,d.canonical_url,
 'Grower diets tested 0, 2.5 and 4% poultry by-product meal from 3 to 6 weeks; body weight, feed intake and FCR were not affected. Crude protein digestibility decreased in the PBM diet.',
 'One older trial and a specific rendered product; digestible AA, ash, processing severity and batch composition must be measured. Not a general 10% ceiling.'
from public.source_documents d join public.source_versions sv using(source_document_id) where d.source_id='KIRKPINAR_2004_PBM'
union all
select 'SOYBEAN_HULLS','soybean hulls','unprocessed soybean hulls','ALL','{}'::text[],'{male}'::text[],1,35,0.04,'no_major_growth_effect','moderate',sv.source_version_id,d.canonical_url,
 '680 Hubbard male broilers; diets tested 0, 2, 4, 6 and 8% for 35 d. Diets containing 2 and 4% showed better nutrient utilization and intestinal health than higher levels.',
 'The study supports a low inclusion range; carcass yield and nutrient digestibility declined as soybean hull inclusion increased.'
from public.source_documents d join public.source_versions sv using(source_document_id) where d.source_id='SOYHULLS_2024'
union all
select 'SOYBEAN_HULLS','soybean hulls','unprocessed soybean hulls','ALL','{}'::text[],'{male}'::text[],1,35,0.08,'performance_tradeoff','moderate',sv.source_version_id,d.canonical_url,
 '8% was a tested treatment in the 0–8% Hubbard broiler trial; higher hull levels were associated with lower nutrient digestibility and carcass yield than 2–4%.',
 '8% is a tested experimental level, not a recommended inclusion. Fibre, particle size, energy compensation and enzyme strategy matter.'
from public.source_documents d join public.source_versions sv using(source_document_id) where d.source_id='SOYHULLS_2024'
union all
select 'PALM_KERNEL_MEAL','palm kernel meal','PKM in digestible-AA-balanced corn-based diet with enzyme cocktail','STARTER_1_21','{ROSS_308}'::text[],'{male}'::text[],1,21,0.16,'no_major_growth_effect','moderate',sv.source_version_id,d.canonical_url,
 '384 male Ross 308 broilers; 0, 8, 16 and 24% PKM tested. 8 and 16% did not impair growth when diets were balanced for digestible AA and enzyme was included; 24% markedly reduced weight gain and feed intake.',
 'The 16% level depends on digestible AA formulation and enzyme cocktail; 24% is a clear adverse tested level. Pellet durability decreased with increasing PKM.'
from public.source_documents d join public.source_versions sv using(source_document_id) where d.source_id='ABDOLLAHI_2016_PKM'
union all
select 'PALM_KERNEL_MEAL','palm kernel meal','PKM in isoenergetic/isonitrogenous neonatal diet','PRESTARTER_1_10','{ROSS_308}'::text[],'{as_hatched}'::text[],1,10,0.10,'no_major_growth_effect','limited',sv.source_version_id,d.canonical_url,
 '1,152 Ross 308 chicks; 5, 10 and 15% PKM tested during the first 10 d. 5 and 10% increased final body weight versus control, and 10% improved FCR.',
 'Only a 10-day neonatal trial; not transferable to grower/finisher or to other PKM fibre/energy profiles.'
from public.source_documents d join public.source_versions sv using(source_document_id) where d.source_id='MARTINEZ_2020_PKM'
union all
select 'COTTONSEED_MEAL','decorticated cottonseed meal, non-detectable free gossypol','decorticated; non-detectable free gossypol','ALL','{}'::text[],'{as_hatched,male,female,mixed}'::text[],0,42,0.20,'no_major_growth_effect','moderate',sv.source_version_id,d.canonical_url,
 '320 broilers, 0–6 weeks; decorticated cottonseed meal at 0, 5, 10, 15 and 20%, with or without 0.035% protease. No adverse performance effect reported up to 20%.',
 'This is a specific decorticated, non-detectable free-gossypol product. Do not generalize to conventional cottonseed meal; assay free gossypol and reactive lysine.'
from public.source_documents d join public.source_versions sv using(source_document_id) where d.source_id='COTTONSEED_DCSM_2016'
union all
select 'BLACK_SOLDIER_FLY_MEAL','black soldier fly larvae meal','dried larvae meal; substrate and processing characterized','ALL','{}'::text[],'{as_hatched,male,female,mixed}'::text[],0,37,0.28,'context_only','moderate',sv.source_version_id,d.canonical_url,
 '2026 meta-analysis of 15 broiler studies (2015–2025) found no significant pooled effect on ADG, ADFI or FCR; meta-regression found higher inclusion associated with lower ADFI. The authors discussed a 28% inclusion level within a 37-day feeding duration.',
 '28% is a meta-analysis-derived context, not a universal safe cap. Substrate, chitin, fat, ash, processing, age, strain and study heterogeneity are important.'
from public.source_documents d join public.source_versions sv using(source_document_id) where d.source_id='OKON_2026_BSFL_META'
union all
select 'FISH_MEAL','fish meal','5% fish meal in balanced broiler diet','GROWER_FINISHER_15_42','{ROSS_308}'::text[],'{male}'::text[],15,42,0.05,'context_only','limited',sv.source_version_id,d.canonical_url,
 'Male Ross 308 broilers aged 15–42 d; 5% fish meal served as control against 5% feather meal, meat-and-bone meal and blood meal. Fish meal produced the best overall growth response among tested animal protein treatments.',
 'This was a protein-source comparison, not a graded fish-meal dose-response; 5% is a tested comparator, not a maximum.'
from public.source_documents d join public.source_versions sv using(source_document_id) where d.source_id='SWE_2022_ANIMAL_BYPRODUCTS'
union all
select 'BLOOD_MEAL','blood meal','rendered blood meal','GROWER_FINISHER_15_42','{ROSS_308}'::text[],'{male}'::text[],15,42,0.05,'performance_tradeoff','limited',sv.source_version_id,d.canonical_url,
 'In a 5% animal by-product comparison in male Ross 308 broilers, blood meal had the poorest cumulative FCR relative to fish meal, feather meal and meat-and-bone meal.',
 'One small comparison; blood meal processing, amino acid balance, palatability and digestibility vary widely. Do not infer a universal adverse effect.'
from public.source_documents d join public.source_versions sv using(source_document_id) where d.source_id='SWE_2022_ANIMAL_BYPRODUCTS'
on conflict do nothing;
