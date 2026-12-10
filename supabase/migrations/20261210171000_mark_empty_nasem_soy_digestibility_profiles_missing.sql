-- These two NASEM Table 3-1 soybean entries currently have no imported numeric digestibility rows.
-- Do not present an empty profile as a usable partial nutrient matrix.

update public.ingredient_reference_profiles p
set profile_status = 'missing',
    notes = concat_ws(
        ' ',
        nullif(btrim(p.notes), ''),
        'No numeric AID/SID observations are currently imported for this profile; do not use for formulation until Table 3-1 values, sample counts, SD, source locators and license review are entered.'
    )
where p.profile_code in (
    'NASEM2026_TABLE3_1_SOYBEAN_MEAL_44',
    'NASEM2026_TABLE3_1_SOYBEAN_MEAL_48'
)
and not exists (
    select 1
    from public.ingredient_reference_values v
    where v.profile_id = p.profile_id
);

do $$
begin
    if (
        select count(*)
        from public.ingredient_reference_profiles p
        where p.profile_code in (
            'NASEM2026_TABLE3_1_SOYBEAN_MEAL_44',
            'NASEM2026_TABLE3_1_SOYBEAN_MEAL_48'
        )
          and p.profile_status = 'missing'
          and not exists (
              select 1
              from public.ingredient_reference_values v
              where v.profile_id = p.profile_id
          )
    ) <> 2 then
        raise exception 'Expected two empty NASEM Table 3-1 soybean profiles to be marked missing';
    end if;
end $$;
