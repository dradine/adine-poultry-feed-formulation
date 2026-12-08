-- v0.10.2: distinguish the printed Table 14-3 BW-band lookup from the separate lysine regression domain.
update public.requirement_profiles rp
set scope = jsonb_set(
  jsonb_set(
    jsonb_set(
      coalesce(rp.scope,'{}'::jsonb),
      '{bw_g_min}', '0'::jsonb, true
    ),
    '{bw_g_max}', '4300'::jsonb, true
  ),
  '{regression_domain}',
  '{"bw_g_min":108,"bw_g_max":4306,"equations":["SID_LYSINE_PERCENT","SID_LYSINE_MG_BIRD_DAY"],"activation_status":"research_only_not_implemented"}'::jsonb,
  true
) || jsonb_build_object(
  'notes',
  'Male pooled Ross/Cobb datasets only. This engine uses the printed Table 14-3 body-weight band lookup from 0 to 4,300 g without interpolation or extrapolation. The separate SID-lysine regression equations have an empirical midpoint domain of 108 to 4,306 g and are not implemented by this lookup profile. Mean ME is research-diet context, not a ME requirement.'
)
from public.source_versions sv
join public.source_documents sd on sd.source_document_id=sv.source_document_id
where rp.source_version_id=sv.source_version_id
  and sd.source_id='NASEM14_3'
  and rp.approval_status='draft';
