
delete from public.ingredient_inclusion_guidance g
using public.source_versions sv,public.source_documents d
where g.source_version_id=sv.source_version_id and sv.source_document_id=d.source_document_id
and d.source_id='RIEDEL_2026_SUNFLOWER' and g.ingredient_id='SUNFLOWER_MEAL';

insert into public.ingredient_inclusion_guidance
(ingredient_id,product_form,processing,phase_code,strain_profile_ids,sex_basis,age_day_min,age_day_max,tested_inclusion_fraction,interpretation,evidence_grade,source_version_id,source_locator,evidence_summary,limitations)
select 'SUNFLOWER_MEAL',v.product_form,v.processing,v.phase_code,'{ROSS_308}'::text[],'{male}'::text[],v.age_min,v.age_max,v.inclusion,'performance_tradeoff','moderate',sv.source_version_id,d.canonical_url,v.summary,v.limitations
from (values
('high-fibre sunflower meal (HFSM)','HFSM; CP 38.39%, CF 16.68%, NDF 24.92%','GROWER_11_24',11,24,0.20,'600 male Ross 308 broilers; 20% HFSM tested during days 11–24. Feed intake and body-weight gain were not significantly different from control, but grower FCR was significantly higher.','Specific experimental HFSM product; higher fibre, lower protein than LFSM. Overall FCR was poorer than control.'),
('high-fibre sunflower meal (HFSM)','HFSM; CP 38.39%, CF 16.68%, NDF 24.92%','GROWER_11_24',11,24,0.30,'600 male Ross 308 broilers; 30% HFSM tested during days 11–24. Feed intake and body-weight gain were not significantly different from control, but grower FCR was significantly higher.','Specific experimental HFSM product; not transferable to commercial meal without fibre/AA/AMEn matching.'),
('low-fibre sunflower meal (LFSM)','LFSM; CP 43.84%, CF 10.35%, NDF 20.02%','GROWER_11_24',11,24,0.20,'600 male Ross 308 broilers; 20% LFSM tested during days 11–24. Feed intake and body-weight gain were not significantly different from control, but grower FCR was significantly higher.','Specific experimental LFSM product; higher protein and lower fibre than HFSM. Overall FCR was poorer than control.'),
('low-fibre sunflower meal (LFSM)','LFSM; CP 43.84%, CF 10.35%, NDF 20.02%','GROWER_11_24',11,24,0.30,'600 male Ross 308 broilers; 30% LFSM tested during days 11–24. Feed intake and body-weight gain were not significantly different from control, but grower FCR was significantly higher.','Specific experimental LFSM product; do not infer a universal safe maximum from this trial.'),
('high-fibre sunflower meal (HFSM)','HFSM; CP 38.39%, CF 16.68%, NDF 24.92%','FINISHER_25_38',25,38,0.20,'600 male Ross 308 broilers; 20% HFSM tested during days 25–38. Finisher FCR was numerically higher but not significantly different from control.','Specific experimental HFSM product; overall FCR across the full trial was significantly poorer than control.'),
('high-fibre sunflower meal (HFSM)','HFSM; CP 38.39%, CF 16.68%, NDF 24.92%','FINISHER_25_38',25,38,0.30,'600 male Ross 308 broilers; 30% HFSM tested during days 25–38. Finisher BWG was significantly higher than control and finisher FCR was not significantly different.','Do not interpret the higher BWG as a universal benefit; overall FCR across the full trial was poorer than control.'),
('low-fibre sunflower meal (LFSM)','LFSM; CP 43.84%, CF 10.35%, NDF 20.02%','FINISHER_25_38',25,38,0.20,'600 male Ross 308 broilers; 20% LFSM tested during days 25–38. Finisher BWG was numerically lower and FCR was significantly higher than control.','Specific experimental LFSM product; this treatment showed the clearest adverse finisher response.'),
('low-fibre sunflower meal (LFSM)','LFSM; CP 43.84%, CF 10.35%, NDF 20.02%','FINISHER_25_38',25,38,0.30,'600 male Ross 308 broilers; 30% LFSM tested during days 25–38. Finisher BWG was significantly lower than control; FCR was numerically higher.','Specific experimental LFSM product; avoid treating 30% as a generally safe inclusion.')
) as v(product_form,processing,phase_code,age_min,age_max,inclusion,summary,limitations)
join public.source_documents d on d.source_id='RIEDEL_2026_SUNFLOWER'
join public.source_versions sv on sv.source_document_id=d.source_document_id and sv.version_label='Table 1 normalized extract, HFSM/LFSM proximate values'
on conflict do nothing;
