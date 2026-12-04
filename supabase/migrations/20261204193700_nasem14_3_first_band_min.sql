-- Table 14-3's first printed BW band is 0–600 g; 108 g belongs only to the separate regression midpoint domain.
alter table public.requirement_values
  drop constraint if exists requirement_values_bw_g_min_check;
alter table public.requirement_values
  add constraint requirement_values_bw_g_min_check
  check (bw_g_min is null or bw_g_min >= 0);

update public.requirement_values rv
set bw_g_min=0
from public.requirement_profiles rp
join public.source_versions sv on sv.source_version_id=rp.source_version_id
join public.source_documents sd on sd.source_document_id=sv.source_document_id
where rv.requirement_profile_id=rp.requirement_profile_id
  and sd.source_id='NASEM14_3'
  and rv.phase_code='bw_0_600'
  and rv.bw_g_min=108;
