-- v0.10.6: preserve source-specific available-phosphorus systems without silent conversion.
alter table public.requirement_values drop constraint if exists requirement_values_digestibility_system_check;
alter table public.requirement_values add constraint requirement_values_digestibility_system_check
check (digestibility_system = any (array[
  'total','AID','SID','available','available_classical',
  'available_cobb_unspecified','available_hubbard_unspecified',
  'digestible','not_applicable'
]::text[]));

alter table public.ingredient_analyses drop constraint if exists ingredient_analyses_digestibility_system_check;
alter table public.ingredient_analyses add constraint ingredient_analyses_digestibility_system_check
check (digestibility_system = any (array[
  'total','AID','SID','available','available_classical',
  'available_cobb_unspecified','available_hubbard_unspecified',
  'digestible','not_applicable'
]::text[]));
