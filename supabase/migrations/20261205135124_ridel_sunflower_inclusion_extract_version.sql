
insert into public.source_versions(source_document_id,version_label,sha256,locator,approval_status,hash_scope)
select d.source_document_id,'Table 4 normalized production response, HFSM/LFSM 20/30%',
encode(digest(convert_to('Riedel 2026 Animals 16:162; Table 4; 600 male Ross 308; HFSM/LFSM 20/30%; grower days 11-24; finisher days 25-38','UTF8'),'sha256'),'hex'),
'https://doi.org/10.3390/ani16020162','draft','normalized_extract'
from public.source_documents d where d.source_id='RIEDEL_2026_SUNFLOWER'
and not exists(select 1 from public.source_versions sv where sv.source_document_id=d.source_document_id and sv.version_label='Table 4 normalized production response, HFSM/LFSM 20/30%');

update public.ingredient_inclusion_guidance g set source_version_id=sv.source_version_id
from public.source_versions sv join public.source_documents d using(source_document_id)
where d.source_id='RIEDEL_2026_SUNFLOWER'
and sv.version_label='Table 4 normalized production response, HFSM/LFSM 20/30%'
and g.source_locator=d.canonical_url
and g.ingredient_id='SUNFLOWER_MEAL'
and g.phase_code in ('GROWER_11_24','FINISHER_25_38');

update public.source_versions sv set sha256=encode(digest(convert_to(
 (select coalesce(jsonb_agg(to_jsonb(g) order by g.product_form,g.phase_code,g.tested_inclusion_fraction),'[]'::jsonb)::text
 from (select ingredient_id,product_form,processing,phase_code,strain_profile_ids,sex_basis,age_day_min,age_day_max,tested_inclusion_fraction,interpretation,evidence_grade,source_locator,evidence_summary,limitations from public.ingredient_inclusion_guidance where source_version_id=sv.source_version_id) g)
 ,'UTF8'),'sha256'),'hex')
where sv.version_label='Table 4 normalized production response, HFSM/LFSM 20/30%';
