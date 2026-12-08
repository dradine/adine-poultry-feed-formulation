begin;

-- Numeric source data is distributable only after scientific approval,
-- source-version approval, strain-profile approval, and an explicit
-- commercial/public-domain license status.

drop policy if exists requirement_profiles_read on public.requirement_profiles;
create policy requirement_profiles_read
on public.requirement_profiles
for select
to authenticated
using (
  approval_status = 'approved'
  and exists (
    select 1
    from public.source_versions sv
    join public.source_documents sd
      on sd.source_document_id = sv.source_document_id
    where sv.source_version_id = requirement_profiles.source_version_id
      and sv.approval_status = 'approved'
      and sd.license_status in ('commercial_permitted', 'public_domain')
  )
  and exists (
    select 1
    from public.strain_profile_versions spv
    where spv.profile_version_id = requirement_profiles.profile_version_id
      and spv.approval_status = 'approved'
  )
);

drop policy if exists requirement_values_read on public.requirement_values;
create policy requirement_values_read
on public.requirement_values
for select
to authenticated
using (
  exists (
    select 1
    from public.requirement_profiles rp
    join public.source_versions sv
      on sv.source_version_id = rp.source_version_id
    join public.source_documents sd
      on sd.source_document_id = sv.source_document_id
    join public.strain_profile_versions spv
      on spv.profile_version_id = rp.profile_version_id
    where rp.requirement_profile_id = requirement_values.requirement_profile_id
      and rp.approval_status = 'approved'
      and sv.approval_status = 'approved'
      and sd.license_status in ('commercial_permitted', 'public_domain')
      and spv.approval_status = 'approved'
  )
);

drop policy if exists added_supplement_specs_read on public.added_supplement_specs;
create policy added_supplement_specs_read
on public.added_supplement_specs
for select
to authenticated
using (
  approval_status = 'approved'
  and exists (
    select 1
    from public.source_versions sv
    join public.source_documents sd
      on sd.source_document_id = sv.source_document_id
    where sv.source_version_id = added_supplement_specs.source_version_id
      and sv.approval_status = 'approved'
      and sd.license_status in ('commercial_permitted', 'public_domain')
  )
  and exists (
    select 1
    from public.strain_profile_versions spv
    where spv.profile_version_id = added_supplement_specs.profile_version_id
      and spv.approval_status = 'approved'
  )
);

commit;
