begin;

-- The NASEM 14-3 normalized extract was corrected to preserve the printed 0–600 g table band
-- separately from the 108–4,306 g lysine-regression domain. Refresh the draft extract hash.
do $$
declare
  v_updated integer;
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

  -- Idempotency: the corrected hash may already be present in a clean seed or
  -- when this migration is replayed in a rebuilt validation database.
  if v_updated = 0 then
    select count(*) into v_updated
    from public.source_versions sv
    join public.source_documents sd using (source_document_id)
    where sd.source_id='NASEM14_3'
      and sv.version_label='2026'
      and sv.hash_scope='normalized_extract'
      and sv.approval_status='draft'
      and sv.sha256='24ab91d2ddb0526df0930f997f815c8de19291dfe8cb164ebcb185d2bada7bb4';
  end if;

  if v_updated <> 1 then
    raise exception 'Expected exactly one draft NASEM14_3 normalized extract at corrected hash; found %', v_updated;
  end if;
end $$;

commit;
