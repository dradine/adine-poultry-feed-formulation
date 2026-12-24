begin;

insert into public.nutrient_definitions(
  nutrient_id, canonical_name, unit_dimension, description, is_active
)
values (
  'CALCIUM_UNSPECIFIED',
  'Calcium (source method unspecified)',
  'concentration',
  'Manufacturer table labels Calcium without specifying total, soluble, or another calcium basis. Keep reference-only until method is confirmed.',
  true
)
on conflict (nutrient_id) do nothing;

update public.requirement_values
set nutrient_id='CALCIUM_UNSPECIFIED',
    constraint_role='reference_only',
    source_locator=case when position('basis unspecified; not total calcium' in source_locator)>0 then source_locator else source_locator || '; source labels Calcium only; basis unspecified; not total calcium' end
where requirement_profile_id='1f0eb157-c8ea-5ea1-9483-7a313f337927'
  and nutrient_id='CALCIUM_TOTAL';

update public.requirement_values
set constraint_role='reference_only',
    digestibility_system='available_cobb_unspecified',
    source_locator=case when position('available-phosphorus method unspecified; reference only' in source_locator)>0 then source_locator else source_locator || '; available-phosphorus method unspecified; reference only' end
where requirement_profile_id='1f0eb157-c8ea-5ea1-9483-7a313f337927'
  and nutrient_id='PHOSPHORUS_AVAILABLE';

update public.requirement_values
set target_value=coalesce(target_value,lower_value),
    lower_value=null,
    source_locator=case when position('AMEn is a published target' in source_locator)>0 then source_locator else source_locator || '; AMEn is a published target, not a hard minimum' end
where requirement_profile_id='1f0eb157-c8ea-5ea1-9483-7a313f337927'
  and nutrient_id='AMEn';

update public.requirement_profiles
set scope=(scope - 'market_class') || jsonb_build_object(
      'coverage_status','partial',
      'blocked_age_day_values',jsonb_build_array(50),
      'available_phosphorus_system','available_cobb_unspecified',
      'calcium_basis','unspecified'
    ),
    source_selection_note='Cobb800 Broiler Nutrition and Management Supplement 5-2026, printed pp.20-21. AMEn is explicit. Amino acids are digestible, but SID is not specified; use generic digestible only. Calcium basis is unspecified and is reference-only, not Total Calcium. Available P method is unspecified and reference-only. CP is advisory/reference-only. Choline is a complete-feed minimum. Sodium/chloride/potassium are only specified for Grower 2. Day 50 is blocked because Finisher 2 is printed >50 and Finisher 1 ends at 49. p.21 ratios remain reference-only and are not hard minima. Analysis-only, no LP or production.'
where requirement_profile_id='1f0eb157-c8ea-5ea1-9483-7a313f337927';

update public.strain_profile_versions
set payload=payload || jsonb_build_object(
      'blocked_age_day_values',jsonb_build_array(50),
      'source_selection_note','Cobb800 Broiler Nutrition and Management Supplement 5-2026, printed pp.20-21. AMEn explicit; amino acids digestible but not identified as SID; calcium and available-P methods unspecified; CP advisory; choline complete-feed minimum; day 50 blocked; p.21 ratios reference-only; analysis-only.'
    )
where profile_version_id='2c86fed4-b0c7-5706-9814-d69bd1ceeb52';

update public.source_versions
set locator='https://cobbgenetics.com/assets/Cobb-Files/Cobb800_5-2026_Digital.pdf#page=20; printed pp.20-21, Table 20/21, 5-2026; SHA-256 covers the normalized 78-row Table 20 requirement extract, not the original PDF bytes; retrieved 2026-12-11'
where source_version_id='0b1011cc-3a65-5a18-be81-8802e292e07a';

update public.source_versions sv
set hash_scope='normalized_extract',
    sha256=(
      select encode(digest(convert_to(coalesce(string_agg(
        concat_ws('|',nutrient_id,coalesce(age_day_min::text,''),coalesce(age_day_max::text,''),
          coalesce(lower_value::text,''),coalesce(target_value::text,''),coalesce(upper_value::text,''),
          unit,basis,coalesce(digestibility_system,''),coalesce(energy_system,''),
          phase_code,constraint_role,source_locator),
        chr(10) order by age_day_min,nutrient_id
      ),''),'UTF8'),'sha256'),'hex')
      from public.requirement_values
      where requirement_profile_id='1f0eb157-c8ea-5ea1-9483-7a313f337927'
    )
where sv.source_version_id='0b1011cc-3a65-5a18-be81-8802e292e07a';

commit;