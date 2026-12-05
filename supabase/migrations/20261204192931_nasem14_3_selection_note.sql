update public.requirement_profiles rp
set source_selection_note =
  'NASEM Table 14-3 is used here only as the male pooled Ross/Cobb printed BW-band lookup (0–4,300 g). The separate SID-Lys regression equations have a 108–4,306 g empirical midpoint domain and remain research-only/not implemented; they are not used to extend this table lookup.'
from public.source_versions sv
join public.source_documents sd on sd.source_document_id=sv.source_document_id
where rp.source_version_id=sv.source_version_id
  and sd.source_id='NASEM14_3'
  and rp.approval_status='draft';
