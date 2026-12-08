
update public.ingredient_inclusion_guidance g set
 evidence_summary='Systematic review and meta-analysis of broiler cDDGS studies: increasing dietary cDDGS inclusion was associated with reduced growth performance, with a larger penalty in starter than finisher. 20% is a studied level represented in the literature, not a recommended or universally safe maximum.',
 limitations='No universal safe maximum can be derived from the pooled result. Source-to-source AMEn and amino acid digestibility variation is substantial; formulate from lot-specific values and use greater caution in starter diets.'
from public.source_versions sv join public.source_documents d using(source_document_id)
where g.source_version_id=sv.source_version_id and d.source_id='JANG_2022_DDGS_META'
and g.ingredient_id='CORN_DDGS' and g.tested_inclusion_fraction=0.20;

update public.ingredient_inclusion_guidance g set
 interpretation='performance_tradeoff',
 evidence_summary='680 male Hubbard broilers; 0, 2, 4, 6 and 8% soybean hulls tested for 35 d. The 2% treatment showed the most consistent growth advantage; nutrient digestibility remained unaffected up to 4%, but growth performance declined as inclusion increased above 2%.',
 limitations='4% is a tested level with a digestibility advantage relative to higher hull levels, but it was not the best growth treatment. Do not treat 4% as a performance-neutral recommendation.'
from public.source_versions sv join public.source_documents d using(source_document_id)
where g.source_version_id=sv.source_version_id and d.source_id='SOYHULLS_2024'
and g.ingredient_id='SOYBEAN_HULLS' and g.tested_inclusion_fraction=0.04;

insert into public.ingredient_inclusion_guidance
(ingredient_id,product_form,processing,phase_code,strain_profile_ids,sex_basis,age_day_min,age_day_max,tested_inclusion_fraction,interpretation,evidence_grade,source_version_id,source_locator,evidence_summary,limitations)
select 'SOYBEAN_HULLS','soybean hulls','unprocessed soybean hulls','ALL','{}'::text[],'{male}'::text[],1,35,0.02,'no_major_growth_effect','moderate',sv.source_version_id,d.canonical_url,
 '680 male Hubbard broilers; 2% soybean hulls was the lowest inclusion treatment and showed body-weight gain comparable to or better than control, with the most consistent performance and nutrient-utilization response across the trial.',
 'This is one 35-day Hubbard trial. Do not generalize to other hull grades, particle sizes, strains or diet energy/fibre matrices.'
from public.source_documents d join public.source_versions sv using(source_document_id)
where d.source_id='SOYHULLS_2024' and sv.version_label='2026-12-05 metadata snapshot'
on conflict do nothing;
