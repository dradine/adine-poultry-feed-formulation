-- v0.10.7: allow an explicitly sex-neutral manufacturer table when the source does not separate sex.
alter table public.strain_profile_versions drop constraint if exists strain_profile_versions_sex_basis_check;
alter table public.strain_profile_versions add constraint strain_profile_versions_sex_basis_check
check (sex_basis = any (array['male','female','as_hatched','mixed','unknown','any']::text[]));
