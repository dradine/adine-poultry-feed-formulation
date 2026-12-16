begin;

-- The NASEM 14-3 normalized extract was corrected to preserve the printed 0–600 g table band
-- separately from the 108–4,306 g lysine-regression domain. Refresh the draft extract hash.
do $$
declare
  v_updated integer;
  v_already integer;
  v_total integer;
begin
  update public.source_versions sv
  set sha256='24ab91d2ddb0526df0930f997f815c8de19291dfe8cb164ebcb185d2bada7bb4'
  from public.source_documents sd
  where sd.source_document_id=sv.source_document_id
    and sd.source_id='NASEM14_3'
    and sv.version_label='2026'
    and sv.hash_scope='normalized_extract'
    and sv.approval_status='draft'
    and sv.sha256='60315725f8c5903f0fa2e7540b4871a8f769d5eb6caa92aa950fbe15292d67b4';
  get diagnostics v_updated = row_count;

  -- The seed payload may already carry the corrected extract hash. Accept exactly
  -- one row in that state; reject missing, duplicate or non-draft source versions.
  select count(*) into v_total
  from public.source_versions sv
  join public.source_documents sd on sd.source_document_id=sv.source_document_id
  where sd.source_id='NASEM14_3'
    and sv.version_label='2026'
    and sv.hash_scope='normalized_extract'
    and sv.approval_status='draft';

  select count(*) into v_already
  from public.source_versions sv
  join public.source_documents sd on sd.source_document_id=sv.source_document_id
  where sd.source_id='NASEM14_3'
    and sv.version_label='2026'
    and sv.hash_scope='normalized_extract'
    and sv.approval_status='draft'
    and sv.sha256='24ab91d2ddb0526df0930f997f815c8de19291dfe8cb164ebcb185d2bada7bb4';

  -- Migrations execute before seed SQL in Supabase. An absent row is therefore
  -- valid here; the idempotent seed function creates the normalized source version
  -- after migrations. If the row already exists, it must be exactly one approved
  -- draft hash in either the old-to-new transition or final state.
  if v_total = 0 then
    null;
  elsif v_total = 1 and v_already = 1 then
    null;
  elsif v_total = 1 and v_updated = 1 and v_already = 0 then
    raise exception 'NASEM14_3 hash update did not persist the expected final hash';
  else
    raise exception 'Expected zero pre-seed rows or exactly one final draft NASEM14_3 normalized extract; updated %, total %, final matches %', v_updated, v_total, v_already;
  end if;
end $$;

commit;
