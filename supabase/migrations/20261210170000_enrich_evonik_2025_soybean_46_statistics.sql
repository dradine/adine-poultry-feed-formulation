-- Preserve the dispersion and observed range published in Evonik 2025 USA Feed Ingredient Report, Table 2.
-- The 2025 crop aggregate is n=252 and standardized to 88% dry matter by the source.
-- Values remain source-reference only; this does not create an assayed lot or solver eligibility.

with source_stats(nutrient_id, expected_mean, sd_value, min_value, max_value) as (
    values
      ('CRUDE_PROTEIN',45.98,0.74,43.76,47.96),
      ('ETHER_EXTRACT',2.55,0.52,1.70,4.40),
      ('STARCH',0.52,0.08,0.30,0.70),
      ('SUGAR',11.10,0.53,9.70,12.10),
      ('ASH',6.26,0.16,5.80,6.80),
      ('CRUDE_FIBRE',4.00,0.45,2.80,5.60),
      ('AA_MET_TOTAL',0.61,0.01,0.58,0.64),
      ('AA_CYS_TOTAL',0.66,0.02,0.60,0.71),
      ('AA_MET_CYS_TOTAL',1.27,0.03,1.18,1.33),
      ('AA_LYS_TOTAL',2.84,0.05,2.68,2.97),
      ('AA_THR_TOTAL',1.78,0.03,1.68,1.85),
      ('AA_TRP_TOTAL',0.63,0.01,0.60,0.66),
      ('AA_ARG_TOTAL',3.33,0.06,3.17,3.51),
      ('AA_ILE_TOTAL',2.07,0.04,1.97,2.17),
      ('AA_LEU_TOTAL',3.45,0.06,3.27,3.61),
      ('AA_VAL_TOTAL',2.17,0.03,2.07,2.27),
      ('AA_HIS_TOTAL',1.19,0.02,1.12,1.24),
      ('AA_PHE_TOTAL',2.31,0.04,2.19,2.42)
)
update public.ingredient_reference_values v
set sd = s.sd_value,
    min_value = s.min_value,
    max_value = s.max_value
from public.ingredient_reference_profiles p
join source_stats s on true
where p.profile_id = v.profile_id
  and p.ingredient_id = 'SOYBEAN_MEAL_46'
  and p.profile_code = 'EVONIK_2025_88DM_USA_CROP'
  and v.nutrient_id = s.nutrient_id
  and v.sample_count = 252
  and v.mean_value = s.expected_mean;

do $$
begin
    if (
        select count(*)
        from public.ingredient_reference_values v
        join public.ingredient_reference_profiles p using (profile_id)
        where p.ingredient_id = 'SOYBEAN_MEAL_46'
          and p.profile_code = 'EVONIK_2025_88DM_USA_CROP'
          and v.sample_count = 252
          and v.sd is not null
          and v.min_value is not null
          and v.max_value is not null
    ) <> 18 then
        raise exception 'Evonik 2025 SBM 46 dispersion update expected exactly 18 matched source rows';
    end if;
end $$;
