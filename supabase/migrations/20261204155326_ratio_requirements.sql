-- v0.10.4: explicit linearizable nutrient-to-energy ratio constraints.
alter table public.requirement_values
  add column if not exists ratio_energy_nutrient_id text,
  add column if not exists ratio_numerator_unit text,
  add column if not exists ratio_denominator_unit text;

alter table public.requirement_values
  drop constraint if exists requirement_values_ratio_metadata_check;
alter table public.requirement_values
  add constraint requirement_values_ratio_metadata_check check (
    (ratio_energy_nutrient_id is null and ratio_numerator_unit is null and ratio_denominator_unit is null)
    or
    (ratio_energy_nutrient_id is not null and ratio_numerator_unit is not null and ratio_denominator_unit is not null
     and energy_system is not null)
  );
