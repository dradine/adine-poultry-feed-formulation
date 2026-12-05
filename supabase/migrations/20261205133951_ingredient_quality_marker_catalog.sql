
create table if not exists public.ingredient_quality_markers(
 marker_id uuid primary key default gen_random_uuid(),
 ingredient_id text not null references public.ingredient_catalog(ingredient_id) on delete restrict,
 product_form text not null,
 marker_code text not null,
 marker_name text not null,
 marker_category text not null check(marker_category in ('proximate','amino_acid','antinutritional','mycotoxin','oxidation','microbiology','mineral','processing','other')),
 unit text,
 test_priority text not null check(test_priority in ('critical','high','medium')),
 recommended_method text not null,
 purpose text not null,
 acceptance_min numeric,
 acceptance_max numeric,
 threshold_status text not null default 'not_set' check(threshold_status in ('not_set','source_specific','local_regulatory','product_specification')),
 source_version_id uuid references public.source_versions(source_version_id) on delete restrict,
 source_locator text,
 notes text not null default '',
 created_at timestamptz not null default now(),
 check(acceptance_min is null or acceptance_min>=0),
 check(acceptance_max is null or acceptance_max>=0),
 check(acceptance_min is null or acceptance_max is null or acceptance_min<=acceptance_max),
 unique(ingredient_id,product_form,marker_code)
);
alter table public.ingredient_quality_markers enable row level security;
revoke all on table public.ingredient_quality_markers from anon,authenticated;
grant select on table public.ingredient_quality_markers to service_role;
drop policy if exists ingredient_quality_markers_service_read on public.ingredient_quality_markers;
create policy ingredient_quality_markers_service_read on public.ingredient_quality_markers for select to service_role using(true);
create index if not exists ingredient_quality_markers_lookup_idx on public.ingredient_quality_markers(ingredient_id,test_priority,marker_category);

insert into public.source_documents(source_id,title,publisher,publication_year,canonical_url,license_status) values
('AOAC_OMA_CURRENT','Official Methods of Analysis of AOAC INTERNATIONAL','AOAC INTERNATIONAL',2023,'https://www.aoac.org/official-methods-of-analysis/','unknown'),
('AOCS_OFFICIAL_METHODS','Official Methods and Recommended Practices of the AOCS','AOCS',2024,'https://www.aocs.org/attain-lab-services/methods','unknown'),
('ISO_6579_1','Microbiology of the food chain — Horizontal method for detection of Salmonella spp.','International Organization for Standardization',2017,'https://www.iso.org/standard/56712.html','unknown')
on conflict(source_id) do update set title=excluded.title,publisher=excluded.publisher,publication_year=excluded.publication_year,canonical_url=excluded.canonical_url;
insert into public.source_versions(source_document_id,version_label,sha256,locator,approval_status,hash_scope)
select d.source_document_id,'2026-12-05 method catalogue metadata',
 encode(digest(convert_to(d.source_id||'|'||d.canonical_url||'|'||d.title,'UTF8'),'sha256'),'hex'),
 d.canonical_url,'draft','source_metadata'
from public.source_documents d where d.source_id in ('AOAC_OMA_CURRENT','AOCS_OFFICIAL_METHODS','ISO_6579_1')
and not exists(select 1 from public.source_versions sv where sv.source_document_id=d.source_document_id and sv.version_label='2026-12-05 method catalogue metadata');

insert into public.ingredient_quality_markers
(ingredient_id,product_form,marker_code,marker_name,marker_category,unit,test_priority,recommended_method,purpose,source_version_id,source_locator,notes)
select x.ingredient_id,x.product_form,x.marker_code,x.marker_name,x.category,x.unit,x.priority,x.method,x.purpose,
 (select sv.source_version_id from public.source_versions sv join public.source_documents d using(source_document_id) where d.source_id=x.source_id and sv.version_label='2026-12-05 method catalogue metadata' limit 1),
 x.locator,x.notes
from (values
('SOYBEAN_MEAL_48','solvent-extracted soybean meal','UREASE_ACTIVITY','Urease activity','processing','pH rise','high','AOAC/AACC validated urease activity method','Screen underprocessing or excessive heat treatment.','AOAC_OMA_CURRENT','https://www.aoac.org/official-methods-of-analysis/','Interpret together with KOH protein solubility and trypsin inhibitor activity; urease alone is not a complete heat-quality assessment.'),
('SOYBEAN_MEAL_48','solvent-extracted soybean meal','KOH_SOLUBILITY','Protein solubility in KOH','processing','%','high','Validated KOH protein solubility method','Screen overheating and loss of reactive lysine.','AOAC_OMA_CURRENT','https://www.aoac.org/official-methods-of-analysis/','Use validated lab method and soybean meal process-specific reference range.'),
('SOYBEAN_MEAL_48','solvent-extracted soybean meal','TRYPSIN_INHIBITOR','Trypsin inhibitor activity','antinutritional','TIU/mg','critical','Validated trypsin inhibitor activity assay','Assess residual antinutritional activity after heat treatment.','AOAC_OMA_CURRENT','https://www.aoac.org/official-methods-of-analysis/','No universal numerical acceptance limit inserted; method and product category must be specified.'),
('SOYBEAN_MEAL_48','solvent-extracted soybean meal','REACTIVE_LYSINE','Reactive lysine','amino_acid','g/kg','high','Reactive lysine assay; validated chromatographic method','Detect heat damage not reflected by crude protein alone.','AOAC_OMA_CURRENT','https://www.aoac.org/official-methods-of-analysis/','Total lysine can overestimate nutritionally available lysine in overheated meal.'),
('CANOLA_MEAL','canola/00 meal','GLUCOSINOLATES','Total glucosinolates','antinutritional','µmol/g','critical','HPLC/validated glucosinolate method','Verify low-glucosinolate cultivar and processing category.','AOAC_OMA_CURRENT','https://www.aoac.org/official-methods-of-analysis/','Do not classify as 00 canola without product-specific evidence.'),
('RAPESEED_MEAL','rapeseed meal, unspecified cultivar','GLUCOSINOLATES','Total glucosinolates','antinutritional','µmol/g','critical','HPLC/validated glucosinolate method','Quantify goitrogenic glucosinolate exposure.','AOAC_OMA_CURRENT','https://www.aoac.org/official-methods-of-analysis/','Generic rapeseed meal must not inherit canola/00 limits.'),
('RAPESEED_MEAL','rapeseed meal, unspecified cultivar','ERUCIC_ACID','Erucic acid in residual oil','antinutritional','% fatty acids','high','GC-FID fatty acid profile','Identify cultivar/oil-quality risk and product identity.','AOCS_OFFICIAL_METHODS','https://www.aocs.org/attain-lab-services/methods','Relevant when residual oil is material; use product-specific specification.'),
('SUNFLOWER_MEAL','sunflower meal','HULL_FRACTION','Hull fraction / fibre grade','processing','%','high','Physical separation plus NDF/ADF crude fibre analysis','Distinguish dehulled, partially dehulled and non-dehulled meal.','AOAC_OMA_CURRENT','https://www.aoac.org/official-methods-of-analysis/','Do not use dehulled profile for non-dehulled meal.'),
('SUNFLOWER_MEAL','sunflower meal','NDF_ADF','NDF and ADF','proximate','%','high','Validated detergent fibre method (AOAC 2002.04 or current equivalent)','Quantify fibre-related energy and inclusion trade-offs.','AOAC_OMA_CURRENT','https://www.aoac.org/official-methods-of-analysis/','Use same analytical method across lots and reference values.'),
('COTTONSEED_MEAL','cottonseed meal','FREE_GOSSYPOL','Free gossypol','antinutritional','mg/kg','critical','Validated HPLC/UV gossypol assay','Assess gossypol exposure and suitability for broilers.','AOAC_OMA_CURRENT','https://www.aoac.org/official-methods-of-analysis/','No universal limit inserted; consider age, duration, dietary iron and regulatory/product specifications.'),
('COTTONSEED_MEAL','cottonseed meal','TOTAL_GOSSYPOL','Total gossypol','antinutritional','mg/kg','high','Validated HPLC/UV gossypol assay','Differentiate free and bound gossypol pools.','AOAC_OMA_CURRENT','https://www.aoac.org/official-methods-of-analysis/','Free gossypol is the principal safety marker; total gossypol supports interpretation.'),
('RICE_BRAN','rice bran','FREE_FATTY_ACIDS','Free fatty acids / acid value','oxidation','% as oleic acid','critical','AOCS acid value/free fatty acid method','Detect hydrolytic rancidity and poor stabilization.','AOCS_OFFICIAL_METHODS','https://www.aocs.org/attain-lab-services/methods','Especially important for full-fat rice bran; sample and store airtight and cool.'),
('RICE_BRAN','rice bran','PEROXIDE_VALUE','Peroxide value','oxidation','meq O2/kg oil','high','AOCS peroxide value method','Screen primary lipid oxidation.','AOCS_OFFICIAL_METHODS','https://www.aocs.org/attain-lab-services/methods','Interpret with p-anisidine and sensory quality; low PV alone does not exclude secondary oxidation.'),
('RICE_BRAN','rice bran','PHYTATE_P','Phytate phosphorus','antinutritional','g/kg','high','Validated phytate/phytate-P method','Estimate phosphorus bound in phytate and mineral interactions.','AOAC_OMA_CURRENT','https://www.aoac.org/official-methods-of-analysis/','Do not treat total P as available or digestible P.'),
('BARLEY_GRAIN','barley grain','BETA_GLUCAN','Mixed-linkage beta-glucan','antinutritional','%','high','AOAC 995.16 or current validated equivalent','Assess soluble NSP/viscosity risk and beta-glucanase requirement.','AOAC_OMA_CURRENT','https://www.aoac.org/official-methods-of-analysis/','Variety and growing conditions strongly influence concentration.'),
('BARLEY_GRAIN','barley grain','DIGESTA_VISCOSITY','Extract/digesta viscosity','processing','mPa·s','medium','Validated viscometry under defined extraction conditions','Estimate functional NSP effect beyond crude fibre.','AOAC_OMA_CURRENT','https://www.aoac.org/official-methods-of-analysis/','Method, temperature and dilution must be standardized.'),
('SORGHUM_GRAIN','sorghum grain','CONDENSED_TANNINS','Condensed tannins','antinutritional','g/kg','critical','Validated butanol-HCl or protein-precipitation assay','Verify low-tannin versus high-tannin sorghum.','AOAC_OMA_CURRENT','https://www.aoac.org/official-methods-of-analysis/','Assay method changes reported values; do not compare different assays without conversion.'),
('MAIZE_GRAIN','maize grain','MYCOTOXIN_PANEL','Aflatoxin, DON, fumonisins, zearalenone','mycotoxin','µg/kg','critical','Validated LC-MS/MS or accredited rapid screen with confirmatory method','Assess mycotoxin risk in grain and finished feed.','AOAC_OMA_CURRENT','https://www.aoac.org/official-methods-of-analysis/','Use representative sampling; contamination is highly heterogeneous.'),
('WHEAT_GRAIN','wheat grain','MYCOTOXIN_PANEL','DON, zearalenone, T-2/HT-2 and other relevant mycotoxins','mycotoxin','µg/kg','critical','Validated LC-MS/MS or accredited rapid screen with confirmatory method','Assess Fusarium and storage-related mycotoxin risk.','AOAC_OMA_CURRENT','https://www.aoac.org/official-methods-of-analysis/','Panel should reflect crop origin and regional surveillance.'),
('CORN_DDGS','maize DDGS','MYCOTOXIN_PANEL','Aflatoxin, DON, fumonisins, zearalenone','mycotoxin','µg/kg','critical','Validated LC-MS/MS or accredited rapid screen with confirmatory method','Detect concentration of mycotoxins during ethanol processing.','AOAC_OMA_CURRENT','https://www.aoac.org/official-methods-of-analysis/','DDGS can concentrate mycotoxins relative to source grain; analyze each lot.'),
('CORN_DDGS','maize DDGS','SULFUR','Total sulfur','mineral','%','high','ICP-OES/validated sulfur method','Assess sulfur contribution and potential interactions.','AOAC_OMA_CURRENT','https://www.aoac.org/official-methods-of-analysis/','Process water and solubles addition can affect sulfur.'),
('FISH_MEAL','fish meal','HISTAMINE','Histamine','antinutritional','mg/kg','critical','AOAC 977.13 or validated HPLC method','Assess freshness, spoilage and biogenic amine risk.','AOAC_OMA_CURRENT','https://www.aoac.org/official-methods-of-analysis/','Consider total volatile basic nitrogen and source freshness.'),
('FISH_MEAL','fish meal','TVN','Total volatile basic nitrogen','processing','mg N/100g','high','Validated TVB-N method','Assess freshness and protein breakdown.','AOAC_OMA_CURRENT','https://www.aoac.org/official-methods-of-analysis/','Interpret with histamine, sensory quality and source process.'),
('FISH_MEAL','fish meal','PEROXIDE_ANISIDINE','Peroxide and p-anisidine values','oxidation','method-specific','high','AOCS peroxide and p-anisidine methods','Assess oxidation of residual fish oil.','AOCS_OFFICIAL_METHODS','https://www.aocs.org/attain-lab-services/methods','Secondary oxidation may persist when peroxide value falls.'),
('FISH_MEAL','fish meal','SALMONELLA','Salmonella spp.','microbiology','presence/absence','critical','ISO 6579-1 or accredited equivalent','Verify microbiological safety.','ISO_6579_1','https://www.iso.org/standard/56712.html','Use representative sampling and accredited laboratory methods.'),
('GROUNDNUT_MEAL','groundnut meal','AFLATOXIN_B1','Aflatoxin B1','mycotoxin','µg/kg','critical','AOAC 991.31 or validated LC-MS/MS','Assess high-priority aflatoxin contamination risk.','AOAC_OMA_CURRENT','https://www.aoac.org/official-methods-of-analysis/','High-risk material; test every incoming lot.'),
('COPRA_MEAL','copra meal','MANNAN_NSP','Mannan / mannan-rich NSP','antinutritional','%','high','Validated NSP/fibre fraction method','Assess substrate load and mannanase response.','AOAC_OMA_CURRENT','https://www.aoac.org/official-methods-of-analysis/','Total crude fibre alone does not characterize mannan.'),
('PALM_KERNEL_MEAL','palm kernel meal','MANNAN_NSP','Mannan / mannan-rich NSP','antinutritional','%','high','Validated NSP/fibre fraction method','Assess substrate load and mannanase response.','AOAC_OMA_CURRENT','https://www.aoac.org/official-methods-of-analysis/','High fibre and mannan; product extraction and shell contamination matter.'),
('BLACK_SOLDIER_FLY_MEAL','black soldier fly larvae meal','CHITIN','Chitin','antinutritional','%','high','Validated chitin/N-acetylglucosamine assay','Assess chitin contribution and digestibility implications.','AOAC_OMA_CURRENT','https://www.aoac.org/official-methods-of-analysis/','Substrate, larval stage, defatting and processing materially alter composition.'),
('SOYBEAN_OIL','soybean oil','FFA_PV_ANISIDINE','FFA, peroxide and p-anisidine values','oxidation','method-specific','critical','AOCS acid value, peroxide and p-anisidine methods','Assess hydrolytic and oxidative rancidity.','AOCS_OFFICIAL_METHODS','https://www.aocs.org/attain-lab-services/methods','Use fatty acid profile and antioxidant history where relevant.'),
('PALM_OIL','palm oil','FFA_PV_ANISIDINE','FFA, peroxide and p-anisidine values','oxidation','method-specific','critical','AOCS acid value, peroxide and p-anisidine methods','Assess hydrolytic and oxidative rancidity.','AOCS_OFFICIAL_METHODS','https://www.aocs.org/attain-lab-services/methods','Fatty acid profile, blending and temperature history affect energy availability.'),
('CORN_DDGS','maize DDGS','REACTIVE_LYSINE','Reactive lysine','amino_acid','g/kg','high','Reactive lysine assay; validated chromatographic method','Detect heat damage and reduced amino acid availability.','AOAC_OMA_CURRENT','https://www.aoac.org/official-methods-of-analysis/','Color is only a screening clue; direct analysis is preferred.'),
('FISH_MEAL','fish meal','ASH_CA_P','Ash, calcium and phosphorus','mineral','%','high','AOAC proximate and mineral methods / ICP-OES','Characterize mineral load and detect excessive bone/ash.','AOAC_OMA_CURRENT','https://www.aoac.org/official-methods-of-analysis/','High ash can dilute protein and alter Ca:P balance.'),
('COTTONSEED_MEAL','cottonseed meal','LYSINE_REACTIVE','Total and reactive lysine','amino_acid','g/kg','high','Amino acid hydrolysis plus reactive lysine method','Detect lysine binding associated with gossypol and heat processing.','AOAC_OMA_CURRENT','https://www.aoac.org/official-methods-of-analysis/','Crude protein alone is insufficient to predict available lysine.')
) as x(ingredient_id,product_form,marker_code,marker_name,category,unit,priority,method,purpose,source_id,locator,notes)
on conflict(ingredient_id,product_form,marker_code) do update set marker_name=excluded.marker_name,marker_category=excluded.marker_category,unit=excluded.unit,test_priority=excluded.test_priority,recommended_method=excluded.recommended_method,purpose=excluded.purpose,source_version_id=excluded.source_version_id,source_locator=excluded.source_locator,notes=excluded.notes;
